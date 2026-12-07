"""Restaurants and food menu discovery endpoints."""

from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.database.session import get_db
from app.models.restaurant import MenuCategory, MenuItem, Restaurant
from app.schemas.restaurant import (
    MenuCategoryOut,
    MenuItemOut,
    RestaurantDetailOut,
    RestaurantOut,
)

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("", response_model=List[RestaurantOut])
def list_restaurants(
    search: Optional[str] = Query(default=None),
    cuisine: Optional[str] = Query(default=None),
    veg_only: Optional[bool] = Query(default=None),
    max_delivery_fee: Optional[Decimal] = Query(default=None),
    max_item_price: Optional[Decimal] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Restaurant).filter(Restaurant.is_open.is_(True))
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Restaurant.name.ilike(term),
                Restaurant.cuisine_type.ilike(term),
                Restaurant.description.ilike(term),
            )
        )
    if cuisine and cuisine.lower() != "all":
        q = q.filter(Restaurant.cuisine_type.ilike(f"%{cuisine.strip()}%"))
    if veg_only:
        q = q.filter(Restaurant.is_veg_only.is_(True))
    if max_delivery_fee is not None:
        q = q.filter(Restaurant.delivery_fee <= max_delivery_fee)
    if max_item_price is not None:
        q = q.filter(
            Restaurant.items.any(
                (MenuItem.price <= max_item_price) & (MenuItem.is_available.is_(True))
            )
        )
    restaurants = q.order_by(Restaurant.rating.desc()).offset(offset).limit(limit).all()
    return [RestaurantOut.model_validate(r) for r in restaurants]


@router.get("/items/popular", response_model=List[MenuItemOut])
def popular_items(
    veg_only: Optional[bool] = Query(default=None),
    limit: int = Query(default=8, ge=1, le=30),
    db: Session = Depends(get_db),
):
    q = db.query(MenuItem).filter(MenuItem.is_available.is_(True))
    if veg_only:
        q = q.filter(MenuItem.is_veg.is_(True))
    items = (
        q.order_by(MenuItem.is_bestseller.desc(), MenuItem.rating.desc())
        .limit(limit)
        .all()
    )
    return [MenuItemOut.model_validate(i) for i in items]


@router.get("/{restaurant_id}", response_model=RestaurantDetailOut)
def get_restaurant(
    restaurant_id: str,
    veg_only: Optional[bool] = Query(default=None),
    max_price: Optional[Decimal] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    restaurant = (
        db.query(Restaurant)
        .options(joinedload(Restaurant.categories).joinedload(MenuCategory.items))
        .filter(Restaurant.id == restaurant_id)
        .first()
    )
    if not restaurant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")

    def _matches(item: MenuItem) -> bool:
        if veg_only and not item.is_veg:
            return False
        if max_price is not None and item.price > max_price:
            return False
        if search:
            s = search.strip().lower()
            if s not in item.name.lower() and s not in item.description.lower():
                return False
        return True

    categories_out: List[MenuCategoryOut] = []
    all_items: List[MenuItemOut] = []
    for cat in sorted(restaurant.categories, key=lambda c: c.display_order):
        filtered = [MenuItemOut.model_validate(i) for i in cat.items if _matches(i)]
        all_items.extend(filtered)
        categories_out.append(
            MenuCategoryOut(
                id=cat.id,
                name=cat.name,
                description=cat.description,
                display_order=cat.display_order,
                items=filtered,
            )
        )

    base = RestaurantOut.model_validate(restaurant).model_dump()
    return RestaurantDetailOut(**base, categories=categories_out, menu_items=all_items)


@router.get("/{restaurant_id}/menu", response_model=List[MenuItemOut])
def get_restaurant_menu(
    restaurant_id: str,
    veg_only: Optional[bool] = Query(default=None),
    max_price: Optional[Decimal] = Query(default=None),
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    restaurant = db.query(Restaurant).filter(Restaurant.id == restaurant_id).first()
    if not restaurant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")
    q = db.query(MenuItem).filter(MenuItem.restaurant_id == restaurant_id)
    if veg_only:
        q = q.filter(MenuItem.is_veg.is_(True))
    if max_price is not None:
        q = q.filter(MenuItem.price <= max_price)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(or_(MenuItem.name.ilike(term), MenuItem.description.ilike(term)))
    items = q.order_by(MenuItem.is_bestseller.desc(), MenuItem.price.asc()).all()
    return [MenuItemOut.model_validate(i) for i in items]
