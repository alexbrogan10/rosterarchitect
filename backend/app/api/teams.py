from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analytics.alerts import generate_alerts
from app.analytics.future_needs import organizational_needs, project_team_forecast
from app.analytics.position_analysis import compute_position_health
from app.analytics.roster_health import compute_roster_health
from app.config import settings
from app.database import get_db
from app.models import DraftPick, Player, Team
from app.models.enums import POSITION_GROUPS
from app.schemas.analytics import (
    AlertOut,
    ForecastYearOut,
    OrganizationalNeedOut,
    PositionAnalysisOut,
    PositionForecastOut,
    PositionScoreOut,
    RosterHealthOut,
    TeamForecastOut,
)
from app.schemas.player import PlayerOut
from app.schemas.team import TeamOut

router = APIRouter(prefix="/api/teams", tags=["teams"])


def _get_team_or_404(db: Session, team_id: int) -> Team:
    team = db.get(Team, team_id)
    if team is None:
        raise HTTPException(status_code=404, detail=f"Team {team_id} not found")
    return team


@router.get("", response_model=list[TeamOut])
def list_teams(db: Session = Depends(get_db)):
    return db.query(Team).order_by(Team.name).all()


@router.get("/{team_id}", response_model=TeamOut)
def get_team(team_id: int, db: Session = Depends(get_db)):
    return _get_team_or_404(db, team_id)


@router.get("/{team_id}/roster", response_model=list[PlayerOut])
def get_roster(
    team_id: int,
    position: str | None = Query(None),
    min_age: int | None = Query(None),
    max_age: int | None = Query(None),
    search: str | None = Query(None),
    db: Session = Depends(get_db),
):
    _get_team_or_404(db, team_id)
    q = db.query(Player).filter(Player.team_id == team_id)
    if position:
        q = q.filter(Player.position == position.upper())
    if min_age is not None:
        q = q.filter(Player.age >= min_age)
    if max_age is not None:
        q = q.filter(Player.age <= max_age)
    if search:
        q = q.filter(Player.name.ilike(f"%{search}%"))
    return q.order_by(Player.position, Player.depth_chart_rank).all()


@router.get("/{team_id}/health", response_model=RosterHealthOut)
def get_health(team_id: int, db: Session = Depends(get_db)):
    _get_team_or_404(db, team_id)
    result = compute_roster_health(db, team_id)
    return RosterHealthOut(
        team_id=team_id,
        season=settings.current_season,
        overall_score=result.overall_score,
        status=result.status,
        position_scores=[
            PositionScoreOut(position=p.position, label=p.label, score=p.overall_score, status=p.status)
            for p in result.positions
        ],
    )


@router.get("/{team_id}/position/{position}", response_model=PositionAnalysisOut)
def get_position_analysis(team_id: int, position: str, db: Session = Depends(get_db)):
    _get_team_or_404(db, team_id)
    position = position.upper()
    if position not in POSITION_GROUPS:
        raise HTTPException(status_code=400, detail=f"Invalid position '{position}'")
    result = compute_position_health(db, team_id, position)
    return PositionAnalysisOut(
        position=result.position, label=result.label,
        starter_strength=result.starter_strength, depth=result.depth,
        age_risk=result.age_risk, contract_risk=result.contract_risk,
        future_stability=result.future_stability, overall_score=result.overall_score,
        status=result.status, explanation=result.explanation,
    )


@router.get("/{team_id}/forecast", response_model=TeamForecastOut)
def get_forecast(team_id: int, db: Session = Depends(get_db)):
    _get_team_or_404(db, team_id)
    forecast = project_team_forecast(db, team_id)
    return TeamForecastOut(
        team_id=team_id,
        base_season=settings.current_season,
        positions=[
            PositionForecastOut(
                position=pf.position, label=pf.label, insight=pf.insight,
                years=[ForecastYearOut(year=y.year, years_out=y.years_out, score=y.score, status=y.status)
                       for y in pf.years],
            )
            for pf in forecast.positions
        ],
        overall_by_year=[
            ForecastYearOut(year=y.year, years_out=y.years_out, score=y.score, status=y.status)
            for y in forecast.overall_by_year
        ],
    )


@router.get("/{team_id}/needs", response_model=list[OrganizationalNeedOut])
def get_needs(team_id: int, db: Session = Depends(get_db)):
    _get_team_or_404(db, team_id)
    needs = organizational_needs(db, team_id)
    return [
        OrganizationalNeedOut(
            rank=n.rank, position=n.position, label=n.label, severity=n.severity,
            critical_by_year=n.critical_by_year, reasons=n.reasons, confidence=n.confidence,
        )
        for n in needs
    ]


@router.get("/{team_id}/alerts", response_model=list[AlertOut])
def get_alerts(team_id: int, db: Session = Depends(get_db)):
    _get_team_or_404(db, team_id)
    alerts = generate_alerts(db, team_id)
    return [
        AlertOut(id=a.id, level=a.level, icon=a.icon, title=a.title, message=a.message, position=a.position)
        for a in alerts
    ]


@router.get("/{team_id}/draft-picks")
def get_draft_picks(team_id: int, year: int | None = None, db: Session = Depends(get_db)):
    _get_team_or_404(db, team_id)
    q = db.query(DraftPick).filter(DraftPick.team_id == team_id, DraftPick.used.is_(False))
    if year:
        q = q.filter(DraftPick.year == year)
    picks = q.order_by(DraftPick.year, DraftPick.round).all()
    return [
        {"id": p.id, "year": p.year, "round": p.round, "pick_number": p.pick_number}
        for p in picks
    ]
