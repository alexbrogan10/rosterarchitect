from pydantic import BaseModel


class PositionScoreOut(BaseModel):
    position: str
    label: str
    score: float
    status: str  # STRONG | MODERATE | CONCERN | CRITICAL


class RosterHealthOut(BaseModel):
    team_id: int
    season: int
    overall_score: float
    status: str
    position_scores: list[PositionScoreOut]


class PositionAnalysisOut(BaseModel):
    position: str
    label: str
    starter_strength: float
    depth: float
    age_risk: float
    contract_risk: float
    future_stability: float
    overall_score: float
    status: str
    explanation: list[str]


class ForecastYearOut(BaseModel):
    year: int
    years_out: int
    score: float
    status: str


class PositionForecastOut(BaseModel):
    position: str
    label: str
    years: list[ForecastYearOut]
    insight: str


class TeamForecastOut(BaseModel):
    team_id: int
    base_season: int
    positions: list[PositionForecastOut]
    overall_by_year: list[ForecastYearOut]


class NeedReasonOut(BaseModel):
    text: str


class OrganizationalNeedOut(BaseModel):
    rank: int
    position: str
    label: str
    severity: str  # CRITICAL | MAJOR | MODERATE | MINOR
    critical_by_year: int
    reasons: list[str]
    confidence: str


class AlertOut(BaseModel):
    id: str
    level: str  # CRITICAL | AGING | DEPTH | OPPORTUNITY
    icon: str
    title: str
    message: str
    position: str | None = None


class CareerProjectionPointOut(BaseModel):
    year: int
    years_out: int
    projected_score: float
    confidence: str


class PlayerProjectionOut(BaseModel):
    player_id: int
    name: str
    position: str
    current_score: float
    projections: list[CareerProjectionPointOut]
    method: str
    disclaimer: str
