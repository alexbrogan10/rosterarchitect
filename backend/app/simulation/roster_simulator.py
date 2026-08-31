"""Free-agent signing and draft-pick simulation.

Both simulate adding a new player to a team's in-memory roster (never
committed) and re-score the roster to show the projected impact.
"""
from __future__ import annotations

from app.analytics.position_analysis import compute_position_health
from app.analytics.roster_health import compute_roster_health
from app.config import settings
from app.models import Contract, DraftPick, Player, PlayerSeason
from app.schemas.simulation import DraftRequest, SignRequest
from app.simulation._util import hypothetical


def simulate_sign(db, request: SignRequest) -> dict:
    before_overall = compute_roster_health(db, request.team_id)
    before_position = compute_position_health(db, request.team_id, request.position)

    with hypothetical(db):
        player = Player(
            name=request.prospect_name, position=request.position, age=request.age,
            experience=max(0, request.age - 22), team_id=request.team_id, status="ACTIVE",
            depth_chart_rank=1 if request.projected_score >= before_position.starter_strength else 99,
        )
        db.add(player)
        db.flush()
        db.add(PlayerSeason(
            player_id=player.id, season=settings.current_season, games_played=17,
            performance_metrics={}, overall_performance_score=request.projected_score,
        ))
        end_year = settings.current_season + request.contract_years
        db.add(Contract(
            player_id=player.id, start_year=settings.current_season, end_year=end_year,
            annual_salary=request.annual_salary, guaranteed_money=request.guaranteed_money,
            contract_status="ACTIVE" if end_year > settings.current_season + 1 else "EXPIRING",
        ))
        db.flush()

        after_overall = compute_roster_health(db, request.team_id)
        after_position = compute_position_health(db, request.team_id, request.position)

    notes = [
        f"Signed {request.prospect_name} ({request.position}) projected at {request.projected_score:.0f}/100.",
        f"{request.contract_years}-year deal worth ${request.annual_salary:,.0f}/yr "
        f"(${request.guaranteed_money:,.0f} guaranteed).",
    ]
    return _impact_dict(before_overall.overall_score, after_overall.overall_score,
                         before_position.overall_score, after_position.overall_score,
                         request.annual_salary, request.annual_salary * request.contract_years, notes)


def simulate_draft(db, request: DraftRequest) -> dict:
    before_overall = compute_roster_health(db, request.team_id)
    before_position = compute_position_health(db, request.team_id, request.prospect_position)

    rookie_perf = max(20.0, min(70.0, request.prospect_grade * 0.75))
    rookie_salary = round(700_000 + max(0, 5 - request.round) * 900_000, 0)

    with hypothetical(db):
        player = Player(
            name=request.prospect_name, position=request.prospect_position, age=22, experience=0,
            team_id=request.team_id, status="ACTIVE", draft_year=settings.current_season,
            draft_round=request.round, depth_chart_rank=50,
        )
        db.add(player)
        db.flush()
        db.add(PlayerSeason(
            player_id=player.id, season=settings.current_season, games_played=17,
            performance_metrics={}, overall_performance_score=rookie_perf,
        ))
        db.add(Contract(
            player_id=player.id, start_year=settings.current_season,
            end_year=settings.current_season + (4 if request.round <= 3 else 3),
            annual_salary=rookie_salary, guaranteed_money=rookie_salary * 1.5,
            contract_status="ROOKIE_DEAL",
        ))
        if request.draft_pick_id is not None:
            pick = db.get(DraftPick, request.draft_pick_id)
            if pick is not None:
                pick.used = True
                pick.prospect_name = request.prospect_name
                pick.prospect_position = request.prospect_position
        db.flush()

        after_overall = compute_roster_health(db, request.team_id)
        after_position = compute_position_health(db, request.team_id, request.prospect_position)

    notes = [
        f"Drafted {request.prospect_name} ({request.prospect_position}), Round {request.round}, "
        f"grade {request.prospect_grade:.0f}/100.",
        f"Estimated rookie-year performance: {rookie_perf:.0f}/100 on a rookie-scale contract "
        f"(${rookie_salary:,.0f}/yr).",
    ]
    return _impact_dict(before_overall.overall_score, after_overall.overall_score,
                         before_position.overall_score, after_position.overall_score,
                         rookie_salary, rookie_salary * (4 if request.round <= 3 else 3), notes)


def _impact_dict(before_o, after_o, before_p, after_p, cap_now, cap_total, notes) -> dict:
    return {
        "before_roster_score": round(before_o, 1),
        "after_roster_score": round(after_o, 1),
        "delta": round(after_o - before_o, 1),
        "position_before": round(before_p, 1),
        "position_after": round(after_p, 1),
        "cap_impact_current_year": round(cap_now, 0),
        "cap_impact_total": round(cap_total, 0),
        "notes": notes,
    }
