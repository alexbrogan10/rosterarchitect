import { Link, useParams } from 'react-router-dom'
import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { useFetch } from '../hooks/useFetch'
import { playersApi } from '../services/api'
import { CONFIDENCE_ICON, formatCurrency } from '../utils/format'

export function PlayerProfilePage() {
  const { playerId } = useParams<{ playerId: string }>()
  const id = Number(playerId)

  const player = useFetch(() => playersApi.get(id), [id])
  const value = useFetch(() => playersApi.value(id), [id])
  const projection = useFetch(() => playersApi.projection(id), [id])

  if (player.loading) return <LoadingState label="Loading player…" />
  if (player.error || !player.data) return <ErrorState message={player.error ?? 'Player not found.'} />

  const p = player.data
  const seasons = [...p.seasons].sort((a, b) => a.season - b.season)
  const latestContract = p.contracts.length
    ? [...p.contracts].sort((a, b) => b.end_year - a.end_year)[0]
    : null

  interface ChartPoint {
    year: number
    actual?: number
    projected?: number
  }
  const chartData: ChartPoint[] = [
    ...seasons.map((s): ChartPoint => ({ year: s.season, actual: s.overall_performance_score })),
    ...(projection.data
      ? projection.data.projections.map((pt): ChartPoint => ({ year: pt.year, projected: pt.projected_score }))
      : []),
  ]
  // Bridge the actual/projected lines so they connect visually.
  if (seasons.length && chartData.some((d) => d.projected !== undefined)) {
    const bridgeIndex = chartData.findIndex((d) => d.projected !== undefined)
    if (bridgeIndex > 0) chartData[bridgeIndex - 1] = { ...chartData[bridgeIndex - 1], projected: seasons[seasons.length - 1].overall_performance_score }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-ink-100">{p.name}</h2>
          <p className="text-sm text-ink-500">
            {p.position} · {p.team_name ?? 'Free Agent'} {p.team_abbreviation ? `(${p.team_abbreviation})` : ''}
          </p>
        </div>
        <Link to="/roster" className="text-sm text-brand-400 hover:underline">
          ← Back to Roster
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card title="Player Info">
          <dl className="space-y-2 text-sm">
            <Row label="Age" value={p.age} />
            <Row label="Experience" value={`${p.experience} yrs`} />
            <Row label="College" value={p.college ?? '—'} />
            <Row label="Height / Weight" value={p.height_in && p.weight_lb ? `${Math.floor(p.height_in / 12)}'${p.height_in % 12}" / ${p.weight_lb} lb` : '—'} />
            <Row label="Drafted" value={p.draft_year ? `${p.draft_year}, Round ${p.draft_round}` : 'Undrafted'} />
            <Row label="Depth Chart" value={`#${p.depth_chart_rank}`} />
          </dl>
        </Card>

        <Card title="Contract Status">
          {latestContract ? (
            <dl className="space-y-2 text-sm">
              <Row label="Status" value={latestContract.contract_status.replace('_', ' ')} />
              <Row label="Years" value={`${latestContract.start_year}–${latestContract.end_year}`} />
              <Row label="Annual Salary" value={formatCurrency(latestContract.annual_salary)} />
              <Row label="Guaranteed" value={formatCurrency(latestContract.guaranteed_money)} />
            </dl>
          ) : (
            <p className="text-sm text-ink-500">No contract on file.</p>
          )}
        </Card>

        <Card title="Player Value Score">
          {value.loading && <LoadingState />}
          {value.data && (
            <>
              <div className="mb-3 text-center text-4xl font-bold text-brand-400">{Math.round(value.data.value_score)}</div>
              <div className="space-y-2">
                {Object.entries(value.data.components).map(([k, v]) => (
                  <div key={k}>
                    <div className="mb-0.5 flex justify-between text-xs text-ink-500">
                      <span className="capitalize">{k.replace('_', ' ')}</span>
                      <span>{Math.round(v)}</span>
                    </div>
                    <div className="h-1.5 overflow-hidden rounded-full bg-surface-700">
                      <div className="h-full rounded-full bg-brand-500" style={{ width: `${Math.max(2, v)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
              <p className="mt-3 text-xs text-ink-500">Confidence: {CONFIDENCE_ICON[value.data.confidence]} {value.data.confidence}</p>
            </>
          )}
        </Card>
      </div>

      <Card title="Career Projection">
        <ResponsiveContainer width="100%" height={280}>
          <LineChart data={chartData} margin={{ top: 8, right: 16, left: -20, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-surface-700)" vertical={false} />
            <XAxis dataKey="year" tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
            <YAxis domain={[0, 100]} tick={{ fill: 'var(--color-ink-500)', fontSize: 12 }} axisLine={false} tickLine={false} />
            <Tooltip
              contentStyle={{ background: 'var(--color-surface-800)', border: '1px solid var(--color-surface-600)', borderRadius: 8 }}
              labelStyle={{ color: 'var(--color-ink-100)' }}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line type="monotone" dataKey="actual" name="Actual" stroke="#4fd1c5" strokeWidth={3} dot={{ r: 4 }} connectNulls={false} />
            <Line
              type="monotone"
              dataKey="projected"
              name="Projected"
              stroke="#fbbf24"
              strokeWidth={3}
              strokeDasharray="6 4"
              dot={{ r: 4 }}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
        {projection.data && (
          <>
            <p className="mt-2 text-xs italic text-ink-500">{projection.data.disclaimer}</p>
            <div className="mt-3 flex flex-wrap gap-3 text-xs text-ink-500">
              {projection.data.projections.map((pt) => (
                <span key={pt.year} className="rounded-full bg-surface-900 px-3 py-1">
                  {pt.year}: {CONFIDENCE_ICON[pt.confidence]} {pt.confidence.toLowerCase()} confidence
                </span>
              ))}
            </div>
          </>
        )}
      </Card>

      <Card title="Season-by-Season Performance">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-surface-700 text-xs uppercase tracking-wide text-ink-500">
                <th className="py-2 pr-3">Season</th>
                <th className="py-2 pr-3">Games</th>
                <th className="py-2 pr-3">Overall Score</th>
                <th className="py-2 pr-3">Key Metrics</th>
              </tr>
            </thead>
            <tbody>
              {[...seasons].reverse().map((s) => (
                <tr key={s.id} className="border-b border-surface-800/60 last:border-0">
                  <td className="py-2 pr-3 font-medium text-ink-100">{s.season}</td>
                  <td className="py-2 pr-3 text-ink-300">{s.games_played}</td>
                  <td className="py-2 pr-3 text-ink-300">{Math.round(s.overall_performance_score)}</td>
                  <td className="py-2 pr-3 text-ink-400">
                    {Object.entries(s.performance_metrics)
                      .slice(0, 4)
                      .map(([k, v]) => `${k.replace(/_/g, ' ')}: ${v}`)
                      .join(' · ')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  )
}

function Row({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="flex items-center justify-between">
      <dt className="text-ink-500">{label}</dt>
      <dd className="font-medium text-ink-200">{value}</dd>
    </div>
  )
}
