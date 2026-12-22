"""Tests for Meal Circles, single-restaurant cart rules, bill splitting, checkout, and Swiggy MCP."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import AppError
from app.services.swiggy_mcp import SwiggyMCPAdapter


def test_health_and_discovery_simulation_mode(client: TestClient) -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["mcp_mode"] == "simulation"

    disc = client.get("/api/discovery?veg_only=true&max_budget=150")
    assert disc.status_code == 200
    body = disc.json()
    assert body["is_simulated"] is True
    assert "Simulation Mode" in body["disclaimer"]
    assert all(item["is_veg"] and item["price_inr"] <= 150 for item in body["menu_items"])


def test_circle_create_join_guards_and_single_restaurant_lock(client: TestClient) -> None:
    # Create a circle with participant limit = 2
    create_res = client.post(
        "/api/circles",
        json={
            "name": "Test Lunch Circle",
            "host_name": "Rohan",
            "host_handle": "rohan_t",
            "campus_id": "campus-iitb",
            "pickup_point_id": "pp-iitb-hostel15",
            "meal_type": "lunch",
            "meal_date": "2026-12-22",
            "meal_window": "1:00 PM Lunch Break (12:45 - 1:30 PM)",
            "max_individual_budget": 160,
            "participant_limit": 2,
            "description": "Test",
            "host_dietary_pref": "veg",
            "host_cuisine_pref": "North Indian",
        },
    )
    assert create_res.status_code == 201
    circle = create_res.json()
    code = circle["circle_code"]
    host_id = circle["participants"][0]["id"]

    # Duplicate join with same handle -> 409
    dup_res = client.post(
        f"/api/circles/{code}/join",
        json={
            "student_handle": "rohan_t",
            "display_name": "Rohan",
            "dietary_pref": "veg",
            "budget_limit": 150,
            "cuisine_pref": "Any",
        },
    )
    assert dup_res.status_code == 409

    # Valid second join
    join2 = client.post(
        f"/api/circles/{code}/join",
        json={
            "student_handle": "meera_k",
            "display_name": "Meera",
            "dietary_pref": "any",
            "budget_limit": 180,
            "cuisine_pref": "Any",
        },
    )
    assert join2.status_code == 200
    meera_id = [p["id"] for p in join2.json()["participants"] if p["student_handle"] == "meera_k"][0]

    # Third join exceeds participant_limit=2 -> 409
    join3 = client.post(
        f"/api/circles/{code}/join",
        json={
            "student_handle": "extra_u",
            "display_name": "Extra",
            "dietary_pref": "any",
            "budget_limit": 150,
            "cuisine_pref": "Any",
        },
    )
    assert join3.status_code == 409

    # Veg participant adding non-veg item -> 422
    non_veg_res = client.post(
        f"/api/circles/{code}/selections",
        json={"participant_id": host_id, "menu_item_id": "item-chicken-biryani", "quantity": 1},
    )
    assert non_veg_res.status_code == 422

    # Host adds veg item from Tiffin Express (₹115)
    add_ok = client.post(
        f"/api/circles/{code}/selections",
        json={"participant_id": host_id, "menu_item_id": "item-rajma-bowl", "quantity": 1},
    )
    assert add_ok.status_code == 200
    assert add_ok.json()["cart"]["restaurant_id"] == "rest-tiffin-express"

    # Meera tries adding from a different restaurant -> 409 single-restaurant lock
    cross_rest = client.post(
        f"/api/circles/{code}/selections",
        json={"participant_id": meera_id, "menu_item_id": "item-chicken-biryani", "quantity": 1},
    )
    assert cross_rest.status_code == 409

    # Meera adds from the same restaurant (₹149) -> succeeds and splits delivery/GST
    add_meera = client.post(
        f"/api/circles/{code}/selections",
        json={"participant_id": meera_id, "menu_item_id": "item-paneer-thali", "quantity": 1},
    )
    assert add_meera.status_code == 200
    cart = add_meera.json()["cart"]
    assert cart["subtotal_inr"] == 264.0
    assert cart["delivery_fee_inr"] == 35.0
    assert round(sum(b["payable_inr"] for b in cart["participant_bills"]), 2) == pytest.approx(
        cart["total_payable_inr"], abs=0.05
    )


def test_checkout_requires_explicit_confirmation(client: TestClient) -> None:
    # IITB-LUNCH1 is seeded with selections
    bad_checkout = client.post(
        "/api/circles/IITB-LUNCH1/checkout",
        json={"confirmed_by": "Aarav", "explicit_confirmation": False, "payment_method": "UPI"},
    )
    assert bad_checkout.status_code == 422

    ok_checkout = client.post(
        "/api/circles/IITB-LUNCH1/checkout",
        json={
            "confirmed_by": "Aarav",
            "explicit_confirmation": True,
            "coupon_code": "CAMPUS30",
            "payment_method": "UPI",
        },
    )
    assert ok_checkout.status_code == 200
    order = ok_checkout.json()
    assert order["is_simulated"] is True
    assert order["coupon_code"] == "CAMPUS30"


@pytest.mark.asyncio
async def test_live_mcp_requires_token() -> None:
    adapter = SwiggyMCPAdapter(Settings(swiggy_mcp_mode="live", swiggy_mcp_access_token=""))
    with pytest.raises(AppError):
        await adapter.invoke_live_tool("search_restaurants", {"query": "lunch"})
