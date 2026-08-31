"""Generate a synthetic, fully fictional NFL-style league dataset for Roster Architect.

This does NOT use any real player, contract, or team data. It procedurally
builds a plausible 8-team league (rosters, multi-season stats, contracts,
and draft picks) using position-specific aging curves so that the analytics
and ML layers have realistic patterns to work with.

Output: CSV files in data/raw/ — teams.csv, players.csv, player_stats.csv,
contracts.csv, draft_picks.csv.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

SEED = 42
CURRENT_SEASON = 2026
HISTORY_SEASONS = [2023, 2024, 2025, 2026]
FUTURE_DRAFT_YEARS = [2027, 2028, 2029]

RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "raw")

rng = np.random.default_rng(SEED)

TEAMS = [
    {"name": "Cascade Timber", "abbreviation": "CAS", "conference": "Eastern", "division": "Eastern North"},
    {"name": "Ironclad", "abbreviation": "IRC", "conference": "Eastern", "division": "Eastern South"},
    {"name": "Redrock Vipers", "abbreviation": "RRV", "conference": "Eastern", "division": "Eastern North"},
    {"name": "Harborview Tide", "abbreviation": "HVT", "conference": "Eastern", "division": "Eastern South"},
    {"name": "Prairie Wolves", "abbreviation": "PRW", "conference": "Western", "division": "Western North"},
    {"name": "Sundown Marshals", "abbreviation": "SDM", "conference": "Western", "division": "Western South"},
    {"name": "Granite Sentinels", "abbreviation": "GRS", "conference": "Western", "division": "Western North"},
    {"name": "Bayline Kraken", "abbreviation": "BLK", "conference": "Western", "division": "Western South"},
]

# Roster construction target counts (sums to 53).
ROSTER_TEMPLATE = {
    "QB": 3, "RB": 4, "WR": 6, "TE": 3, "OL": 9,
    "DL": 6, "EDGE": 4, "LB": 5, "CB": 6, "S": 4, "ST": 3,
}

# Typical age range a position group is drawn from, and the age at which
# performance peaks (used to build the synthetic aging curve).
POSITION_AGE_PROFILE = {
    "QB":   {"min": 22, "max": 39, "peak": 29, "decline_rate": 0.028},
    "RB":   {"min": 21, "max": 31, "peak": 25, "decline_rate": 0.065},
    "WR":   {"min": 21, "max": 33, "peak": 27, "decline_rate": 0.045},
    "TE":   {"min": 22, "max": 34, "peak": 28, "decline_rate": 0.040},
    "OL":   {"min": 22, "max": 36, "peak": 28, "decline_rate": 0.030},
    "DL":   {"min": 21, "max": 34, "peak": 27, "decline_rate": 0.040},
    "EDGE": {"min": 21, "max": 34, "peak": 27, "decline_rate": 0.042},
    "LB":   {"min": 21, "max": 33, "peak": 27, "decline_rate": 0.038},
    "CB":   {"min": 21, "max": 33, "peak": 26, "decline_rate": 0.050},
    "S":    {"min": 21, "max": 34, "peak": 27, "decline_rate": 0.038},
    "ST":   {"min": 22, "max": 40, "peak": 29, "decline_rate": 0.018},
}

# Relative market value multiplier used for salary generation.
POSITION_MARKET_VALUE = {
    "QB": 3.4, "EDGE": 1.9, "WR": 1.75, "OL": 1.55, "CB": 1.5,
    "DL": 1.35, "S": 1.05, "LB": 1.0, "TE": 1.0, "RB": 0.85, "ST": 0.45,
}

FIRST_NAMES = [
    "James","Michael","Chris","David","Marcus","Jordan","Tyler","Brandon","Justin","Andre",
    "Xavier","Malik","Derrick","Trevor","Cameron","Isaiah","DeShawn","Austin","Kyle","Jalen",
    "Elijah","Antonio","Ryan","Dominic","Terrell","Jaylen","Devin","Sean","Marquise","Cole",
    "Nate","Reggie","Blake","Darius","Grant","Omar","Vince","Corey","Zach","Miles",
]
LAST_NAMES = [
    "Carter","Bennett","Sullivan","Reeves","Coleman","Franklin","Whitfield","Anderson","Marshall","Grant",
    "Hayes","Fisher","Pruitt","Ellison","Sinclair","Donovan","Larkin","Vaughn","Osei","Nakamura",
    "Delgado","Beaumont","Rutledge","Castellano","McAllister","Okafor","Bishop","Harmon","Trask","Wexler",
    "Amaro","Boone","Calloway","Duffy","Estrada","Farrow","Guerrero","Holbrook","Ibarra","Jansen",
]
COLLEGES = [
    "Ohio State","Alabama","Georgia","LSU","Michigan","Clemson","Oklahoma","Texas","Oregon","Penn State",
    "Florida","USC","Notre Dame","Wisconsin","Iowa","Auburn","Miami","Florida State","Utah","Baylor",
]


def _rng_choice(arr):
    return arr[rng.integers(0, len(arr))]


def gen_name(used: set[str]) -> str:
    for _ in range(50):
        name = f"{_rng_choice(FIRST_NAMES)} {_rng_choice(LAST_NAMES)}"
        if name not in used:
            used.add(name)
            return name
    # fall back with a numeric suffix if we somehow collide 50 times
    name = f"{_rng_choice(FIRST_NAMES)} {_rng_choice(LAST_NAMES)} {len(used)}"
    used.add(name)
    return name


def talent_to_score(talent: float, age: int, position: str) -> float:
    """Map a player's latent talent + age to a 0-100 performance score
    using a position-specific aging curve (rises to a peak, then declines)."""
    profile = POSITION_AGE_PROFILE[position]
    peak = profile["peak"]
    decline_rate = profile["decline_rate"]
    if age <= peak:
        # gentle ramp into the prime
        age_factor = 1.0 - 0.012 * max(peak - age, 0) ** 1.15
    else:
        years_past_peak = age - peak
        age_factor = 1.0 - decline_rate * years_past_peak ** 1.35
    age_factor = float(np.clip(age_factor, 0.25, 1.0))
    score = talent * age_factor
    return float(np.clip(score, 5, 99))


def position_metrics(position: str, score: float, games: int) -> dict:
    """Generate plausible position-specific box-score metrics correlated with `score`."""
    s = score / 100.0
    noise = lambda scale: float(rng.normal(0, scale))  # noqa: E731

    if position == "QB":
        return {
            "pass_yards": round(max(0, 2200 + s * 2600 + noise(250)) * games / 17),
            "pass_tds": round(max(0, 10 + s * 30 + noise(3)) * games / 17),
            "interceptions": round(max(0, 14 - s * 9 + noise(2)) * games / 17),
            "completion_pct": round(float(np.clip(56 + s * 15 + noise(2), 50, 75)), 1),
            "qbr": round(float(np.clip(35 + s * 55 + noise(5), 20, 99)), 1),
        }
    if position == "RB":
        return {
            "rush_yards": round(max(0, 250 + s * 1150 + noise(150)) * games / 17),
            "rush_tds": round(max(0, 1 + s * 10 + noise(1.5))),
            "yards_per_carry": round(float(np.clip(3.2 + s * 2.0 + noise(0.3), 2.5, 6.0)), 1),
            "receptions": round(max(0, 8 + s * 45 + noise(8)) * games / 17),
        }
    if position == "WR":
        return {
            "receptions": round(max(0, 15 + s * 85 + noise(10)) * games / 17),
            "rec_yards": round(max(0, 180 + s * 1250 + noise(150)) * games / 17),
            "rec_tds": round(max(0, 0.5 + s * 9 + noise(1.2))),
            "yards_per_reception": round(float(np.clip(9 + s * 6 + noise(1), 7, 18)), 1),
        }
    if position == "TE":
        return {
            "receptions": round(max(0, 10 + s * 55 + noise(8)) * games / 17),
            "rec_yards": round(max(0, 100 + s * 650 + noise(100)) * games / 17),
            "rec_tds": round(max(0, 0.3 + s * 6 + noise(1))),
        }
    if position == "OL":
        return {
            "pressures_allowed": round(max(0, 45 - s * 30 + noise(5)) * games / 17),
            "sacks_allowed": round(max(0, 8 - s * 6 + noise(1.2)) * games / 17),
            "run_block_win_rate": round(float(np.clip(55 + s * 25 + noise(3), 45, 90)), 1),
        }
    if position == "DL":
        return {
            "tackles": round(max(0, 20 + s * 45 + noise(6)) * games / 17),
            "sacks": round(max(0, 1 + s * 8 + noise(1.3)), 1),
            "tackles_for_loss": round(max(0, 3 + s * 10 + noise(2)), 1),
        }
    if position == "EDGE":
        return {
            "sacks": round(max(0, 1.5 + s * 12 + noise(1.5)), 1),
            "pressures": round(max(0, 12 + s * 45 + noise(6)) * games / 17),
            "tackles": round(max(0, 15 + s * 30 + noise(5)) * games / 17),
        }
    if position == "LB":
        return {
            "tackles": round(max(0, 35 + s * 75 + noise(10)) * games / 17),
            "sacks": round(max(0, 0.5 + s * 4 + noise(0.8)), 1),
            "interceptions": round(max(0, s * 3 + noise(0.5))),
            "pass_deflections": round(max(0, 1 + s * 7 + noise(1.2))),
        }
    if position == "CB":
        return {
            "pass_deflections": round(max(0, 3 + s * 15 + noise(2.5))),
            "interceptions": round(max(0, s * 5 + noise(0.8))),
            "tackles": round(max(0, 20 + s * 40 + noise(6)) * games / 17),
            "targets_allowed_comp_pct": round(float(np.clip(70 - s * 20 + noise(3), 40, 75)), 1),
        }
    if position == "S":
        return {
            "tackles": round(max(0, 30 + s * 60 + noise(8)) * games / 17),
            "interceptions": round(max(0, s * 4 + noise(0.7))),
            "pass_deflections": round(max(0, 2 + s * 9 + noise(1.5))),
        }
    # Special teams
    return {
        "field_goal_pct": round(float(np.clip(65 + s * 30 + noise(3), 60, 99)), 1),
        "punt_avg": round(float(np.clip(38 + s * 8 + noise(1.5), 36, 52)), 1),
        "kicking_rating": round(float(np.clip(40 + s * 55 + noise(4), 30, 99)), 1),
    }


def overall_from_metrics(score: float) -> float:
    return round(float(np.clip(score + rng.normal(0, 1.5), 1, 99)), 1)


def build() -> None:
    os.makedirs(RAW_DIR, exist_ok=True)
    used_names: set[str] = set()

    teams_rows = []
    for i, t in enumerate(TEAMS, start=1):
        teams_rows.append({"id": i, **t, "cap_space": round(float(rng.uniform(-8_000_000, 45_000_000)), 2)})
    teams_df = pd.DataFrame(teams_rows)

    players_rows = []
    stats_rows = []
    contracts_rows = []

    player_id = 1
    season_id = 1
    contract_id = 1

    for team in teams_rows:
        for position, count in ROSTER_TEMPLATE.items():
            profile = POSITION_AGE_PROFILE[position]
            for depth_rank in range(1, count + 1):
                # Starters (and near-starters) skew toward prime age/talent;
                # deep depth skews younger with more variance (young/unproven or aging depth).
                is_starter = depth_rank == 1
                base_talent = rng.normal(78 if is_starter else 60 - depth_rank * 2, 11)
                base_talent = float(np.clip(base_talent, 20, 96))

                if is_starter:
                    age = int(np.clip(rng.normal(profile["peak"], 3.2), profile["min"], profile["max"]))
                else:
                    # depth players are more likely to be young (developmental) or aging vets
                    if rng.random() < 0.6:
                        age = int(np.clip(rng.normal(profile["min"] + 2, 2.0), profile["min"], profile["peak"]))
                    else:
                        age = int(np.clip(rng.normal(profile["peak"] + 3, 3.5), profile["min"], profile["max"]))

                experience = max(0, age - int(rng.integers(21, 23)))
                draft_year = CURRENT_SEASON - experience if experience > 0 else None
                draft_round = int(rng.integers(1, 8)) if draft_year else None

                name = gen_name(used_names)
                players_rows.append({
                    "id": player_id,
                    "name": name,
                    "position": position,
                    "age": age,
                    "experience": experience,
                    "team_id": team["id"],
                    "status": "ACTIVE",
                    "height_in": int(rng.integers(68, 80)),
                    "weight_lb": int(rng.integers(180, 330)),
                    "college": _rng_choice(COLLEGES),
                    "draft_year": draft_year,
                    "draft_round": draft_round,
                    "depth_chart_rank": depth_rank,
                })

                # Multi-season history: only for seasons the player was old enough / in the league.
                for season in HISTORY_SEASONS:
                    years_before_now = CURRENT_SEASON - season
                    season_age = age - years_before_now
                    if season_age < profile["min"] - 1 or (draft_year and season < draft_year):
                        continue
                    games = int(np.clip(rng.normal(15.5, 2.2), 1, 17))
                    perf_score = talent_to_score(base_talent, season_age, position)
                    metrics = position_metrics(position, perf_score, games)
                    stats_rows.append({
                        "id": season_id,
                        "player_id": player_id,
                        "season": season,
                        "games_played": games,
                        "performance_metrics": metrics,
                        "overall_performance_score": overall_from_metrics(perf_score),
                    })
                    season_id += 1

                # Contract: rookie-scale for early-career players, market-scaled veteran deals otherwise.
                current_score = talent_to_score(base_talent, age, position)
                market_mult = POSITION_MARKET_VALUE[position]
                if experience <= 3 and draft_year:
                    start_year = draft_year
                    end_year = draft_year + (4 if draft_round and draft_round <= 3 else 3)
                    base_salary = 900_000 + max(0, (5 - (draft_round or 5))) * 1_400_000
                    annual_salary = round(base_salary * market_mult * 0.5, 2)
                    guaranteed = round(annual_salary * (end_year - start_year) * 0.55, 2)
                    status = "ROOKIE_DEAL"
                else:
                    # A currently-rostered veteran must be under a contract that still
                    # covers the current season, so anchor `end_year` to that constraint
                    # instead of picking start/end independently (which could otherwise
                    # produce an already-expired contract for an active player).
                    contract_length = int(rng.integers(1, 6))
                    elapsed = int(rng.integers(0, contract_length))
                    start_year = CURRENT_SEASON - elapsed
                    end_year = start_year + contract_length
                    annual_salary = round(
                        (900_000 + (current_score / 100) ** 1.8 * 26_000_000) * market_mult / 1.6, 2
                    )
                    guaranteed = round(annual_salary * rng.uniform(0.15, 0.75) * contract_length, 2)
                    status = "EXPIRING" if end_year <= CURRENT_SEASON + 1 else "ACTIVE"
                    if current_score > 85 and rng.random() < 0.05:
                        status = "FRANCHISE_TAG"
                        end_year = CURRENT_SEASON + 1

                contracts_rows.append({
                    "id": contract_id,
                    "player_id": player_id,
                    "start_year": start_year,
                    "end_year": end_year,
                    "annual_salary": annual_salary,
                    "guaranteed_money": guaranteed,
                    "contract_status": status,
                })
                contract_id += 1
                player_id += 1

    players_df = pd.DataFrame(players_rows)
    stats_df = pd.DataFrame(stats_rows)
    contracts_df = pd.DataFrame(contracts_rows)

    # Future draft picks (unused, available for the draft simulator).
    draft_rows = []
    pick_id = 1
    for year in FUTURE_DRAFT_YEARS:
        for rnd in range(1, 8):
            order = rng.permutation(len(TEAMS))
            for slot, team_idx in enumerate(order, start=1):
                draft_rows.append({
                    "id": pick_id,
                    "team_id": teams_rows[team_idx]["id"],
                    "year": year,
                    "round": rnd,
                    "pick_number": (rnd - 1) * len(TEAMS) + slot,
                    "used": False,
                    "prospect_name": None,
                    "prospect_position": None,
                })
                pick_id += 1
    draft_df = pd.DataFrame(draft_rows)

    teams_df.to_csv(os.path.join(RAW_DIR, "teams.csv"), index=False)
    players_df.to_csv(os.path.join(RAW_DIR, "players.csv"), index=False)
    stats_df = stats_df.assign(
        performance_metrics=stats_df["performance_metrics"].apply(json.dumps)
    )
    stats_df.to_csv(os.path.join(RAW_DIR, "player_stats.csv"), index=False)
    contracts_df.to_csv(os.path.join(RAW_DIR, "contracts.csv"), index=False)
    draft_df.to_csv(os.path.join(RAW_DIR, "draft_picks.csv"), index=False)

    print(f"Generated {len(teams_df)} teams, {len(players_df)} players, "
          f"{len(stats_df)} season records, {len(contracts_df)} contracts, "
          f"{len(draft_df)} draft picks -> {RAW_DIR}")


if __name__ == "__main__":
    build()
