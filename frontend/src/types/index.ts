export type Status = 'STRONG' | 'MODERATE' | 'CONCERN' | 'CRITICAL'
export type Confidence = 'HIGH' | 'MODERATE' | 'LOW'

export interface Team {
  id: number
  name: string
  abbreviation: string
  conference: string
  division: string
  cap_space: number
}

export interface Player {
  id: number
  name: string
  position: string
  age: number
  experience: number
  team_id: number | null
  status: string
  height_in: number | null
  weight_lb: number | null
  college: string | null
  draft_year: number | null
  draft_round: number | null
  depth_chart_rank: number
}

export interface PlayerSeason {
  id: number
  season: number
  games_played: number
  performance_metrics: Record<string, number>
  overall_performance_score: number
}

export interface Contract {
  id: number
  start_year: number
  end_year: number
  annual_salary: number
  guaranteed_money: number
  contract_status: string
}

export interface PlayerDetail extends Player {
  seasons: PlayerSeason[]
  contracts: Contract[]
  team_name: string | null
  team_abbreviation: string | null
}

export interface PlayerValue {
  player_id: number
  name: string
  position: string
  value_score: number
  components: Record<string, number>
  confidence: Confidence
}

export interface PositionScore {
  position: string
  label: string
  score: number
  status: Status
}

export interface RosterHealth {
  team_id: number
  season: number
  overall_score: number
  status: Status
  position_scores: PositionScore[]
}

export interface PositionAnalysis {
  position: string
  label: string
  starter_strength: number
  depth: number
  age_risk: number
  contract_risk: number
  future_stability: number
  overall_score: number
  status: Status
  explanation: string[]
}

export interface ForecastYear {
  year: number
  years_out: number
  score: number
  status: Status
}

export interface PositionForecast {
  position: string
  label: string
  years: ForecastYear[]
  insight: string
}

export interface TeamForecast {
  team_id: number
  base_season: number
  positions: PositionForecast[]
  overall_by_year: ForecastYear[]
}

export interface OrganizationalNeed {
  rank: number
  position: string
  label: string
  severity: 'CRITICAL' | 'MAJOR' | 'MODERATE' | 'MINOR'
  critical_by_year: number
  reasons: string[]
  confidence: Confidence
}

export interface Alert {
  id: string
  level: 'CRITICAL' | 'AGING' | 'DEPTH' | 'OPPORTUNITY'
  icon: string
  title: string
  message: string
  position: string | null
}

export interface CareerProjectionPoint {
  year: number
  years_out: number
  projected_score: number
  confidence: Confidence
}

export interface PlayerProjection {
  player_id: number
  name: string
  position: string
  current_score: number
  projections: CareerProjectionPoint[]
  method: string
  disclaimer: string
}

export interface ContractOption {
  score: number
  [key: string]: unknown
}

export interface ContractDecision {
  player_id: number
  player_name: string
  position: string
  recommendation: string
  reasoning: string[]
  extend: {
    projected_performance_yr2: number
    estimated_annual_cost: number
    age_risk: string
    decline_risk: string
    score: number
  }
  draft: {
    draft_capital_required: string
    expected_rookie_performance: number
    cost_savings: number
    risk: string
    score: number
  }
  free_agency: {
    estimated_annual_cost: number
    expected_performance: number
    market_alternatives: number
    risk: string
    score: number
  }
  internal: {
    candidate_name: string | null
    candidate_score: number | null
    readiness: string
    score: number
  }
}

export interface SimulationImpact {
  before_roster_score: number
  after_roster_score: number
  delta: number
  position_before: number
  position_after: number
  cap_impact_current_year: number
  cap_impact_total: number
  notes: string[]
}

export interface DraftPickOption {
  id: number
  year: number
  round: number
  pick_number: number | null
}

export interface ScenarioResult {
  name: string
  action: string
  current_performance: number
  projection_yr3: number
  cost_efficiency: number
  risk: number
  overall_value: number
}

export interface ScenarioCompareResult {
  results: ScenarioResult[]
  recommended: string
  reasoning: string[]
}

export interface PositionMeta {
  code: string
  label: string
}
