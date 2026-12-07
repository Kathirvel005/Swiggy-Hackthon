"""Restaurant, menu category, and menu item models."""

import uuid
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Boolean, ForeignKey, Index, Integer, JSON, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


def _uuid() -> str:
    return str(uuid.uuid4())


class Restaurant(Base, TimestampMixin):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    slug: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    cuisine_type: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    rating: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=Decimal("4.30"), nullable=False)
    rating_count: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    delivery_time_mins: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    delivery_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("30.00"), nullable=False
    )
    min_order_amount: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("149.00"), nullable=False
    )
    tax_rate: Mapped[Decimal] = mapped_column(
        Numeric(5, 4), default=Decimal("0.0500"), nullable=False
    )
    discount_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("10.00"), nullable=False
    )
    discount_cap: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("100.00"), nullable=False
    )
    min_discount_order: Mapped[Decimal] = mapped_column(
        Numeric(10, 2), default=Decimal("399.00"), nullable=False
    )
    is_veg_only: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_open: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_sample_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    address_text: Mapped[str] = mapped_column(String(255), nullable=False)

    categories: Mapped[List["MenuCategory"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )
    items: Mapped[List["MenuItem"]] = relationship(
        back_populates="restaurant", cascade="all, delete-orphan"
    )


class MenuCategory(Base, TimestampMixin):
    __tablename__ = "menu_categories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    restaurant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    restaurant: Mapped["Restaurant"] = relationship(back_populates="categories")
    items: Mapped[List["MenuItem"]] = relationship(
        back_populates="category", cascade="all, delete-orphan"
    )


class MenuItem(Base, TimestampMixin):
    __tablename__ = "menu_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    restaurant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("menu_categories.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    original_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    dietary_type: Mapped[str] = mapped_column(String(24), default="veg", nullable=False)
    is_veg: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    spice_level: Mapped[str] = mapped_column(String(24), default="medium", nullable=False)
    allergens: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    tags: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    calories: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_bestseller: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rating: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=Decimal("4.20"), nullable=False)
    image_url: Mapped[str] = mapped_column(String(500), nullable=False)
    prep_time_mins: Mapped[int] = mapped_column(Integer, default=20, nullable=False)

    restaurant: Mapped["Restaurant"] = relationship(back_populates="items")
    category: Mapped["MenuCategory"] = relationship(back_populates="items")

    __table_args__ = (
        Index("ix_menu_items_restaurant_veg", "restaurant_id", "is_veg", "is_available"),
    )
