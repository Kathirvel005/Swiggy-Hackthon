"""User, profile, preference, and address models."""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="student", nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    reset_token: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    reset_token_expires_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    profile: Mapped[Optional["UserProfile"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    preference: Mapped[Optional["UserPreference"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    addresses: Mapped[List["Address"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class UserProfile(Base, TimestampMixin):
    __tablename__ = "user_profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    college_name: Mapped[str] = mapped_column(String(180), default="Campus University", nullable=False)
    phone_number: Mapped[Optional[str]] = mapped_column(String(24), nullable=True)
    hostel_or_area: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    monthly_budget: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("5000.00"), nullable=False
    )
    notify_order_updates: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_group_invites: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_budget_alerts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")


class UserPreference(Base, TimestampMixin):
    __tablename__ = "user_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    dietary_type: Mapped[str] = mapped_column(String(32), default="veg", nullable=False)
    spice_level: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    favorite_cuisines: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    favorite_categories: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    allergies: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    disliked_ingredients: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    favorite_restaurant_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_budget_per_meal: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("250.00"), nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="preference")


class Address(Base, TimestampMixin):
    __tablename__ = "addresses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str] = mapped_column(String(60), default="Hostel", nullable=False)
    street: Mapped[str] = mapped_column(String(255), nullable=False)
    hostel_block: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    landmark: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    city: Mapped[str] = mapped_column(String(100), default="Bengaluru", nullable=False)
    pincode: Mapped[str] = mapped_column(String(16), default="560001", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user: Mapped["User"] = relationship(back_populates="addresses")

    __table_args__ = (Index("ix_addresses_user_default", "user_id", "is_default"),)
