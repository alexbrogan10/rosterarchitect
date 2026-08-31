"""Contract extension simulation: what happens to the position group's
health and cap picture if a player is signed to a new extension now.
"""
from __future__ import annotations

from app.analytics.position_analysis import compute_position_health
from app.analytics.roster_health import compute_roster_health
from app.config import settings
from app.models import Contract, Player
from app.schemas.simulation import ExtendRequest
from app.simulation._util import hypothetical
from app.simulation.roster_simulator import _impact_dict


def simulate_extend(db, request: ExtendRequest) -> dict:
    player = db.get(Player, request.player_id)
    if player is None:
        raise ValueError(f"Player {request.player_id} not found")

    before_overall = compute_roster_health(db, player.team_id)
    before_position = compute_position_health(db, player.team_id, player.position)

    with hypothetical(db):
        end_year = settings.current_season + request.contract_years
        db.add(Contract(
            player_id=player.id, start_year=settings.current_season, end_year=end_year,
            annual_salary=request.annual_salary, guaranteed_money=request.guaranteed_money,
            contract_status="ACTIVE" if end_year > settings.current_season + 1 else "EXPIRING",
        ))
        db.flush()

        after_overall = compute_roster_health(db, player.team_id)
        after_position = compute_position_health(db, player.team_id, player.position)

    notes = [
        f"Extended {player.name} through {end_year}: ${request.annual_salary:,.0f}/yr "
        f"(${request.guaranteed_money:,.0f} guaranteed).",
    ]
    return _impact_dict(
        before_overall.overall_score, after_overall.overall_score,
        before_position.overall_score, after_position.overall_score,
        request.annual_salary, request.annual_salary * request.contract_years, notes,
    )
