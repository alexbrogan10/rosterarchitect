from pydantic import BaseModel


class ExtendOptionOut(BaseModel):
    projected_performance_yr2: float
    estimated_annual_cost: float
    age_risk: str
    decline_risk: str
    score: float


class DraftOptionOut(BaseModel):
    draft_capital_required: str
    expected_rookie_performance: float
    cost_savings: float
    risk: str
    score: float


class FreeAgencyOptionOut(BaseModel):
    estimated_annual_cost: float
    expected_performance: float
    market_alternatives: int
    risk: str
    score: float


class InternalOptionOut(BaseModel):
    candidate_name: str | None
    candidate_score: float | None
    readiness: str
    score: float


class ContractDecisionOut(BaseModel):
    player_id: int
    player_name: str
    position: str
    recommendation: str  # EXTEND | KEEP | REPLACE_DRAFT | REPLACE_FREE_AGENCY | REPLACE_INTERNAL | TRADE | RELEASE
    reasoning: list[str]
    extend: ExtendOptionOut
    draft: DraftOptionOut
    free_agency: FreeAgencyOptionOut
    internal: InternalOptionOut
