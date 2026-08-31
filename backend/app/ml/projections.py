"""Serves player performance projections using the persisted GBR model,
with an automatic fallback to the transparent aging-curve rule if no
trained model is present (e.g. before `scripts/train_models.py` has run).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

import joblib
import pandas as pd

from app.analytics.aging_curves import project_score_at_age
from app.config import settings
from app.ml.train_models import FEATURE_COLUMNS, MODEL_FILENAME

DISCLAIMER = (
    "Projection is a data-driven estimate, not a guaranteed outcome. "
    "Actual performance depends on health, scheme, and other factors the model cannot see."
)


@dataclass
class ProjectionPoint:
    years_out: int
    score: float
    confidence: str  # HIGH | MODERATE | LOW


@lru_cache(maxsize=1)
def _load_model():
    path = os.path.join(settings.models_dir, MODEL_FILENAME)
    if not os.path.exists(path):
        return None
    return joblib.load(path)


def _confidence_label(years_out: int, n_seasons: int) -> str:
    conf = 0.92 - 0.16 * years_out - (0.12 if n_seasons < 2 else 0)
    if conf >= 0.7:
        return "HIGH"
    if conf >= 0.45:
        return "MODERATE"
    return "LOW"


def project_player(
    *,
    position: str,
    age: int,
    experience: int,
    games_played: int,
    recent_score: float,
    trend: float,
    n_seasons: int,
    years: list[int] | None = None,
) -> tuple[list[ProjectionPoint], str]:
    """Project a player's performance `years` seasons into the future.

    Autoregressive: each future year's projection feeds into the next as the
    new "recent_score", with age incrementing accordingly.
    """
    years = years or [1, 2, 3]
    model = _load_model()
    method = "ml_gradient_boosting" if model is not None else "rule_based_aging_curve"

    points: list[ProjectionPoint] = []
    cur_age, cur_score, cur_trend, cur_exp = age, recent_score, trend, experience

    for step in range(1, max(years) + 1):
        baseline = project_score_at_age(cur_score, cur_age, position, 1)
        if model is not None and baseline > 0:
            row = pd.DataFrame([{
                "position": position, "age": cur_age, "experience": cur_exp,
                "games_played": games_played, "recent_score": cur_score, "trend": cur_trend,
            }])[FEATURE_COLUMNS]
            residual = float(model.predict(row)[0])
            next_score = max(0.0, min(99.0, baseline + residual))
        else:
            next_score = baseline

        new_trend = next_score - cur_score
        cur_age += 1
        cur_exp += 1
        cur_trend = new_trend
        cur_score = next_score

        if step in years:
            points.append(ProjectionPoint(
                years_out=step,
                score=round(next_score, 1),
                confidence=_confidence_label(step, n_seasons),
            ))

    return points, method
