"""Individual and shared group cart REST APIs with WebSocket sync."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database.session import get_db
from app.models.cart import CartItem
from app.models.restaurant import MenuItem
from app.models.user import User
from app.schemas.cart import AddCartItemRequest, GroupCartOut, UpdateCartItemRequest
from app.services.cart_service import build_group_cart_snapshot
from app.services.group_service import ensure_group_member, get_or_create_group_cart
from app.websocket.manager import ws_manager

router = APIRouter(tags=["Cart"])


@router.get("/api/groups/{group_id}/cart", response_model=GroupCartOut)
def get_group_cart(
    group_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ensure_group_member(db, group_id, current_user)
    return build_group_cart_snapshot(db, group_id)


@router.post("/api/groups/{group_id}/cart/items", response_model=GroupCartOut, status_code=status.HTTP_201_CREATED)
async def add_cart_item(
    group_id: str,
    payload: AddCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    group, _ = ensure_group_member(db, group_id, current_user)
    if group.is_locked or group.status != "open":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group ordering is currently locked or closed",
        )

    menu_item = db.query(MenuItem).filter(MenuItem.id == payload.menu_item_id).first()
    if not menu_item or not menu_item.is_available:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Menu item is unavailable or not found",
        )

    if group.restaurant_id and menu_item.restaurant_id != group.restaurant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This group is locked to a specific restaurant. Choose items from the selected restaurant.",
        )

    cart = get_or_create_group_cart(db, group)
    existing = (
        db.query(CartItem)
        .filter(
            CartItem.cart_id == cart.id,
            CartItem.user_id == current_user.id,
            CartItem.menu_item_id == menu_item.id,
        )
        .first()
    )
    if existing:
        existing.quantity = min(50, existing.quantity + payload.quantity)
        if payload.special_instructions is not None:
            existing.special_instructions = payload.special_instructions.strip() or None
    else:
        db.add(
            CartItem(
                cart_id=cart.id,
                group_id=group.id,
                user_id=current_user.id,
                menu_item_id=menu_item.id,
                quantity=payload.quantity,
                unit_price=menu_item.price,
                special_instructions=payload.special_instructions.strip()
                if payload.special_instructions
                else None,
            )
        )
    if not cart.restaurant_id:
        cart.restaurant_id = menu_item.restaurant_id
    db.commit()

    snapshot = build_group_cart_snapshot(db, group.id)
    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "cart_updated",
            "action": "item_added",
            "group_id": group.id,
            "actor_id": current_user.id,
            "actor_name": current_user.full_name,
            "item_name": menu_item.name,
            "cart": snapshot.model_dump(mode="json"),
        },
    )
    return snapshot


@router.put("/api/cart/items/{item_id}", response_model=GroupCartOut)
async def update_cart_item(
    item_id: str,
    payload: UpdateCartItemRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(CartItem).filter(CartItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")

    group, membership = ensure_group_member(db, item.group_id, current_user)
    is_admin = bool(
        current_user.role == "platform_admin"
        or group.creator_id == current_user.id
        or (membership and membership.role == "admin")
    )
    if item.user_id != current_user.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only modify your own cart items",
        )
    if group.is_locked or group.status != "open":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group ordering is locked",
        )

    if payload.quantity == 0:
        db.delete(item)
    else:
        item.quantity = payload.quantity
        if payload.special_instructions is not None:
            item.special_instructions = payload.special_instructions.strip() or None
    db.commit()

    snapshot = build_group_cart_snapshot(db, group.id)
    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "cart_updated",
            "action": "item_updated",
            "group_id": group.id,
            "actor_id": current_user.id,
            "actor_name": current_user.full_name,
            "cart": snapshot.model_dump(mode="json"),
        },
    )
    return snapshot


@router.delete("/api/cart/items/{item_id}", response_model=GroupCartOut)
async def delete_cart_item(
    item_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.query(CartItem).filter(CartItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Cart item not found")

    group, membership = ensure_group_member(db, item.group_id, current_user)
    is_admin = bool(
        current_user.role == "platform_admin"
        or group.creator_id == current_user.id
        or (membership and membership.role == "admin")
    )
    if item.user_id != current_user.id and not is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only remove your own cart items",
        )
    if group.is_locked or group.status != "open":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Group ordering is locked",
        )

    db.delete(item)
    db.commit()

    snapshot = build_group_cart_snapshot(db, group.id)
    await ws_manager.broadcast_group_event(
        group.id,
        {
            "event": "cart_updated",
            "action": "item_removed",
            "group_id": group.id,
            "actor_id": current_user.id,
            "actor_name": current_user.full_name,
            "cart": snapshot.model_dump(mode="json"),
        },
    )
    return snapshot
