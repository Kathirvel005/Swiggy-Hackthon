"""Pydantic schemas for checkout, bill splitting, orders, and payments."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CheckoutRequest(BaseModel):
    delivery_location: Optional[str] = Field(default=None, min_length=2, max_length=255)
    split_method: Optional[str] = Field(default=None, pattern="^(equal|proportional)$")
    payment_method: str = Field(
        default="simulated_online", pattern="^(simulated_online|cod_demo|razorpay_test)$"
    )


class OrderItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    user_name: Optional[str] = None
    menu_item_id: Optional[str] = None
    item_name: str
    restaurant_name: str
    is_veg: bool
    quantity: int
    unit_price: Decimal
    total_price: Decimal
    special_instructions: Optional[str] = None


class OrderEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: str
    title: str
    description: str
    created_at: datetime


class PaymentAllocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    user_id: str
    user_name: Optional[str] = None
    payment_id: Optional[str] = None
    item_subtotal: Decimal
    discount_share: Decimal
    delivery_share: Decimal
    tax_share: Decimal
    extra_charges: Decimal
    final_amount: Decimal
    status: str


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_number: str
    group_id: str
    group_name: Optional[str] = None
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    created_by: str
    delivery_location: str
    split_method: str
    items_subtotal: Decimal
    discount_amount: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    status: str
    estimated_delivery_mins: int
    is_simulated: bool
    created_at: datetime
    items: List[OrderItemOut] = []
    events: List[OrderEventOut] = []
    allocations: List[PaymentAllocationOut] = []


class BillResponseOut(BaseModel):
    order_id: str
    order_number: str
    split_method: str
    items_subtotal: Decimal
    discount_amount: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    total_amount: Decimal
    allocations: List[PaymentAllocationOut]


class CreatePaymentRequest(BaseModel):
    order_id: str
    allocation_id: Optional[str] = None
    method: str = Field(
        default="simulated_online", pattern="^(simulated_online|cod_demo|razorpay_test)$"
    )


class VerifyPaymentRequest(BaseModel):
    payment_id: str
    provider_order_id: str
    provider_payment_id: Optional[str] = None
    provider_signature: Optional[str] = None
    simulate_outcome: str = Field(default="paid", pattern="^(paid|failed|refunded)$")


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    order_id: str
    user_id: Optional[str] = None
    amount: Decimal
    currency: str
    method: str
    status: str
    provider_order_id: Optional[str] = None
    provider_payment_id: Optional[str] = None
    is_simulated: bool
    metadata_json: Dict[str, Any] = {}
    created_at: datetime
