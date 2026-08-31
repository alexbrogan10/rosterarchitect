"""Shared position-specific aging profiles.

These curves are the transparent, rule-based backbone used across the
analytics engine (and as a fallback for the ML projection module) to relate
a player's age to expected performance. They encode a simple, well-known
football idea: performance rises toward a positional prime and declines
afterward, with the rate of decline differing by position (e.g. running
backs decline faster than quarterbacks).
"""
from __future__ import annotations

import numpy as np

POSITION_AGE_PROFILE: dict[str, dict[str, float]] = {
    "QB":   {"min": 22, "max": 39, "peak": 29, "decline_rate": 0.028},
    "RB":   {"min": 21, "max": 31, "peak": 25, "decline_rate": 0.065},
    "WR":   {"min": 21, "max": 33, "peak": 27, "decline_rate": 0.045},
    "TE":   {"min": 22, "max": 34, "peak": 28, "decline_rate": 0.040},
    "OL":   {"min": 22, "max": 36, "peak": 28, "decline_rate": 0.030},
    "DL":   {"min": 21, "max": 34, "peak": 27, "decline_rate": 0.040},
    "EDGE": {"min": 21, "max": 34, "peak": 27, "decline_rate": 0.042},
    "LB":   {"min": 21, "max": 33, "peak": 27, "decline_rate": 0.038},
    "CB":   {"min": 21, "max": 33, "peak": 26, "decline_rate": 0.050},
    "S":    {"min": 21, "max": 34, "peak": 27, "decline_rate": 0.038},
    "ST":   {"min": 22, "max": 40, "peak": 29, "decline_rate": 0.018},
}


def age_factor(age: int | float, position: str) -> float:
    """Return a multiplier in roughly [0.25, 1.0] describing how age affects
    performance relative to a player's positional prime."""
    profile = POSITION_AGE_PROFILE.get(position, POSITION_AGE_PROFILE["ST"])
    peak = profile["peak"]
    decline_rate = profile["decline_rate"]
    if age <= peak:
        factor = 1.0 - 0.012 * max(peak - age, 0) ** 1.15
    else:
        years_past_peak = age - peak
        factor = 1.0 - decline_rate * years_past_peak ** 1.35
    return float(np.clip(factor, 0.25, 1.0))


def implied_talent(current_score: float, current_age: int, position: str) -> float:
    """Invert the aging curve to estimate a player's underlying talent level
    from their current age-adjusted performance score."""
    factor = age_factor(current_age, position)
    return float(np.clip(current_score / max(factor, 0.25), 0, 130))


def project_score_at_age(current_score: float, current_age: int, position: str, years_forward: int) -> float:
    """Rule-based projection: hold talent constant, move the player forward
    on their position's aging curve."""
    talent = implied_talent(current_score, current_age, position)
    future_age = current_age + years_forward
    profile = POSITION_AGE_PROFILE.get(position, POSITION_AGE_PROFILE["ST"])
    if future_age > profile["max"]:
        return 0.0  # assumed retired
    return float(np.clip(talent * age_factor(future_age, position), 0, 99))


def years_past_peak(age: int, position: str) -> int:
    profile = POSITION_AGE_PROFILE.get(position, POSITION_AGE_PROFILE["ST"])
    return max(0, age - profile["peak"])
