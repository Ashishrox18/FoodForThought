"""Feature engineering utilities for Campus Demand Intelligence."""

from typing import Any

import numpy as np
import pandas as pd

MEAL_WINDOW_INDEX: dict[str, int] = {
    "breakfast": 0,
    "lunch": 1,
    "snacks": 2,
    "dinner": 3,
    "late_night": 4,
}

CAMPUS_INDEX: dict[str, int] = {
    "campus-iitb": 0,
    "campus-du": 1,
    "campus-iiitb": 2,
}

FEATURE_COLUMNS: list[str] = [
    "day_of_week",
    "is_weekend",
    "meal_window_idx",
    "campus_idx",
    "rolling_prev_participants",
    "has_campus_event",
]


def encode_demand_row(
    *,
    day_of_week: int,
    meal_type: str,
    campus_id: str,
    rolling_prev_participants: float,
    has_campus_event: bool,
) -> dict[str, Any]:
    return {
        "day_of_week": int(day_of_week) % 7,
        "is_weekend": 1 if (int(day_of_week) % 7) >= 5 else 0,
        "meal_window_idx": MEAL_WINDOW_INDEX.get(meal_type, 1),
        "campus_idx": CAMPUS_INDEX.get(campus_id, 0),
        "rolling_prev_participants": float(max(0.0, rolling_prev_participants)),
        "has_campus_event": 1 if has_campus_event else 0,
    }


def build_feature_matrix(df: pd.DataFrame) -> np.ndarray:
    """Convert raw dataframe columns into ordered float feature matrix."""
    return df[FEATURE_COLUMNS].astype(float).to_numpy()
