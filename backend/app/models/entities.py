"""ORM models for Swiggy Campus Circles."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, utc_now


def _uuid() -> str:
    return str(uuid4())


class Campus(Base):
    __tablename__ = "campuses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    city: Mapped[str] = mapped_column(String(64), nullable=False)
    eligible_students: Mapped[int] = mapped_column(Integer, nullable=False, default=5000)
    is_pilot_campus: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    pickup_points = relationship("CampusPickupPoint", back_populates="campus", cascade="all, delete-orphan")


class CampusPickupPoint(Base):
    __tablename__ = "campus_pickup_points"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    campus_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campuses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    landmark: Mapped[str] = mapped_column(String(160), nullable=False)
    access_note: Mapped[str] = mapped_column(String(240), nullable=False)

    campus = relationship("Campus", back_populates="pickup_points")


class MealWindow(Base):
    __tablename__ = "meal_windows"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    label: Mapped[str] = mapped_column(String(64), nullable=False)
    meal_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    start_time: Mapped[str] = mapped_column(String(16), nullable=False)
    end_time: Mapped[str] = mapped_column(String(16), nullable=False)


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    cuisine: Mapped[str] = mapped_column(String(120), nullable=False)
    rating: Mapped[float] = mapped_column(Float, nullable=False, default=4.2)
    delivery_mins: Mapped[int] = mapped_column(Integer, nullable=False, default=28)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False, default=2.0)
    availability_status: Mapped[str] = mapped_column(String(24), nullable=False, default="OPEN")
    avg_cost_for_one: Mapped[int] = mapped_column(Integer, nullable=False, default=140)
    veg_friendly: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    source_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="simulation")
    image_url: Mapped[str] = mapped_column(String(300), nullable=False, default="")

    menu_items = relationship("MenuItem", back_populates="restaurant", cascade="all, delete-orphan")


class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[str] = mapped_column(String(48), primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(140), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    cuisine: Mapped[str] = mapped_column(String(64), nullable=False)
    meal_type: Mapped[str] = mapped_column(String(32), nullable=False, default="lunch")
    price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    is_veg: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_filling: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    in_stock: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    variants: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)

    restaurant = relationship("Restaurant", back_populates="menu_items")


class MealCircle(Base):
    __tablename__ = "meal_circles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    circle_code: Mapped[str] = mapped_column(String(16), nullable=False, unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    host_name: Mapped[str] = mapped_column(String(80), nullable=False)
    campus_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campuses.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    pickup_point_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("campus_pickup_points.id", ondelete="RESTRICT"), nullable=False
    )
    meal_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    meal_date: Mapped[str] = mapped_column(String(16), nullable=False)
    meal_window: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    restaurant_id: Mapped[str | None] = mapped_column(
        String(48), ForeignKey("restaurants.id", ondelete="SET NULL"), nullable=True
    )
    max_individual_budget: Mapped[float] = mapped_column(Float, nullable=False, default=180.0)
    participant_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=8)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="open", index=True)
    source_mode: Mapped[str] = mapped_column(String(24), nullable=False, default="simulation")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    participants = relationship(
        "CircleParticipant", back_populates="circle", cascade="all, delete-orphan"
    )
    selections = relationship(
        "MenuSelection", back_populates="circle", cascade="all, delete-orphan"
    )


class CircleParticipant(Base):
    __tablename__ = "circle_participants"
    __table_args__ = (UniqueConstraint("circle_id", "student_handle", name="uq_circle_student"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    circle_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meal_circles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_handle: Mapped[str] = mapped_column(String(64), nullable=False)
    display_name: Mapped[str] = mapped_column(String(80), nullable=False)
    dietary_pref: Mapped[str] = mapped_column(String(32), nullable=False, default="any")
    budget_limit: Mapped[float] = mapped_column(Float, nullable=False, default=150.0)
    cuisine_pref: Mapped[str] = mapped_column(String(64), nullable=False, default="Any")
    confirmed_selection: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    joined_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    circle = relationship("MealCircle", back_populates="participants")


class MenuSelection(Base):
    __tablename__ = "menu_selections"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    circle_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meal_circles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    participant_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("circle_participants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    restaurant_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("restaurants.id", ondelete="RESTRICT"), nullable=False
    )
    menu_item_id: Mapped[str] = mapped_column(
        String(48), ForeignKey("menu_items.id", ondelete="RESTRICT"), nullable=False
    )
    item_name: Mapped[str] = mapped_column(String(140), nullable=False)
    variant_name: Mapped[str | None] = mapped_column(String(64), nullable=True)
    unit_price_inr: Mapped[float] = mapped_column(Float, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)

    circle = relationship("MealCircle", back_populates="selections")


class CircleOrder(Base):
    __tablename__ = "circle_orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    circle_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("meal_circles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    restaurant_id: Mapped[str] = mapped_column(String(48), nullable=False)
    subtotal_inr: Mapped[float] = mapped_column(Float, nullable=False)
    taxes_inr: Mapped[float] = mapped_column(Float, nullable=False)
    delivery_fee_inr: Mapped[float] = mapped_column(Float, nullable=False)
    discount_inr: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    total_payable_inr: Mapped[float] = mapped_column(Float, nullable=False)
    coupon_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    payment_method: Mapped[str] = mapped_column(String(24), nullable=False, default="UPI")
    tracking_status: Mapped[str] = mapped_column(String(48), nullable=False, default="CONFIRMED_SIMULATED")
    is_simulated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    confirmed_by: Mapped[str] = mapped_column(String(80), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class ResearchResponse(Base):
    __tablename__ = "research_responses"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    campus_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    year_of_study: Mapped[str] = mapped_column(String(32), nullable=False)
    consent_given: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    contact_optional: Mapped[str | None] = mapped_column(String(120), nullable=True)
    ordering_frequency: Mapped[str] = mapped_column(String(48), nullable=False)
    typical_budget_inr: Mapped[int] = mapped_column(Integer, nullable=False)
    individual_vs_group: Mapped[str] = mapped_column(String(48), nullable=False)
    main_frustration: Mapped[str] = mapped_column(String(120), nullable=False)
    interest_in_circles: Mapped[str] = mapped_column(String(48), nullable=False)
    preferred_incentive: Mapped[str] = mapped_column(String(80), nullable=False)
    preferred_meal_timing: Mapped[str] = mapped_column(String(48), nullable=False)
    pickup_vs_delivery: Mapped[str] = mapped_column(String(48), nullable=False)
    preferred_cuisine: Mapped[str] = mapped_column(String(64), nullable=False)
    willingness_shared_ordering: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    actor: Mapped[str] = mapped_column(String(80), nullable=False, default="system")
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utc_now)
