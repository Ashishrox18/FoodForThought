"""Idempotent startup seed for campuses, pickup points, meal windows, simulation catalog, and demo circles."""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.entities import (
    Campus,
    CampusPickupPoint,
    CircleParticipant,
    MealCircle,
    MealWindow,
    MenuItem,
    MenuSelection,
    Restaurant,
)


def seed_initial_catalog(db: Session) -> None:
    """Seed campuses, meal windows, simulation restaurants, and starter circles idempotently."""
    if db.scalar(select(Campus.id).limit(1)) is not None:
        return

    campuses = [
        Campus(
            id="campus-iitb",
            name="IIT Bombay (Powai Campus)",
            city="Mumbai",
            eligible_students=11500,
            is_pilot_campus=True,
        ),
        Campus(
            id="campus-du",
            name="Delhi University North Campus",
            city="Delhi",
            eligible_students=18000,
            is_pilot_campus=False,
        ),
        Campus(
            id="campus-iiitb",
            name="IIIT Bangalore (Electronic City)",
            city="Bengaluru",
            eligible_students=4200,
            is_pilot_campus=False,
        ),
    ]
    db.add_all(campuses)

    pickup_points = [
        CampusPickupPoint(
            id="pp-iitb-main",
            campus_id="campus-iitb",
            name="Main Gate Hostel Drop Bay",
            landmark="Near Gulmohar Restaurant & Security Gate 2",
            access_note="2-wheeler & Swiggy rider drop zone open 7 AM - 11:30 PM",
        ),
        CampusPickupPoint(
            id="pp-iitb-hostel15",
            campus_id="campus-iitb",
            name="Hostel 15/16 Porch Rack",
            landmark="Opposite H15 Cycle Stand",
            access_note="Designated shelf for batch lunch & late-night snacks",
        ),
        CampusPickupPoint(
            id="pp-du-arts",
            campus_id="campus-du",
            name="Arts Faculty North Gate",
            landmark="Near Vishwavidyalaya Metro Exit 2",
            access_note="High-traffic lunch pickup hub (12:30 PM - 2:30 PM)",
        ),
        CampusPickupPoint(
            id="pp-iiitb-gate",
            campus_id="campus-iiitb",
            name="Academic Block Security Desk",
            landmark="Main Reception Parcel Table",
            access_note="Covered pickup table with QR verification",
        ),
    ]
    db.add_all(pickup_points)

    windows = [
        MealWindow(
            id="mw-breakfast",
            label="Morning Class Rush (8:30 - 9:30 AM)",
            meal_type="breakfast",
            start_time="08:30",
            end_time="09:30",
        ),
        MealWindow(
            id="mw-lunch-1",
            label="1:00 PM Lunch Break (12:45 - 1:30 PM)",
            meal_type="lunch",
            start_time="12:45",
            end_time="13:30",
        ),
        MealWindow(
            id="mw-snacks",
            label="Evening Chai & Snacks (5:00 - 6:00 PM)",
            meal_type="snacks",
            start_time="17:00",
            end_time="18:00",
        ),
        MealWindow(
            id="mw-dinner",
            label="Hostel Dinner Window (8:00 - 9:00 PM)",
            meal_type="dinner",
            start_time="20:00",
            end_time="21:00",
        ),
        MealWindow(
            id="mw-latenight",
            label="Exam Night Fuel (11:00 PM - 12:15 AM)",
            meal_type="late_night",
            start_time="23:00",
            end_time="00:15",
        ),
    ]
    db.add_all(windows)

    restaurants = [
        Restaurant(
            id="rest-tiffin-express",
            name="Campus Tiffin Express",
            cuisine="North Indian, Thalis",
            rating=4.4,
            delivery_mins=24,
            distance_km=1.4,
            availability_status="OPEN",
            avg_cost_for_one=135,
            veg_friendly=True,
            source_mode="simulation",
        ),
        Restaurant(
            id="rest-udupi-bhavan",
            name="Udupi Sagar Kitchen",
            cuisine="South Indian, Beverages",
            rating=4.5,
            delivery_mins=20,
            distance_km=1.1,
            availability_status="OPEN",
            avg_cost_for_one=105,
            veg_friendly=True,
            source_mode="simulation",
        ),
        Restaurant(
            id="rest-bowl-company",
            name="Bowl & Biryani Co.",
            cuisine="Biryani, Bowls, Mughlai",
            rating=4.3,
            delivery_mins=29,
            distance_km=2.2,
            availability_status="OPEN",
            avg_cost_for_one=165,
            veg_friendly=False,
            source_mode="simulation",
        ),
        Restaurant(
            id="rest-wok-station",
            name="Desi Wok Station",
            cuisine="Chinese, Street Food",
            rating=4.1,
            delivery_mins=27,
            distance_km=1.8,
            availability_status="OPEN",
            avg_cost_for_one=130,
            veg_friendly=True,
            source_mode="simulation",
        ),
        Restaurant(
            id="rest-protein-shack",
            name="FitFuel Wrap & Salad Bar",
            cuisine="Healthy, Wraps, Salads",
            rating=4.4,
            delivery_mins=26,
            distance_km=2.0,
            availability_status="OPEN",
            avg_cost_for_one=155,
            veg_friendly=True,
            source_mode="simulation",
        ),
    ]
    db.add_all(restaurants)
    db.flush()

    items = [
        MenuItem(
            id="item-rajma-bowl",
            restaurant_id="rest-tiffin-express",
            name="Homestyle Rajma Chawal Bowl",
            category="Budget Bowls",
            cuisine="North Indian",
            meal_type="lunch",
            price_inr=115.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Regular Bowl", "price_delta": 0}, {"name": "Jumbo + Curd", "price_delta": 30}],
            tags=["high-protein", "filling", "student-favorite"],
        ),
        MenuItem(
            id="item-paneer-thali",
            restaurant_id="rest-tiffin-express",
            name="Mini Paneer Butter Masala Thali",
            category="Thalis",
            cuisine="North Indian",
            meal_type="lunch",
            price_inr=149.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "2 Rotis + Rice", "price_delta": 0}, {"name": "4 Rotis", "price_delta": 15}],
            tags=["filling", "thali"],
        ),
        MenuItem(
            id="item-chole-bhature",
            restaurant_id="rest-tiffin-express",
            name="Punjabi Chole + 2 Bhature",
            category="Combos",
            cuisine="North Indian",
            meal_type="breakfast",
            price_inr=99.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Standard", "price_delta": 0}],
            tags=["under-100", "filling"],
        ),
        MenuItem(
            id="item-masala-dosa",
            restaurant_id="rest-udupi-bhavan",
            name="Crispy Masala Dosa + Sambar",
            category="Dosas",
            cuisine="South Indian",
            meal_type="breakfast",
            price_inr=89.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Plain Roast", "price_delta": 0}, {"name": "Ghee Roast", "price_delta": 20}],
            tags=["under-100", "quick"],
        ),
        MenuItem(
            id="item-idli-vada",
            restaurant_id="rest-udupi-bhavan",
            name="Idli Vada Filter Coffee Combo",
            category="Combos",
            cuisine="South Indian",
            meal_type="snacks",
            price_inr=95.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Standard", "price_delta": 0}],
            tags=["under-100", "light"],
        ),
        MenuItem(
            id="item-veg-biryani",
            restaurant_id="rest-bowl-company",
            name="Subz Dum Biryani + Raita",
            category="Biryani",
            cuisine="Biryani",
            meal_type="lunch",
            price_inr=145.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Half Box (400g)", "price_delta": 0}, {"name": "Full Box (600g)", "price_delta": 50}],
            tags=["filling", "group-favorite"],
        ),
        MenuItem(
            id="item-chicken-biryani",
            restaurant_id="rest-bowl-company",
            name="Hyderabadi Chicken Dum Biryani",
            category="Biryani",
            cuisine="Biryani",
            meal_type="dinner",
            price_inr=179.0,
            is_veg=False,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Regular", "price_delta": 0}, {"name": "Boneless", "price_delta": 30}],
            tags=["high-protein", "filling"],
        ),
        MenuItem(
            id="item-egg-fried-rice",
            restaurant_id="rest-wok-station",
            name="Street-Style Egg Fried Rice",
            category="Wok Mains",
            cuisine="Chinese",
            meal_type="late_night",
            price_inr=125.0,
            is_veg=False,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Regular", "price_delta": 0}],
            tags=["late-night", "quick"],
        ),
        MenuItem(
            id="item-veg-hakka",
            restaurant_id="rest-wok-station",
            name="Veg Hakka Noodles + Chilli Paneer",
            category="Combos",
            cuisine="Chinese",
            meal_type="dinner",
            price_inr=139.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Medium Spice", "price_delta": 0}, {"name": "Extra Schezwan", "price_delta": 10}],
            tags=["filling", "late-night"],
        ),
        MenuItem(
            id="item-paneer-wrap",
            restaurant_id="rest-protein-shack",
            name="Grilled Paneer Tikka Protein Wrap",
            category="Wraps",
            cuisine="Healthy",
            meal_type="snacks",
            price_inr=135.0,
            is_veg=True,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Whole Wheat", "price_delta": 0}],
            tags=["high-protein", "portable"],
        ),
        MenuItem(
            id="item-chicken-bowl",
            restaurant_id="rest-protein-shack",
            name="Peri-Peri Chicken Rice & Beans Bowl",
            category="Protein Bowls",
            cuisine="Healthy",
            meal_type="lunch",
            price_inr=169.0,
            is_veg=False,
            is_filling=True,
            in_stock=True,
            variants=[{"name": "Standard", "price_delta": 0}],
            tags=["high-protein", "filling"],
        ),
    ]
    db.add_all(items)

    today_str = date.today().isoformat()
    circle_1 = MealCircle(
        id="circle-demo-lunch",
        circle_code="IITB-LUNCH1",
        name="CSE 1 PM Hostel 15 Lunch Circle",
        host_name="Aarav Mehta",
        campus_id="campus-iitb",
        pickup_point_id="pp-iitb-hostel15",
        meal_type="lunch",
        meal_date=today_str,
        meal_window="1:00 PM Lunch Break (12:45 - 1:30 PM)",
        restaurant_id="rest-tiffin-express",
        max_individual_budget=160.0,
        participant_limit=8,
        description="Quick lunch drop before afternoon lab. Veg-friendly thalis and bowls.",
        status="open",
        source_mode="simulation",
    )
    circle_2 = MealCircle(
        id="circle-demo-night",
        circle_code="IITB-EXAM88",
        name="Midsem Prep Midnight Wok Drop",
        host_name="Sneha Iyer",
        campus_id="campus-iitb",
        pickup_point_id="pp-iitb-main",
        meal_type="late_night",
        meal_date=today_str,
        meal_window="Exam Night Fuel (11:00 PM - 12:15 AM)",
        restaurant_id="rest-wok-station",
        max_individual_budget=150.0,
        participant_limit=10,
        description="Shared late-night noodles & fried rice order at Main Gate.",
        status="open",
        source_mode="simulation",
    )
    db.add_all([circle_1, circle_2])
    db.flush()

    p1 = CircleParticipant(
        id="part-aarav",
        circle_id=circle_1.id,
        student_handle="aarav_m",
        display_name="Aarav Mehta",
        dietary_pref="veg",
        budget_limit=150.0,
        cuisine_pref="North Indian",
        confirmed_selection=True,
    )
    p2 = CircleParticipant(
        id="part-diya",
        circle_id=circle_1.id,
        student_handle="diya_k",
        display_name="Diya Kulkarni",
        dietary_pref="veg",
        budget_limit=130.0,
        cuisine_pref="North Indian",
        confirmed_selection=True,
    )
    p3 = CircleParticipant(
        id="part-sneha",
        circle_id=circle_2.id,
        student_handle="sneha_i",
        display_name="Sneha Iyer",
        dietary_pref="veg",
        budget_limit=150.0,
        cuisine_pref="Chinese",
        confirmed_selection=True,
    )
    db.add_all([p1, p2, p3])
    db.flush()

    db.add_all(
        [
            MenuSelection(
                circle_id=circle_1.id,
                participant_id=p1.id,
                restaurant_id="rest-tiffin-express",
                menu_item_id="item-paneer-thali",
                item_name="Mini Paneer Butter Masala Thali",
                variant_name="2 Rotis + Rice",
                unit_price_inr=149.0,
                quantity=1,
            ),
            MenuSelection(
                circle_id=circle_1.id,
                participant_id=p2.id,
                restaurant_id="rest-tiffin-express",
                menu_item_id="item-rajma-bowl",
                item_name="Homestyle Rajma Chawal Bowl",
                variant_name="Regular Bowl",
                unit_price_inr=115.0,
                quantity=1,
            ),
            MenuSelection(
                circle_id=circle_2.id,
                participant_id=p3.id,
                restaurant_id="rest-wok-station",
                menu_item_id="item-veg-hakka",
                item_name="Veg Hakka Noodles + Chilli Paneer",
                variant_name="Medium Spice",
                unit_price_inr=139.0,
                quantity=1,
            ),
        ]
    )
    db.commit()
