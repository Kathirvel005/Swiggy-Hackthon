"""Pydantic schemas for AI budget optimizer and BiteBot assistant."""

from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class OptimizerMemberInput(BaseModel):
    user_id: Optional[str] = None
    name: str = "Member"
    dietary_type: str = Field(default="veg", pattern="^(veg|non_veg|eggetarian|vegan)$")
    allergies: List[str] = []
    favorite_cuisines: List[str] = []
    spice_level: str = "medium"
    individual_budget: Optional[Decimal] = None


class OptimizeBudgetRequest(BaseModel):
    group_id: Optional[str] = None
    restaurant_id: Optional[str] = None
    mode: str = Field(default="balanced", pattern="^(cheapest|best_match|balanced)$")
    total_budget: Optional[Decimal] = Field(default=None, gt=0)
    individual_budget_limit: Optional[Decimal] = Field(default=None, gt=0)
    members: Optional[List[OptimizerMemberInput]] = None


class AllocatedItemOut(BaseModel):
    member_id: str
    member_name: str
    dietary_type: str
    menu_item_id: str
    item_name: str
    is_veg: bool
    unit_price: Decimal
    quantity: int
    shared_charge_share: Decimal
    total_member_payable: Decimal
    match_reason: str


class OptimizationPlanOut(BaseModel):
    recommendation_id: Optional[str] = None
    mode: str
    feasible: bool
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    total_budget: Decimal
    items_subtotal: Decimal
    discount_amount: Decimal
    delivery_fee: Decimal
    tax_amount: Decimal
    shared_charges: Decimal
    total_cost: Decimal
    remaining_budget: Decimal
    estimated_savings: Decimal
    reason: str
    allocations: List[AllocatedItemOut] = []
    alternatives: List[str] = []


class MultiModeOptimizationResponse(BaseModel):
    selected_mode: str
    plans: Dict[str, OptimizationPlanOut]


class RecommendationActionRequest(BaseModel):
    status: str = Field(pattern="^(accepted|rejected)$")


class BiteBotChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    group_id: Optional[str] = None


class BiteBotChatResponse(BaseModel):
    reply: str
    engine_mode: str
    intent: str
    optimization: Optional[OptimizationPlanOut] = None
    suggested_items: List[Dict[str, Any]] = []
    bill_summary: Optional[List[Dict[str, Any]]] = None
