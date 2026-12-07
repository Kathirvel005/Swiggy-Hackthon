"""Pydantic schemas for individual and shared group carts."""

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class AddCartItemRequest(BaseModel):
    menu_item_id: str
    quantity: int = Field(default=1, ge=1, le=50)
    special_instructions: Optional[str] = Field(default=None, max_length=300)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=0, le=50)
    special_instructions: Optional[str] = Field(default=None, max_length=300)


class CartItemOut(BaseModel):
    id: str
    cart_id: str
    group_id: str
    user_id: str
    user_name: str
    menu_item_id: str
    item_name: str
    restaurant_id: str
    restaurant_name: str
    is_veg: bool
    quantity: int
    unit_price: Decimal
    line_total: Decimal
    special_instructions: Optional[str] = None
    image_url: Optional[str] = None


class MemberCartSummaryOut(BaseModel):
    user_id: str
    user_name: str
    item_count: int
    subtotal: Decimal
    individual_budget_limit: Optional[Decimal] = None
    over_individual_budget: bool = False
    items: List[CartItemOut] = []


class GroupCartOut(BaseModel):
    cart_id: str
    group_id: str
    group_name: str
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    status: str
    is_locked: bool
    total_budget: Decimal
    items_subtotal: Decimal
    estimated_discount: Decimal
    estimated_delivery_fee: Decimal
    estimated_tax: Decimal
    estimated_total: Decimal
    remaining_budget: Decimal
    over_group_budget: bool
    total_items_count: int
    items: List[CartItemOut] = []
    member_carts: List[MemberCartSummaryOut] = []
