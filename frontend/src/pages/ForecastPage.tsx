import { useState } from 'react'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { StatusBadge } from '../components/StatusBadge'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { teamsApi } from '../services/api'

export function ForecastPage() {
  const { selectedTeamId } = useTeamContext()
  const [selected, setSelected] = useState<string | null>(null)

  const forecast = useFetch(
    () => (selectedTeamId ? teamsApi.forecast(selectedTeamId) : Promise.reject(new Error('no team'))),
    [selectedTeamId],
  )

  if (!selectedTeamId || forecast.loading) return <LoadingState label="Projecting the roster forward…" />
  if (forecast.error || !forecast.data) return <ErrorState message={forecast.error ?? 'Failed to load.'} />

  const active = forecast.data.positions.find((p) => p.position === selected) ?? forecast.data.positions[0]

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Future Roster Forecast</h2>
        <p className="text-sm text-ink-500">
          Projected 0-3 seasons forward, assuming no further roster moves — contracts run out, players age, and no
          replacements are added.
        </p>
      </div>

      <Card title="Overall Roster Health Trajectory">
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={forecast.data.overall_by_year} margin={{ top: 8, right: 16, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-700)" vertical={false} />
            <XAxis dataKey="year" tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
            <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ background: 'var(--color-surface-800)', border: '1px solid var(--color-surface-600)', borderRadius: 8 }}
              labelStyle={{ color: 'var(--color-ink-100)' }}
            />
            <Line type="monotone" dataKey="score" stroke="#4fd1c5" strokeWidth={3} dot={{ r: 4 }} />
          </LineChart>
        </ResponsiveContainer>
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[280px_1fr]">
        <Card className="!p-2">
          <ul className="space-y-1">
            {forecast.data.positions.map((p) => {
              const last = p.years[p.years.length - 1]
              return (
                <li key={p.position}>
                  <button
                    onClick={() => setSelected(p.position)}
                    className={`flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-left text-sm transition-colors ${
                      p.position === active.position ? 'bg-brand-500/15 text-brand-400' : 'text-ink-300 hover:bg-surface-800'
                    }`}
                  >
                    <span className="font-medium">{p.label}</span>
                    <StatusBadge status={last.status} />
                  </button>
                </li>
              )
            })}
          </ul>
        </Card>

        <div className="space-y-6">
          <Card title={`${active.label}: ${forecast.data.base_season}-${forecast.data.base_season + 3}`}>
            <ResponsiveContainer width="100%" height={220}>
              <LineChart data={active.years} margin={{ top: 8, right: 16, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-700)" vertical={false} />
                <XAxis dataKey="year" tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
                <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ background: 'var(--color-surface-800)', border: '1px solid var(--color-surface-600)', borderRadius: 8 }}
                  labelStyle={{ color: 'var(--color-ink-100)' }}
                />
                <Line type="monotone" dataKey="score" stroke="#2bb8ab" strokeWidth={3} dot={{ r: 5 }} />
              </LineChart>
            </ResponsiveContainer>

            <div className="mt-4 grid grid-cols-4 gap-3">
              {active.years.map((y) => (
                <div key={y.year} className="rounded-lg border border-surface-700 bg-surface-900/50 p-3 text-center">
                  <div className="text-xs text-ink-500">{y.year}</div>
                  <div className="text-xl font-bold text-ink-100">{Math.round(y.score)}</div>
                  <StatusBadge status={y.status} className="mt-1" />
                </div>
              ))}
            </div>
          </Card>

          <Card title="Insight">
            <p className="text-sm leading-relaxed text-ink-200">{active.insight}</p>
          </Card>
        </div>
      </div>
    </div>
  )
}
