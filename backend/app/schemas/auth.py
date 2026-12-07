"""Authentication, user profile, preferences, and address schemas."""

from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    college_name: str = Field(min_length=2, max_length=180)
    phone_number: Optional[str] = Field(default=None, max_length=24)
    role: Optional[str] = Field(default="student")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=6, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=6, max_length=128)


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    college_name: str
    phone_number: Optional[str] = None
    hostel_or_area: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    monthly_budget: Decimal
    notify_order_updates: bool
    notify_group_invites: bool
    notify_budget_alerts: bool


class UserPreferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    dietary_type: str
    spice_level: str
    favorite_cuisines: List[str]
    favorite_categories: List[str]
    allergies: List[str]
    disliked_ingredients: List[str]
    favorite_restaurant_ids: List[str]
    preferred_budget_per_meal: Decimal


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    full_name: str
    email: str
    role: str
    is_active: bool
    profile: Optional[UserProfileOut] = None
    preference: Optional[UserPreferenceOut] = None


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut


class UpdateProfileRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    college_name: Optional[str] = Field(default=None, min_length=2, max_length=180)
    phone_number: Optional[str] = Field(default=None, max_length=24)
    hostel_or_area: Optional[str] = Field(default=None, max_length=180)
    bio: Optional[str] = Field(default=None, max_length=500)
    monthly_budget: Optional[Decimal] = Field(default=None, gt=0)
    notify_order_updates: Optional[bool] = None
    notify_group_invites: Optional[bool] = None
    notify_budget_alerts: Optional[bool] = None


class UpdatePreferenceRequest(BaseModel):
    dietary_type: Optional[str] = Field(default=None, pattern="^(veg|non_veg|eggetarian|vegan)$")
    spice_level: Optional[str] = Field(default=None, pattern="^(mild|medium|spicy)$")
    favorite_cuisines: Optional[List[str]] = None
    favorite_categories: Optional[List[str]] = None
    allergies: Optional[List[str]] = None
    disliked_ingredients: Optional[List[str]] = None
    favorite_restaurant_ids: Optional[List[str]] = None
    preferred_budget_per_meal: Optional[Decimal] = Field(default=None, gt=0)


class AddressCreate(BaseModel):
    label: str = Field(min_length=1, max_length=60)
    street: str = Field(min_length=2, max_length=255)
    hostel_block: Optional[str] = Field(default=None, max_length=120)
    landmark: Optional[str] = Field(default=None, max_length=180)
    city: str = Field(default="Bengaluru", max_length=100)
    pincode: str = Field(default="560001", max_length=16)
    is_default: bool = False


class AddressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    label: str
    street: str
    hostel_block: Optional[str] = None
    landmark: Optional[str] = None
    city: str
    pincode: str
    is_default: bool
