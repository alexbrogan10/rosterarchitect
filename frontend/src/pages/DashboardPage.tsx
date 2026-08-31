import { Link } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from '../components/Card'
import { EmptyState, ErrorState, LoadingState } from '../components/LoadingState'
import { ScoreRing } from '../components/ScoreRing'
import { StatusBadge } from '../components/StatusBadge'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { teamsApi } from '../services/api'
import { STATUS_COLORS } from '../utils/format'

export function DashboardPage() {
  const { selectedTeamId, selectedTeam } = useTeamContext()

  const health = useFetch(
    () => (selectedTeamId ? teamsApi.health(selectedTeamId) : Promise.reject(new Error('no team'))),
    [selectedTeamId],
  )
  const alerts = useFetch(
    () => (selectedTeamId ? teamsApi.alerts(selectedTeamId) : Promise.reject(new Error('no team'))),
    [selectedTeamId],
  )

  if (!selectedTeamId) return <LoadingState label="Loading teams…" />
  if (health.loading) return <LoadingState label="Crunching roster health…" />
  if (health.error || !health.data) return <ErrorState message={health.error ?? 'Failed to load.'} />

  const { overall_score, status, position_scores } = health.data
  const chartData = position_scores.map((p) => ({ ...p, fill: STATUS_COLORS[p.status].hex }))

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">{selectedTeam?.name ?? 'Executive Dashboard'}</h2>
        <p className="text-sm text-ink-500">
          {selectedTeam?.conference} Conference · {selectedTeam?.division}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card title="Overall Roster Health Score" className="flex flex-col items-center justify-center gap-3">
          <ScoreRing score={overall_score} status={status} size={160} />
          <StatusBadge status={status} />
          <p className="text-center text-xs text-ink-500">
            Blends starter quality, depth, age, contract stability, and future outlook across all 11 position
            groups.
          </p>
        </Card>

        <Card title="Position Group Scores" className="lg:col-span-2">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={chartData} margin={{ top: 4, right: 8, left: -20, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-700)" vertical={false} />
              <XAxis dataKey="position" tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: 'var(--color-surface-800)', border: '1px solid var(--color-surface-600)', borderRadius: 8 }}
                labelStyle={{ color: 'var(--color-ink-100)' }}
                formatter={(value, _name, entry) => [`${value} (${entry.payload.status})`, entry.payload.label]}
              />
              <Bar dataKey="score" radius={[6, 6, 0, 0]}>
                {chartData.map((entry) => (
                  <Cell key={entry.position} fill={entry.fill} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card title="Position Breakdown">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6">
          {position_scores.map((p) => (
            <Link
              key={p.position}
              to="/positions"
              className="rounded-lg border border-surface-700 bg-surface-900/60 p-3 transition-colors hover:border-brand-500"
            >
              <div className="text-xs font-semibold uppercase tracking-wide text-ink-500">{p.position}</div>
              <div className="mt-1 text-xl font-bold text-ink-100">{Math.round(p.score)}</div>
              <StatusBadge status={p.status} className="mt-2" />
            </Link>
          ))}
        </div>
      </Card>

      <Card title="Roster Alerts">
        {alerts.loading && <LoadingState label="Scanning for alerts…" />}
        {alerts.error && <ErrorState message={alerts.error} />}
        {alerts.data && alerts.data.length === 0 && <EmptyState message="No active alerts for this roster." />}
        {alerts.data && alerts.data.length > 0 && (
          <ul className="space-y-2">
            {alerts.data.map((a) => (
              <li
                key={a.id}
                className="flex items-start gap-3 rounded-lg border border-surface-700 bg-surface-900/50 px-4 py-3"
              >
                <span className="text-lg leading-none">{a.icon}</span>
                <div>
                  <div className="text-sm font-semibold text-ink-100">{a.title}</div>
                  <div className="text-sm text-ink-400">{a.message}</div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
