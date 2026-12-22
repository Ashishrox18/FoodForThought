"""REST API routes for Campus Circles, Discovery, ML Intelligence, Research, and CircleMate."""

from fastapi import APIRouter, Depends, Query, Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.session import get_db
from app.models.entities import (
    Campus,
    CampusPickupPoint,
    CircleOrder,
    CircleParticipant,
    MealCircle,
    MealWindow,
    MenuItem,
    Restaurant,
)
from app.schemas.campus import (
    AddSelectionRequest,
    CampusResponse,
    CheckoutConfirmRequest,
    CircleDetailResponse,
    CircleOrderResponse,
    CreateCircleRequest,
    JoinCircleRequest,
    MealWindowResponse,
    MenuItemResponse,
    PickupPointResponse,
    ResearchDashboardResponse,
    ResearchSubmissionRequest,
    RestaurantResponse,
)
from app.services.circle_service import (
    add_menu_selection,
    build_circle_detail,
    confirm_circle_checkout,
    create_circle,
    get_circle_by_id_or_code,
    join_circle,
    remove_menu_selection,
)
from app.services.circlemate_ai import CircleMateRequest, CircleMateResponse, handle_circlemate_chat
from app.services.research_service import (
    export_research_csv,
    get_campus_pulse_and_insights,
    get_research_dashboard,
    import_research_csv,
    submit_research_response,
)
from app.services.swiggy_mcp import SwiggyMCPAdapter
from ml.demand_model import predict_campus_demand
from ml.group_compatibility import evaluate_group_compatibility
from ml.recommendation_model import rank_menu_items

router = APIRouter(tags=["campus-circles"])


class CsvImportRequest(BaseModel):
    csv_text: str = Field(..., min_length=10, max_length=200000)


