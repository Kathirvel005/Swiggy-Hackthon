"""Checkout, order listing, bill breakdown, and order status tracking APIs."""

import secrets
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.ai import Notification
from app.models.cart import Cart, CartItem
from app.models.group import GroupMember
from app.models.order import Order, OrderEvent, OrderItem, PaymentAllocation
from app.models.restaurant import MenuItem, Restaurant
from app.models.user import User
from app.schemas.order import (
    BillResponseOut,
    CheckoutRequest,
    OrderEventOut,
    OrderItemOut,
    OrderOut,
    PaymentAllocationOut,
)
from app.services.bill_splitter import preview_group_bill
from app.services.group_service import ensure_group_member
from app.utils.money import quantize_money, to_decimal
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Checkout & Orders"])

ORDER_STATUS_FLOW = [
    ("confirmed", "Group Order Confirmed", "Your group order has been confirmed and sent to the sample kitchen."),
    ("preparing", "Restaurant Preparing", "The kitchen is actively preparing your group's items."),
    ("ready", "Food Ready", "All items are packed and awaiting pickup."),
    ("out_for_delivery", "Out for Delivery", "Campus delivery partner is on the way to your drop point."),
    ("delivered", "Delivered (Simulated)", "Order marked delivered! Enjoy your meal together."),
]


def _serialize_order(db: Session, order: Order) -> OrderOut:
    rest = (
        db.query(Restaurant).filter(Restaurant.id == order.restaurant_id).first()
        if order.restaurant_id
        else None
    )
    from app.models.group import Group

    group = db.query(Group).filter(Group.id == order.group_id).first()
    user_cache: dict[str, str] = {}

    def _uname(uid: str) -> str:
        if uid not in user_cache:
            u = db.query(User).filter(User.id == uid).first()
            user_cache[uid] = u.full_name if u else "Member"
        return user_cache[uid]

    items_out = [
        OrderItemOut(
            id=it.id,
            user_id=it.user_id,
            user_name=_uname(it.user_id),
            menu_item_id=it.menu_item_id,
            item_name=it.item_name,
            restaurant_name=it.restaurant_name,
            is_veg=it.is_veg,
            quantity=it.quantity,
            unit_price=it.unit_price,
            total_price=it.total_price,
            special_instructions=it.special_instructions,
        )
        for it in order.items
    ]
    events_out = [
        OrderEventOut.model_validate(ev)
        for ev in sorted(order.events, key=lambda e: e.created_at)
    ]
    allocs_out = [
        PaymentAllocationOut(
            id=al.id,
            order_id=al.order_id,
            user_id=al.user_id,
            user_name=_uname(al.user_id),
            payment_id=al.payment_id,
            item_subtotal=al.item_subtotal,
            discount_share=al.discount_share,
            delivery_share=al.delivery_share,
            tax_share=al.tax_share,
            extra_charges=al.extra_charges,
            final_amount=al.final_amount,
            status=al.status,
        )
        for al in order.allocations
    ]

    return OrderOut(
        id=order.id,
        order_number=order.order_number,
        group_id=order.group_id,
        group_name=group.name if group else None,
        restaurant_id=order.restaurant_id,
        restaurant_name=rest.name if rest else None,
        created_by=order.created_by,
        delivery_location=order.delivery_location,
        split_method=order.split_method,
        items_subtotal=order.items_subtotal,
        discount_amount=order.discount_amount,
        delivery_fee=order.delivery_fee,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        status=order.status,
        estimated_delivery_mins=order.estimated_delivery_mins,
        is_simulated=order.is_simulated,
        created_at=order.created_at,
        items=items_out,
        events=events_out,
        allocations=allocs_out,
    )


