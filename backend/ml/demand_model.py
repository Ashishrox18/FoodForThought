"""ML Module A: Campus Meal Demand Prediction (RandomForest + Time-Based Validation + Cold-Start Fallback)."""

import json
import pickle
from pathlib import Path
from typing import Any

from ml.features import FEATURE_COLUMNS, build_feature_matrix, encode_demand_row

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_PATH = ARTIFACTS_DIR / "demand_model.pkl"
META_PATH = ARTIFACTS_DIR / "model_metadata.json"

MIN_LIVE_CIRCLES_FOR_VALIDATED = 15


def demand_category(expected_participants: float) -> str:
    if expected_participants >= 12.0:
        return "high"
    if expected_participants >= 6.0:
        return "medium"
    return "low"


def load_model_metadata() -> dict[str, Any]:
    if META_PATH.exists():
        return json.loads(META_PATH.read_text(encoding="utf-8"))
    return {
        "model_version": "heuristic-fallback-v1",
        "training_rows": 0,
        "last_trained_at": None,
        "baseline_mae": None,
        "model_mae": None,
        "feature_importances": {},
        "fallback_active": True,
    }


def predict_campus_demand(
    *,
    day_of_week: int,
    meal_type: str,
    campus_id: str,
    historical_participants: float,
    live_circle_count: int = 0,
    has_campus_event: bool = False,
) -> dict[str, Any]:
    """Predict expected circle participants for a campus meal window without retraining per request."""
    meta = load_model_metadata()
    encoded = encode_demand_row(
        day_of_week=day_of_week,
        meal_type=meal_type,
        campus_id=campus_id,
        rolling_prev_participants=historical_participants,
        has_campus_event=has_campus_event,
    )

    used_fallback = False
    if MODEL_PATH.exists():
        try:
            import pandas as pd

            with MODEL_PATH.open("rb") as f:
                model = pickle.load(f)
            df = pd.DataFrame([encoded])
            X = build_feature_matrix(df)
            raw_pred = float(model.predict(X)[0])
            expected = round(max(2.0, raw_pred), 1)
        except Exception:
            used_fallback = True
    else:
        used_fallback = True

    if used_fallback:
        base = max(3.0, historical_participants)
        if meal_type in {"lunch", "dinner", "late_night"}:
            base *= 1.15
        if has_campus_event:
            base += 3.0
        expected = round(base, 1)

    is_preliminary = used_fallback or (live_circle_count < MIN_LIVE_CIRCLES_FOR_VALIDATED)
    cat = demand_category(expected)

    return {
        "expected_participants": expected,
        "demand_category": cat,
        "is_preliminary": is_preliminary,
        "fallback_active": used_fallback,
        "explanation": (
            f"Estimated ~{expected} participants ({cat} demand) for {meal_type}. "
            + (
                "Preliminary estimate: live campus order history is below 15 circles, "
                "so benchmark/heuristic priors apply."
                if is_preliminary
                else "Validated against historical campus circle activity."
            )
        ),
        "model_info": meta,
        "features_used": {k: encoded[k] for k in FEATURE_COLUMNS},
    }
