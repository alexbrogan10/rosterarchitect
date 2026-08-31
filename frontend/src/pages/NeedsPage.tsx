import { Card } from '../components/Card'
import { EmptyState, ErrorState, LoadingState } from '../components/LoadingState'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { teamsApi } from '../services/api'
import { CONFIDENCE_ICON, SEVERITY_COLORS } from '../utils/format'

export function NeedsPage() {
  const { selectedTeamId } = useTeamContext()
  const needs = useFetch(
    () => (selectedTeamId ? teamsApi.needs(selectedTeamId) : Promise.reject(new Error('no team'))),
    [selectedTeamId],
  )

  if (!selectedTeamId || needs.loading) return <LoadingState label="Forecasting organizational needs…" />
  if (needs.error || !needs.data) return <ErrorState message={needs.error ?? 'Failed to load.'} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Organizational Needs Forecast</h2>
        <p className="text-sm text-ink-500">
          Ranked by urgency — where the roster is trending toward a need over the next three seasons, not just where
          it's weak today.
        </p>
      </div>

      {needs.data.length === 0 && <EmptyState message="No forward-looking needs identified — the roster projects to stay healthy." />}

      <div className="space-y-4">
        {needs.data.map((n) => {
          const colors = SEVERITY_COLORS[n.severity] ?? SEVERITY_COLORS.MODERATE
          return (
            <Card key={n.position}>
              <div className="flex items-start justify-between gap-4">
                <div className="flex items-start gap-4">
                  <div
                    className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full text-lg font-bold"
                    style={{ backgroundColor: `${colors.hex}26`, color: colors.hex }}
                  >
                    {n.rank}
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-lg font-semibold text-ink-100">{n.label}</h3>
                      <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${colors.bg} ${colors.text}`}>
                        {n.severity}
                      </span>
                    </div>
                    <p className="text-sm text-ink-500">Critical by {n.critical_by_year}</p>
                  </div>
                </div>
                <div className="flex items-center gap-1 text-xs text-ink-500">
                  {CONFIDENCE_ICON[n.confidence]} {n.confidence} confidence
                </div>
              </div>
              <ul className="mt-4 space-y-1.5 pl-14 text-sm text-ink-300">
                {n.reasons.map((r, i) => (
                  <li key={i} className="flex gap-2">
                    <span className="text-ink-600">–</span>
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
            </Card>
          )
        })}
      </div>
    </div>
  )
}
