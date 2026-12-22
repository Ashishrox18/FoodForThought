"""ML Module C: Group Compatibility Engine respecting hard dietary restrictions."""

from typing import Any

from app.models.entities import CircleParticipant, MenuItem, Restaurant


def evaluate_group_compatibility(
    participants: list[CircleParticipant],
    restaurants: list[Restaurant],
    menu_items: list[MenuItem],
    *,
    meal_type: str | None = None,
) -> list[dict[str, Any]]:
    """Score restaurants for an entire Circle without ever violating hard vegetarian constraints."""
    items_by_rest: dict[str, list[MenuItem]] = {}
    for item in menu_items:
        if item.in_stock:
            items_by_rest.setdefault(item.restaurant_id, []).append(item)

    results: list[dict[str, Any]] = []
    p_count = max(1, len(participants))

    for rest in restaurants:
        if rest.availability_status != "OPEN":
            continue
        rest_items = items_by_rest.get(rest.id, [])

        diet_satisfied = 0
        budget_satisfied = 0
        cuisine_matched = 0
        unmet: list[str] = []

        for p in participants:
            eligible_for_p = [
                it
                for it in rest_items
                if (p.dietary_pref != "veg" or it.is_veg) and it.price_inr <= p.budget_limit
            ]
            veg_ok = any(p.dietary_pref != "veg" or it.is_veg for it in rest_items)
            if veg_ok:
                diet_satisfied += 1
            else:
                unmet.append(f"{p.display_name}: no vegetarian options")

            if eligible_for_p:
                budget_satisfied += 1
            elif veg_ok:
                unmet.append(f"{p.display_name}: no option within ₹{p.budget_limit:.0f} budget")

            if p.cuisine_pref == "Any" or p.cuisine_pref.lower() in rest.cuisine.lower():
                cuisine_matched += 1

        diet_cov = diet_satisfied / p_count
        budget_cov = budget_satisfied / p_count
        cuisine_cov = cuisine_matched / p_count
        meal_bonus = 1.0 if (meal_type and any(it.meal_type == meal_type for it in rest_items)) else 0.5

        # Hard dietary veto: if any veg participant has 0 veg options, cap score strictly
        raw_score = (diet_cov * 45.0) + (budget_cov * 35.0) + (cuisine_cov * 15.0) + (meal_bonus * 5.0)
        if diet_cov < 1.0:
            raw_score = min(raw_score, 40.0)

        results.append(
            {
                "restaurant_id": rest.id,
                "restaurant_name": rest.name,
                "cuisine": rest.cuisine,
                "compatibility_score": round(raw_score, 1),
                "preference_coverage_pct": round(((diet_cov + budget_cov) / 2.0) * 100.0, 1),
                "budget_fit_pct": round(budget_cov * 100.0, 1),
                "dietary_safe": (diet_cov == 1.0),
                "unmet_preferences": unmet,
                "eligible_item_count": len(rest_items),
            }
        )

    results.sort(key=lambda r: (-bool(r["dietary_safe"]), -float(r["compatibility_score"])))
    return results
