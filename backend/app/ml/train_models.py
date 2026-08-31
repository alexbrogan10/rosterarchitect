"""Trains Roster Architect's player-performance projection model.

Design: rather than predicting a raw future score from scratch (hard with a
few hundred sample players), the model predicts a *residual correction* on
top of the transparent, rule-based aging-curve estimate
(`app.analytics.aging_curves.project_score_at_age`). This keeps the model
small, interpretable, and well-behaved even with a modest training set,
while still letting it learn patterns (e.g. players who are trending up/down,
durability effects) that the pure age curve can't see.

A single gradient-boosted model is trained across all positions, with
position included as a categorical feature — this pools data across
position groups (which individually have too few players for a stable
model) while still letting the model learn position-specific behavior.

Run via `python scripts/train_models.py`. Do NOT call this at API startup;
`app.ml.projections` loads the persisted model from `models/`.
"""
from __future__ import annotations

import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from app.analytics.aging_curves import project_score_at_age
from app.config import settings
from app.database import SessionLocal
from app.models import Player, PlayerSeason

FEATURE_COLUMNS = ["position", "age", "experience", "games_played", "recent_score", "trend"]
TARGET_COLUMN = "residual"
MODEL_FILENAME = "player_projection_model.joblib"
METRICS_FILENAME = "player_projection_metrics.json"


def _build_training_frame() -> pd.DataFrame:
    db = SessionLocal()
    try:
        players = {p.id: p for p in db.query(Player).all()}
        seasons_by_player: dict[int, list[PlayerSeason]] = {}
        for s in db.query(PlayerSeason).order_by(PlayerSeason.season).all():
            seasons_by_player.setdefault(s.player_id, []).append(s)

        rows = []
        for player_id, seasons in seasons_by_player.items():
            player = players.get(player_id)
            if player is None or len(seasons) < 2:
                continue
            seasons = sorted(seasons, key=lambda s: s.season)
            for i in range(1, len(seasons)):
                prev, cur = seasons[i - 1], seasons[i]
                if cur.season - prev.season != 1:
                    continue
                age_at_prev = player.age - (settings.current_season - prev.season)
                trend = prev.overall_performance_score and (
                    cur.overall_performance_score - prev.overall_performance_score
                )
                baseline_next = project_score_at_age(
                    prev.overall_performance_score, age_at_prev, player.position, 1
                )
                rows.append({
                    "position": player.position,
                    "age": age_at_prev,
                    "experience": max(0, player.experience - (settings.current_season - prev.season)),
                    "games_played": prev.games_played,
                    "recent_score": prev.overall_performance_score,
                    "trend": trend,
                    "target_next": cur.overall_performance_score,
                    "baseline_next": baseline_next,
                    "residual": cur.overall_performance_score - baseline_next,
                })
        return pd.DataFrame(rows)
    finally:
        db.close()


def train() -> dict:
    df = _build_training_frame()
    if len(df) < 30:
        raise RuntimeError(
            f"Not enough training samples ({len(df)}). Run data ingestion first."
        )

    X = df[FEATURE_COLUMNS]
    y = df[TARGET_COLUMN]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    preprocessor = ColumnTransformer(
        transformers=[("position", OneHotEncoder(handle_unknown="ignore"), ["position"])],
        remainder="passthrough",
    )
    model = Pipeline(steps=[
        ("preprocess", preprocessor),
        ("gbr", GradientBoostingRegressor(
            n_estimators=120, max_depth=2, learning_rate=0.04, subsample=0.85, random_state=42
        )),
    ])
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    metrics = {
        "n_samples": int(len(df)),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "mae_residual": float(mean_absolute_error(y_test, preds)),
        "rmse_residual": float(np.sqrt(mean_squared_error(y_test, preds))),
        "r2_residual": float(r2_score(y_test, preds)) if len(y_test) > 1 else None,
    }

    # Also report end-to-end accuracy (baseline + predicted residual vs actual next score)
    baseline_test = df.loc[X_test.index, "baseline_next"]
    actual_next = df.loc[X_test.index, "target_next"]
    final_preds = baseline_test + preds
    metrics["mae_final_score"] = float(mean_absolute_error(actual_next, final_preds))
    metrics["rmse_final_score"] = float(np.sqrt(mean_squared_error(actual_next, final_preds)))

    # Baseline-only (pure aging curve, no ML) for comparison — shows the ML layer's added value.
    metrics["mae_baseline_only"] = float(mean_absolute_error(actual_next, baseline_test))

    os.makedirs(settings.models_dir, exist_ok=True)
    joblib.dump(model, os.path.join(settings.models_dir, MODEL_FILENAME))
    with open(os.path.join(settings.models_dir, METRICS_FILENAME), "w") as f:
        json.dump(metrics, f, indent=2)

    return metrics


if __name__ == "__main__":
    result = train()
    print(json.dumps(result, indent=2))
