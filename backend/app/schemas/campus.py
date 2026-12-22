"""Pydantic schemas for Campuses, Discovery, Circles, Cart, Checkout, and Research."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PickupPointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    campus_id: str
    name: str
    landmark: str
    access_note: str


class CampusResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    city: str
    eligible_students: int
    is_pilot_campus: bool
    pickup_points: list[PickupPointResponse] = Field(default_factory=list)


class MealWindowResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    label: str
    meal_type: str
    start_time: str
    end_time: str


class MenuItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    restaurant_id: str
    name: str
    category: str
    cuisine: str
    meal_type: str
    price_inr: float
    is_veg: bool
    is_filling: bool
    in_stock: bool
    variants: list[dict[str, Any]] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)


class RestaurantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    cuisine: str
    rating: float
    delivery_mins: int
    distance_km: float
    availability_status: str
    avg_cost_for_one: int
    veg_friendly: bool
    source_mode: str


class CreateCircleRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    host_name: str = Field(..., min_length=2, max_length=80)
    host_handle: str = Field(..., min_length=2, max_length=64)
    campus_id: str = Field(..., min_length=3, max_length=36)
    pickup_point_id: str = Field(..., min_length=3, max_length=36)
    meal_type: Literal["breakfast", "lunch", "snacks", "dinner", "late_night"]
    meal_date: str = Field(..., min_length=8, max_length=16)
    meal_window: str = Field(..., min_length=3, max_length=48)
    restaurant_id: str | None = Field(default=None, max_length=48)
    max_individual_budget: float = Field(default=160.0, ge=40.0, le=1000.0)
    participant_limit: int = Field(default=8, ge=2, le=25)
    description: str = Field(default="", max_length=400)
    host_dietary_pref: Literal["veg", "non_veg", "any"] = "any"
    host_cuisine_pref: str = Field(default="Any", max_length=64)


class JoinCircleRequest(BaseModel):
    student_handle: str = Field(..., min_length=2, max_length=64)
    display_name: str = Field(..., min_length=2, max_length=80)
    dietary_pref: Literal["veg", "non_veg", "any"] = "any"
    budget_limit: float = Field(default=150.0, ge=40.0, le=1000.0)
    cuisine_pref: str = Field(default="Any", max_length=64)


class AddSelectionRequest(BaseModel):
    participant_id: str = Field(..., min_length=2, max_length=36)
    menu_item_id: str = Field(..., min_length=2, max_length=48)
    variant_name: str | None = Field(default=None, max_length=64)
    quantity: int = Field(default=1, ge=1, le=10)


class ParticipantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    circle_id: str
    student_handle: str
    display_name: str
    dietary_pref: str
    budget_limit: float
    cuisine_pref: str
    confirmed_selection: bool
    joined_at: datetime


class SelectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    circle_id: str
    participant_id: str
    restaurant_id: str
    menu_item_id: str
    item_name: str
    variant_name: str | None = None
    unit_price_inr: float
    quantity: int


class ParticipantBillBreakdown(BaseModel):
    participant_id: str
    display_name: str
    items_subtotal_inr: float
    share_taxes_inr: float
    share_delivery_fee_inr: float
    share_discount_inr: float
    payable_inr: float
    within_budget: bool
    budget_limit: float


class CircleCartSummary(BaseModel):
    restaurant_id: str | None = None
    restaurant_name: str | None = None
    subtotal_inr: float
    taxes_inr: float
    delivery_fee_inr: float
    discount_inr: float
    total_payable_inr: float
    coupon_code: str | None = None
    participant_bills: list[ParticipantBillBreakdown] = Field(default_factory=list)
    cod_eligible: bool


class CircleDetailResponse(BaseModel):
    id: str
    circle_code: str
    name: str
    host_name: str
    campus_id: str
    pickup_point_id: str
    meal_type: str
    meal_date: str
    meal_window: str
    restaurant_id: str | None = None
    max_individual_budget: float
    participant_limit: int
    description: str
    status: str
    source_mode: str
    invite_link: str
    participants_count: int
    participants_selected_count: int
    average_individual_spend: float
    target_progress_pct: int
    participants: list[ParticipantResponse] = Field(default_factory=list)
    selections: list[SelectionResponse] = Field(default_factory=list)
    cart: CircleCartSummary


class CheckoutConfirmRequest(BaseModel):
    confirmed_by: str = Field(..., min_length=2, max_length=80)
    explicit_confirmation: bool
    coupon_code: str | None = Field(default=None, max_length=32)
    payment_method: Literal["UPI", "COD"] = "UPI"

    @field_validator("explicit_confirmation")
    @classmethod
    def require_explicit_confirm(cls, val: bool) -> bool:
        if not val:
            raise ValueError("Explicit user confirmation is required before placing a circle order.")
        return val


class CircleOrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    circle_id: str
    restaurant_id: str
    subtotal_inr: float
    taxes_inr: float
    delivery_fee_inr: float
    discount_inr: float
    total_payable_inr: float
    coupon_code: str | None = None
    payment_method: str
    tracking_status: str
    is_simulated: bool
    confirmed_by: str
    created_at: datetime


class ResearchSubmissionRequest(BaseModel):
    campus_name: str = Field(..., min_length=2, max_length=120)
    year_of_study: str = Field(..., min_length=1, max_length=32)
    consent_given: bool
    contact_optional: str | None = Field(default=None, max_length=120)
    ordering_frequency: str = Field(..., min_length=2, max_length=48)
    typical_budget_inr: int = Field(..., ge=40, le=2000)
    individual_vs_group: str = Field(..., min_length=2, max_length=48)
    main_frustration: str = Field(..., min_length=2, max_length=120)
    interest_in_circles: str = Field(..., min_length=2, max_length=48)
    preferred_incentive: str = Field(..., min_length=2, max_length=80)
    preferred_meal_timing: str = Field(..., min_length=2, max_length=48)
    pickup_vs_delivery: str = Field(..., min_length=2, max_length=48)
    preferred_cuisine: str = Field(..., min_length=2, max_length=64)
    willingness_shared_ordering: int = Field(..., ge=1, le=5)

    @field_validator("consent_given")
    @classmethod
    def require_consent(cls, val: bool) -> bool:
        if not val:
            raise ValueError("Student research consent is required before storing a response.")
        return val


class ResearchDashboardResponse(BaseModel):
    total_responses: int
    validation_status: str
    budget_distribution: list[dict[str, Any]]
    group_ordering_frequency: list[dict[str, Any]]
    main_pain_points: list[dict[str, Any]]
    preferred_meal_windows: list[dict[str, Any]]
    preferred_pickup_methods: list[dict[str, Any]]
    circle_interest_breakdown: list[dict[str, Any]]
    avg_willingness_score: float | None = None
