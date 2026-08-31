"""Scenario Comparison: side-by-side evaluation of roster-building strategies
(e.g. Extend vs Draft vs Free Agency) for a given player/need.
"""
from __future__ import annotations

import numpy as np

from app.analytics.contract_decision import evaluate_contract_decision
from app.schemas.simulation import ScenarioCompareRequest, ScenarioResultOut

_RISK_LABEL_TO_NUM = {"LOW": 25.0, "MODERATE": 50.0, "HIGH": 78.0}

# The annual cost ($) at which cost efficiency has decayed to half its
# performance-only value — calibrated so a rookie/internal-scale deal
# (~$1-4M) reads as highly cost-efficient and a top-market veteran deal
# (~$25M+) reads as capital-intensive, without either saturating to 0/100.
_COST_EFFICIENCY_REFERENCE = 8_000_000.0


def _autofill_from_contract_decision(db, scenario) -> dict:
    """If a scenario references a player and an option type but omits
    numeric fields, pull them from the Contract Decision engine so the two
    features stay consistent."""
    if scenario.player_id is None:
        return {}
    decision = evaluate_contract_decision(db, scenario.player_id)
    mapping = {
        "EXTEND": decision.extend, "DRAFT": decision.draft,
        "FREE_AGENCY": decision.free_agency, "INTERNAL": decision.internal,
    }
    option = mapping.get(scenario.action)
    if not option:
        return {}
    if scenario.action == "EXTEND":
        return {
            "cost": option["estimated_annual_cost"],
            "perf_now": decision_current_score(db, scenario.player_id),
            "perf_yr3": option["projected_performance_yr2"],
            "risk": _RISK_LABEL_TO_NUM.get(option["decline_risk"], 50.0),
        }
    if scenario.action == "DRAFT":
        # `cost_savings` is relative to the extend cost, not a dollar cost itself —
        # back out the rookie contract's actual annual cost from it.
        rookie_cost = max(500_000, decision.extend["estimated_annual_cost"] - option["cost_savings"])
        return {
            "cost": rookie_cost, "perf_now": option["expected_rookie_performance"] * 0.7,
            "perf_yr3": option["expected_rookie_performance"],
            "risk": _RISK_LABEL_TO_NUM.get(option["risk"], 65.0),
        }
    if scenario.action == "FREE_AGENCY":
        return {
            "cost": option["estimated_annual_cost"], "perf_now": option["expected_performance"],
            "perf_yr3": option["expected_performance"] * 0.9,
            "risk": _RISK_LABEL_TO_NUM.get(option["risk"], 50.0),
        }
    if scenario.action == "INTERNAL":
        return {
            "cost": 1_500_000, "perf_now": option["candidate_score"] or 40.0,
            "perf_yr3": (option["candidate_score"] or 40.0) + 5,
            "risk": _RISK_LABEL_TO_NUM.get(option["readiness"], 50.0) if option["readiness"] != "HIGH" else 30.0,
        }
    return {}


def decision_current_score(db, player_id: int) -> float:
    from app.analytics.player_value import compute_player_value
    from app.models import Player
    player = db.get(Player, player_id)
    seasons = sorted(player.seasons, key=lambda s: s.season)
    return compute_player_value(player, seasons).score


def compare_scenarios(db, request: ScenarioCompareRequest) -> dict:
    results: list[ScenarioResultOut] = []
    for scenario in request.scenarios:
        autofill = _autofill_from_contract_decision(db, scenario)
        cost = scenario.projected_cost or autofill.get("cost", 0.0)
        perf_now = scenario.projected_performance_now or autofill.get("perf_now", 0.0)
        perf_yr3 = scenario.projected_performance_yr3 or autofill.get("perf_yr3", 0.0)
        risk = scenario.risk if scenario.risk != 50.0 else autofill.get("risk", scenario.risk)

        cost_factor = _COST_EFFICIENCY_REFERENCE / (max(cost, 0) + _COST_EFFICIENCY_REFERENCE)
        cost_efficiency = float(np.clip(perf_yr3 * cost_factor, 0, 100))
        overall_value = float(np.clip(
            0.30 * perf_now + 0.30 * perf_yr3 + 0.25 * cost_efficiency + 0.15 * (100 - risk), 0, 100
        ))

        results.append(ScenarioResultOut(
            name=scenario.name, action=scenario.action,
            current_performance=round(perf_now, 1), projection_yr3=round(perf_yr3, 1),
            cost_efficiency=round(cost_efficiency, 1), risk=round(risk, 1),
            overall_value=round(overall_value, 1),
        ))

    best = max(results, key=lambda r: r.overall_value) if results else None
    reasoning = []
    if best:
        reasoning.append(f"'{best.name}' scores highest on overall long-term value ({best.overall_value:.0f}/100), "
                          f"balancing 3-year projection, cost efficiency, and risk.")
        for r in results:
            if r.name != best.name:
                reasoning.append(f"'{r.name}' trails by {best.overall_value - r.overall_value:.0f} points, "
                                  f"primarily on {'cost efficiency' if r.cost_efficiency < best.cost_efficiency else 'projected performance'}.")

    return {"results": results, "recommended": best.name if best else "", "reasoning": reasoning}
