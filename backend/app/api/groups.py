"""Group order management endpoints: create, list, detail, join, invite, leave, admin controls."""

from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.database.session import get_db
from app.models.ai import Notification
from app.models.cart import Cart, CartItem
from app.models.group import Group, GroupInvitation, GroupMember
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.group import (
    GroupCreateRequest,
    GroupDetailOut,
    GroupInviteOut,
    GroupSummaryOut,
    GroupUpdateRequest,
    JoinGroupRequest,
)
from app.services.group_service import (
    build_group_detail,
    build_group_summary,
    create_invitation_record,
    ensure_group_member,
    generate_invite_code,
)
from app.utils.qr import generate_qr_data_url
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/api/groups", tags=["Groups"])


@router.post("", response_model=GroupDetailOut, status_code=status.HTTP_201_CREATED)
async def create_group(
    payload: GroupCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.restaurant_id:
        rest = db.query(Restaurant).filter(Restaurant.id == payload.restaurant_id).first()
        if not rest:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected restaurant not found")

    code = generate_invite_code(db)
    group = Group(
        name=payload.name.strip(),
        description=payload.description.strip() if payload.description else None,
        creator_id=current_user.id,
        restaurant_id=payload.restaurant_id,
        max_members=payload.max_members,
        total_budget=payload.total_budget,
        individual_budget_limit=payload.individual_budget_limit,
        delivery_location=payload.delivery_location.strip(),
        order_deadline=payload.order_deadline,
        status="open",
        is_locked=False,
        invitation_code=code,
        split_method=payload.split_method,
    )
    db.add(group)
    db.flush()

    member = GroupMember(
        group_id=group.id,
        user_id=current_user.id,
        role="admin",
        individual_budget=payload.individual_budget_limit,
        status="active",
    )
    db.add(member)
    create_invitation_record(db, group, current_user.id)
    db.add(Cart(group_id=group.id, restaurant_id=payload.restaurant_id, status="active"))
    db.add(
        Notification(
            user_id=current_user.id,
            group_id=group.id,
            title="Group Created",
            message=f"Group '{group.name}' is live! Share code {code} to invite friends.",
            type="group",
            link_url=f"/group/{group.id}",
        )
    )
    db.commit()
    db.refresh(group)
    return build_group_detail(db, group)


@router.get("", response_model=List[GroupSummaryOut])
def list_my_groups(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    memberships = (
        db.query(GroupMember)
        .filter(GroupMember.user_id == current_user.id, GroupMember.status == "active")
        .all()
    )
    group_ids = [m.group_id for m in memberships]
    if not group_ids:
        return []
    groups = (
        db.query(Group)
        .filter(Group.id.in_(group_ids))
        .order_by(Group.created_at.desc())
        .all()
    )
    return [build_group_summary(db, g) for g in groups]


@router.get("/{group_id}", response_model=GroupDetailOut)
def get_group_detail(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, _ = ensure_group_member(db, group_id, current_user)
    return build_group_detail(db, group)


@router.post("/join", response_model=GroupDetailOut)
async def join_group(
    payload: JoinGroupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    code = payload.invitation_code.strip().upper()
    group = db.query(Group).filter(Group.invitation_code == code).first()
    if not group:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid invitation code")

    if group.status in ("cancelled", "ordered"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot join a group that is already {group.status}",
        )
    if group.is_locked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This group is locked by the group admin",
        )
    if group.order_deadline:
        dl = group.order_deadline
        if dl.tzinfo is None:
            dl = dl.replace(tzinfo=timezone.utc)
        if dl < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Group order deadline has passed")

    existing = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group.id, GroupMember.user_id == current_user.id)
        .first()
    )
    if existing and existing.status == "active":
        return build_group_detail(db, group)

    active_count = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group.id, GroupMember.status == "active")
        .count()
    )
    if active_count >= group.max_members:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Group has reached maximum member limit")

    inv = (
        db.query(GroupInvitation)
        .filter(GroupInvitation.code == code, GroupInvitation.is_active.is_(True))
        .first()
    )
    if inv:
        if inv.expires_at:
            exp = inv.expires_at if inv.expires_at.tzinfo else inv.expires_at.replace(tzinfo=timezone.utc)
            if exp < datetime.now(timezone.utc):
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invitation has expired")
        if inv.use_count >= inv.max_uses:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invitation usage limit reached")
        inv.use_count += 1

    if existing:
        existing.status = "active"
        existing.dietary_note = payload.dietary_note
        existing.joined_at = datetime.now(timezone.utc)
    else:
        db.add(
            GroupMember(
                group_id=group.id,
                user_id=current_user.id,
                role="member",
                individual_budget=group.individual_budget_limit,
                dietary_note=payload.dietary_note,
                status="active",
            )
        )

    db.add(
        Notification(
            user_id=group.creator_id,
            group_id=group.id,
            title="New Member Joined",
            message=f"{current_user.full_name} joined '{group.name}'.",
            type="group",
            link_url=f"/group/{group.id}",
        )
    )
    db.commit()

    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "member_joined",
            "group_id": group.id,
            "user_id": current_user.id,
            "user_name": current_user.full_name,
            "message": f"{current_user.full_name} joined the group",
        },
    )
    return build_group_detail(db, group)


