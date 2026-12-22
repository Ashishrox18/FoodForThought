"""Campus Circles service: creation, duplicate-safe joins, single-restaurant shared cart, and explicit checkout."""

import secrets
import string
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationAppError
from app.models.entities import (
    AuditEvent,
    Campus,
    CampusPickupPoint,
    CircleOrder,
    CircleParticipant,
    MealCircle,
    MenuItem,
    MenuSelection,
    Restaurant,
)
from app.schemas.campus import (
    AddSelectionRequest,
    CheckoutConfirmRequest,
    CircleCartSummary,
    CircleDetailResponse,
    CreateCircleRequest,
    JoinCircleRequest,
    ParticipantBillBreakdown,
    ParticipantResponse,
    SelectionResponse,
)
from app.services.swiggy_mcp import SIMULATED_COUPONS

TAX_RATE = 0.05  # Standard 5% restaurant GST
BASE_DELIVERY_FEE_INR = 35.0
COD_CAP_INR = 1000.0  # Official Swiggy Food MCP COD limit noted in order-food.md


def _generate_circle_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    suffix = "".join(secrets.choice(alphabet) for _ in range(5))
    return f"CAMP-{suffix}"


def _record_audit(db: Session, action: str, entity_id: str, actor: str, details: dict[str, object]) -> None:
    db.add(AuditEvent(action=action, entity_id=entity_id, actor=actor, details=details))


def compute_circle_cart(
    db: Session,
    circle: MealCircle,
    participants: list[CircleParticipant],
    selections: list[MenuSelection],
    coupon_code: str | None = None,
) -> CircleCartSummary:
    """Deterministic cart and per-participant bill calculation (never delegated to LLM)."""
    rest_id = circle.restaurant_id
    if not rest_id and selections:
        rest_id = selections[0].restaurant_id

    rest_name: str | None = None
    if rest_id:
        rest = db.scalar(select(Restaurant).where(Restaurant.id == rest_id))
        rest_name = rest.name if rest else None

    per_user_subtotals: dict[str, float] = defaultdict(float)
    subtotal = 0.0
    for sel in selections:
        line = round(sel.unit_price_inr * sel.quantity, 2)
        per_user_subtotals[sel.participant_id] += line
        subtotal += line
    subtotal = round(subtotal, 2)

    taxes = round(subtotal * TAX_RATE, 2) if subtotal > 0 else 0.0
    delivery_fee = BASE_DELIVERY_FEE_INR if subtotal > 0 else 0.0

    discount = 0.0
    applied_coupon: str | None = None
    if coupon_code:
        coupon = SIMULATED_COUPONS.get(coupon_code.strip().upper())
        if coupon and subtotal >= float(coupon["min_cart_inr"]):
            discount = float(coupon["discount_inr"])
            applied_coupon = str(coupon["code"])

    total_payable = round(max(0.0, subtotal + taxes + delivery_fee - discount), 2)

    active_orderers = [p for p in participants if per_user_subtotals.get(p.id, 0.0) > 0]
    splitter_count = len(active_orderers)

    bills: list[ParticipantBillBreakdown] = []
    for p in participants:
        item_sub = round(per_user_subtotals.get(p.id, 0.0), 2)
        if item_sub > 0 and subtotal > 0 and splitter_count > 0:
            share_ratio = item_sub / subtotal
            share_tax = round(taxes * share_ratio, 2)
            share_delivery = round(delivery_fee / splitter_count, 2)
            share_disc = round(discount * share_ratio, 2)
            payable = round(max(0.0, item_sub + share_tax + share_delivery - share_disc), 2)
        else:
            share_tax = 0.0
            share_delivery = 0.0
            share_disc = 0.0
            payable = 0.0

        bills.append(
            ParticipantBillBreakdown(
                participant_id=p.id,
                display_name=p.display_name,
                items_subtotal_inr=item_sub,
                share_taxes_inr=share_tax,
                share_delivery_fee_inr=share_delivery,
                share_discount_inr=share_disc,
                payable_inr=payable,
                within_budget=(payable <= p.budget_limit),
                budget_limit=p.budget_limit,
            )
        )

    return CircleCartSummary(
        restaurant_id=rest_id,
        restaurant_name=rest_name,
        subtotal_inr=subtotal,
        taxes_inr=taxes,
        delivery_fee_inr=delivery_fee,
        discount_inr=discount,
        total_payable_inr=total_payable,
        coupon_code=applied_coupon,
        participant_bills=bills,
        cod_eligible=(total_payable <= COD_CAP_INR),
    )


