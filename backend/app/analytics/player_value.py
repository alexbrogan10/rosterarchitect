"""Player Value Score: a single 0-100 measure of a player's overall value to
the roster, combining recent performance, age outlook, positional value,
durability, and projected future performance.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from app.analytics.aging_curves import age_factor
from app.models import Player, PlayerSeason

# Relative positional market value, used to weight scarce/premium positions
# more heavily in composite scores (mirrors real roster-building priorities).
POSITION_MARKET_VALUE: dict[str, float] = {
    "QB": 3.4, "EDGE": 1.9, "WR": 1.75, "OL": 1.55, "CB": 1.5,
    "DL": 1.35, "S": 1.05, "LB": 1.0, "TE": 1.0, "RB": 0.85, "ST": 0.45,
}
_MIN_MV = min(POSITION_MARKET_VALUE.values())
_MAX_MV = max(POSITION_MARKET_VALUE.values())


def positional_value_score(position: str) -> float:
    mv = POSITION_MARKET_VALUE.get(position, 1.0)
    return float(np.clip((mv - _MIN_MV) / (_MAX_MV - _MIN_MV) * 100, 0, 100))


@dataclass
class PlayerValueResult:
    score: float
    components: dict[str, float]
    confidence: str
    latest_season: int | None = None
    seasons_used: int = 0
    reasons: list[str] = field(default_factory=list)


def compute_player_value(player: Player, seasons: list[PlayerSeason]) -> PlayerValueResult:
    seasons_sorted = sorted(seasons, key=lambda s: s.season)
    reasons: list[str] = []

    if not seasons_sorted:
        # No history (e.g. incoming rookie): fall back to a neutral, age/position-only estimate.
        performance = 55.0
        reasons.append("No professional season history available; using a position/age baseline.")
    else:
        latest = seasons_sorted[-1]
        performance = latest.overall_performance_score
        if len(seasons_sorted) >= 2:
            prior = seasons_sorted[-2]
            trend = latest.overall_performance_score - prior.overall_performance_score
            performance = 0.7 * latest.overall_performance_score + 0.3 * (latest.overall_performance_score + trend)
            if trend >= 4:
                reasons.append(f"Performance trending up (+{trend:.1f} pts year-over-year).")
            elif trend <= -4:
                reasons.append(f"Performance trending down ({trend:.1f} pts year-over-year).")
        performance = float(np.clip(performance, 0, 100))

    factor = age_factor(player.age, player.position_group)
    age_score = float(np.clip(factor * 100, 0, 100))
    if factor < 0.65:
        reasons.append(f"Age ({player.age}) is well past the typical {player.position} prime.")

    pos_value = positional_value_score(player.position_group)

    if seasons_sorted:
        recent = seasons_sorted[-3:]
        avg_games = np.mean([s.games_played for s in recent])
        durability = float(np.clip(avg_games / 17 * 100, 0, 100))
        if avg_games < 12:
            reasons.append(f"Averaged only {avg_games:.0f} games played over the last {len(recent)} season(s).")
    else:
        durability = 70.0

    future_outlook_score = performance * factor  # crude 1-yr-out proxy, rule-based

    weights = {
        "performance": 0.35, "age": 0.20, "positional_value": 0.15,
        "durability": 0.15, "future_outlook": 0.15,
    }
    components = {
        "performance": round(performance, 1),
        "age": round(age_score, 1),
        "positional_value": round(pos_value, 1),
        "durability": round(durability, 1),
        "future_outlook": round(float(np.clip(future_outlook_score, 0, 100)), 1),
    }
    score = sum(components[k] * weights[k] for k in weights)

    if len(seasons_sorted) >= 3:
        confidence = "HIGH"
    elif len(seasons_sorted) >= 1:
        confidence = "MODERATE"
    else:
        confidence = "LOW"

    return PlayerValueResult(
        score=round(float(np.clip(score, 0, 100)), 1),
        components=components,
        confidence=confidence,
        latest_season=seasons_sorted[-1].season if seasons_sorted else None,
        seasons_used=len(seasons_sorted),
        reasons=reasons,
    )
