"""Data validation and cleaning rules applied to raw CSV data before load.

Handles: missing values, duplicate players, incorrect data types, and
invalid position codes, per Roster Architect's ingestion requirements.
"""
from __future__ import annotations

import pandas as pd

from app.models.enums import POSITION_GROUPS

VALID_POSITIONS = set(POSITION_GROUPS)
VALID_CONTRACT_STATUSES = {"ACTIVE", "EXPIRING", "FRANCHISE_TAG", "EXPIRED", "ROOKIE_DEAL"}


class ValidationReport:
    def __init__(self, source: str):
        self.source = source
        self.issues: list[str] = []
        self.rows_in = 0
        self.rows_out = 0

    def log(self, message: str) -> None:
        self.issues.append(message)

    def summary(self) -> str:
        lines = [f"[{self.source}] {self.rows_in} rows in -> {self.rows_out} rows out"]
        lines += [f"  - {i}" for i in self.issues]
        return "\n".join(lines)


def clean_teams(df: pd.DataFrame) -> tuple[pd.DataFrame, ValidationReport]:
    report = ValidationReport("teams")
    report.rows_in = len(df)

    df = df.dropna(subset=["name", "abbreviation"]).copy()
    before = len(df)
    df = df.drop_duplicates(subset=["abbreviation"])
    if before != len(df):
        report.log(f"dropped {before - len(df)} duplicate team abbreviation(s)")

    df["cap_space"] = pd.to_numeric(df["cap_space"], errors="coerce").fillna(0.0)
    df["id"] = pd.to_numeric(df["id"], errors="coerce").astype("Int64")

    report.rows_out = len(df)
    return df, report


def clean_players(df: pd.DataFrame, valid_team_ids: set[int]) -> tuple[pd.DataFrame, ValidationReport]:
    report = ValidationReport("players")
    report.rows_in = len(df)

    df = df.copy()
    before = len(df)
    df = df.dropna(subset=["name", "position", "age"])
    if before != len(df):
        report.log(f"dropped {before - len(df)} row(s) missing required fields")

    before = len(df)
    invalid_pos = ~df["position"].isin(VALID_POSITIONS)
    if invalid_pos.any():
        report.log(f"dropped {invalid_pos.sum()} row(s) with invalid position codes: "
                    f"{sorted(set(df.loc[invalid_pos, 'position'])) }")
        df = df[~invalid_pos]

    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df = df.dropna(subset=["age"])
    df["age"] = df["age"].astype(int)
    df = df[(df["age"] >= 18) & (df["age"] <= 50)]

    df["experience"] = pd.to_numeric(df["experience"], errors="coerce").fillna(0).astype(int)
    df["depth_chart_rank"] = pd.to_numeric(df["depth_chart_rank"], errors="coerce").fillna(1).astype(int)
    df["team_id"] = pd.to_numeric(df["team_id"], errors="coerce").astype("Int64")

    bad_team = df["team_id"].notna() & ~df["team_id"].isin(valid_team_ids)
    if bad_team.any():
        report.log(f"nulled team_id for {bad_team.sum()} player(s) referencing unknown teams")
        df.loc[bad_team, "team_id"] = pd.NA

    before = len(df)
    df = df.drop_duplicates(subset=["name", "position", "team_id"], keep="first")
    if before != len(df):
        report.log(f"dropped {before - len(df)} duplicate player row(s)")

    df["status"] = df["status"].fillna("ACTIVE")
    for col in ["draft_year", "draft_round", "height_in", "weight_lb"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").astype("Int64")

    report.rows_out = len(df)
    return df, report


def clean_player_stats(df: pd.DataFrame, valid_player_ids: set[int]) -> tuple[pd.DataFrame, ValidationReport]:
    report = ValidationReport("player_stats")
    report.rows_in = len(df)

    df = df.copy()
    df = df.dropna(subset=["player_id", "season"])
    df["player_id"] = pd.to_numeric(df["player_id"], errors="coerce").astype("Int64")
    df["season"] = pd.to_numeric(df["season"], errors="coerce").astype("Int64")

    before = len(df)
    df = df[df["player_id"].isin(valid_player_ids)]
    if before != len(df):
        report.log(f"dropped {before - len(df)} stat row(s) referencing unknown players")

    df["games_played"] = pd.to_numeric(df["games_played"], errors="coerce").fillna(0).clip(0, 17).astype(int)
    df["overall_performance_score"] = pd.to_numeric(
        df["overall_performance_score"], errors="coerce"
    ).fillna(0).clip(0, 100)

    before = len(df)
    df = df.drop_duplicates(subset=["player_id", "season"], keep="last")
    if before != len(df):
        report.log(f"dropped {before - len(df)} duplicate season record(s)")

    report.rows_out = len(df)
    return df, report


def clean_contracts(df: pd.DataFrame, valid_player_ids: set[int]) -> tuple[pd.DataFrame, ValidationReport]:
    report = ValidationReport("contracts")
    report.rows_in = len(df)

    df = df.copy()
    df = df.dropna(subset=["player_id", "start_year", "end_year", "annual_salary"])
    df["player_id"] = pd.to_numeric(df["player_id"], errors="coerce").astype("Int64")

    before = len(df)
    df = df[df["player_id"].isin(valid_player_ids)]
    if before != len(df):
        report.log(f"dropped {before - len(df)} contract(s) referencing unknown players")

    df["annual_salary"] = pd.to_numeric(df["annual_salary"], errors="coerce").fillna(0).clip(lower=0)
    df["guaranteed_money"] = pd.to_numeric(df["guaranteed_money"], errors="coerce").fillna(0).clip(lower=0)

    invalid_status = ~df["contract_status"].isin(VALID_CONTRACT_STATUSES)
    if invalid_status.any():
        report.log(f"reset {invalid_status.sum()} contract(s) with invalid status to ACTIVE")
        df.loc[invalid_status, "contract_status"] = "ACTIVE"

    invalid_years = df["end_year"] < df["start_year"]
    if invalid_years.any():
        report.log(f"dropped {invalid_years.sum()} contract(s) with end_year before start_year")
        df = df[~invalid_years]

    report.rows_out = len(df)
    return df, report


def clean_draft_picks(df: pd.DataFrame, valid_team_ids: set[int]) -> tuple[pd.DataFrame, ValidationReport]:
    report = ValidationReport("draft_picks")
    report.rows_in = len(df)

    df = df.copy()
    df = df.dropna(subset=["team_id", "year", "round"])
    df["team_id"] = pd.to_numeric(df["team_id"], errors="coerce").astype("Int64")

    before = len(df)
    df = df[df["team_id"].isin(valid_team_ids)]
    if before != len(df):
        report.log(f"dropped {before - len(df)} pick(s) referencing unknown teams")

    df["round"] = pd.to_numeric(df["round"], errors="coerce").fillna(1).astype(int)
    df["round"] = df["round"].clip(1, 7)
    df["used"] = df["used"].fillna(False).astype(bool)

    report.rows_out = len(df)
    return df, report