def build_circle_detail(
    db: Session, circle: MealCircle, coupon_code: str | None = None
) -> CircleDetailResponse:
    participants = list(
        db.scalars(
            select(CircleParticipant)
            .where(CircleParticipant.circle_id == circle.id)
            .order_by(CircleParticipant.joined_at.asc())
        ).all()
    )
    selections = list(
        db.scalars(
            select(MenuSelection)
            .where(MenuSelection.circle_id == circle.id)
            .order_by(MenuSelection.created_at.asc())
        ).all()
    )
    cart = compute_circle_cart(db, circle, participants, selections, coupon_code=coupon_code)

    selected_count = sum(1 for p in participants if p.confirmed_selection)
    p_count = len(participants)
    avg_spend = round(cart.subtotal_inr / selected_count, 2) if selected_count > 0 else 0.0
    progress_pct = int(round((selected_count / max(1, p_count)) * 100)) if p_count > 0 else 0

    return CircleDetailResponse(
        id=circle.id,
        circle_code=circle.circle_code,
        name=circle.name,
        host_name=circle.host_name,
        campus_id=circle.campus_id,
        pickup_point_id=circle.pickup_point_id,
        meal_type=circle.meal_type,
        meal_date=circle.meal_date,
        meal_window=circle.meal_window,
        restaurant_id=circle.restaurant_id,
        max_individual_budget=circle.max_individual_budget,
        participant_limit=circle.participant_limit,
        description=circle.description,
        status=circle.status,
        source_mode=circle.source_mode,
        invite_link=f"/?join={circle.circle_code}",
        participants_count=p_count,
        participants_selected_count=selected_count,
        average_individual_spend=avg_spend,
        target_progress_pct=progress_pct,
        participants=[ParticipantResponse.model_validate(p) for p in participants],
        selections=[SelectionResponse.model_validate(s) for s in selections],
        cart=cart,
    )


def get_circle_by_id_or_code(db: Session, circle_ref: str) -> MealCircle:
    cleaned = circle_ref.strip()
    circle = db.scalar(
        select(MealCircle).where(
            (MealCircle.id == cleaned) | (MealCircle.circle_code == cleaned.upper())
        )
    )
    if circle is None:
        raise NotFoundError("MealCircle", circle_ref)
    return circle


