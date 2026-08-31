"""Per-position-group health evaluation for a team's roster.

For each position group this computes five component scores — Starter
Strength, Depth, Age Risk, Contract Risk, and Future Stability — and rolls
them into an Overall Position Health Score with a plain-language
explanation of the drivers, per Roster Architect's explainability principle.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sqlalchemy.orm import Session

from app.analytics.aging_curves import POSITION_AGE_PROFILE, years_past_peak
from app.analytics.player_value import compute_player_value
from app.config import settings
from app.models import Contract, Player
from app.models.enums import POSITION_LABELS

# How many players in a position group are considered "starters" for
# health-scoring purposes (the rest count toward Depth).
STARTER_SLOTS: dict[str, int] = {
    "QB": 1, "RB": 1, "WR": 3, "TE": 1, "OL": 5,
    "DL": 3, "EDGE": 2, "LB": 3, "CB": 2, "S": 2, "ST": 3,
}

STATUS_THRESHOLDS = [(82, "STRONG"), (68, "MODERATE"), (50, "CONCERN"), (0, "CRITICAL")]


def score_status(score: float) -> str:
    for threshold, label in STATUS_THRESHOLDS:
        if score >= threshold:
            return label
    return "CRITICAL"


@dataclass
class PlayerScored:
    player: Player
    value_score: float
    is_starter: bool


@dataclass
class PositionHealthResult:
    position: str
    label: str
    starter_strength: float
    depth: float
    age_risk: float
    contract_risk: float
    future_stability: float
    overall_score: float
    status: str
    explanation: list[str] = field(default_factory=list)
    players_scored: list[PlayerScored] = field(default_factory=list)


def _latest_contract(contracts: list[Contract]) -> Contract | None:
    if not contracts:
        return None
    return max(contracts, key=lambda c: c.end_year)


def compute_position_health(db: Session, team_id: int, position: str) -> PositionHealthResult:
    label = POSITION_LABELS.get(position, position)
    players = (
        db.query(Player)
        .filter(Player.team_id == team_id, Player.position == position)
        .order_by(Player.depth_chart_rank.asc())
        .all()
    )

    if not players:
        return PositionHealthResult(
            position=position, label=label, starter_strength=0, depth=0,
            age_risk=0, contract_risk=0, future_stability=0, overall_score=0,
            status="CRITICAL", explanation=[f"No {label} players currently on the roster."],
        )

    starter_slots = STARTER_SLOTS.get(position, 1)
    scored: list[PlayerScored] = []
    for i, p in enumerate(players):
        seasons = sorted(p.seasons, key=lambda s: s.season)
        value = compute_player_value(p, seasons)
        scored.append(PlayerScored(player=p, value_score=value.score, is_starter=i < starter_slots))

    starters = [s for s in scored if s.is_starter]
    depth_players = [s for s in scored if not s.is_starter]

    starter_strength = float(np.mean([s.value_score for s in starters])) if starters else 0.0
    if depth_players:
        depth = float(np.mean([s.value_score for s in depth_players]))
        # Penalize thin depth (fewer bodies than a typical bench for this group).
        expected_depth_count = max(1, starter_slots)
        depth *= float(np.clip(len(depth_players) / expected_depth_count, 0.4, 1.0))
    else:
        depth = 25.0  # no depth at all behind the starters

    # --- Age risk ---
    profile = POSITION_AGE_PROFILE.get(position, POSITION_AGE_PROFILE["ST"])
    starter_ages_past_peak = [years_past_peak(s.player.age, position) for s in starters]
    avg_past_peak = float(np.mean(starter_ages_past_peak)) if starter_ages_past_peak else 0.0
    age_risk = float(np.clip(100 - avg_past_peak * 9, 20, 100))
    aging_starters = [s for s in starters if years_past_peak(s.player.age, position) >= 3]

    # --- Contract risk ---
    expiring_starters = []
    for s in starters:
        contract = _latest_contract(list(s.player.contracts))
        if contract and contract.contract_status in {"EXPIRING", "FRANCHISE_TAG"}:
            expiring_starters.append(s)
        elif contract and contract.end_year <= settings.current_season:
            expiring_starters.append(s)
    pct_expiring = len(expiring_starters) / len(starters) if starters else 0
    contract_risk = float(np.clip(100 - pct_expiring * 100, 10, 100))

    # --- Future stability: blends depth quality, age, and contract runway,
    # plus a bonus for having young (pre-peak) depth able to step in.
    young_depth = [s for s in depth_players if s.player.age <= profile["peak"] - 1]
    young_depth_bonus = min(10, len(young_depth) * 3)
    future_stability = float(np.clip(
        0.40 * depth + 0.30 * age_risk + 0.30 * contract_risk + young_depth_bonus, 0, 100
    ))

    overall = float(np.clip(
        0.35 * starter_strength + 0.20 * depth + 0.15 * age_risk
        + 0.15 * contract_risk + 0.15 * future_stability,
        0, 100,
    ))
    status = score_status(overall)

    explanation: list[str] = []
    explanation.append(
        f"{len(starters)} starter(s) averaging a {starter_strength:.0f} value score; "
        f"{len(depth_players)} depth player(s) behind them."
    )
    if aging_starters:
        names = ", ".join(f"{s.player.name} ({s.player.age})" for s in aging_starters[:3])
        explanation.append(f"{len(aging_starters)} starter(s) are past the typical {label} prime: {names}.")
    if expiring_starters:
        names = ", ".join(s.player.name for s in expiring_starters[:3])
        explanation.append(f"{len(expiring_starters)} starter contract(s) expiring soon: {names}.")
    if not depth_players:
        explanation.append(f"No proven depth behind the starting {label.lower()}(s) — a single injury is a major risk.")
    elif len(depth_players) < starter_slots:
        explanation.append(f"Depth is thin relative to a typical {starter_slots}-player rotation.")
    if young_depth:
        explanation.append(f"{len(young_depth)} young depth piece(s) provide developmental upside.")

    return PositionHealthResult(
        position=position, label=label,
        starter_strength=round(starter_strength, 1), depth=round(depth, 1),
        age_risk=round(age_risk, 1), contract_risk=round(contract_risk, 1),
        future_stability=round(future_stability, 1), overall_score=round(overall, 1),
        status=status, explanation=explanation, players_scored=scored,
    )
