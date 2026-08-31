"""Trade simulation: swap players and/or draft picks between two teams and
show the acting team's before/after roster impact.
"""
from __future__ import annotations

from app.analytics.position_analysis import compute_position_health
from app.analytics.roster_health import compute_roster_health
from app.models import DraftPick, Player
from app.schemas.simulation import TradeRequest
from app.simulation._util import hypothetical
from app.simulation.roster_simulator import _impact_dict


def simulate_trade(db, request: TradeRequest) -> dict:
    before_overall = compute_roster_health(db, request.team_id)

    primary_position: str | None = None
    for asset in request.assets_out + request.assets_in:
        if asset.player_id is not None:
            p = db.get(Player, asset.player_id)
            if p is not None:
                primary_position = p.position
                break
    before_position = (
        compute_position_health(db, request.team_id, primary_position) if primary_position else None
    )

    cap_delta_now = 0.0
    cap_delta_total = 0.0
    notes: list[str] = []

    with hypothetical(db):
        for asset in request.assets_out:
            if asset.player_id is not None:
                p = db.get(Player, asset.player_id)
                if p is not None:
                    p.team_id = request.other_team_id
                    for c in p.contracts:
                        cap_delta_now -= c.annual_salary
                        cap_delta_total -= c.annual_salary * max(1, c.end_year - c.start_year)
                    notes.append(f"Traded away {p.name} ({p.position}).")
            if asset.draft_pick_id is not None:
                pick = db.get(DraftPick, asset.draft_pick_id)
                if pick is not None:
                    pick.team_id = request.other_team_id
                    notes.append(f"Traded away a {pick.year} Round {pick.round} pick.")

        for asset in request.assets_in:
            if asset.player_id is not None:
                p = db.get(Player, asset.player_id)
                if p is not None:
                    p.team_id = request.team_id
                    for c in p.contracts:
                        cap_delta_now += c.annual_salary
                        cap_delta_total += c.annual_salary * max(1, c.end_year - c.start_year)
                    notes.append(f"Acquired {p.name} ({p.position}).")
            if asset.draft_pick_id is not None:
                pick = db.get(DraftPick, asset.draft_pick_id)
                if pick is not None:
                    pick.team_id = request.team_id
                    notes.append(f"Acquired a {pick.year} Round {pick.round} pick.")

        db.flush()
        after_overall = compute_roster_health(db, request.team_id)
        after_position = (
            compute_position_health(db, request.team_id, primary_position) if primary_position else None
        )

    return _impact_dict(
        before_overall.overall_score, after_overall.overall_score,
        before_position.overall_score if before_position else before_overall.overall_score,
        after_position.overall_score if after_position else after_overall.overall_score,
        cap_delta_now, cap_delta_total, notes or ["No assets specified."],
    )
