from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.analytics.contract_decision import evaluate_contract_decision
from app.analytics.player_value import compute_player_value
from app.config import settings
from app.database import get_db
from app.ml.projections import project_player
from app.models import Player, Team
from app.schemas.analytics import CareerProjectionPointOut, PlayerProjectionOut
from app.schemas.contract_decision import (
    ContractDecisionOut,
    DraftOptionOut,
    ExtendOptionOut,
    FreeAgencyOptionOut,
    InternalOptionOut,
)
from app.schemas.player import PlayerDetailOut, PlayerOut, PlayerValueOut

router = APIRouter(prefix="/api/players", tags=["players"])


def _get_player_or_404(db: Session, player_id: int) -> Player:
    player = db.get(Player, player_id)
    if player is None:
        raise HTTPException(status_code=404, detail=f"Player {player_id} not found")
    return player


@router.get("", response_model=list[PlayerOut])
def list_players(
    position: str | None = Query(None),
    team_id: int | None = Query(None),
    min_age: int | None = Query(None),
    max_age: int | None = Query(None),
    search: str | None = Query(None),
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    q = db.query(Player)
    if position:
        q = q.filter(Player.position == position.upper())
    if team_id is not None:
        q = q.filter(Player.team_id == team_id)
    if min_age is not None:
        q = q.filter(Player.age >= min_age)
    if max_age is not None:
        q = q.filter(Player.age <= max_age)
    if search:
        q = q.filter(Player.name.ilike(f"%{search}%"))
    return q.order_by(Player.name).offset(offset).limit(limit).all()


@router.get("/{player_id}", response_model=PlayerDetailOut)
def get_player(player_id: int, db: Session = Depends(get_db)):
    player = _get_player_or_404(db, player_id)
    team = db.get(Team, player.team_id) if player.team_id else None
    out = PlayerDetailOut.model_validate(player)
    out.team_name = team.name if team else None
    out.team_abbreviation = team.abbreviation if team else None
    return out


@router.get("/{player_id}/value", response_model=PlayerValueOut)
def get_player_value(player_id: int, db: Session = Depends(get_db)):
    player = _get_player_or_404(db, player_id)
    seasons = sorted(player.seasons, key=lambda s: s.season)
    result = compute_player_value(player, seasons)
    return PlayerValueOut(
        player_id=player.id, name=player.name, position=player.position,
        value_score=result.score, components=result.components, confidence=result.confidence,
    )


@router.get("/{player_id}/projection", response_model=PlayerProjectionOut)
def get_player_projection(player_id: int, db: Session = Depends(get_db)):
    player = _get_player_or_404(db, player_id)
    seasons = sorted(player.seasons, key=lambda s: s.season)
    latest = seasons[-1] if seasons else None
    # Use the player's actual latest season score (not the blended Player Value
    # Score) as the projection's starting point, so the career chart is continuous.
    current = latest.overall_performance_score if latest else compute_player_value(player, seasons).score
    trend = 0.0
    if len(seasons) >= 2:
        trend = seasons[-1].overall_performance_score - seasons[-2].overall_performance_score

    points, method = project_player(
        position=player.position, age=player.age, experience=player.experience,
        games_played=latest.games_played if latest else 14,
        recent_score=current, trend=trend, n_seasons=len(seasons), years=[1, 2, 3],
    )
    return PlayerProjectionOut(
        player_id=player.id, name=player.name, position=player.position, current_score=current,
        projections=[
            CareerProjectionPointOut(
                year=settings.current_season + p.years_out, years_out=p.years_out,
                projected_score=p.score, confidence=p.confidence,
            )
            for p in points
        ],
        method=method,
        disclaimer="Projection is a data-driven estimate, not a guaranteed outcome.",
    )


@router.get("/{player_id}/contract-analysis", response_model=ContractDecisionOut)
def get_contract_analysis(player_id: int, db: Session = Depends(get_db)):
    _get_player_or_404(db, player_id)
    try:
        result = evaluate_contract_decision(db, player_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    return ContractDecisionOut(
        player_id=result.player_id, player_name=result.player_name, position=result.position,
        recommendation=result.recommendation, reasoning=result.reasoning,
        extend=ExtendOptionOut(**result.extend), draft=DraftOptionOut(**result.draft),
        free_agency=FreeAgencyOptionOut(**result.free_agency), internal=InternalOptionOut(**result.internal),
    )
