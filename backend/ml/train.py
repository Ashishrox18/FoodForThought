"""Reproducible training pipeline with chronological time-based split (no random split leakage)."""

import json
import pickle
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error

from ml.features import FEATURE_COLUMNS, build_feature_matrix, encode_demand_row

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
DATA_PATH = Path(__file__).resolve().parent / "data" / "campus_demand_benchmark.csv"


def _generate_chronological_benchmark_csv() -> pd.DataFrame:
    """Create a deterministic, transparent time-ordered benchmark dataset for cold-start artifact training."""
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(42)
    start = datetime(2026, 9, 1, tzinfo=UTC)
    rows = []
    campuses = ["campus-iitb", "campus-du", "campus-iiitb"]
    meals = ["breakfast", "lunch", "snacks", "dinner", "late_night"]
    prev_state: dict[tuple[str, str], float] = {}

    for day_offset in range(42):
        dt = start + timedelta(days=day_offset)
        dow = dt.weekday()
        for campus in campuses:
            for meal in meals:
                key = (campus, meal)
                prev_val = prev_state.get(key, 6.0)
                has_event = bool(
                    (day_offset % 7 == 3 and meal == "dinner")
                    or (day_offset % 14 == 5 and meal == "lunch")
                )
                base = 5.0 + (3.5 if meal in {"lunch", "dinner"} else 1.5 if meal == "late_night" else 0.0)
                if campus == "campus-du":
                    base += 1.5
                if dow >= 5:
                    base -= 1.2
                if has_event:
                    base += 4.0
                target = max(2.0, round(0.55 * base + 0.45 * prev_val + float(rng.normal(0, 0.8))))
                feat = encode_demand_row(
                    day_of_week=dow,
                    meal_type=meal,
                    campus_id=campus,
                    rolling_prev_participants=prev_val,
                    has_campus_event=has_event,
                )
                rows.append({"timestamp": dt.isoformat(), **feat, "participants": target})
                prev_state[key] = float(target)

    df = pd.DataFrame(rows)
    df.to_csv(DATA_PATH, index=False)
    return df


def train_and_evaluate() -> dict[str, object]:
    df = pd.read_csv(DATA_PATH) if DATA_PATH.exists() else _generate_chronological_benchmark_csv()
    df = df.sort_values("timestamp").reset_index(drop=True)

    # Strict chronological 80/20 split — zero future leakage
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    X_train = build_feature_matrix(train_df)
    y_train = train_df["participants"].to_numpy(dtype=float)
    X_test = build_feature_matrix(test_df)
    y_test = test_df["participants"].to_numpy(dtype=float)

    # Baseline: historical window average by meal_window_idx
    window_means = train_df.groupby("meal_window_idx")["participants"].mean().to_dict()
    global_mean = float(y_train.mean())
    baseline_preds = np.array(
        [window_means.get(int(row["meal_window_idx"]), global_mean) for _, row in test_df.iterrows()]
    )
    baseline_mae = float(mean_absolute_error(y_test, baseline_preds))

    model = RandomForestRegressor(n_estimators=60, max_depth=6, random_state=42)
    model.fit(X_train, y_train)
    rf_preds = model.predict(X_test)
    model_mae = float(mean_absolute_error(y_test, rf_preds))

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    with (ARTIFACTS_DIR / "demand_model.pkl").open("wb") as f:
        pickle.dump(model, f)

    importances = {
        col: round(float(imp), 4)
        for col, imp in zip(FEATURE_COLUMNS, model.feature_importances_, strict=True)
    }
    meta = {
        "model_version": "rf-demand-v1.0",
        "training_rows": int(len(train_df)),
        "validation_rows": int(len(test_df)),
        "validation_method": "chronological_80_20_holdout",
        "last_trained_at": datetime.now(UTC).isoformat(),
        "baseline_mae": round(baseline_mae, 3),
        "model_mae": round(model_mae, 3),
        "feature_importances": importances,
        "fallback_active": False,
        "data_note": (
            "Trained on deterministic benchmark log; live pilot predictions remain labeled "
            "preliminary until >= 15 live campus circles accumulate."
        ),
    }
    (ARTIFACTS_DIR / "model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


if __name__ == "__main__":
    summary = train_and_evaluate()
    print(json.dumps(summary, indent=2))
