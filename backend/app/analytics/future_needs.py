"""Future Roster Forecasting and the Organizational Needs Forecast.

Projects each position group's health forward 0-3 seasons under a "no
further roster moves" baseline: players age along their position's curve
(refined by the ML projection model), and any player whose contract expires
before a given future season is assumed to depart in free agency. This is a
transparent, explicitly-stated assumption — not a claim about what a team
will actually do — surfaced in the generated insight text and API responses.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from sqlalchemy.orm import Session

from app.analytics.aging_curves import POSITION_AGE_PROFILE, years_past_peak
from app.analytics.player_value import compute_player_value
from app.analytics.position_analysis import STARTER_SLOTS, compute_position_health, score_status
from app.analytics.roster_health import POSITION_WEIGHTS
from app.config import settings
from app.ml.projections import project_player
from app.models import Contract, Player
from app.models.enums import POSITION_GROUPS, POSITION_LABELS

YEARS_OUT = [0, 1, 2, 3]


@dataclass
class ForecastYear:
    year: int
    years_out: int
    score: float
    status: str
    departed: list[str] = field(default_factory=list)


@dataclass
class PositionForecast:
    position: str
    label: str
    years: list[ForecastYear]
    insight: str


@dataclass
class TeamForecast:
    positions: list[PositionForecast]
    overall_by_year: list[ForecastYear]


def _latest_contract(contracts: list[Contract]) -> Contract | None:
    if not contracts:
        return None
    return max(contracts, key=lambda c: c.end_year)


def _still_rostered(player: Player, season_year: int) -> bool:
    contract = _latest_contract(list(player.contracts))
    if contract is None:
        return True
    if contract.end_year < season_year:
        return False
    profile = POSITION_AGE_PROFILE.get(player.position, POSITION_AGE_PROFILE["ST"])
    projected_age = player.age + (season_year - settings.current_season)
    return projected_age <= profile["max"]


def _project_position(db: Session, team_id: int, position: str) -> PositionForecast:
    label = POSITION_LABELS.get(position, position)
    players = (
        db.query(Player)
        .filter(Player.team_id == team_id, Player.position == position)
        .order_by(Player.depth_chart_rank.asc())
        .all()
    )
    starter_slots = STARTER_SLOTS.get(position, 1)

    # Pre-compute each player's multi-year projection once.
    player_projections: dict[int, dict[int, float]] = {}
    for p in players:
        seasons = sorted(p.seasons, key=lambda s: s.season)
        current = compute_player_value(p, seasons).score
        if seasons:
            latest = seasons[-1]
            trend = 0.0
            if len(seasons) >= 2:
                trend = latest.overall_performance_score - seasons[-2].overall_performance_score
            points, _ = project_player(
                position=position, age=p.age, experience=p.experience,
                games_played=latest.games_played, recent_score=latest.overall_performance_score,
                trend=trend, n_seasons=len(seasons), years=[1, 2, 3],
            )
        else:
            points, _ = project_player(
                position=position, age=p.age, experience=p.experience,
                games_played=14, recent_score=current, trend=0.0, n_seasons=0, years=[1, 2, 3],
            )
        year_scores = {0: current}
        for pt in points:
            year_scores[pt.years_out] = pt.score
        player_projections[p.id] = year_scores

    years: list[ForecastYear] = []
    all_departed: set[str] = set()
    for yo in YEARS_OUT:
        season_year = settings.current_season + yo
        active = [p for p in players if _still_rostered(p, season_year)]
        departed_now = [p.name for p in players if p not in active]
        for name in departed_now:
            all_departed.add(name)

        if not active:
            years.append(ForecastYear(year=season_year, years_out=yo, score=0.0, status="CRITICAL",
                                       departed=sorted(all_departed)))
            continue

        active_sorted = sorted(active, key=lambda p: p.depth_chart_rank)
        scored = [(p, player_projections[p.id].get(yo, player_projections[p.id][0])) for p in active_sorted]
        starters = scored[:starter_slots]
        depth = scored[starter_slots:]

        starter_strength = float(np.mean([s for _, s in starters])) if starters else 0.0
        depth_score = float(np.mean([s for _, s in depth])) if depth else 25.0
        if depth:
            depth_score *= float(np.clip(len(depth) / max(1, starter_slots), 0.4, 1.0))

        avg_past_peak = float(np.mean([
            years_past_peak(p.age + yo, position) for p, _ in starters
        ])) if starters else 0.0
        age_risk = float(np.clip(100 - avg_past_peak * 9, 20, 100))

        roster_count_factor = float(np.clip(len(active) / max(1, starter_slots * 2), 0.3, 1.0)) * 100

        overall = float(np.clip(
            0.45 * starter_strength + 0.25 * depth_score + 0.20 * age_risk + 0.10 * roster_count_factor,
            0, 100,
        ))
        years.append(ForecastYear(
            year=season_year, years_out=yo, score=round(overall, 1),
            status=score_status(overall), departed=sorted(all_departed),
        ))

    start_score, end_score = years[0].score, years[-1].score
    delta = end_score - start_score
    if delta <= -15:
        trend_text = f"projects to decline sharply, from {start_score:.0f} to {end_score:.0f} over three seasons"
    elif delta <= -6:
        trend_text = f"projects to weaken, from {start_score:.0f} to {end_score:.0f} over three seasons"
    elif delta >= 8:
        trend_text = f"projects to strengthen, from {start_score:.0f} to {end_score:.0f} over three seasons"
    else:
        trend_text = f"projects to stay roughly steady, around {start_score:.0f}-{end_score:.0f}"

    reasons = []
    if all_departed:
        reasons.append(f"{len(all_departed)} player(s) are projected to leave via free agency/retirement "
                        f"as contracts expire ({', '.join(sorted(all_departed)[:3])}{'…' if len(all_departed) > 3 else ''})")
    worsening_year = next((y for y in years if y.status in {"CONCERN", "CRITICAL"}), None)
    if worsening_year and worsening_year.years_out > 0:
        reasons.append(f"becomes a {worsening_year.status.lower()} by {worsening_year.year} on the current trajectory")

    insight = f"{label} {trend_text}" + (f"; {'; '.join(reasons)}." if reasons else ".")

    return PositionForecast(position=position, label=label, years=years, insight=insight)


def project_team_forecast(db: Session, team_id: int) -> TeamForecast:
    positions = [_project_position(db, team_id, pos) for pos in POSITION_GROUPS]

    overall_by_year: list[ForecastYear] = []
    for yo in YEARS_OUT:
        year_entries = {pf.position: next(y for y in pf.years if y.years_out == yo) for pf in positions}
        score = sum(year_entries[pos].score * POSITION_WEIGHTS.get(pos, 0) for pos in POSITION_GROUPS)
        overall_by_year.append(ForecastYear(
            year=settings.current_season + yo, years_out=yo, score=round(score, 1), status=score_status(score),
        ))

    return TeamForecast(positions=positions, overall_by_year=overall_by_year)


@dataclass
class OrganizationalNeed:
    rank: int
    position: str
    label: str
    severity: str
    critical_by_year: int
    reasons: list[str]
    confidence: str


def organizational_needs(db: Session, team_id: int, forecast: TeamForecast | None = None) -> list[OrganizationalNeed]:
    forecast = forecast or project_team_forecast(db, team_id)
    candidates: list[tuple[float, OrganizationalNeed]] = []

    for pf in forecast.positions:
        start = pf.years[0]
        worst = min(pf.years, key=lambda y: y.score)
        decline = start.score - worst.score

        if worst.status == "CRITICAL":
            severity = "CRITICAL"
        elif worst.status == "CONCERN":
            severity = "MAJOR"
        elif decline >= 10:
            severity = "MODERATE"
        else:
            continue  # not a forward-looking need

        critical_year = next((y.year for y in pf.years if y.status in {"CONCERN", "CRITICAL"}), worst.year)

        reasons: list[str] = []
        health = compute_position_health(db, team_id, pf.position)
        aging_starters = [
            s for s in health.players_scored
            if s.is_starter and years_past_peak(s.player.age, pf.position) >= 2
        ]
        if aging_starters:
            reasons.append(
                f"{len(aging_starters)} starter(s) age {min(s.player.age for s in aging_starters)}+ "
                f"are past the positional prime"
            )
        if pf.years[-1].departed:
            reasons.append(f"{len(pf.years[-1].departed)} contract(s) are set to expire, thinning the room")
        if health.depth < 55:
            reasons.append("current depth behind the starters is below a typical bench standard")
        if not reasons:
            reasons.append("projected performance decline outweighs the current depth chart's ability to compensate")

        confidence = "HIGH" if decline >= 20 else ("MODERATE" if decline >= 10 else "LOW")

        need = OrganizationalNeed(
            rank=0, position=pf.position, label=pf.label, severity=severity,
            critical_by_year=critical_year, reasons=reasons, confidence=confidence,
        )
        urgency_score = decline + (30 if severity == "CRITICAL" else 15 if severity == "MAJOR" else 0)
        candidates.append((urgency_score, need))

    candidates.sort(key=lambda t: t[0], reverse=True)
    result = []
    for i, (_, need) in enumerate(candidates[:8], start=1):
        need.rank = i
        result.append(need)
    return result