@router.get("/api/groups/{group_id}/bill-preview")
def get_bill_preview(
    group_id: str,
    split_method: Optional[str] = Query(default=None, pattern="^(equal|proportional)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_group_member(db, group_id, current_user)
    return preview_group_bill(db, group_id, split_method)


@router.post("/api/groups/{group_id}/checkout", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
async def checkout_group_order(
    group_id: str,
    payload: CheckoutRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, _ = ensure_group_member(db, group_id, current_user)
    if group.status == "cancelled":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Cancelled group cannot be checked out")
    if group.status == "ordered":
        existing_order = (
            db.query(Order)
            .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
            .filter(Order.group_id == group.id)
            .order_by(Order.created_at.desc())
            .first()
        )
        if existing_order:
            return _serialize_order(db, existing_order)

    cart_items = db.query(CartItem).filter(CartItem.group_id == group.id).all()
    if not cart_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group cart is empty. Add food items before checking out.",
        )

    split_method = payload.split_method or group.split_method
    bill = preview_group_bill(db, group.id, split_method)
    if not bill["allocations"]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No billable items found")

    first_item = db.query(MenuItem).filter(MenuItem.id == cart_items[0].menu_item_id).first()
    restaurant_id = group.restaurant_id or (first_item.restaurant_id if first_item else None)
    restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first() if restaurant_id else None

    order_number = f"GB-{secrets.token_hex(3).upper()}"
    order = Order(
        order_number=order_number,
        group_id=group.id,
        restaurant_id=restaurant_id,
        created_by=current_user.id,
        delivery_location=(payload.delivery_location or group.delivery_location).strip(),
        split_method=split_method,
        items_subtotal=bill["items_subtotal"],
        discount_amount=bill["discount_amount"],
        delivery_fee=bill["delivery_fee"],
        tax_amount=bill["tax_amount"],
        total_amount=bill["total_amount"],
        status="confirmed",
        estimated_delivery_mins=restaurant.delivery_time_mins if restaurant else 30,
        is_simulated=True,
    )
    db.add(order)
    db.flush()

    for ci in cart_items:
        mi = db.query(MenuItem).filter(MenuItem.id == ci.menu_item_id).first()
        rest = db.query(Restaurant).filter(Restaurant.id == mi.restaurant_id).first() if mi else None
        unit_p = to_decimal(ci.unit_price)
        db.add(
            OrderItem(
                order_id=order.id,
                user_id=ci.user_id,
                menu_item_id=ci.menu_item_id,
                item_name=mi.name if mi else "Menu Item",
                restaurant_name=rest.name if rest else "Sample Restaurant",
                is_veg=mi.is_veg if mi else True,
                quantity=ci.quantity,
                unit_price=unit_p,
                total_price=quantize_money(unit_p * ci.quantity),
                special_instructions=ci.special_instructions,
            )
        )

    for alloc in bill["allocations"]:
        db.add(
            PaymentAllocation(
                order_id=order.id,
                user_id=alloc["user_id"],
                item_subtotal=alloc["item_subtotal"],
                discount_share=alloc["discount_share"],
                delivery_share=alloc["delivery_share"],
                tax_share=alloc["tax_share"],
                extra_charges=alloc["extra_charges"],
                final_amount=alloc["final_amount"],
                status="pending",
            )
        )

    db.add(
        OrderEvent(
            order_id=order.id,
            status="confirmed",
            title="Group Order Confirmed",
            description=f"Order {order_number} placed by {current_user.full_name} (Demo Sandbox).",
            actor_id=current_user.id,
        )
    )

    group.status = "ordered"
    group.is_locked = True
    group.split_method = split_method
    cart = db.query(Cart).filter(Cart.group_id == group.id).first()
    if cart:
        cart.status = "checked_out"

    # Notify active group members
    gms = (
        db.query(GroupMember)
        .filter(GroupMember.group_id == group.id, GroupMember.status == "active")
        .all()
    )
    for gm in gms:
        db.add(
            Notification(
                user_id=gm.user_id,
                group_id=group.id,
                title=f"Order {order_number} Confirmed",
                message=f"Group '{group.name}' order confirmed! Total ₹{bill['total_amount']}. Complete your individual split payment.",
                type="order",
                link_url=f"/orders?orderId={order.id}",
            )
        )

    db.commit()

    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "order_created",
            "group_id": group.id,
            "order_id": order.id,
            "order_number": order_number,
            "total_amount": str(bill["total_amount"]),
            "message": f"Order {order_number} confirmed!",
        },
    )

    loaded = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
        .filter(Order.id == order.id)
        .first()
    )
    return _serialize_order(db, loaded)


@router.get("/api/orders", response_model=List[OrderOut])
def list_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role == "platform_admin":
        orders = (
            db.query(Order)
            .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
            .order_by(Order.created_at.desc())
            .all()
        )
        return [_serialize_order(db, o) for o in orders]

    memberships = (
        db.query(GroupMember)
        .filter(GroupMember.user_id == current_user.id, GroupMember.status == "active")
        .all()
    )
    group_ids = [m.group_id for m in memberships]
    orders = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
        .filter((Order.group_id.in_(group_ids)) | (Order.created_by == current_user.id))
        .order_by(Order.created_at.desc())
        .all()
    )
    return [_serialize_order(db, o) for o in orders]


@router.get("/api/orders/{order_id}", response_model=OrderOut)
def get_order_detail(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_group_member(db, order.group_id, current_user)
    return _serialize_order(db, order)


@router.get("/api/orders/{order_id}/bill", response_model=BillResponseOut)
def get_order_bill(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.allocations))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_group_member(db, order.group_id, current_user)

    allocs_out = []
    for al in order.allocations:
        u = db.query(User).filter(User.id == al.user_id).first()
        allocs_out.append(
            PaymentAllocationOut(
                id=al.id,
                order_id=al.order_id,
                user_id=al.user_id,
                user_name=u.full_name if u else "Member",
                payment_id=al.payment_id,
                item_subtotal=al.item_subtotal,
                discount_share=al.discount_share,
                delivery_share=al.delivery_share,
                tax_share=al.tax_share,
                extra_charges=al.extra_charges,
                final_amount=al.final_amount,
                status=al.status,
            )
        )

    return BillResponseOut(
        order_id=order.id,
        order_number=order.order_number,
        split_method=order.split_method,
        items_subtotal=order.items_subtotal,
        discount_amount=order.discount_amount,
        delivery_fee=order.delivery_fee,
        tax_amount=order.tax_amount,
        total_amount=order.total_amount,
        allocations=allocs_out,
    )


@router.post("/api/orders/{order_id}/advance-status", response_model=OrderOut)
async def advance_order_status(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
        .filter(Order.id == order_id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    ensure_group_member(db, order.group_id, current_user)

    statuses = [s[0] for s in ORDER_STATUS_FLOW]
    if order.status not in statuses or order.status == "delivered":
        return _serialize_order(db, order)

    next_idx = statuses.index(order.status) + 1
    next_status, title, desc = ORDER_STATUS_FLOW[next_idx]
    order.status = next_status
    db.add(
        OrderEvent(
            order_id=order.id,
            status=next_status,
            title=title,
            description=desc,
            actor_id=current_user.id,
        )
    )
    db.commit()

    await ws_manager.broadcast_group_event(
        order.group_id,
        {
            "event": "order_status_updated",
            "order_id": order.id,
            "status": next_status,
            "title": title,
        },
    )

    loaded = (
        db.query(Order)
        .options(joinedload(Order.items), joinedload(Order.events), joinedload(Order.allocations))
        .filter(Order.id == order.id)
        .first()
    )
    return _serialize_order(db, loaded)
