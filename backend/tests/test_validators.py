"""Tests for the CSV ingestion validators: missing values, duplicates,
bad types, and invalid position codes must all be handled, not crash."""
import pandas as pd

from app.ingestion.validators import clean_contracts, clean_draft_picks, clean_player_stats, clean_players, clean_teams


def test_clean_teams_drops_duplicate_abbreviation():
    df = pd.DataFrame([
        {"id": 1, "name": "Team A", "abbreviation": "AAA", "conference": "East", "division": "North", "cap_space": 1},
        {"id": 2, "name": "Team A Dup", "abbreviation": "AAA", "conference": "East", "division": "North", "cap_space": 1},
    ])
    cleaned, report = clean_teams(df)
    assert len(cleaned) == 1
    assert report.rows_in == 2 and report.rows_out == 1


def test_clean_players_drops_invalid_position_and_missing_fields():
    df = pd.DataFrame([
        {"id": 1, "name": "Valid Player", "position": "QB", "age": 25, "experience": 3, "team_id": 1,
         "status": "ACTIVE", "depth_chart_rank": 1},
        {"id": 2, "name": "Bad Position", "position": "KICKER_RETURNER", "age": 25, "experience": 3, "team_id": 1,
         "status": "ACTIVE", "depth_chart_rank": 1},
        {"id": 3, "name": None, "position": "QB", "age": 25, "experience": 3, "team_id": 1,
         "status": "ACTIVE", "depth_chart_rank": 1},
    ])
    cleaned, report = clean_players(df, valid_team_ids={1})
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["name"] == "Valid Player"
    assert any("invalid position" in i for i in report.issues)


def test_clean_players_nulls_unknown_team():
    df = pd.DataFrame([
        {"id": 1, "name": "Orphan", "position": "WR", "age": 24, "experience": 2, "team_id": 999,
         "status": "ACTIVE", "depth_chart_rank": 1},
    ])
    cleaned, _ = clean_players(df, valid_team_ids={1, 2})
    assert pd.isna(cleaned.iloc[0]["team_id"])


def test_clean_players_deduplicates():
    row = {"id": 1, "name": "Dup Player", "position": "RB", "age": 24, "experience": 2, "team_id": 1,
           "status": "ACTIVE", "depth_chart_rank": 1}
    df = pd.DataFrame([row, {**row, "id": 2}])
    cleaned, _ = clean_players(df, valid_team_ids={1})
    assert len(cleaned) == 1


def test_clean_player_stats_drops_orphaned_and_clips_games():
    df = pd.DataFrame([
        {"player_id": 1, "season": 2025, "games_played": 25, "performance_metrics": "{}",
         "overall_performance_score": 500},
        {"player_id": 999, "season": 2025, "games_played": 10, "performance_metrics": "{}",
         "overall_performance_score": 50},
    ])
    cleaned, report = clean_player_stats(df, valid_player_ids={1})
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["games_played"] == 17  # clipped to a valid season max
    assert cleaned.iloc[0]["overall_performance_score"] == 100  # clipped to 0-100


def test_clean_contracts_resets_invalid_status_and_drops_bad_years():
    df = pd.DataFrame([
        {"player_id": 1, "start_year": 2026, "end_year": 2028, "annual_salary": 1_000_000,
         "guaranteed_money": 500_000, "contract_status": "NOT_REAL"},
        {"player_id": 1, "start_year": 2028, "end_year": 2026, "annual_salary": 1_000_000,
         "guaranteed_money": 0, "contract_status": "ACTIVE"},
    ])
    cleaned, report = clean_contracts(df, valid_player_ids={1})
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["contract_status"] == "ACTIVE"


def test_clean_draft_picks_clips_round_and_filters_team():
    df = pd.DataFrame([
        {"team_id": 1, "year": 2027, "round": 12, "pick_number": 5, "used": False},
        {"team_id": 999, "year": 2027, "round": 2, "pick_number": 5, "used": False},
    ])
    cleaned, _ = clean_draft_picks(df, valid_team_ids={1})
    assert len(cleaned) == 1
    assert cleaned.iloc[0]["round"] == 7
