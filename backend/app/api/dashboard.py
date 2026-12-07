"""Personalized student dashboard endpoint powered by live database data."""

from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.ai import Notification
from app.models.group import Group, GroupMember
from app.models.order import Order, PaymentAllocation
from app.models.restaurant import MenuItem, Restaurant
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.restaurant import MenuItemOut, RestaurantOut
from app.services.group_service import build_group_summary
from app.utils.money import ZERO, quantize_money, to_decimal

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("")
def get_dashboard(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    memberships = (
        db.query(GroupMember)
        .filter(GroupMember.user_id == current_user.id, GroupMember.status == "active")
        .all()
    )
    group_ids = [m.group_id for m in memberships]
    groups = (
        db.query(Group)
        .filter(Group.id.in_(group_ids))
        .order_by(Group.created_at.desc())
        .all()
        if group_ids
        else []
    )
    active_groups = [build_group_summary(db, g) for g in groups if g.status in ("open", "locked")]
    recent_groups = [build_group_summary(db, g) for g in groups[:5]]

    # Orders & Spending
    allocations = (
        db.query(PaymentAllocation)
        .filter(PaymentAllocation.user_id == current_user.id)
        .all()
    )
    total_spending = sum((to_decimal(a.final_amount) for a in allocations), ZERO)
    total_spending = quantize_money(total_spending)

    user_orders = (
        db.query(Order)
        .filter((Order.group_id.in_(group_ids)) | (Order.created_by == current_user.id))
        .order_by(Order.created_at.desc())
        .limit(5)
        .all()
        if (group_ids or True)
        else []
    )

    monthly_budget = (
        to_decimal(current_user.profile.monthly_budget)
        if current_user.profile
        else Decimal("5000.00")
    )
    available_budget = quantize_money(max(ZERO, monthly_budget - total_spending))

    # Recommended restaurants based on user's dietary type & favorite cuisines
    pref = current_user.preference
    veg_only = bool(pref and pref.dietary_type in ("veg", "vegan"))
    rest_q = db.query(Restaurant).filter(Restaurant.is_open.is_(True))
    if veg_only:
        rest_q = rest_q.filter(Restaurant.is_veg_only.is_(True))
    recommended_restaurants = rest_q.order_by(Restaurant.rating.desc()).limit(4).all()
    if len(recommended_restaurants) < 4:
        recommended_restaurants = (
            db.query(Restaurant)
            .filter(Restaurant.is_open.is_(True))
            .order_by(Restaurant.rating.desc())
            .limit(4)
            .all()
        )

    item_q = db.query(MenuItem).filter(MenuItem.is_available.is_(True))
    if veg_only:
        item_q = item_q.filter(MenuItem.is_veg.is_(True))
    popular_items = (
        item_q.order_by(MenuItem.is_bestseller.desc(), MenuItem.rating.desc()).limit(6).all()
    )

    notifications = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(8)
        .all()
    )

    return {
        "user": UserOut.model_validate(current_user),
        "metrics": {
            "total_orders": len(
                db.query(Order)
                .filter((Order.group_id.in_(group_ids)) | (Order.created_by == current_user.id))
                .all()
            )
            if group_ids
            else db.query(Order).filter(Order.created_by == current_user.id).count(),
            "active_groups_count": len(active_groups),
            "total_spending": total_spending,
            "monthly_budget": monthly_budget,
            "available_budget": available_budget,
        },
        "active_groups": active_groups,
        "recent_groups": recent_groups,
        "recent_orders": [
            {
                "id": o.id,
                "order_number": o.order_number,
                "status": o.status,
                "total_amount": o.total_amount,
                "delivery_location": o.delivery_location,
                "created_at": o.created_at,
            }
            for o in user_orders
        ],
        "recommended_restaurants": [
            RestaurantOut.model_validate(r) for r in recommended_restaurants
        ],
        "popular_items": [MenuItemOut.model_validate(i) for i in popular_items],
        "recent_activities": [
            {
                "id": n.id,
                "title": n.title,
                "message": n.message,
                "type": n.type,
                "is_read": n.is_read,
                "link_url": n.link_url,
                "created_at": n.created_at,
            }
            for n in notifications
        ],
    }