def create_circle(db: Session, payload: CreateCircleRequest) -> CircleDetailResponse:
    campus = db.scalar(select(Campus).where(Campus.id == payload.campus_id))
    if campus is None:
        raise NotFoundError("Campus", payload.campus_id)

    pickup = db.scalar(
        select(CampusPickupPoint).where(
            CampusPickupPoint.id == payload.pickup_point_id,
            CampusPickupPoint.campus_id == payload.campus_id,
        )
    )
    if pickup is None:
        raise ValidationAppError("Selected pickup point does not belong to the chosen campus.")

    if payload.restaurant_id:
        rest = db.scalar(select(Restaurant).where(Restaurant.id == payload.restaurant_id))
        if rest is None:
            raise NotFoundError("Restaurant", payload.restaurant_id)

    code = _generate_circle_code()
    circle = MealCircle(
        circle_code=code,
        name=payload.name.strip(),
        host_name=payload.host_name.strip(),
        campus_id=payload.campus_id,
        pickup_point_id=payload.pickup_point_id,
        meal_type=payload.meal_type,
        meal_date=payload.meal_date,
        meal_window=payload.meal_window,
        restaurant_id=payload.restaurant_id,
        max_individual_budget=payload.max_individual_budget,
        participant_limit=payload.participant_limit,
        description=payload.description.strip(),
        status="open",
        source_mode="simulation",
    )
    db.add(circle)
    db.flush()

    host_participant = CircleParticipant(
        circle_id=circle.id,
        student_handle=payload.host_handle.strip().lower(),
        display_name=payload.host_name.strip(),
        dietary_pref=payload.host_dietary_pref,
        budget_limit=payload.max_individual_budget,
        cuisine_pref=payload.host_cuisine_pref.strip() or "Any",
        confirmed_selection=False,
    )
    db.add(host_participant)
    _record_audit(
        db,
        "circle_created",
        circle.id,
        payload.host_name.strip(),
        {"circle_code": code, "meal_type": payload.meal_type},
    )
    db.commit()
    db.refresh(circle)
    return build_circle_detail(db, circle)


def join_circle(db: Session, circle_ref: str, payload: JoinCircleRequest) -> CircleDetailResponse:
    circle = get_circle_by_id_or_code(db, circle_ref)
    if circle.status != "open":
        raise ConflictError(f"Circle '{circle.circle_code}' is '{circle.status}' and no longer accepts joins.")

    handle = payload.student_handle.strip().lower()
    existing = db.scalar(
        select(CircleParticipant).where(
            CircleParticipant.circle_id == circle.id,
            CircleParticipant.student_handle == handle,
        )
    )
    if existing is not None:
        raise ConflictError(f"Student '{handle}' has already joined circle '{circle.circle_code}'.")

    current_participants = list(
        db.scalars(select(CircleParticipant).where(CircleParticipant.circle_id == circle.id)).all()
    )
    if len(current_participants) >= circle.participant_limit:
        raise ConflictError(
            f"Circle '{circle.circle_code}' has reached its participant limit ({circle.participant_limit})."
        )

    participant = CircleParticipant(
        circle_id=circle.id,
        student_handle=handle,
        display_name=payload.display_name.strip(),
        dietary_pref=payload.dietary_pref,
        budget_limit=min(payload.budget_limit, circle.max_individual_budget),
        cuisine_pref=payload.cuisine_pref.strip() or "Any",
        confirmed_selection=False,
    )
    db.add(participant)
    _record_audit(
        db,
        "circle_joined",
        circle.id,
        payload.display_name.strip(),
        {"handle": handle},
    )
    db.commit()
    return build_circle_detail(db, circle)


def add_menu_selection(
    db: Session, circle_ref: str, payload: AddSelectionRequest
) -> CircleDetailResponse:
    circle = get_circle_by_id_or_code(db, circle_ref)
    if circle.status != "open":
        raise ConflictError(f"Circle '{circle.circle_code}' is '{circle.status}' and locked for edits.")

    participant = db.scalar(
        select(CircleParticipant).where(
            CircleParticipant.id == payload.participant_id,
            CircleParticipant.circle_id == circle.id,
        )
    )
    if participant is None:
        raise NotFoundError("CircleParticipant", payload.participant_id)

    item = db.scalar(select(MenuItem).where(MenuItem.id == payload.menu_item_id))
    if item is None:
        raise NotFoundError("MenuItem", payload.menu_item_id)
    if not item.in_stock:
        raise ConflictError(f"Menu item '{item.name}' is currently out of stock.")

    # Enforce Swiggy single-restaurant cart limitation
    if circle.restaurant_id and circle.restaurant_id != item.restaurant_id:
        raise ConflictError(
            "Swiggy carts are scoped to one restaurant per circle. "
            "Clear existing items or choose from the circle's restaurant."
        )

    if participant.dietary_pref == "veg" and not item.is_veg:
        raise ValidationAppError(
            f"Hard dietary constraint: '{participant.display_name}' is Vegetarian and cannot add non-veg '{item.name}'."
        )

    unit_price = item.price_inr
    if payload.variant_name and item.variants:
        for v in item.variants:
            if str(v.get("name", "")).lower() == payload.variant_name.lower():
                unit_price += float(v.get("price_delta", 0))
                break

    existing_line = round(unit_price * payload.quantity, 2)
    if existing_line > participant.budget_limit:
        raise ValidationAppError(
            f"Item cost (₹{existing_line:.0f}) exceeds participant budget limit (₹{participant.budget_limit:.0f})."
        )

    if not circle.restaurant_id:
        circle.restaurant_id = item.restaurant_id

    selection = MenuSelection(
        circle_id=circle.id,
        participant_id=participant.id,
        restaurant_id=item.restaurant_id,
        menu_item_id=item.id,
        item_name=item.name,
        variant_name=payload.variant_name,
        unit_price_inr=unit_price,
        quantity=payload.quantity,
    )
    db.add(selection)
    participant.confirmed_selection = True
    db.commit()
    return build_circle_detail(db, circle)


