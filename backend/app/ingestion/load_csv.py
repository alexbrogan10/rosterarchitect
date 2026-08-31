"""CSV ingestion pipeline: raw/*.csv -> validated -> processed/*.csv -> PostgreSQL.

Run via `python scripts/ingest_data.py`.
"""
from __future__ import annotations

import json
import os

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import Base, SessionLocal, engine
from app.ingestion import validators as v
from app.models import Contract, DraftPick, Player, PlayerSeason, Team

BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..")
RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(os.path.join(RAW_DIR, name))


def run_pipeline(echo: bool = True) -> dict[str, v.ValidationReport]:
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    reports: dict[str, v.ValidationReport] = {}

    teams_raw = _read("teams.csv")
    teams, rpt = v.clean_teams(teams_raw)
    reports["teams"] = rpt
    valid_team_ids = set(teams["id"].astype(int))

    players_raw = _read("players.csv")
    players, rpt = v.clean_players(players_raw, valid_team_ids)
    reports["players"] = rpt
    valid_player_ids = set(players["id"].astype(int))

    stats_raw = _read("player_stats.csv")
    stats, rpt = v.clean_player_stats(stats_raw, valid_player_ids)
    reports["player_stats"] = rpt

    contracts_raw = _read("contracts.csv")
    contracts, rpt = v.clean_contracts(contracts_raw, valid_player_ids)
    reports["contracts"] = rpt

    picks_raw = _read("draft_picks.csv")
    picks, rpt = v.clean_draft_picks(picks_raw, valid_team_ids)
    reports["draft_picks"] = rpt

    teams.to_csv(os.path.join(PROCESSED_DIR, "teams.csv"), index=False)
    players.to_csv(os.path.join(PROCESSED_DIR, "players.csv"), index=False)
    stats.to_csv(os.path.join(PROCESSED_DIR, "player_stats.csv"), index=False)
    contracts.to_csv(os.path.join(PROCESSED_DIR, "contracts.csv"), index=False)
    picks.to_csv(os.path.join(PROCESSED_DIR, "draft_picks.csv"), index=False)

    if echo:
        for rpt in reports.values():
            print(rpt.summary())

    load_to_database(teams, players, stats, contracts, picks)
    return reports


def load_to_database(
    teams: pd.DataFrame,
    players: pd.DataFrame,
    stats: pd.DataFrame,
    contracts: pd.DataFrame,
    picks: pd.DataFrame,
) -> None:
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        db.query(Contract).delete()
        db.query(PlayerSeason).delete()
        db.query(DraftPick).delete()
        db.query(Player).delete()
        db.query(Team).delete()
        db.commit()

        for row in teams.to_dict(orient="records"):
            db.add(Team(
                id=int(row["id"]), name=row["name"], abbreviation=row["abbreviation"],
                conference=row["conference"], division=row["division"],
                cap_space=float(row.get("cap_space") or 0.0),
            ))
        db.flush()

        for row in players.to_dict(orient="records"):
            db.add(Player(
                id=int(row["id"]), name=row["name"], position=row["position"],
                age=int(row["age"]), experience=int(row["experience"]),
                team_id=int(row["team_id"]) if pd.notna(row.get("team_id")) else None,
                status=row.get("status") or "ACTIVE",
                height_in=int(row["height_in"]) if pd.notna(row.get("height_in")) else None,
                weight_lb=int(row["weight_lb"]) if pd.notna(row.get("weight_lb")) else None,
                college=row.get("college") if pd.notna(row.get("college")) else None,
                draft_year=int(row["draft_year"]) if pd.notna(row.get("draft_year")) else None,
                draft_round=int(row["draft_round"]) if pd.notna(row.get("draft_round")) else None,
                depth_chart_rank=int(row.get("depth_chart_rank") or 1),
            ))
        db.flush()

        for row in stats.to_dict(orient="records"):
            metrics = row["performance_metrics"]
            if isinstance(metrics, str):
                metrics = json.loads(metrics)
            db.add(PlayerSeason(
                player_id=int(row["player_id"]), season=int(row["season"]),
                games_played=int(row["games_played"]), performance_metrics=metrics,
                overall_performance_score=float(row["overall_performance_score"]),
            ))

        for row in contracts.to_dict(orient="records"):
            db.add(Contract(
                player_id=int(row["player_id"]), start_year=int(row["start_year"]),
                end_year=int(row["end_year"]), annual_salary=float(row["annual_salary"]),
                guaranteed_money=float(row["guaranteed_money"]),
                contract_status=row["contract_status"],
            ))

        for row in picks.to_dict(orient="records"):
            db.add(DraftPick(
                team_id=int(row["team_id"]), year=int(row["year"]), round=int(row["round"]),
                pick_number=int(row["pick_number"]) if pd.notna(row.get("pick_number")) else None,
                used=bool(row.get("used", False)),
                prospect_name=row.get("prospect_name") if pd.notna(row.get("prospect_name")) else None,
                prospect_position=row.get("prospect_position") if pd.notna(row.get("prospect_position")) else None,
            ))

        db.commit()
        _reset_sequences(db)
        print("Database load complete.")
    finally:
        db.close()


def _reset_sequences(db: Session) -> None:
    """Realign PostgreSQL identity sequences after inserting explicit IDs from CSV."""
    if db.bind.dialect.name != "postgresql":
        return
    for table in ["teams", "players", "player_seasons", "contracts", "draft_picks"]:
        db.execute(text(
            f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
            f"COALESCE((SELECT MAX(id) FROM {table}), 1))"
        ))
    db.commit()


if __name__ == "__main__":
    run_pipeline()
