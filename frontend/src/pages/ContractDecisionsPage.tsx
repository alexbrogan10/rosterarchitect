import { useEffect, useState } from 'react'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { playersApi, teamsApi } from '../services/api'
import { formatCurrency } from '../utils/format'

const RECOMMENDATION_LABEL: Record<string, string> = {
  EXTEND: 'EXTEND',
  KEEP: 'KEEP',
  REPLACE_DRAFT: 'REPLACE THROUGH DRAFT',
  REPLACE_FREE_AGENCY: 'REPLACE THROUGH FREE AGENCY',
  REPLACE_INTERNAL: 'REPLACE INTERNALLY',
  TRADE: 'TRADE',
  RELEASE: 'RELEASE',
}

export function ContractDecisionsPage() {
  const { selectedTeamId } = useTeamContext()
  const [playerId, setPlayerId] = useState<number | null>(null)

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

  const decision = useFetch(() => {
    if (!playerId) return Promise.reject(new Error('no player'))
    return playersApi.contractAnalysis(playerId)
  }, [playerId])

  if (!selectedTeamId || roster.loading) return <LoadingState label="Loading roster…" />
  if (roster.error || !roster.data) return <ErrorState message={roster.error ?? 'Failed to load.'} />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Contract Decision Engine</h2>
        <p className="text-sm text-ink-500">Extend vs Replace — a transparent, rules-based comparison, not proprietary scouting.</p>
      </div>

      <Card>
        <label className="mb-2 block text-xs uppercase tracking-wide text-ink-500">Select a player</label>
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
                {p.position} #{p.depth_chart_rank} — {p.name} (age {p.age})
              </option>
            ))}
        </select>
      </Card>

      {decision.loading && <LoadingState label="Evaluating extend vs replace…" />}
      {decision.error && <ErrorState message={decision.error} />}
      {decision.data && (
        <>
          <Card className="border-brand-500/40 bg-brand-500/5">
            <div className="text-xs uppercase tracking-wide text-brand-400">Recommendation</div>
            <div className="mt-1 text-2xl font-bold text-ink-100">
              {RECOMMENDATION_LABEL[decision.data.recommendation] ?? decision.data.recommendation}
            </div>
            <ul className="mt-3 space-y-1.5 text-sm text-ink-300">
              {decision.data.reasoning.map((r, i) => (
                <li key={i} className="flex gap-2">
                  <span className="text-brand-400">•</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </Card>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
            <OptionCard
              title="Option A: Extend"
              score={decision.data.extend.score}
              highlight={decision.data.recommendation === 'EXTEND'}
              rows={[
                ['Projected Yr+2 Performance', Math.round(decision.data.extend.projected_performance_yr2)],
                ['Est. Annual Cost', formatCurrency(decision.data.extend.estimated_annual_cost)],
                ['Age Risk', decision.data.extend.age_risk],
                ['Decline Risk', decision.data.extend.decline_risk],
              ]}
            />
            <OptionCard
              title="Option B: Replace via Draft"
              score={decision.data.draft.score}
              highlight={decision.data.recommendation === 'REPLACE_DRAFT'}
              rows={[
                ['Draft Capital Needed', decision.data.draft.draft_capital_required],
                ['Expected Rookie Perf.', Math.round(decision.data.draft.expected_rookie_performance)],
                ['Cost Savings', formatCurrency(decision.data.draft.cost_savings)],
                ['Risk', decision.data.draft.risk],
              ]}
            />
            <OptionCard
              title="Option C: Replace via Free Agency"
              score={decision.data.free_agency.score}
              highlight={decision.data.recommendation === 'REPLACE_FREE_AGENCY'}
              rows={[
                ['Est. Annual Cost', formatCurrency(decision.data.free_agency.estimated_annual_cost)],
                ['Expected Performance', Math.round(decision.data.free_agency.expected_performance)],
                ['Market Alternatives', decision.data.free_agency.market_alternatives],
                ['Risk', decision.data.free_agency.risk],
              ]}
            />
            <OptionCard
              title="Option D: Internal Replacement"
              score={decision.data.internal.score}
              highlight={decision.data.recommendation === 'REPLACE_INTERNAL'}
              rows={[
                ['Candidate', decision.data.internal.candidate_name ?? 'None on roster'],
                ['Candidate Score', decision.data.internal.candidate_score ? Math.round(decision.data.internal.candidate_score) : '—'],
                ['Readiness', decision.data.internal.readiness],
              ]}
            />
          </div>
        </>
      )}
    </div>
  )
}

function OptionCard({
  title,
  score,
  rows,
  highlight,
}: {
  title: string
  score: number
  rows: [string, string | number][]
  highlight: boolean
}) {
  return (
    <Card className={highlight ? 'border-brand-500/60 ring-1 ring-brand-500/30' : undefined}>
      <div className="mb-3 flex items-center justify-between">
        <h4 className="text-sm font-semibold text-ink-100">{title}</h4>
        <span className="text-lg font-bold text-brand-400">{Math.round(score)}</span>
      </div>
      <dl className="space-y-2 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="flex items-center justify-between">
            <dt className="text-ink-500">{label}</dt>
            <dd className="font-medium text-ink-200">{value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  )
}