@router.get("/health")
def health(db: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict[str, object]:
    circles_count = len(list(db.scalars(select(MealCircle.id)).all()))
    return {
        "status": "ok",
        "database": "connected",
        "mcp_mode": settings.effective_mcp_mode,
        "ai_mode": settings.effective_ai_mode,
        "circles_count": circles_count,
    }


@router.get("/campuses", response_model=list[CampusResponse])
def list_campuses(db: Session = Depends(get_db)) -> list[CampusResponse]:
    campuses = list(db.scalars(select(Campus)).all())
    points = list(db.scalars(select(CampusPickupPoint)).all())
    by_campus: dict[str, list[PickupPointResponse]] = {}
    for pt in points:
        by_campus.setdefault(pt.campus_id, []).append(PickupPointResponse.model_validate(pt))
    return [
        CampusResponse(
            id=c.id,
            name=c.name,
            city=c.city,
            eligible_students=c.eligible_students,
            is_pilot_campus=c.is_pilot_campus,
            pickup_points=by_campus.get(c.id, []),
        )
        for c in campuses
    ]


@router.get("/meal-windows", response_model=list[MealWindowResponse])
def list_meal_windows(db: Session = Depends(get_db)) -> list[MealWindowResponse]:
    rows = list(db.scalars(select(MealWindow)).all())
    return [MealWindowResponse.model_validate(r) for r in rows]


@router.get("/discovery")
def discover_food(
    cuisine: str | None = Query(default=None),
    max_budget: float | None = Query(default=None, ge=30, le=1000),
    query: str | None = Query(default=None, max_length=80),
    veg_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    adapter = SwiggyMCPAdapter(settings)
    res = adapter.discover_restaurants(
        db, cuisine=cuisine, max_budget=max_budget, query=query, veg_only=veg_only
    )
    return {
        "mode": res["mode"],
        "is_simulated": res["is_simulated"],
        "disclaimer": res["disclaimer"],
        "supported_mcp_tools": res["supported_mcp_tools"],
        "restaurants": [RestaurantResponse.model_validate(r) for r in res["restaurants"]],
        "menu_items": [MenuItemResponse.model_validate(i) for i in res["menu_items"]],
        "coupons": res["coupons"],
    }


@router.get("/circles", response_model=list[CircleDetailResponse])
def list_circles(
    campus_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[CircleDetailResponse]:
    stmt = select(MealCircle)
    if campus_id:
        stmt = stmt.where(MealCircle.campus_id == campus_id)
    circles = list(db.scalars(stmt.order_by(MealCircle.created_at.desc())).all())
    return [build_circle_detail(db, c) for c in circles]


@router.post("/circles", response_model=CircleDetailResponse, status_code=201)
def create_circle_endpoint(
    payload: CreateCircleRequest, db: Session = Depends(get_db)
) -> CircleDetailResponse:
    return create_circle(db, payload)


@router.get("/circles/{circle_ref}", response_model=CircleDetailResponse)
def get_circle_endpoint(
    circle_ref: str,
    coupon_code: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> CircleDetailResponse:
    circle = get_circle_by_id_or_code(db, circle_ref)
    return build_circle_detail(db, circle, coupon_code=coupon_code)


@router.post("/circles/{circle_ref}/join", response_model=CircleDetailResponse)
def join_circle_endpoint(
    circle_ref: str, payload: JoinCircleRequest, db: Session = Depends(get_db)
) -> CircleDetailResponse:
    return join_circle(db, circle_ref, payload)


@router.post("/circles/{circle_ref}/selections", response_model=CircleDetailResponse)
def add_selection_endpoint(
    circle_ref: str, payload: AddSelectionRequest, db: Session = Depends(get_db)
) -> CircleDetailResponse:
    return add_menu_selection(db, circle_ref, payload)


@router.delete("/circles/{circle_ref}/selections/{selection_id}", response_model=CircleDetailResponse)
def delete_selection_endpoint(
    circle_ref: str, selection_id: str, db: Session = Depends(get_db)
) -> CircleDetailResponse:
    return remove_menu_selection(db, circle_ref, selection_id)


@router.post("/circles/{circle_ref}/checkout", response_model=CircleOrderResponse)
def checkout_circle_endpoint(
    circle_ref: str, payload: CheckoutConfirmRequest, db: Session = Depends(get_db)
) -> CircleOrderResponse:
    order = confirm_circle_checkout(db, circle_ref, payload)
    return CircleOrderResponse.model_validate(order)


@router.get("/circles/{circle_ref}/order", response_model=CircleOrderResponse | None)
def get_circle_order_endpoint(
    circle_ref: str, db: Session = Depends(get_db)
) -> CircleOrderResponse | None:
    circle = get_circle_by_id_or_code(db, circle_ref)
    order = db.scalar(select(CircleOrder).where(CircleOrder.circle_id == circle.id))
    return CircleOrderResponse.model_validate(order) if order else None


@router.post("/copilot/circlemate", response_model=CircleMateResponse)
async def circlemate_chat_endpoint(
    payload: CircleMateRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> CircleMateResponse:
    return await handle_circlemate_chat(db, payload, settings=settings)


@router.get("/ml/demand-forecast")
def ml_demand_forecast(
    day_of_week: int = Query(default=2, ge=0, le=6),
    meal_type: str = Query(default="lunch"),
    campus_id: str = Query(default="campus-iitb"),
    has_campus_event: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    circles = list(db.scalars(select(MealCircle).where(MealCircle.campus_id == campus_id)).all())
    participants = list(db.scalars(select(CircleParticipant)).all())
    hist_avg = round(len(participants) / max(1, len(circles)), 1) if circles else 5.0
    return predict_campus_demand(
        day_of_week=day_of_week,
        meal_type=meal_type,
        campus_id=campus_id,
        historical_participants=hist_avg,
        live_circle_count=len(circles),
        has_campus_event=has_campus_event,
    )


@router.get("/ml/recommendations")
def ml_personalized_recommendations(
    max_budget: float = Query(default=160.0, ge=40, le=1000),
    dietary_pref: str = Query(default="any"),
    cuisine: str = Query(default="Any"),
    meal_type: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rests = {r.id: r for r in db.scalars(select(Restaurant)).all()}
    items = list(db.scalars(select(MenuItem)).all())
    ranked = rank_menu_items(
        items,
        rests,
        max_budget_inr=max_budget,
        dietary_pref=dietary_pref,
        preferred_cuisine=cuisine,
        meal_type=meal_type,
    )
    return {"items": ranked}


@router.get("/ml/group-compatibility/{circle_ref}")
def ml_group_compatibility(circle_ref: str, db: Session = Depends(get_db)) -> dict[str, object]:
    circle = get_circle_by_id_or_code(db, circle_ref)
    participants = list(
        db.scalars(select(CircleParticipant).where(CircleParticipant.circle_id == circle.id)).all()
    )
    rests = list(db.scalars(select(Restaurant)).all())
    items = list(db.scalars(select(MenuItem)).all())
    scored = evaluate_group_compatibility(participants, rests, items, meal_type=circle.meal_type)
    return {"circle_code": circle.circle_code, "restaurants": scored}


@router.get("/insights/pulse")
def campus_pulse_endpoint(db: Session = Depends(get_db)) -> dict[str, object]:
    return get_campus_pulse_and_insights(db)


@router.post("/research/responses", status_code=201)
def create_research_response(
    payload: ResearchSubmissionRequest, db: Session = Depends(get_db)
) -> dict[str, str]:
    row = submit_research_response(db, payload)
    return {"id": row.id, "status": "recorded"}


@router.post("/research/import-csv")
def import_research_csv_endpoint(
    payload: CsvImportRequest, db: Session = Depends(get_db)
) -> dict[str, int]:
    count = import_research_csv(db, payload.csv_text)
    return {"imported_count": count}


@router.get("/research/export-csv")
def export_research_csv_endpoint(db: Session = Depends(get_db)) -> Response:
    csv_data = export_research_csv(db)
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="campus_research_responses.csv"'},
    )


@router.get("/research/dashboard", response_model=ResearchDashboardResponse)
def research_dashboard_endpoint(db: Session = Depends(get_db)) -> ResearchDashboardResponse:
    return get_research_dashboard(db)
