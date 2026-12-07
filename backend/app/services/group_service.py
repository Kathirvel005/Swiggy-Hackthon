"""Group authorization, invitation generation, and summary helpers."""

import secrets
import string
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.models.cart import Cart, CartItem
from app.models.group import Group, GroupInvitation, GroupMember
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas.group import GroupDetailOut, GroupMemberOut, GroupSummaryOut
from app.utils.money import ZERO, quantize_money, to_decimal
from app.utils.qr import generate_qr_data_url


def generate_invite_code(db: Session, length: int = 8) -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(20):
        code = "".join(secrets.choice(alphabet) for _ in range(length))
        exists = db.query(Group).filter(Group.invitation_code == code).first()
        if not exists:
            return code
    return secrets.token_hex(4).upper()


def ensure_group_member(
    db: Session, group_id: str, user: User, require_admin: bool = False
) -> tuple[Group, GroupMember | None]:
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found")

    membership = (
        db.query(GroupMember)
        .filter(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user.id,
            GroupMember.status == "active",
        )
        .first()
    )

    if user.role == "platform_admin":
        return group, membership

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not an active member of this group",
        )

    if require_admin and membership.role != "admin" and group.creator_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the group admin can perform this action",
        )
    return group, membership


def get_or_create_group_cart(db: Session, group: Group) -> Cart:
    cart = db.query(Cart).filter(Cart.group_id == group.id).first()
    if not cart:
        cart = Cart(group_id=group.id, restaurant_id=group.restaurant_id, status="active")
        db.add(cart)
        db.commit()
        db.refresh(cart)
    return cart


def build_group_summary(db: Session, group: Group) -> GroupSummaryOut:
    active_members = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group.id, GroupMember.status == "active")
        .count()
    )
    restaurant_name = None
    if group.restaurant_id:
        r = db.query(Restaurant).filter(Restaurant.id == group.restaurant_id).first()
        if r:
            restaurant_name = r.name

    cart_items = db.query(CartItem).filter(CartItem.group_id == group.id).all()
    subtotal = sum((to_decimal(ci.unit_price) * ci.quantity for ci in cart_items), ZERO)
    subtotal = quantize_money(subtotal)
    remaining = quantize_money(to_decimal(group.total_budget) - subtotal)

    return GroupSummaryOut(
        id=group.id,
        name=group.name,
        description=group.description,
        creator_id=group.creator_id,
        restaurant_id=group.restaurant_id,
        restaurant_name=restaurant_name,
        max_members=group.max_members,
        member_count=active_members,
        total_budget=to_decimal(group.total_budget),
        individual_budget_limit=to_decimal(group.individual_budget_limit)
        if group.individual_budget_limit is not None
        else None,
        delivery_location=group.delivery_location,
        order_deadline=group.order_deadline,
        status=group.status,
        is_locked=group.is_locked,
        invitation_code=group.invitation_code,
        split_method=group.split_method,
        cart_subtotal=subtotal,
        remaining_budget=remaining,
        created_at=group.created_at,
    )


def build_group_detail(db: Session, group: Group) -> GroupDetailOut:
    settings = get_settings()
    summary = build_group_summary(db, group)
    members_rows = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group.id, GroupMember.status == "active")
        .order_by(GroupMember.joined_at.asc())
        .all()
    )
    cart_items = db.query(CartItem).filter(CartItem.group_id == group.id).all()
    spend_by_user: dict[str, Decimal] = {}
    for ci in cart_items:
        spend_by_user[ci.user_id] = quantize_money(
            spend_by_user.get(ci.user_id, ZERO) + to_decimal(ci.unit_price) * ci.quantity
        )

    members_out: List[GroupMemberOut] = []
    for gm in members_rows:
        u = (
            db.query(User)
            .options(joinedload(User.preference))
            .filter(User.id == gm.user_id)
            .first()
        )
        if not u:
            continue
        members_out.append(
            GroupMemberOut(
                id=gm.id,
                user_id=u.id,
                full_name=u.full_name,
                email=u.email,
                role=gm.role,
                dietary_type=u.preference.dietary_type if u.preference else "veg",
                allergies=u.preference.allergies if u.preference else [],
                individual_budget=gm.individual_budget,
                dietary_note=gm.dietary_note,
                status=gm.status,
                member_subtotal=spend_by_user.get(u.id, ZERO),
                joined_at=gm.joined_at,
            )
        )

    invite_url = f"{settings.NEXT_PUBLIC_APP_URL}/groups?code={group.invitation_code}"
    qr_data_url = generate_qr_data_url(invite_url)

    return GroupDetailOut(
        **summary.model_dump(),
        invite_url=invite_url,
        qr_code_data_url=qr_data_url,
        members=members_out,
    )


def create_invitation_record(db: Session, group: Group, user_id: str) -> GroupInvitation:
    settings = get_settings()
    invite_url = f"{settings.NEXT_PUBLIC_APP_URL}/groups?code={group.invitation_code}"
    existing = (
        db.query(GroupInvitation)
        .filter(GroupInvitation.code == group.invitation_code, GroupInvitation.is_active.is_(True))
        .first()
    )
    if existing:
        return existing
    inv = GroupInvitation(
        group_id=group.id,
        code=group.invitation_code,
        created_by=user_id,
        invite_url=invite_url,
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
        max_uses=50,
        use_count=0,
        is_active=True,
    )
    db.add(inv)
    db.flush()
    return inv
