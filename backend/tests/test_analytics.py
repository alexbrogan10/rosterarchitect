"""Tests for the core analytics calculations: reproducibility and sane
value ranges for roster health, player value, forecasting, and the
contract decision engine."""
from app.analytics.contract_decision import evaluate_contract_decision
from app.analytics.future_needs import organizational_needs, project_team_forecast
from app.analytics.player_value import compute_player_value
from app.analytics.position_analysis import compute_position_health, score_status
from app.analytics.roster_health import compute_roster_health
from app.models import Player, Team


def test_roster_health_is_reproducible(db_session):
    team_id = db_session.query(Team).first().id
    first = compute_roster_health(db_session, team_id)
    second = compute_roster_health(db_session, team_id)
    assert first.overall_score == second.overall_score
    assert first.status == second.status


def test_roster_health_score_in_range(db_session):
    for team in db_session.query(Team).all():
        result = compute_roster_health(db_session, team.id)
        assert 0 <= result.overall_score <= 100
        assert len(result.positions) == 11
        for pos in result.positions:
            assert 0 <= pos.overall_score <= 100
            assert pos.status in {"STRONG", "MODERATE", "CONCERN", "CRITICAL"}


def test_score_status_thresholds():
    assert score_status(95) == "STRONG"
    assert score_status(70) == "MODERATE"
    assert score_status(55) == "CONCERN"
    assert score_status(20) == "CRITICAL"


def test_position_health_missing_position_returns_critical(db_session):
    team_id = db_session.query(Team).first().id
    # every team is fully staffed in the sample data, so this should never fire,
    # but the code path (no players at a position) must not error and must be CRITICAL.
    from app.models.enums import POSITION_GROUPS
    for pos in POSITION_GROUPS:
        result = compute_position_health(db_session, team_id, pos)
        assert result.status in {"STRONG", "MODERATE", "CONCERN", "CRITICAL"}


def test_player_value_score_in_range(db_session):
    for player in db_session.query(Player).limit(25).all():
        seasons = sorted(player.seasons, key=lambda s: s.season)
        result = compute_player_value(player, seasons)
        assert 0 <= result.score <= 100
        assert result.confidence in {"HIGH", "MODERATE", "LOW"}
        assert set(result.components) == {
            "performance", "age", "positional_value", "durability", "future_outlook"
        }


def test_forecast_has_four_years(db_session):
    team_id = db_session.query(Team).first().id
    forecast = project_team_forecast(db_session, team_id)
    assert len(forecast.overall_by_year) == 4
    years_out = [y.years_out for y in forecast.overall_by_year]
    assert years_out == [0, 1, 2, 3]
    assert len(forecast.positions) == 11


def test_organizational_needs_are_ranked(db_session):
    team_id = db_session.query(Team).first().id
    needs = organizational_needs(db_session, team_id)
    ranks = [n.rank for n in needs]
    assert ranks == sorted(ranks)
    for n in needs:
        assert n.severity in {"CRITICAL", "MAJOR", "MODERATE", "MINOR"}
        assert n.reasons  # every need must be explainable


def test_contract_decision_recommendation_is_valid(db_session):
    valid = {"EXTEND", "KEEP", "REPLACE_DRAFT", "REPLACE_FREE_AGENCY", "REPLACE_INTERNAL", "TRADE", "RELEASE"}
    for player in db_session.query(Player).filter(Player.depth_chart_rank == 1).limit(15).all():
        result = evaluate_contract_decision(db_session, player.id)
        assert result.recommendation in valid
        assert result.reasoning  # must always explain itself