@router.post("/{group_id}/invite", response_model=GroupInviteOut)
def get_or_refresh_invite(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    group, _ = ensure_group_member(db, group_id, current_user)
    inv = create_invitation_record(db, group, current_user.id)
    db.commit()
    invite_url = f"{settings.NEXT_PUBLIC_APP_URL}/groups?code={group.invitation_code}"
    return GroupInviteOut(
        group_id=group.id,
        invitation_code=group.invitation_code,
        invite_url=invite_url,
        qr_code_data_url=generate_qr_data_url(invite_url),
        expires_at=inv.expires_at,
    )


@router.post("/{group_id}/leave")
async def leave_group(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, membership = ensure_group_member(db, group_id, current_user)
    if not membership:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Not a member")
    if group.creator_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group creator cannot leave; cancel the group instead",
        )
    membership.status = "left"
    db.query(CartItem).filter(
        CartItem.group_id == group.id, CartItem.user_id == current_user.id
    ).delete()
    db.commit()

    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "member_left",
            "group_id": group.id,
            "user_id": current_user.id,
            "user_name": current_user.full_name,
            "message": f"{current_user.full_name} left the group",
        },
    )
    return {"success": True, "message": "Left group successfully"}


@router.patch("/{group_id}", response_model=GroupDetailOut)
async def update_group(
    group_id: str,
    payload: GroupUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, _ = ensure_group_member(db, group_id, current_user, require_admin=True)
    if group.status in ("cancelled", "ordered"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Group is already {group.status}")

    for field in (
        "name",
        "description",
        "total_budget",
        "individual_budget_limit",
        "delivery_location",
        "order_deadline",
        "restaurant_id",
        "is_locked",
        "split_method",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(group, field, val)

    if payload.is_locked is not None:
        group.status = "locked" if payload.is_locked else "open"

    if payload.restaurant_id:
        cart = db.query(Cart).filter(Cart.group_id == group.id).first()
        if cart:
            cart.restaurant_id = payload.restaurant_id

    db.commit()
    db.refresh(group)

    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "group_updated",
            "group_id": group.id,
            "is_locked": group.is_locked,
            "status": group.status,
            "message": "Group settings updated by admin",
        },
    )
    return build_group_detail(db, group)


@router.delete("/{group_id}/members/{member_user_id}")
async def remove_group_member(
    group_id: str,
    member_user_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, _ = ensure_group_member(db, group_id, current_user, require_admin=True)
    if member_user_id == group.creator_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot remove group creator")

    gm = (
        db.query(GroupMember)
        .filter(
            GroupMember.group_id == group.id,
            GroupMember.user_id == member_user_id,
            GroupMember.status == "active",
        )
        .first()
    )
    if not gm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Member not found in group")
    gm.status = "removed"
    db.query(CartItem).filter(
        CartItem.group_id == group.id, CartItem.user_id == member_user_id
    ).delete()
    db.commit()

    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "member_removed",
            "group_id": group.id,
            "user_id": member_user_id,
            "message": "A member was removed from the group",
        },
    )
    return {"success": True, "message": "Member removed"}


@router.post("/{group_id}/cancel", response_model=GroupSummaryOut)
async def cancel_group(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, _ = ensure_group_member(db, group_id, current_user, require_admin=True)
    if group.status == "ordered":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot cancel an already ordered group")
    group.status = "cancelled"
    group.is_locked = True
    db.commit()
    db.refresh(group)

    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "group_cancelled",
            "group_id": group.id,
            "message": "Group order was cancelled by admin",
        },
    )
    return build_group_summary(db, group)