def remove_menu_selection(db: Session, circle_ref: str, selection_id: str) -> CircleDetailResponse:
    circle = get_circle_by_id_or_code(db, circle_ref)
    if circle.status != "open":
        raise ConflictError("Cannot remove items after order confirmation.")

    sel = db.scalar(
        select(MenuSelection).where(
            MenuSelection.id == selection_id, MenuSelection.circle_id == circle.id
        )
    )
    if sel is None:
        raise NotFoundError("MenuSelection", selection_id)

    pid = sel.participant_id
    db.delete(sel)
    db.flush()

    remaining = db.scalar(
        select(MenuSelection.id).where(
            MenuSelection.circle_id == circle.id, MenuSelection.participant_id == pid
        )
    )
    if remaining is None:
        participant = db.scalar(select(CircleParticipant).where(CircleParticipant.id == pid))
        if participant is not None:
            participant.confirmed_selection = False
    db.commit()
    return build_circle_detail(db, circle)


def confirm_circle_checkout(
    db: Session, circle_ref: str, payload: CheckoutConfirmRequest
) -> CircleOrder:
    circle = get_circle_by_id_or_code(db, circle_ref)
    if circle.status == "ordered":
        raise ConflictError("This circle already has a confirmed order.")

    detail = build_circle_detail(db, circle, coupon_code=payload.coupon_code)
    if detail.cart.subtotal_inr <= 0 or not detail.cart.restaurant_id:
        raise ValidationAppError("Cannot checkout an empty circle cart. At least one meal must be selected.")

    if payload.payment_method == "COD" and not detail.cart.cod_eligible:
        raise ValidationAppError(
            f"COD orders on Swiggy Food MCP are capped at ₹{COD_CAP_INR:.0f}; please select UPI."
        )

    order = CircleOrder(
        circle_id=circle.id,
        restaurant_id=detail.cart.restaurant_id,
        subtotal_inr=detail.cart.subtotal_inr,
        taxes_inr=detail.cart.taxes_inr,
        delivery_fee_inr=detail.cart.delivery_fee_inr,
        discount_inr=detail.cart.discount_inr,
        total_payable_inr=detail.cart.total_payable_inr,
        coupon_code=detail.cart.coupon_code,
        payment_method=payload.payment_method,
        tracking_status="CONFIRMED_SIMULATED",
        is_simulated=True,
        confirmed_by=payload.confirmed_by.strip(),
    )
    db.add(order)
    circle.status = "ordered"
    _record_audit(
        db,
        "circle_order_confirmed",
        circle.id,
        payload.confirmed_by.strip(),
        {
            "total_payable_inr": detail.cart.total_payable_inr,
            "is_simulated": True,
            "payment_method": payload.payment_method,
        },
    )
    db.commit()
    db.refresh(order)
    return order
