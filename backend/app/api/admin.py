"""Platform Administrator analytics, user, restaurant, and menu management APIs."""

import re
from collections import Counter
from decimal import Decimal
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_platform_admin
from app.database.session import get_db
from app.models.group import Group
from app.models.order import Order, OrderItem
from app.models.restaurant import MenuCategory, MenuItem, Restaurant
from app.models.user import User
from app.schemas.auth import UserOut
from app.schemas.restaurant import MenuItemOut, RestaurantOut
from app.utils.money import ZERO, quantize_money, to_decimal

router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
    dependencies=[Depends(require_platform_admin)],
)


class AdminUserUpdate(BaseModel):
    role: Optional[str] = Field(default=None, pattern="^(student|group_admin|platform_admin)$")
    is_active: Optional[bool] = None


class AdminRestaurantCreate(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=4)
    cuisine_type: str = Field(min_length=2, max_length=100)
    delivery_time_mins: int = Field(default=30, ge=5, le=120)
    delivery_fee: Decimal = Field(default=Decimal("30.00"), ge=0)
    min_order_amount: Decimal = Field(default=Decimal("149.00"), ge=0)
    discount_percent: Decimal = Field(default=Decimal("10.00"), ge=0, le=80)
    discount_cap: Decimal = Field(default=Decimal("100.00"), ge=0)
    min_discount_order: Decimal = Field(default=Decimal("399.00"), ge=0)
    is_veg_only: bool = False
    image_url: str = "https://images.unsplash.com/photo-1504674900247-0877df9cc836?auto=format&fit=crop&w=900&q=80"
    address_text: str = "Campus Food Hub"


class AdminMenuItemCreate(BaseModel):
    restaurant_id: str
    category_name: str = "Specials"
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2)
    price: Decimal = Field(gt=0)
    dietary_type: str = Field(default="veg", pattern="^(veg|non_veg|vegan)$")
    is_veg: bool = True
    spice_level: str = Field(default="medium", pattern="^(mild|medium|spicy)$")
    allergens: List[str] = []
    tags: List[str] = []
    is_available: bool = True
    is_bestseller: bool = False


class AdminMenuItemPatch(BaseModel):
    price: Optional[Decimal] = Field(default=None, gt=0)
    is_available: Optional[bool] = None
    is_bestseller: Optional[bool] = None


@router.get("/overview")
def admin_overview(db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    total_groups = db.query(Group).count()
    orders = db.query(Order).all()
    total_orders = len(orders)
    total_restaurants = db.query(Restaurant).count()
    total_menu_items = db.query(MenuItem).count()

    total_order_value = quantize_money(sum((to_decimal(o.total_amount) for o in orders), ZERO))

    # Popular cuisines / categories from menu items & order items
    cuisine_counts: Counter[str] = Counter()
    for r in db.query(Restaurant).all():
        item_count = db.query(MenuItem).filter(MenuItem.restaurant_id == r.id).count()
        cuisine_counts[r.cuisine_type] += item_count

    order_status_counts: Counter[str] = Counter(o.status for o in orders)

    # Order value by restaurant
    rest_revenue: dict[str, Decimal] = {}
    for o in orders:
        if o.restaurant_id:
            r = db.query(Restaurant).filter(Restaurant.id == o.restaurant_id).first()
            name = r.name.replace(" (Sample)", "") if r else "Other"
            rest_revenue[name] = quantize_money(
                rest_revenue.get(name, ZERO) + to_decimal(o.total_amount)
            )

    popular_categories = [
        {"category": k, "items": v} for k, v in cuisine_counts.most_common(8)
    ]
    order_analytics = [
        {"status": k.replace("_", " ").title(), "count": v}
        for k, v in order_status_counts.items()
    ]
    revenue_by_restaurant = [
        {"restaurant": k, "value": float(v)} for k, v in rest_revenue.items()
    ]

    return {
        "metrics": {
            "total_users": total_users,
            "total_groups": total_groups,
            "total_orders": total_orders,
            "total_restaurants": total_restaurants,
            "total_menu_items": total_menu_items,
            "total_simulated_order_value": total_order_value,
        },
        "popular_categories": popular_categories,
        "order_analytics": order_analytics,
        "revenue_by_restaurant": revenue_by_restaurant,
    }


@router.get("/users", response_model=List[UserOut])
def admin_list_users(db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserOut.model_validate(u) for u in users]


@router.patch("/users/{user_id}", response_model=UserOut)
def admin_update_user(user_id: str, payload: AdminUserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    db.commit()
    db.refresh(user)
    return UserOut.model_validate(user)


@router.post("/restaurants", response_model=RestaurantOut, status_code=status.HTTP_201_CREATED)
def admin_create_restaurant(payload: AdminRestaurantCreate, db: Session = Depends(get_db)):
    slug_base = re.sub(r"[^a-z0-9]+", "-", payload.name.lower()).strip("-")
    slug = slug_base
    idx = 1
    while db.query(Restaurant).filter(Restaurant.slug == slug).first():
        idx += 1
        slug = f"{slug_base}-{idx}"
    r = Restaurant(
        name=payload.name.strip(),
        slug=slug,
        description=payload.description.strip(),
        cuisine_type=payload.cuisine_type.strip(),
        delivery_time_mins=payload.delivery_time_mins,
        delivery_fee=payload.delivery_fee,
        min_order_amount=payload.min_order_amount,
        discount_percent=payload.discount_percent,
        discount_cap=payload.discount_cap,
        min_discount_order=payload.min_discount_order,
        is_veg_only=payload.is_veg_only,
        is_open=True,
        is_sample_data=True,
        image_url=payload.image_url,
        address_text=payload.address_text,
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return RestaurantOut.model_validate(r)


@router.post("/menu-items", response_model=MenuItemOut, status_code=status.HTTP_201_CREATED)
def admin_create_menu_item(payload: AdminMenuItemCreate, db: Session = Depends(get_db)):
    rest = db.query(Restaurant).filter(Restaurant.id == payload.restaurant_id).first()
    if not rest:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found")

    cat = (
        db.query(MenuCategory)
        .filter(
            MenuCategory.restaurant_id == rest.id,
            MenuCategory.name == payload.category_name.strip(),
        )
        .first()
    )
    if not cat:
        cat = MenuCategory(
            restaurant_id=rest.id,
            name=payload.category_name.strip(),
            display_order=0,
        )
        db.add(cat)
        db.flush()

    item = MenuItem(
        restaurant_id=rest.id,
        category_id=cat.id,
        name=payload.name.strip(),
        description=payload.description.strip(),
        price=payload.price,
        dietary_type=payload.dietary_type,
        is_veg=payload.is_veg,
        spice_level=payload.spice_level,
        allergens=payload.allergens,
        tags=payload.tags,
        is_available=payload.is_available,
        is_bestseller=payload.is_bestseller,
        image_url=rest.image_url,
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return MenuItemOut.model_validate(item)


@router.patch("/menu-items/{item_id}", response_model=MenuItemOut)
def admin_patch_menu_item(item_id: str, payload: AdminMenuItemPatch, db: Session = Depends(get_db)):
    item = db.query(MenuItem).filter(MenuItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Menu item not found")
    if payload.price is not None:
        item.price = payload.price
    if payload.is_available is not None:
        item.is_available = payload.is_available
    if payload.is_bestseller is not None:
        item.is_bestseller = payload.is_bestseller
    db.commit()
    db.refresh(item)
    return MenuItemOut.model_validate(item)
