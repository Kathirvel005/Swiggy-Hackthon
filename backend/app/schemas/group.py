"""Group creation, invitation, membership, and admin control schemas."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class GroupCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    description: Optional[str] = Field(default=None, max_length=500)
    max_members: int = Field(default=8, ge=2, le=50)
    total_budget: Decimal = Field(gt=0)
    individual_budget_limit: Optional[Decimal] = Field(default=None, gt=0)
    delivery_location: str = Field(min_length=2, max_length=255)
    order_deadline: Optional[datetime] = None
    restaurant_id: Optional[str] = None
    split_method: str = Field(default="proportional", pattern="^(equal|proportional)$")


class GroupUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=160)
    description: Optional[str] = Field(default=None, max_length=500)
    total_budget: Optional[Decimal] = Field(default=None, gt=0)
    individual_budget_limit: Optional[Decimal] = Field(default=None, gt=0)
    delivery_location: Optional[str] = Field(default=None, min_length=2, max_length=255)
    order_deadline: Optional[datetime] = None
    restaurant_id: Optional[str] = None
    is_locked: Optional[bool] = None
    split_method: Optional[str] = Field(default=None, pattern="^(equal|proportional)$")


class JoinGroupRequest(BaseModel):
    invitation_code: str = Field(min_length=4, max_length=16)
    dietary_note: Optional[str] = Field(default=None, max_length=200)


class GroupMemberOut(BaseModel):
    id: str
    user_id: str
    full_name: str
    email: str
    role: str
    dietary_type: str
    allergies: List[str] = []
    individual_budget: Optional[Decimal] = None
    dietary_note: Optional[str] = None
    status: str
    member_subtotal: Decimal = Decimal("0.00")
    joined_at: datetime


class GroupInviteOut(BaseModel):
    group_id: str
    invitation_code: str
    invite_url: str
    qr_code_data_url: str
    expires_at: Optional[datetime] = None


class GroupSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: Optional[str] = None
    creator_id: str
    restaurant_id: Optional[str] = None
    restaurant_name: Optional[str] = None
    max_members: int
    member_count: int
    total_budget: Decimal
    individual_budget_limit: Optional[Decimal] = None
    delivery_location: str
    order_deadline: Optional[datetime] = None
    status: str
    is_locked: bool
    invitation_code: str
    split_method: str
    cart_subtotal: Decimal = Decimal("0.00")
    remaining_budget: Decimal = Decimal("0.00")
    created_at: datetime


class GroupDetailOut(GroupSummaryOut):
    invite_url: str
    qr_code_data_url: str
    members: List[GroupMemberOut] = []
