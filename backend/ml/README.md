# Campus Demand Intelligence ML Architecture

This module isolates all machine learning and deterministic scoring logic from Groq LLM inference.

## Modules
1. **Demand Prediction (`demand_model.py`):**
   - Compares a historical meal-window mean baseline against a `RandomForestRegressor` using a strict **chronological 80/20 split** (preventing temporal leakage).
   - Persists `artifacts/demand_model.pkl` and `artifacts/model_metadata.json` via `python -m ml.train` so inference never retrains per request.
   - Automatically flags predictions as **preliminary** when live campus circle count `< 15`, falling back cleanly if artifacts are missing.
2. **Personalized Meal Ranking (`recommendation_model.py`):**
   - Enforces hard filters first (`in_stock`, restaurant `OPEN`, `dietary_pref == "veg"`, `price_inr <= max_budget_inr`).
   - Scores eligible items deterministically across budget headroom, cuisine match, meal-window fit, satiety, and restaurant rating.
3. **Group Compatibility (`group_compatibility.py`):**
   - Evaluates restaurants against all circle members' budgets and cuisines while applying a **hard dietary veto** whenever a vegetarian member lacks valid vegetarian options.
