"""Team-level Roster Health: aggregates position-group scores into the
Overall Roster Health Score shown on the Executive Dashboard.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from app.analytics.player_value import POSITION_MARKET_VALUE
from app.analytics.position_analysis import PositionHealthResult, compute_position_health, score_status
from app.models.enums import POSITION_GROUPS

_TOTAL_MV = sum(POSITION_MARKET_VALUE.values())
POSITION_WEIGHTS: dict[str, float] = {k: v / _TOTAL_MV for k, v in POSITION_MARKET_VALUE.items()}


@dataclass
class RosterHealthResult:
    overall_score: float
    status: str
    positions: list[PositionHealthResult] = field(default_factory=list)


def compute_roster_health(db: Session, team_id: int) -> RosterHealthResult:
    positions = [compute_position_health(db, team_id, pos) for pos in POSITION_GROUPS]
    overall = sum(p.overall_score * POSITION_WEIGHTS.get(p.position, 0) for p in positions)
    return RosterHealthResult(
        overall_score=round(overall, 1),
        status=score_status(overall),
        positions=positions,
    )
