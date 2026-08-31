from pydantic import BaseModel, ConfigDict


class PlayerBase(BaseModel):
    name: str
    position: str
    age: int
    experience: int
    team_id: int | None = None
    status: str = "ACTIVE"
    height_in: int | None = None
    weight_lb: int | None = None
    college: str | None = None
    draft_year: int | None = None
    draft_round: int | None = None
    depth_chart_rank: int = 1


class PlayerCreate(PlayerBase):
    pass


class PlayerOut(PlayerBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class PlayerSeasonOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    season: int
    games_played: int
    performance_metrics: dict
    overall_performance_score: float


class ContractOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    start_year: int
    end_year: int
    annual_salary: float
    guaranteed_money: float
    contract_status: str


class ProjectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    projection_year: int
    projected_performance: float
    confidence_score: float


class PlayerDetailOut(PlayerOut):
    seasons: list[PlayerSeasonOut] = []
    contracts: list[ContractOut] = []
    team_name: str | None = None
    team_abbreviation: str | None = None


class PlayerValueOut(BaseModel):
    player_id: int
    name: str
    position: str
    value_score: float
    components: dict[str, float]
    confidence: str
