import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { useTeamContext } from '../context/TeamContext'
import { playersApi, teamsApi } from '../services/api'
import type { PlayerDetail } from '../types'

const POSITIONS = ['ALL', 'QB', 'RB', 'WR', 'TE', 'OL', 'DL', 'EDGE', 'LB', 'CB', 'S', 'ST']
const CONTRACT_STATUSES = ['ALL', 'ACTIVE', 'EXPIRING', 'FRANCHISE_TAG', 'ROOKIE_DEAL', 'EXPIRED']

export function RosterPage() {
  const { selectedTeamId } = useTeamContext()
  const [roster, setRoster] = useState<PlayerDetail[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [position, setPosition] = useState('ALL')
  const [contractStatus, setContractStatus] = useState('ALL')
  const [search, setSearch] = useState('')

  useEffect(() => {
    if (!selectedTeamId) return
    let cancelled = false
    setLoading(true)
    setError(null)
    teamsApi
      .roster(selectedTeamId)
      .then((players) => Promise.all(players.map((p) => playersApi.get(p.id))))
      .then((details) => {
        if (!cancelled) setRoster(details)
      })
      .catch((err) => {
        if (!cancelled) setError(err?.message ?? 'Failed to load roster.')
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [selectedTeamId])

  const filtered = useMemo(() => {
    return roster.filter((p) => {
      if (position !== 'ALL' && p.position !== position) return false
      if (search && !p.name.toLowerCase().includes(search.toLowerCase())) return false
      if (contractStatus !== 'ALL') {
        const latest = latestContract(p)
        if (!latest || latest.contract_status !== contractStatus) return false
      }
      return true
    })
  }, [roster, position, search, contractStatus])

  const grouped = useMemo(() => {
    const map = new Map<string, PlayerDetail[]>()
    for (const p of filtered) {
      const list = map.get(p.position) ?? []
      list.push(p)
      map.set(p.position, list)
    }
    for (const list of map.values()) list.sort((a, b) => a.depth_chart_rank - b.depth_chart_rank)
    return map
  }, [filtered])

  if (!selectedTeamId || loading) return <LoadingState label="Loading roster…" />
  if (error) return <ErrorState message={error} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Team Roster &amp; Depth Chart</h2>
        <p className="text-sm text-ink-500">{filtered.length} of {roster.length} players shown</p>
      </div>

      <Card>
        <div className="flex flex-wrap items-center gap-3">
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search players…"
            className="rounded-lg border border-surface-600 bg-surface-900 px-3 py-2 text-sm outline-none focus:border-brand-500"
          />
          <select
            value={position}
            onChange={(e) => setPosition(e.target.value)}
            className="rounded-lg border border-surface-600 bg-surface-900 px-3 py-2 text-sm outline-none focus:border-brand-500"
          >
            {POSITIONS.map((p) => (
              <option key={p} value={p}>
                {p === 'ALL' ? 'All Positions' : p}
              </option>
            ))}
          </select>
          <select
            value={contractStatus}
            onChange={(e) => setContractStatus(e.target.value)}
            className="rounded-lg border border-surface-600 bg-surface-900 px-3 py-2 text-sm outline-none focus:border-brand-500"
          >
            {CONTRACT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {s === 'ALL' ? 'All Contract Statuses' : s.replace('_', ' ')}
              </option>
            ))}
          </select>
        </div>
      </Card>

      {[...grouped.entries()].map(([pos, players]) => (
        <Card key={pos} title={pos}>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead>
                <tr className="border-b border-surface-700 text-xs uppercase tracking-wide text-ink-500">
                  <th className="py-2 pr-3">Depth</th>
                  <th className="py-2 pr-3">Player</th>
                  <th className="py-2 pr-3">Age</th>
                  <th className="py-2 pr-3">Exp</th>
                  <th className="py-2 pr-3">Last Season Score</th>
                  <th className="py-2 pr-3">Contract</th>
                  <th className="py-2 pr-3">Cap Hit</th>
                </tr>
              </thead>
              <tbody>
                {players.map((p) => {
                  const latest = latestContract(p)
                  const lastSeason = [...p.seasons].sort((a, b) => b.season - a.season)[0]
                  return (
                    <tr key={p.id} className="border-b border-surface-800/60 last:border-0 hover:bg-surface-900/40">
                      <td className="py-2 pr-3 text-ink-500">#{p.depth_chart_rank}</td>
                      <td className="py-2 pr-3 font-medium text-ink-100">
                        <Link to={`/players/${p.id}`} className="hover:text-brand-400">
                          {p.name}
                        </Link>
                      </td>
                      <td className="py-2 pr-3 text-ink-300">{p.age}</td>
                      <td className="py-2 pr-3 text-ink-300">{p.experience}</td>
                      <td className="py-2 pr-3 text-ink-300">
                        {lastSeason ? Math.round(lastSeason.overall_performance_score) : '—'}
                      </td>
                      <td className="py-2 pr-3 text-ink-300">
                        {latest ? latest.contract_status.replace('_', ' ') : 'None'}
                      </td>
                      <td className="py-2 pr-3 text-ink-300">
                        {latest ? `$${(latest.annual_salary / 1_000_000).toFixed(1)}M` : '—'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ))}
    </div>
  )
}

function latestContract(p: PlayerDetail) {
  if (!p.contracts.length) return null
  return [...p.contracts].sort((a, b) => b.end_year - a.end_year)[0]
}
