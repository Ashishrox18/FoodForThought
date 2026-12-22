"""Campus research collection, CSV import/export, Campus Meal Pulse, and Pilot Economics model."""

import csv
import io
from collections import Counter
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import ValidationAppError
from app.models.entities import (
    CircleOrder,
    CircleParticipant,
    MealCircle,
    MenuSelection,
    ResearchResponse,
    Restaurant,
)
from app.schemas.campus import ResearchDashboardResponse, ResearchSubmissionRequest


def submit_research_response(
    db: Session, payload: ResearchSubmissionRequest
) -> ResearchResponse:
    row = ResearchResponse(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def import_research_csv(db: Session, csv_text: str) -> int:
    reader = csv.DictReader(io.StringIO(csv_text))
    imported = 0
    for r in reader:
        consent = str(r.get("consent_given", "")).strip().lower() in {"true", "1", "yes"}
        if not consent:
            continue
        payload = ResearchSubmissionRequest(
            campus_name=(r.get("campus_name") or "Unknown Campus").strip(),
            year_of_study=(r.get("year_of_study") or "UG").strip(),
            consent_given=True,
            contact_optional=(r.get("contact_optional") or "").strip() or None,
            ordering_frequency=(r.get("ordering_frequency") or "2-3x/week").strip(),
            typical_budget_inr=int(float(r.get("typical_budget_inr") or 150)),
            individual_vs_group=(r.get("individual_vs_group") or "Mostly individual").strip(),
            main_frustration=(r.get("main_frustration") or "High delivery fees").strip(),
            interest_in_circles=(r.get("interest_in_circles") or "Interested").strip(),
            preferred_incentive=(r.get("preferred_incentive") or "Shared delivery split").strip(),
            preferred_meal_timing=(r.get("preferred_meal_timing") or "Lunch (12-2 PM)").strip(),
            pickup_vs_delivery=(r.get("pickup_vs_delivery") or "Hostel Gate Rack").strip(),
            preferred_cuisine=(r.get("preferred_cuisine") or "North Indian").strip(),
            willingness_shared_ordering=int(r.get("willingness_shared_ordering") or 4),
        )
        db.add(ResearchResponse(**payload.model_dump()))
        imported += 1
    if imported == 0:
        raise ValidationAppError("No consented rows found in uploaded CSV.")
    db.commit()
    return imported


def export_research_csv(db: Session) -> str:
    rows = list(db.scalars(select(ResearchResponse).order_by(ResearchResponse.created_at.desc())).all())
    buf = io.StringIO()
    fields = [
        "id",
        "campus_name",
        "year_of_study",
        "consent_given",
        "ordering_frequency",
        "typical_budget_inr",
        "individual_vs_group",
        "main_frustration",
        "interest_in_circles",
        "preferred_incentive",
        "preferred_meal_timing",
        "pickup_vs_delivery",
        "preferred_cuisine",
        "willingness_shared_ordering",
        "created_at",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields)
    writer.writeheader()
    for row in rows:
        writer.writerow(
            {
                "id": row.id,
                "campus_name": row.campus_name,
                "year_of_study": row.year_of_study,
                "consent_given": row.consent_given,
                "ordering_frequency": row.ordering_frequency,
                "typical_budget_inr": row.typical_budget_inr,
                "individual_vs_group": row.individual_vs_group,
                "main_frustration": row.main_frustration,
                "interest_in_circles": row.interest_in_circles,
                "preferred_incentive": row.preferred_incentive,
                "preferred_meal_timing": row.preferred_meal_timing,
                "pickup_vs_delivery": row.pickup_vs_delivery,
                "preferred_cuisine": row.preferred_cuisine,
                "willingness_shared_ordering": row.willingness_shared_ordering,
                "created_at": row.created_at.isoformat(),
            }
        )
    return buf.getvalue()


def get_research_dashboard(db: Session) -> ResearchDashboardResponse:
    rows = list(db.scalars(select(ResearchResponse)).all())
    total = len(rows)
    if total == 0:
        return ResearchDashboardResponse(
            total_responses=0,
            validation_status="Research validation pending — illustrative data only.",
            budget_distribution=[],
            group_ordering_frequency=[],
            main_pain_points=[],
            preferred_meal_windows=[],
            preferred_pickup_methods=[],
            circle_interest_breakdown=[],
            avg_willingness_score=None,
        )

    budget_buckets: Counter[str] = Counter()
    for r in rows:
        if r.typical_budget_inr <= 100:
            budget_buckets["<= ₹100"] += 1
        elif r.typical_budget_inr <= 150:
            budget_buckets["₹101 - ₹150"] += 1
        elif r.typical_budget_inr <= 220:
            budget_buckets["₹151 - ₹220"] += 1
        else:
            budget_buckets["> ₹220"] += 1

    def _to_list(c: Counter[str]) -> list[dict[str, Any]]:
        return [{"label": k, "count": v} for k, v in c.most_common()]

    return ResearchDashboardResponse(
        total_responses=total,
        validation_status=f"Validated from {total} consented student response(s).",
        budget_distribution=_to_list(budget_buckets),
        group_ordering_frequency=_to_list(Counter(r.individual_vs_group for r in rows)),
        main_pain_points=_to_list(Counter(r.main_frustration for r in rows)),
        preferred_meal_windows=_to_list(Counter(r.preferred_meal_timing for r in rows)),
        preferred_pickup_methods=_to_list(Counter(r.pickup_vs_delivery for r in rows)),
        circle_interest_breakdown=_to_list(Counter(r.interest_in_circles for r in rows)),
        avg_willingness_score=round(sum(r.willingness_shared_ordering for r in rows) / total, 2),
    )


def get_campus_pulse_and_insights(db: Session) -> dict[str, Any]:
    """Aggregate anonymous campus demand patterns and actual vs projected pilot metrics."""
    circles = list(db.scalars(select(MealCircle)).all())
    participants = list(db.scalars(select(CircleParticipant)).all())
    selections = list(db.scalars(select(MenuSelection)).all())
    orders = list(db.scalars(select(CircleOrder)).all())
    restaurant_count = int(db.scalar(select(func.count(Restaurant.id))) or 0)

    window_counts = Counter(c.meal_window for c in circles)
    cuisine_counts = Counter(p.cuisine_pref for p in participants if p.cuisine_pref != "Any")
    veg_count = sum(1 for p in participants if p.dietary_pref == "veg")
    total_p = len(participants)
    veg_share = round((veg_count / total_p) * 100, 1) if total_p > 0 else 0.0

    avg_group_size = round(total_p / len(circles), 2) if circles else 0.0
    total_gmv = round(sum(s.unit_price_inr * s.quantity for s in selections), 2)
    avg_order_value = round(sum(o.total_payable_inr for o in orders) / len(orders), 2) if orders else 0.0

    repeat_handles = sum(1 for _, cnt in Counter(p.student_handle for p in participants).items() if cnt > 1)

    all_windows = [
        "Morning Class Rush (8:30 - 9:30 AM)",
        "1:00 PM Lunch Break (12:45 - 1:30 PM)",
        "Evening Chai & Snacks (5:00 - 6:00 PM)",
        "Hostel Dinner Window (8:00 - 9:00 PM)",
        "Exam Night Fuel (11:00 PM - 12:15 AM)",
    ]
    underserved = [w for w in all_windows if window_counts.get(w, 0) == 0]

    return {
        "actual_metrics": {
            "active_circles": sum(1 for c in circles if c.status == "open"),
            "total_circles": len(circles),
            "participants": total_p,
            "completed_orders": len(orders),
            "average_group_size": avg_group_size,
            "average_order_value_inr": avg_order_value,
            "active_cart_value_inr": total_gmv,
            "repeat_participants": repeat_handles,
            "participating_restaurants": restaurant_count,
            "estimated_orders_consolidated": max(0, total_p - len(circles)),
        },
        "pulse": {
            "popular_meal_windows": [{"label": k, "count": v} for k, v in window_counts.most_common()],
            "high_demand_cuisines": [{"label": k, "count": v} for k, v in cuisine_counts.most_common()],
            "veg_demand_pct": veg_share,
            "avg_budget_inr": round(sum(p.budget_limit for p in participants) / total_p, 1) if total_p > 0 else 0.0,
            "underserved_windows": underserved,
        },
        "disclaimer": (
            "Actual metrics reflect live database state; "
            "scenario projections are assumption-driven simulations."
        ),
    }
