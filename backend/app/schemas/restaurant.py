"""Pydantic schemas for restaurants, menu categories, and menu items."""

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class MenuItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    restaurant_id: str
    category_id: str
    name: str
    description: str
    price: Decimal
    original_price: Optional[Decimal] = None
    dietary_type: str
    is_veg: bool
    spice_level: str
    allergens: List[str]
    tags: List[str]
    calories: Optional[int] = None
    is_available: bool
    is_bestseller: bool
    rating: Decimal
    image_url: str
    prep_time_mins: int


class MenuCategoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str] = None
    display_order: int
    items: List[MenuItemOut] = []


class RestaurantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str
    cuisine_type: str
    rating: Decimal
    rating_count: int
    delivery_time_mins: int
    delivery_fee: Decimal
    min_order_amount: Decimal
    tax_rate: Decimal
    discount_percent: Decimal
    discount_cap: Decimal
    min_discount_order: Decimal
    is_veg_only: bool
    is_open: bool
    is_sample_data: bool
    image_url: str
    address_text: str


class RestaurantDetailOut(RestaurantOut):
    categories: List[MenuCategoryOut] = []
    menu_items: List[MenuItemOut] = []
