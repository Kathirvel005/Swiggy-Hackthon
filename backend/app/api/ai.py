"""AI budget optimizer and BiteBot chat endpoints."""

from decimal import Decimal
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.ai.bitebot import run_bitebot_chat
from app.ai.optimizer import optimize_group_budget
from app.api.deps import get_current_user
from app.core.rate_limit import rate_limit_ai
from app.database.session import get_db
from app.models.ai import AIRecommendation
from app.models.cart import CartItem
from app.models.group import Group, GroupMember
from app.models.restaurant import MenuItem
from app.models.user import User
from app.schemas.ai import (
    BiteBotChatRequest,
    BiteBotChatResponse,
    MultiModeOptimizationResponse,
    OptimizationPlanOut,
    OptimizeBudgetRequest,
    OptimizerMemberInput,
    RecommendationActionRequest,
)
from app.services.cart_service import build_group_cart_snapshot
from app.services.group_service import ensure_group_member, get_or_create_group_cart
from app.utils.money import to_decimal
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/ai", tags=["AI Engine & BiteBot"])


def _resolve_members_and_budget(
    db: Session, payload: OptimizeBudgetRequest, current_user: User
) -> tuple[List[OptimizerMemberInput], Decimal, Decimal | None, str | None]:
    if payload.group_id:
        group, _ = ensure_group_member(db, payload.group_id, current_user)
        gms = (
            db.query(GroupMember)
            .filter(GroupMember.group_id == group.id, GroupMember.status == "active")
            .all()
        )
        members: List[OptimizerMemberInput] = []
        for gm in gms:
            u = db.query(User).filter(User.id == gm.user_id).first()
            if not u:
                continue
            pref = u.preference
            members.append(
                OptimizerMemberInput(
                    user_id=u.id,
                    name=u.full_name,
                    dietary_type=pref.dietary_type if pref else "veg",
                    allergies=pref.allergies if pref else [],
                    favorite_cuisines=pref.favorite_cuisines if pref else [],
                    spice_level=pref.spice_level if pref else "medium",
                    individual_budget=gm.individual_budget or group.individual_budget_limit,
                )
            )
        budget = payload.total_budget or to_decimal(group.total_budget)
        ind_limit = payload.individual_budget_limit or (
            to_decimal(group.individual_budget_limit) if group.individual_budget_limit else None
        )
        rest_id = payload.restaurant_id or group.restaurant_id
        return members, budget, ind_limit, rest_id

    members = payload.members or [
        OptimizerMemberInput(
            user_id=current_user.id,
            name=current_user.full_name,
            dietary_type=current_user.preference.dietary_type if current_user.preference else "veg",
            allergies=current_user.preference.allergies if current_user.preference else [],
            favorite_cuisines=current_user.preference.favorite_cuisines if current_user.preference else [],
            spice_level=current_user.preference.spice_level if current_user.preference else "medium",
        )
    ]
    budget = payload.total_budget or Decimal("1000.00")
    return members, budget, payload.individual_budget_limit, payload.restaurant_id


