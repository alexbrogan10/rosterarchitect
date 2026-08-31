"""Shared enumerations used across the Roster Architect data model."""
import enum


class Position(str, enum.Enum):
    QB = "QB"
    RB = "RB"
    WR = "WR"
    TE = "TE"
    OL = "OL"
    DL = "DL"
    EDGE = "EDGE"
    LB = "LB"
    CB = "CB"
    S = "S"
    ST = "ST"


POSITION_GROUPS: list[str] = [p.value for p in Position]

# Human-readable labels for the frontend / reports.
POSITION_LABELS: dict[str, str] = {
    "QB": "Quarterback",
    "RB": "Running Back",
    "WR": "Wide Receiver",
    "TE": "Tight End",
    "OL": "Offensive Line",
    "DL": "Defensive Line",
    "EDGE": "Edge Rusher",
    "LB": "Linebacker",
    "CB": "Cornerback",
    "S": "Safety",
    "ST": "Special Teams",
}


class ContractStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    EXPIRING = "EXPIRING"  # ends within the next league year
    FRANCHISE_TAG = "FRANCHISE_TAG"
    EXPIRED = "EXPIRED"
    ROOKIE_DEAL = "ROOKIE_DEAL"


class MoveType(str, enum.Enum):
    SIGN = "SIGN"
    RELEASE = "RELEASE"
    TRADE = "TRADE"
    EXTEND = "EXTEND"
    DRAFT = "DRAFT"


class PlayerStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"
    INJURED_RESERVE = "INJURED_RESERVE"
    FREE_AGENT = "FREE_AGENT"
    RETIRED = "RETIRED"
