import { useState } from 'react'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { StatusBadge } from '../components/StatusBadge'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { teamsApi } from '../services/api'

const COMPONENTS: { key: 'starter_strength' | 'depth' | 'age_risk' | 'contract_risk' | 'future_stability'; label: string }[] = [
  { key: 'starter_strength', label: 'Starter Strength' },
  { key: 'depth', label: 'Depth' },
  { key: 'age_risk', label: 'Age Risk' },
  { key: 'contract_risk', label: 'Contract Risk' },
  { key: 'future_stability', label: 'Future Stability' },
]

export function PositionAnalysisPage() {
  const { selectedTeamId } = useTeamContext()
  const [selected, setSelected] = useState<string | null>(null)

  const health = useFetch(
    () => (selectedTeamId ? teamsApi.health(selectedTeamId) : Promise.reject(new Error('no team'))),
    [selectedTeamId],
  )
  const activePosition = selected ?? health.data?.position_scores[0]?.position ?? null

  const detail = useFetch(
    () =>
      selectedTeamId && activePosition
        ? teamsApi.position(selectedTeamId, activePosition)
        : Promise.reject(new Error('no position')),
    [selectedTeamId, activePosition],
  )

  if (!selectedTeamId || health.loading) return <LoadingState label="Loading position groups…" />
  if (health.error || !health.data) return <ErrorState message={health.error ?? 'Failed to load.'} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Position Analysis</h2>
        <p className="text-sm text-ink-500">Starter strength, depth, age, contract, and stability by position group.</p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[280px_1fr]">
        <Card className="!p-2">
          <ul className="space-y-1">
            {health.data.position_scores.map((p) => (
              <li key={p.position}>
                <button
                  onClick={() => setSelected(p.position)}
                  className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition-colors ${
                    p.position === activePosition
                      ? 'bg-brand-500/15 text-brand-400'
                      : 'text-ink-300 hover:bg-surface-800'
                  }`}
                >
                  <span className="font-medium">{p.label}</span>
                  <span className="flex items-center gap-2">
                    <span className="text-xs text-ink-500">{Math.round(p.score)}</span>
                    <StatusBadge status={p.status} />
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </Card>

        <div className="space-y-6">
          {detail.loading && <LoadingState label="Loading breakdown…" />}
          {detail.error && <ErrorState message={detail.error} />}
          {detail.data && (
            <>
              <Card>
                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <h3 className="text-xl font-bold text-ink-100">{detail.data.label}</h3>
                    <p className="text-sm text-ink-500">Overall Position Health Score</p>
                  </div>
                  <div className="text-right">
                    <div className="text-3xl font-bold text-ink-100">{Math.round(detail.data.overall_score)}</div>
                    <StatusBadge status={detail.data.status} />
                  </div>
                </div>

                <div className="space-y-3">
                  {COMPONENTS.map((c) => (
                    <div key={c.key}>
                      <div className="mb-1 flex items-center justify-between text-sm">
                        <span className="text-ink-300">{c.label}</span>
                        <span className="font-medium text-ink-100">{Math.round(detail.data![c.key])}</span>
                      </div>
                      <div className="h-2 overflow-hidden rounded-full bg-surface-700">
                        <div
                          className="h-full rounded-full bg-brand-500"
                          style={{ width: `${Math.max(2, detail.data![c.key])}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </Card>

              <Card title="Why this score">
                <ul className="space-y-2 text-sm text-ink-300">
                  {detail.data.explanation.map((line, i) => (
                    <li key={i} className="flex gap-2">
                      <span className="text-brand-400">•</span>
                      <span>{line}</span>
                    </li>
                  ))}
                </ul>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