def _save_recommendation(
    db: Session,
    plan: OptimizationPlanOut,
    group_id: str | None,
    user_id: str,
) -> str:
    rec = AIRecommendation(
        group_id=group_id,
        user_id=user_id,
        restaurant_id=plan.restaurant_id,
        mode=plan.mode,
        total_budget=plan.total_budget,
        total_cost=plan.total_cost,
        remaining_budget=plan.remaining_budget,
        estimated_savings=plan.estimated_savings,
        shared_charges=plan.shared_charges,
        recommendation_json=plan.model_dump(mode="json"),
        explanation=plan.reason,
        status="pending",
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec.id


@router.post("/optimize-budget", response_model=MultiModeOptimizationResponse, dependencies=[Depends(rate_limit_ai)])
def optimize_budget_endpoint(
    payload: OptimizeBudgetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    members, budget, ind_limit, rest_id = _resolve_members_and_budget(db, payload, current_user)
    plans = {}
    for m in ("cheapest", "best_match", "balanced"):
        plan = optimize_group_budget(
            db=db,
            members=members,
            total_budget=budget,
            individual_limit=ind_limit,
            restaurant_id=rest_id,
            mode=m,
        )
        rec_id = _save_recommendation(db, plan, payload.group_id, current_user.id)
        plan.recommendation_id = rec_id
        plans[m] = plan

    return MultiModeOptimizationResponse(selected_mode=payload.mode, plans=plans)


@router.post("/recommendations", response_model=OptimizationPlanOut, dependencies=[Depends(rate_limit_ai)])
def single_recommendation(
    payload: OptimizeBudgetRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    members, budget, ind_limit, rest_id = _resolve_members_and_budget(db, payload, current_user)
    plan = optimize_group_budget(
        db=db,
        members=members,
        total_budget=budget,
        individual_limit=ind_limit,
        restaurant_id=rest_id,
        mode=payload.mode,
    )
    rec_id = _save_recommendation(db, plan, payload.group_id, current_user.id)
    plan.recommendation_id = rec_id
    return plan


@router.get("/recommendations/{recommendation_id}", response_model=OptimizationPlanOut)
def get_recommendation(
    recommendation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(AIRecommendation).filter(AIRecommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")
    if rec.group_id:
        ensure_group_member(db, rec.group_id, current_user)
    elif rec.user_id != current_user.id and current_user.role != "platform_admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    plan = OptimizationPlanOut(**rec.recommendation_json)
    plan.recommendation_id = rec.id
    return plan


@router.post("/recommendations/{recommendation_id}/action")
async def action_recommendation(
    recommendation_id: str,
    payload: RecommendationActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = db.query(AIRecommendation).filter(AIRecommendation.id == recommendation_id).first()
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found")

    if rec.group_id:
        group, _ = ensure_group_member(db, rec.group_id, current_user)
        if payload.status == "accepted":
            if group.is_locked or group.status != "open":
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Group is locked")
            plan = OptimizationPlanOut(**rec.recommendation_json)
            if not plan.feasible:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot apply infeasible plan")
            cart = get_or_create_group_cart(db, group)
            # Replace cart with AI optimized items for each active group member
            db.query(CartItem).filter(CartItem.group_id == group.id).delete()
            if plan.restaurant_id:
                cart.restaurant_id = plan.restaurant_id
                if not group.restaurant_id:
                    group.restaurant_id = plan.restaurant_id
            for alloc in plan.allocations:
                mi = db.query(MenuItem).filter(MenuItem.id == alloc.menu_item_id).first()
                target_user = db.query(User).filter(User.id == alloc.member_id).first()
                uid = target_user.id if target_user else current_user.id
                if mi:
                    db.add(
                        CartItem(
                            cart_id=cart.id,
                            group_id=group.id,
                            user_id=uid,
                            menu_item_id=mi.id,
                            quantity=alloc.quantity,
                            unit_price=mi.price,
                            special_instructions=f"AI {plan.mode} recommendation",
                        )
                    )
            rec.status = "accepted"
            db.commit()
            snapshot = build_group_cart_snapshot(db, group.id)
            await ws_manager.broadcast_group_event(
                group.id,
                {
                    "event": "cart_updated",
                    "action": "ai_plan_applied",
                    "group_id": group.id,
                    "actor_name": current_user.full_name,
                    "cart": snapshot.model_dump(mode="json"),
                },
            )
            return {"success": True, "status": rec.status, "cart": snapshot.model_dump(mode="json")}

    rec.status = payload.status
    db.commit()
    return {"success": True, "status": rec.status}


@router.post("/chat", response_model=BiteBotChatResponse, dependencies=[Depends(rate_limit_ai)])
def chat_with_bitebot(
    payload: BiteBotChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.group_id:
        ensure_group_member(db, payload.group_id, current_user)
    return run_bitebot_chat(db, payload.message, current_user, payload.group_id)
