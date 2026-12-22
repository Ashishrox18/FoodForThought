"""Tests for custom ML modules, CircleMate AI fallback, and consent-gated research."""

from fastapi.testclient import TestClient

from app.models.entities import CircleParticipant, MenuItem, Restaurant
from ml.demand_model import predict_campus_demand
from ml.group_compatibility import evaluate_group_compatibility
from ml.recommendation_model import rank_menu_items
from ml.train import train_and_evaluate


def test_ml_demand_training_and_preliminary_prediction() -> None:
    meta = train_and_evaluate()
    assert meta["validation_method"] == "chronological_80_20_holdout"
    assert float(meta["model_mae"]) <= float(meta["baseline_mae"])  # type: ignore[arg-type]

    pred = predict_campus_demand(
        day_of_week=2,
        meal_type="lunch",
        campus_id="campus-iitb",
        historical_participants=6.0,
        live_circle_count=2,
        has_campus_event=True,
    )
    assert pred["is_preliminary"] is True
    assert pred["expected_participants"] >= 2
    assert pred["demand_category"] in {"low", "medium", "high"}


def test_ml_recommendation_enforces_veg_and_budget_hard_filters() -> None:
    restaurants = {
        "r1": Restaurant(
            id="r1",
            name="Test Rest",
            cuisine="North Indian",
            rating=4.4,
            delivery_mins=25,
            distance_km=1.2,
            availability_status="OPEN",
            avg_cost_for_one=140,
            veg_friendly=True,
            source_mode="simulation",
        )
    }
    items = [
        MenuItem(
            id="m-veg-ok",
            restaurant_id="r1",
            name="Veg Thali",
            category="Meals",
            cuisine="North Indian",
            meal_type="lunch",
            price_inr=120.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[],
            tags=["filling"],
        ),
        MenuItem(
            id="m-nonveg",
            restaurant_id="r1",
            name="Chicken Bowl",
            category="Bowls",
            cuisine="North Indian",
            meal_type="lunch",
            price_inr=120.0,
            is_veg=False,
            is_filling=True,
            in_stock=True,
            variants=[],
            tags=[],
        ),
        MenuItem(
            id="m-expensive",
            restaurant_id="r1",
            name="Expensive Paneer",
            category="Meals",
            cuisine="North Indian",
            meal_type="lunch",
            price_inr=250.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[],
            tags=[],
        ),
    ]
    ranked = rank_menu_items(items, restaurants, max_budget_inr=150.0, dietary_pref="veg", meal_type="lunch")
    assert [r["menu_item_id"] for r in ranked] == ["m-veg-ok"]


def test_ml_group_compatibility_detects_veto() -> None:
    restaurants = [
        Restaurant(
            id="r-nonveg",
            name="Only NonVeg",
            cuisine="Fast Food",
            rating=4.0,
            delivery_mins=20,
            distance_km=1.0,
            availability_status="OPEN",
            avg_cost_for_one=150,
            veg_friendly=False,
            source_mode="simulation",
        )
    ]
    items = [
        MenuItem(
            id="i1",
            restaurant_id="r-nonveg",
            name="Chicken Wrap",
            category="Wraps",
            cuisine="Fast Food",
            meal_type="lunch",
            price_inr=140.0,
            is_veg=False,
            is_filling=True,
            in_stock=True,
            variants=[],
            tags=[],
        )
    ]
    members = [
        CircleParticipant(
            id="p1",
            circle_id="c1",
            student_handle="veg_s",
            display_name="Veg Student",
            dietary_pref="veg",
            budget_limit=150.0,
            cuisine_pref="Any",
        )
    ]
    res = evaluate_group_compatibility(members, restaurants, items)
    assert res[0]["dietary_safe"] is False
    assert len(res[0]["unmet_preferences"]) == 1


def test_circlemate_deterministic_fallback_and_research_consent(client: TestClient) -> None:
    chat = client.post(
        "/api/copilot/circlemate",
        json={"message": "I have ₹120 for lunch. I want something filling and vegetarian."},
    )
    assert chat.status_code == 200
    body = chat.json()
    assert body["provider"] in {"groq", "fallback"}
    assert all(r["is_veg"] and r["price_inr"] <= 120 for r in body["recommendations"])

    # Empty research dashboard must display validation pending banner
    dash_empty = client.get("/api/research/dashboard")
    assert dash_empty.status_code == 200
    assert dash_empty.json()["total_responses"] == 0
    assert "Research validation pending" in dash_empty.json()["validation_status"]

    # Research without consent -> 422
    no_consent = client.post(
        "/api/research/responses",
        json={
            "campus_name": "IIT Bombay",
            "year_of_study": "3rd Year UG",
            "consent_given": False,
            "ordering_frequency": "3-5 times/week",
            "typical_budget_inr": 140,
            "individual_vs_group": "Mostly Individual",
            "main_frustration": "High delivery fees",
            "interest_in_circles": "High",
            "preferred_incentive": "Shared delivery fee split",
            "preferred_meal_timing": "1:00 PM Lunch",
            "pickup_vs_delivery": "Hostel Gate Pickup",
            "preferred_cuisine": "North Indian",
            "willingness_shared_ordering": 5,
        },
    )
    assert no_consent.status_code == 422

    # Research with consent -> 201 and CSV export includes it
    ok_res = client.post(
        "/api/research/responses",
        json={
            "campus_name": "IIT Bombay",
            "year_of_study": "3rd Year UG",
            "consent_given": True,
            "ordering_frequency": "3-5 times/week",
            "typical_budget_inr": 140,
            "individual_vs_group": "Mostly Individual",
            "main_frustration": "High delivery fees",
            "interest_in_circles": "High",
            "preferred_incentive": "Shared delivery fee split",
            "preferred_meal_timing": "1:00 PM Lunch",
            "pickup_vs_delivery": "Hostel Gate Pickup",
            "preferred_cuisine": "North Indian",
            "willingness_shared_ordering": 5,
        },
    )
    assert ok_res.status_code == 201
    dash_after = client.get("/api/research/dashboard")
    assert dash_after.json()["total_responses"] == 1
    csv_res = client.get("/api/research/export-csv")
    assert csv_res.status_code == 200
    assert "IIT Bombay" in csv_res.text
