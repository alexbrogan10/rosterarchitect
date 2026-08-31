import { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { scenariosApi, teamsApi } from '../services/api'
import type { ScenarioCompareResult } from '../types'

const METRICS: { key: keyof ScenarioCompareResult['results'][number]; label: string }[] = [
  { key: 'current_performance', label: 'Current Performance' },
  { key: 'projection_yr3', label: '3-Year Projection' },
  { key: 'cost_efficiency', label: 'Cost Efficiency' },
  { key: 'risk', label: 'Risk' },
  { key: 'overall_value', label: 'Overall Value' },
]

export function ScenarioComparisonPage() {
  const { selectedTeamId } = useTeamContext()
  const [playerId, setPlayerId] = useState<number | null>(null)
  const [result, setResult] = useState<ScenarioCompareResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const roster = useFetch(
    () => (selectedTeamId ? teamsApi.roster(selectedTeamId) : Promise.reject(new Error('no team'))),
    [selectedTeamId],
  )

  useEffect(() => {
    if (roster.data && roster.data.length > 0 && playerId === null) {
      const starter = roster.data.find((p) => p.depth_chart_rank === 1) ?? roster.data[0]
      setPlayerId(starter.id)
    }
  }, [roster.data, playerId])

  async function runComparison() {
    if (!selectedTeamId || !playerId) return
    setLoading(true)
    setError(null)
    try {
      const data = await scenariosApi.compare({
        team_id: selectedTeamId,
        scenarios: [
          { name: 'Extend Veteran', action: 'EXTEND', player_id: playerId },
          { name: 'Draft Replacement', action: 'DRAFT', player_id: playerId },
          { name: 'Sign Free Agent', action: 'FREE_AGENCY', player_id: playerId },
          { name: 'Promote Internally', action: 'INTERNAL', player_id: playerId },
        ],
      })
      setResult(data)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Comparison failed.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (playerId) runComparison()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [playerId])

  if (!selectedTeamId || roster.loading) return <LoadingState label="Loading roster…" />
  if (roster.error || !roster.data) return <ErrorState message={roster.error ?? 'Failed to load.'} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Scenario Comparison</h2>
        <p className="text-sm text-ink-500">Compare roster-building strategies for a given need side-by-side.</p>
      </div>

      <Card>
        <label className="mb-2 block text-xs uppercase tracking-wide text-ink-500">Player / Position of Need</label>
        <select
          value={playerId ?? ''}
          onChange={(e) => setPlayerId(Number(e.target.value))}
          className="w-full max-w-md rounded-lg border border-surface-600 bg-surface-900 px-3 py-2 text-sm outline-none focus:border-brand-500 sm:w-auto"
        >
          {roster.data
            .slice()
            .sort((a, b) => a.position.localeCompare(b.position) || a.depth_chart_rank - b.depth_chart_rank)
            .map((p) => (
              <option key={p.id} value={p.id}>
                {p.position} #{p.depth_chart_rank} — {p.name}
              </option>
            ))}
        </select>
      </Card>

      {loading && <LoadingState label="Comparing scenarios…" />}
      {error && <ErrorState message={error} />}

      {result && (
        <>
          <Card className="border-brand-500/40 bg-brand-500/5">
            <div className="text-xs uppercase tracking-wide text-brand-400">Recommended Strategy</div>
            <div className="mt-1 text-2xl font-bold text-ink-100">{result.recommended}</div>
            <ul className="mt-3 space-y-1.5 text-sm text-ink-300">
              {result.reasoning.map((r, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-brand-400">•</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </Card>

          <Card title="Overall Value by Strategy">
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={result.results} margin={{ top: 8, right: 16, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-700)" vertical={false} />
                <XAxis dataKey="name" tick={{ fill: 'var(--color-ink-500)', fontSize: 11 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
                <Tooltip contentStyle={{ background: 'var(--color-surface-800)', border: '1px solid var(--color-surface-600)', borderRadius: 8 }} labelStyle={{ color: 'var(--color-ink-100)' }} />
                <Bar dataKey="overall_value" radius={[6, 6, 0, 0]}>
                  {result.results.map((r) => (
                    <Cell key={r.name} fill={r.name === result.recommended ? '#4fd1c5' : '#3a4568'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </Card>

          <Card title="Scenario Detail">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-surface-700 text-xs uppercase tracking-wide text-ink-500">
                    <th className="py-2 pr-3">Metric</th>
                    {result.results.map((r) => (
                      <th key={r.name} className={`py-2 pr-3 ${r.name === result.recommended ? 'text-brand-400' : ''}`}>
                        {r.name}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {METRICS.map((m) => (
                    <tr key={m.key} className="border-b border-surface-800/60 last:border-0">
                      <td className="py-2 pr-3 text-ink-400">{m.label}</td>
                      {result.results.map((r) => (
                        <td key={r.name} className="py-2 pr-3 font-medium text-ink-100">
                          {Math.round(Number(r[m.key]))}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  )
}
