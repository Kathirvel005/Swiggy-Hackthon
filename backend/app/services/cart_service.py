"""Authoritative database-backed group cart snapshot builder."""

from collections import defaultdict
from decimal import Decimal
from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.cart import Cart, CartItem
from app.models.group import Group, GroupMember
from app.models.restaurant import MenuItem, Restaurant
from app.models.user import User
from app.schemas.cart import CartItemOut, GroupCartOut, MemberCartSummaryOut
from app.utils.money import ZERO, quantize_money, to_decimal


def calculate_cart_charges(
    items_subtotal: Decimal,
    restaurant: Restaurant | None,
) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    """Return (discount, delivery_fee, tax, estimated_total) using exact Decimal math."""
    if items_subtotal <= ZERO:
        return ZERO, ZERO, ZERO, ZERO

    if restaurant:
        delivery_fee = to_decimal(restaurant.delivery_fee)
        discount = ZERO
        if items_subtotal >= to_decimal(restaurant.min_discount_order):
            raw_disc = quantize_money(items_subtotal * (to_decimal(restaurant.discount_percent) / Decimal("100")))
            discount = min(raw_disc, to_decimal(restaurant.discount_cap))
        taxable = max(ZERO, items_subtotal - discount)
        tax = quantize_money(taxable * Decimal(str(restaurant.tax_rate)))
    else:
        delivery_fee = Decimal("30.00")
        discount = ZERO
        tax = quantize_money(items_subtotal * Decimal("0.05"))

    estimated_total = quantize_money(items_subtotal - discount + delivery_fee + tax)
    return discount, delivery_fee, tax, estimated_total


def build_group_cart_snapshot(db: Session, group_id: str) -> GroupCartOut:
    group = db.query(Group).filter(Group.id == group_id).first()
    cart = db.query(Cart).filter(Cart.group_id == group_id).first()
    if not cart and group:
        cart = Cart(group_id=group.id, restaurant_id=group.restaurant_id, status="active")
        db.add(cart)
        db.commit()
        db.refresh(cart)

    rows = (
        db.query(CartItem)
        .filter(CartItem.group_id == group_id)
        .order_by(CartItem.created_at.asc())
        .all()
    )

    items_out: List[CartItemOut] = []
    by_user: Dict[str, List[CartItemOut]] = defaultdict(list)
    items_subtotal = ZERO
    total_qty = 0
    detected_restaurant_id = cart.restaurant_id if cart else None

    for row in rows:
        user = db.query(User).filter(User.id == row.user_id).first()
        menu_item = db.query(MenuItem).filter(MenuItem.id == row.menu_item_id).first()
        restaurant = (
            db.query(Restaurant).filter(Restaurant.id == menu_item.restaurant_id).first()
            if menu_item
            else None
        )
        if not menu_item or not user:
            continue
        if detected_restaurant_id is None:
            detected_restaurant_id = menu_item.restaurant_id

        unit_price = to_decimal(row.unit_price)
        line_total = quantize_money(unit_price * row.quantity)
        items_subtotal = quantize_money(items_subtotal + line_total)
        total_qty += row.quantity

        out = CartItemOut(
            id=row.id,
            cart_id=row.cart_id,
            group_id=row.group_id,
            user_id=row.user_id,
            user_name=user.full_name,
            menu_item_id=row.menu_item_id,
            item_name=menu_item.name,
            restaurant_id=menu_item.restaurant_id,
            restaurant_name=restaurant.name if restaurant else "Sample Restaurant",
            is_veg=menu_item.is_veg,
            quantity=row.quantity,
            unit_price=unit_price,
            line_total=line_total,
            special_instructions=row.special_instructions,
            image_url=menu_item.image_url,
        )
        items_out.append(out)
        by_user[row.user_id].append(out)

    active_restaurant = (
        db.query(Restaurant).filter(Restaurant.id == (group.restaurant_id or detected_restaurant_id)).first()
        if (group and (group.restaurant_id or detected_restaurant_id))
        else None
    )

    discount, delivery_fee, tax, estimated_total = calculate_cart_charges(
        items_subtotal, active_restaurant
    )
    total_budget = to_decimal(group.total_budget) if group else ZERO
    remaining = quantize_money(total_budget - estimated_total)

    members = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group_id, GroupMember.status == "active")
        .all()
    )
    member_carts: List[MemberCartSummaryOut] = []
    for gm in members:
        u = db.query(User).filter(User.id == gm.user_id).first()
        if not u:
            continue
        u_items = by_user.get(u.id, [])
        u_sub = sum((i.line_total for i in u_items), ZERO)
        u_sub = quantize_money(u_sub)
        limit = (
            to_decimal(gm.individual_budget)
            if gm.individual_budget is not None
            else (to_decimal(group.individual_budget_limit) if group and group.individual_budget_limit else None)
        )
        member_carts.append(
            MemberCartSummaryOut(
                user_id=u.id,
                user_name=u.full_name,
                item_count=sum(i.quantity for i in u_items),
                subtotal=u_sub,
                individual_budget_limit=limit,
                over_individual_budget=bool(limit is not None and u_sub > limit),
                items=u_items,
            )
        )

    return GroupCartOut(
        cart_id=cart.id if cart else "",
        group_id=group_id,
        group_name=group.name if group else "",
        restaurant_id=active_restaurant.id if active_restaurant else detected_restaurant_id,
        restaurant_name=active_restaurant.name if active_restaurant else None,
        status=cart.status if cart else "active",
        is_locked=group.is_locked if group else False,
        total_budget=total_budget,
        items_subtotal=items_subtotal,
        estimated_discount=discount,
        estimated_delivery_fee=delivery_fee,
        estimated_tax=tax,
        estimated_total=estimated_total,
        remaining_budget=remaining,
        over_group_budget=estimated_total > total_budget,
        total_items_count=total_qty,
        items=items_out,
        member_carts=member_carts,
    )
