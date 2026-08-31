import { createContext, useContext, useEffect, useMemo, useState, type PropsWithChildren } from 'react'
import { teamsApi } from '../services/api'
import type { Team } from '../types'

interface TeamContextValue {
  teams: Team[]
  selectedTeamId: number | null
  setSelectedTeamId: (id: number) => void
  selectedTeam: Team | null
  loading: boolean
}

const TeamContext = createContext<TeamContextValue | undefined>(undefined)

const STORAGE_KEY = 'rosteriq.selectedTeamId'

export function TeamProvider({ children }: PropsWithChildren) {
  const [teams, setTeams] = useState<Team[]>([])
  const [selectedTeamId, setSelectedTeamIdState] = useState<number | null>(() => {
    const stored = localStorage.getItem(STORAGE_KEY)
    return stored ? Number(stored) : null
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    teamsApi
      .list()
      .then((data) => {
        setTeams(data)
        setSelectedTeamIdState((current) => current ?? data[0]?.id ?? null)
      })
      .finally(() => setLoading(false))
  }, [])

  function setSelectedTeamId(id: number) {
    setSelectedTeamIdState(id)
    localStorage.setItem(STORAGE_KEY, String(id))
  }

  const selectedTeam = useMemo(
    () => teams.find((t) => t.id === selectedTeamId) ?? null,
    [teams, selectedTeamId],
  )

  return (
    <TeamContext.Provider value={{ teams, selectedTeamId, setSelectedTeamId, selectedTeam, loading }}>
      {children}
    </TeamContext.Provider>
  )
}

export function useTeamContext(): TeamContextValue {
  const ctx = useContext(TeamContext)
  if (!ctx) throw new Error('useTeamContext must be used within a TeamProvider')
  return ctx
}
