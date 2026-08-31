"""Contract Decision Engine: Extend vs Replace.

For a given player, compares four transparent, rule-based options —
Extend, Replace via Draft, Replace via Free Agency, and Internal
Replacement — and produces an explainable recommendation. This is not a
proprietary evaluation model; every number here is derived from the
player's own data plus simple, stated market-value and aging assumptions.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sqlalchemy.orm import Session

from app.analytics.aging_curves import years_past_peak
from app.analytics.player_value import POSITION_MARKET_VALUE, compute_player_value
from app.analytics.position_analysis import compute_position_health
from app.config import settings
from app.ml.projections import project_player
from app.models import Contract, Player
from app.models.enums import POSITION_LABELS


def _latest_contract(contracts: list[Contract]) -> Contract | None:
    if not contracts:
        return None
    return max(contracts, key=lambda c: c.end_year)


def _risk_label(value: float, low: float, high: float) -> str:
    if value <= low:
        return "LOW"
    if value <= high:
        return "MODERATE"
    return "HIGH"


@dataclass
class ContractDecisionResult:
    player_id: int
    player_name: str
    position: str
    recommendation: str
    reasoning: list[str]
    extend: dict = field(default_factory=dict)
    draft: dict = field(default_factory=dict)
    free_agency: dict = field(default_factory=dict)
    internal: dict = field(default_factory=dict)


def evaluate_contract_decision(db: Session, player_id: int) -> ContractDecisionResult:
    player = db.get(Player, player_id)
    if player is None:
        raise ValueError(f"Player {player_id} not found")

    seasons = sorted(player.seasons, key=lambda s: s.season)
    value = compute_player_value(player, seasons)
    current_score = value.score
    market_mult = POSITION_MARKET_VALUE.get(player.position, 1.0)
    past_peak = years_past_peak(player.age, player.position)

    latest = seasons[-1] if seasons else None
    trend = 0.0
    if len(seasons) >= 2:
        trend = seasons[-1].overall_performance_score - seasons[-2].overall_performance_score
    proj_points, _ = project_player(
        position=player.position, age=player.age, experience=player.experience,
        games_played=latest.games_played if latest else 14,
        recent_score=latest.overall_performance_score if latest else current_score,
        trend=trend, n_seasons=len(seasons), years=[1, 2],
    )
    proj_yr2 = next((p.score for p in proj_points if p.years_out == 2), current_score)
    decline = current_score - proj_yr2

    # --- Option A: Extend ---
    extend_annual_cost = round((900_000 + (current_score / 100) ** 1.8 * 26_000_000) * market_mult / 1.6, 0)
    age_risk_label = _risk_label(past_peak, 1, 3)
    decline_risk_label = _risk_label(decline, 4, 10)
    extend_value_for_cost = proj_yr2 / max(extend_annual_cost / 5_000_000, 1)
    extend_score = float(np.clip(
        0.55 * proj_yr2 + 0.25 * (100 - decline * 4) - (5 if age_risk_label == "HIGH" else 0)
        - (extend_annual_cost / 2_000_000 if market_mult > 1.5 else extend_annual_cost / 3_000_000),
        0, 100,
    ))

    # --- Option B: Replace via Draft ---
    draft_capital = "Round 1-2" if market_mult >= 1.5 else ("Round 2-4" if market_mult >= 1.0 else "Round 4-7")
    expected_rookie_perf = round(float(np.clip(38 + market_mult * 6, 35, 62)), 1)
    rookie_cost = round(700_000 + (5 - min(4, int(market_mult * 2))) * 900_000, 0)
    cost_savings = max(0.0, extend_annual_cost - rookie_cost)
    draft_risk = "HIGH"  # rookies always carry bust risk in this model
    draft_score = float(np.clip(
        0.45 * expected_rookie_perf + 0.35 * (cost_savings / 300_000) - 10, 0, 100
    ))

    # --- Option C: Replace via Free Agency ---
    fa_cost = round(extend_annual_cost * 1.12, 0)
    fa_expected_perf = round(float(np.clip(current_score - 6, 40, 90)), 1)
    market_alternatives = (
        db.query(Player)
        .filter(Player.position == player.position, Player.id != player.id)
        .count()
    )
    # crude proxy for "available on the market": teammates/leaguemates whose
    # contract is expiring, scaled down since we don't model full FA pools.
    fa_pool = max(1, market_alternatives // 8)
    fa_risk = _risk_label(fa_cost / 1_000_000, 8, 20)
    fa_score = float(np.clip(0.5 * fa_expected_perf - fa_cost / 2_500_000 + fa_pool, 0, 100))

    # --- Option D: Internal Replacement ---
    position_health = compute_position_health(db, player.team_id, player.position) if player.team_id else None
    internal_candidate = None
    internal_score_val = None
    if position_health:
        others = [
            s for s in position_health.players_scored
            if s.player.id != player.id and s.player.depth_chart_rank > player.depth_chart_rank
        ]
        others.sort(key=lambda s: s.value_score, reverse=True)
        if others:
            internal_candidate = others[0]
            internal_score_val = internal_candidate.value_score
    readiness = "LOW"
    if internal_score_val is not None:
        readiness = "HIGH" if internal_score_val >= 65 else ("MODERATE" if internal_score_val >= 50 else "LOW")
    internal_score = float(internal_score_val or 20.0)

    options = {"EXTEND": extend_score, "REPLACE_DRAFT": draft_score,
               "REPLACE_FREE_AGENCY": fa_score, "REPLACE_INTERNAL": internal_score}
    best_option = max(options, key=options.get)

    reasoning: list[str] = []
    label = POSITION_LABELS.get(player.position, player.position)

    # Override rules layered on top of the raw option scores, mirroring how
    # a front office actually frames the decision (cut/trade cases first).
    if current_score < 40:
        recommendation = "RELEASE"
        reasoning.append(f"{player.name}'s current value score ({current_score:.0f}/100) is well below a "
                          f"roster-worthy standard at {label}.")
    elif current_score >= 80 and readiness == "HIGH" and best_option != "EXTEND":
        recommendation = "TRADE"
        reasoning.append(f"{player.name} still grades as a strong player ({current_score:.0f}/100), but "
                          f"{internal_candidate.player.name} is ready to start, creating trade value to capture "
                          f"before an expected decline.")
    else:
        recommendation = best_option
        if recommendation == "EXTEND":
            reasoning.append(f"Projected performance in year 2 ({proj_yr2:.0f}) remains strong relative to the "
                              f"estimated extension cost (${extend_annual_cost:,.0f}/yr).")
        elif recommendation == "REPLACE_DRAFT":
            reasoning.append(f"The player's projected performance is expected to decline "
                              f"({decline:.1f} pts by year 2), and the estimated extension cost is high relative "
                              f"to projected future production.")
            reasoning.append(f"A {draft_capital} rookie at {label} offers comparable long-term value at a "
                              f"fraction of the cost (${cost_savings:,.0f}/yr estimated savings).")
        elif recommendation == "REPLACE_FREE_AGENCY":
            reasoning.append(f"The free-agent market at {label} offers a viable alternative near "
                              f"{fa_expected_perf:.0f}/100 without committing to a long-term extension.")
        elif recommendation == "REPLACE_INTERNAL":
            reasoning.append(f"{internal_candidate.player.name} already grades at {internal_score_val:.0f}/100 "
                              f"on the current depth chart, making an external move unnecessary.")

    if past_peak >= 3:
        reasoning.append(f"{player.name} is {past_peak} year(s) past the typical {label} prime, adding age risk "
                          f"to any long-term commitment.")

    return ContractDecisionResult(
        player_id=player.id, player_name=player.name, position=player.position,
        recommendation=recommendation, reasoning=reasoning,
        extend={
            "projected_performance_yr2": round(proj_yr2, 1), "estimated_annual_cost": extend_annual_cost,
            "age_risk": age_risk_label, "decline_risk": decline_risk_label, "score": round(extend_score, 1),
        },
        draft={
            "draft_capital_required": draft_capital, "expected_rookie_performance": expected_rookie_perf,
            "cost_savings": cost_savings, "risk": draft_risk, "score": round(draft_score, 1),
        },
        free_agency={
            "estimated_annual_cost": fa_cost, "expected_performance": fa_expected_perf,
            "market_alternatives": fa_pool, "risk": fa_risk, "score": round(fa_score, 1),
        },
        internal={
            "candidate_name": internal_candidate.player.name if internal_candidate else None,
            "candidate_score": internal_score_val, "readiness": readiness, "score": round(internal_score, 1),
        },
    )
