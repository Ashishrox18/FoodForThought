"""ML Module B: Personalized Meal Ranking with Hard Dietary/Budget Filters."""

from typing import Any

from app.models.entities import MenuItem, Restaurant


def rank_menu_items(
    items: list[MenuItem],
    restaurants_by_id: dict[str, Restaurant],
    *,
    max_budget_inr: float,
    dietary_pref: str = "any",
    preferred_cuisine: str = "Any",
    meal_type: str | None = None,
    prefer_filling: bool = True,
) -> list[dict[str, Any]]:
    """Apply hard constraints first (veg, budget, in_stock), then deterministically score eligible meals."""
    eligible: list[dict[str, Any]] = []

    for item in items:
        rest = restaurants_by_id.get(item.restaurant_id)
        if not item.in_stock:
            continue
        if rest and rest.availability_status != "OPEN":
            continue
        if dietary_pref == "veg" and not item.is_veg:
            continue
        if item.price_inr > max_budget_inr:
            continue

        # Transparent deterministic scoring (0..100)
        budget_headroom = (max_budget_inr - item.price_inr) / max(1.0, max_budget_inr)
        budget_score = min(30.0, 15.0 + budget_headroom * 20.0)

        has_cuisine = (
            preferred_cuisine
            and preferred_cuisine.lower() != "any"
            and preferred_cuisine.lower() in item.cuisine.lower()
        )
        cuisine_match = 25.0 if has_cuisine else 10.0
        meal_match = 20.0 if (meal_type and item.meal_type == meal_type) else 8.0
        filling_score = 15.0 if (prefer_filling and item.is_filling) else 7.0
        rating_score = ((rest.rating - 3.5) / 1.5) * 10.0 if rest else 5.0

        total_score = round(min(100.0, budget_score + cuisine_match + meal_match + filling_score + rating_score), 1)

        reasons: list[str] = [f"Fits ₹{max_budget_inr:.0f} budget (₹{item.price_inr:.0f})"]
        if has_cuisine and preferred_cuisine:
            reasons.append(f"Matches {preferred_cuisine} preference")
        if meal_type and item.meal_type == meal_type:
            reasons.append(f"Ideal for {meal_type}")
        if item.is_filling:
            reasons.append("Filling portion")

        eligible.append(
            {
                "menu_item_id": item.id,
                "restaurant_id": item.restaurant_id,
                "restaurant_name": rest.name if rest else item.restaurant_id,
                "name": item.name,
                "cuisine": item.cuisine,
                "meal_type": item.meal_type,
                "price_inr": item.price_inr,
                "is_veg": item.is_veg,
                "score": total_score,
                "explanation": " · ".join(reasons),
                "score_breakdown": {
                    "budget_fit": round(budget_score, 1),
                    "cuisine_match": round(cuisine_match, 1),
                    "meal_suitability": round(meal_match, 1),
                    "satiety": round(filling_score, 1),
                    "restaurant_rating": round(rating_score, 1),
                },
            }
        )

    eligible.sort(key=lambda x: (-float(x["score"]), float(x["price_inr"])))
    return eligible
