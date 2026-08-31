import axios from 'axios'
import type {
  Alert,
  ContractDecision,
  DraftPickOption,
  OrganizationalNeed,
  Player,
  PlayerDetail,
  PlayerProjection,
  PlayerValue,
  PositionAnalysis,
  PositionMeta,
  RosterHealth,
  ScenarioCompareResult,
  SimulationImpact,
  Team,
  TeamForecast,
} from '../types'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
})

export const teamsApi = {
  list: () => api.get<Team[]>('/teams').then((r) => r.data),
  get: (teamId: number) => api.get<Team>(`/teams/${teamId}`).then((r) => r.data),
  roster: (teamId: number, params?: { position?: string; min_age?: number; max_age?: number; search?: string }) =>
    api.get<Player[]>(`/teams/${teamId}/roster`, { params }).then((r) => r.data),
  health: (teamId: number) => api.get<RosterHealth>(`/teams/${teamId}/health`).then((r) => r.data),
  position: (teamId: number, position: string) =>
    api.get<PositionAnalysis>(`/teams/${teamId}/position/${position}`).then((r) => r.data),
  forecast: (teamId: number) => api.get<TeamForecast>(`/teams/${teamId}/forecast`).then((r) => r.data),
  needs: (teamId: number) => api.get<OrganizationalNeed[]>(`/teams/${teamId}/needs`).then((r) => r.data),
  alerts: (teamId: number) => api.get<Alert[]>(`/teams/${teamId}/alerts`).then((r) => r.data),
  draftPicks: (teamId: number, year?: number) =>
    api.get<DraftPickOption[]>(`/teams/${teamId}/draft-picks`, { params: { year } }).then((r) => r.data),
}

export const playersApi = {
  list: (params?: { team_id?: number; position?: string; search?: string; limit?: number }) =>
    api.get<Player[]>('/players', { params }).then((r) => r.data),
  get: (playerId: number) => api.get<PlayerDetail>(`/players/${playerId}`).then((r) => r.data),
  value: (playerId: number) => api.get<PlayerValue>(`/players/${playerId}/value`).then((r) => r.data),
  projection: (playerId: number) => api.get<PlayerProjection>(`/players/${playerId}/projection`).then((r) => r.data),
  contractAnalysis: (playerId: number) =>
    api.get<ContractDecision>(`/players/${playerId}/contract-analysis`).then((r) => r.data),
}

export const simulateApi = {
  sign: (payload: Record<string, unknown>) =>
    api.post<SimulationImpact>('/simulate/sign', payload).then((r) => r.data),
  trade: (payload: Record<string, unknown>) =>
    api.post<SimulationImpact>('/simulate/trade', payload).then((r) => r.data),
  draft: (payload: Record<string, unknown>) =>
    api.post<SimulationImpact>('/simulate/draft', payload).then((r) => r.data),
  extend: (payload: Record<string, unknown>) =>
    api.post<SimulationImpact>('/simulate/extend', payload).then((r) => r.data),
}

export const scenariosApi = {
  compare: (payload: Record<string, unknown>) =>
    api.post<ScenarioCompareResult>('/scenarios/compare', payload).then((r) => r.data),
}

export const metaApi = {
  positions: () => api.get<PositionMeta[]>('/meta/positions').then((r) => r.data),
}

export default api
