from pydantic import BaseModel, Field


class SignRequest(BaseModel):
    team_id: int
    player_id: int | None = None
    prospect_name: str = "Free Agent"
    position: str
    projected_score: float = Field(70.0, ge=0, le=100)
    contract_years: int = Field(3, ge=1, le=7)
    annual_salary: float = Field(..., ge=0)
    guaranteed_money: float = Field(0.0, ge=0)
    age: int = 27


class TradeAsset(BaseModel):
    player_id: int | None = None
    draft_pick_id: int | None = None


class TradeRequest(BaseModel):
    team_id: int
    assets_out: list[TradeAsset] = []
    assets_in: list[TradeAsset] = []
    other_team_id: int | None = None


class DraftRequest(BaseModel):
    team_id: int
    draft_pick_id: int | None = None
    round: int = 1
    prospect_name: str = "Prospect"
    prospect_position: str
    prospect_grade: float = Field(70.0, ge=0, le=100)


class ExtendRequest(BaseModel):
    player_id: int
    contract_years: int = Field(3, ge=1, le=7)
    annual_salary: float = Field(..., ge=0)
    guaranteed_money: float = Field(0.0, ge=0)


class SimulationImpactOut(BaseModel):
    before_roster_score: float
    after_roster_score: float
    delta: float
    position_before: float
    position_after: float
    cap_impact_current_year: float
    cap_impact_total: float
    notes: list[str]


class ScenarioInput(BaseModel):
    name: str
    action: str  # EXTEND | DRAFT | FREE_AGENCY | INTERNAL
    player_id: int | None = None
    projected_cost: float = 0.0
    projected_performance_now: float = 0.0
    projected_performance_yr3: float = 0.0
    risk: float = 50.0


class ScenarioCompareRequest(BaseModel):
    team_id: int
    scenarios: list[ScenarioInput]


class ScenarioResultOut(BaseModel):
    name: str
    action: str
    current_performance: float
    projection_yr3: float
    cost_efficiency: float
    risk: float
    overall_value: float


class ScenarioCompareOut(BaseModel):
    results: list[ScenarioResultOut]
    recommended: str
    reasoning: list[str]
