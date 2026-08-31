import { useEffect, useState } from 'react'
import clsx from 'clsx'
import { Card } from '../components/Card'
import { ErrorState, LoadingState } from '../components/LoadingState'
import { useTeamContext } from '../context/TeamContext'
import { useFetch } from '../hooks/useFetch'
import { simulateApi, teamsApi } from '../services/api'
import type { Player, SimulationImpact, Team } from '../types'
import { formatCurrency, signed } from '../utils/format'

const POSITIONS = ['QB', 'RB', 'WR', 'TE', 'OL', 'DL', 'EDGE', 'LB', 'CB', 'S', 'ST']
const TABS = ['sign', 'trade', 'draft'] as const
type Tab = (typeof TABS)[number]

export function SimulatorPage() {
  const { selectedTeamId, teams } = useTeamContext()
  const [tab, setTab] = useState<Tab>('sign')
  const [result, setResult] = useState<SimulationImpact | null>(null)

  if (!selectedTeamId) return <LoadingState label="Loading…" />

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-ink-100">Roster Move Simulator</h2>
        <p className="text-sm text-ink-500">
          Every simulation runs against a scratch copy of the roster — nothing here is saved.
        </p>
      </div>

      <div className="flex gap-2">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => {
              setTab(t)
              setResult(null)
            }}
            className={clsx(
              'rounded-lg px-4 py-2 text-sm font-medium capitalize transition-colors',
              tab === t ? 'bg-brand-500 text-surface-950' : 'bg-surface-800 text-ink-300 hover:bg-surface-700',
            )}
          >
            {t === 'sign' ? 'Free Agent Signing' : t === 'trade' ? 'Trade' : 'Draft'}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {tab === 'sign' && <SignForm teamId={selectedTeamId} onResult={setResult} />}
        {tab === 'trade' && <TradeForm teamId={selectedTeamId} teams={teams} onResult={setResult} />}
        {tab === 'draft' && <DraftForm teamId={selectedTeamId} onResult={setResult} />}

        <ResultPanel result={result} />
      </div>
    </div>
  )
}

function ResultPanel({ result }: { result: SimulationImpact | null }) {
  if (!result) {
    return (
      <Card title="Projected Impact">
        <p className="text-sm text-ink-500">Run a simulation to see the projected roster impact here.</p>
      </Card>
    )
  }
  return (
    <Card title="Projected Impact">
      <div className="grid grid-cols-2 gap-4">
        <Metric label="Roster Score Before" value={result.before_roster_score} />
        <Metric label="Roster Score After" value={result.after_roster_score} highlight />
        <Metric label="Position Before" value={result.position_before} />
        <Metric label="Position After" value={result.position_after} highlight />
      </div>
      <div className="mt-4 rounded-lg border border-surface-700 bg-surface-900/50 p-3 text-center">
        <div className="text-xs uppercase tracking-wide text-ink-500">Net Roster Impact</div>
        <div className={clsx('text-2xl font-bold', result.delta >= 0 ? 'text-emerald-400' : 'text-red-400')}>
          {signed(result.delta)}
        </div>
      </div>
      <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
        <div>
          <div className="text-ink-500">Cap Impact (Yr 1)</div>
          <div className="font-semibold text-ink-100">{formatCurrency(result.cap_impact_current_year)}</div>
        </div>
        <div>
          <div className="text-ink-500">Cap Impact (Total)</div>
          <div className="font-semibold text-ink-100">{formatCurrency(result.cap_impact_total)}</div>
        </div>
      </div>
      <ul className="mt-4 space-y-1.5 text-sm text-ink-300">
        {result.notes.map((n, i) => (
          <li key={i} className="flex gap-2">
            <span className="text-brand-400">•</span>
            <span>{n}</span>
          </li>
        ))}
      </ul>
    </Card>
  )
}

function Metric({ label, value, highlight }: { label: string; value: number; highlight?: boolean }) {
  return (
    <div>
      <div className="text-xs text-ink-500">{label}</div>
      <div className={clsx('text-xl font-bold', highlight ? 'text-brand-400' : 'text-ink-100')}>
        {Math.round(value)}
      </div>
    </div>
  )
}

function SignForm({ teamId, onResult }: { teamId: number; onResult: (r: SimulationImpact) => void }) {
  const [position, setPosition] = useState('CB')
  const [name, setName] = useState('Free Agent Target')
  const [age, setAge] = useState(27)
  const [projectedScore, setProjectedScore] = useState(78)
  const [years, setYears] = useState(3)
  const [salary, setSalary] = useState(12_000_000)
  const [guaranteed, setGuaranteed] = useState(18_000_000)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function submit() {
    setLoading(true)
    setError(null)
    try {
      const result = await simulateApi.sign({
        team_id: teamId, position, prospect_name: name, age,
        projected_score: projectedScore, contract_years: years,
        annual_salary: salary, guaranteed_money: guaranteed,
      })
      onResult(result)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Simulation failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card title="Free Agent Signing">
      <div className="space-y-3">
        <Field label="Prospect Name">
          <input value={name} onChange={(e) => setName(e.target.value)} className={inputClass} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Position">
            <select value={position} onChange={(e) => setPosition(e.target.value)} className={inputClass}>
              {POSITIONS.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </Field>
          <Field label="Age">
            <input type="number" value={age} onChange={(e) => setAge(Number(e.target.value))} className={inputClass} />
          </Field>
        </div>
        <Field label={`Projected Performance (${projectedScore}/100)`}>
          <input type="range" min={20} max={99} value={projectedScore} onChange={(e) => setProjectedScore(Number(e.target.value))} className="w-full accent-brand-500" />
        </Field>
        <div className="grid grid-cols-3 gap-3">
          <Field label="Years">
            <input type="number" value={years} onChange={(e) => setYears(Number(e.target.value))} className={inputClass} />
          </Field>
          <Field label="Annual Salary">
            <input type="number" value={salary} step={500000} onChange={(e) => setSalary(Number(e.target.value))} className={inputClass} />
          </Field>
          <Field label="Guaranteed">
            <input type="number" value={guaranteed} step={500000} onChange={(e) => setGuaranteed(Number(e.target.value))} className={inputClass} />
          </Field>
        </div>
        {error && <ErrorState message={error} />}
        <button onClick={submit} disabled={loading} className={buttonClass}>
          {loading ? 'Simulating…' : 'Simulate Signing'}
        </button>
      </div>
    </Card>
  )
}

function DraftForm({ teamId, onResult }: { teamId: number; onResult: (r: SimulationImpact) => void }) {
  const [position, setPosition] = useState('EDGE')
  const [name, setName] = useState('Draft Prospect')
  const [round, setRound] = useState(1)
  const [grade, setGrade] = useState(75)
  const [pickId, setPickId] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const picks = useFetch(() => teamsApi.draftPicks(teamId), [teamId])

  useEffect(() => {
    if (picks.data) {
      const match = picks.data.find((p) => p.round === round)
      setPickId(match?.id ?? null)
    }
  }, [picks.data, round])

  async function submit() {
    setLoading(true)
    setError(null)
    try {
      const result = await simulateApi.draft({
        team_id: teamId, round, prospect_position: position, prospect_name: name,
        prospect_grade: grade, draft_pick_id: pickId,
      })
      onResult(result)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Simulation failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card title="Draft Simulator">
      <div className="space-y-3">
        <Field label="Prospect Name">
          <input value={name} onChange={(e) => setName(e.target.value)} className={inputClass} />
        </Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Position">
            <select value={position} onChange={(e) => setPosition(e.target.value)} className={inputClass}>
              {POSITIONS.map((p) => (
                <option key={p} value={p}>{p}</option>
              ))}
            </select>
          </Field>
          <Field label="Round">
            <select value={round} onChange={(e) => setRound(Number(e.target.value))} className={inputClass}>
              {[1, 2, 3, 4, 5, 6, 7].map((r) => (
                <option key={r} value={r}>Round {r}</option>
              ))}
            </select>
          </Field>
        </div>
        <Field label={`Draft Grade (${grade}/100)`}>
          <input type="range" min={30} max={99} value={grade} onChange={(e) => setGrade(Number(e.target.value))} className="w-full accent-brand-500" />
        </Field>
        {picks.data && (
          <p className="text-xs text-ink-500">
            {pickId ? `Using an available Round ${round} pick.` : `No available Round ${round} pick found — simulation will proceed without consuming one.`}
          </p>
        )}
        {error && <ErrorState message={error} />}
        <button onClick={submit} disabled={loading} className={buttonClass}>
          {loading ? 'Simulating…' : 'Simulate Draft Pick'}
        </button>
      </div>
    </Card>
  )
}

function TradeForm({ teamId, teams, onResult }: { teamId: number; teams: Team[]; onResult: (r: SimulationImpact) => void }) {
  const otherTeams = teams.filter((t) => t.id !== teamId)
  const [otherTeamId, setOtherTeamId] = useState<number | null>(otherTeams[0]?.id ?? null)
  const [outPlayerId, setOutPlayerId] = useState<number | null>(null)
  const [inPlayerId, setInPlayerId] = useState<number | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!otherTeamId && otherTeams[0]) setOtherTeamId(otherTeams[0].id)
  }, [otherTeams, otherTeamId])

  const ownRoster = useFetch(() => teamsApi.roster(teamId), [teamId])
  const otherRoster = useFetch(
    () => (otherTeamId ? teamsApi.roster(otherTeamId) : Promise.reject(new Error('no team'))),
    [otherTeamId],
  )

  async function submit() {
    setLoading(true)
    setError(null)
    try {
      const result = await simulateApi.trade({
        team_id: teamId,
        other_team_id: otherTeamId,
        assets_out: outPlayerId ? [{ player_id: outPlayerId }] : [],
        assets_in: inPlayerId ? [{ player_id: inPlayerId }] : [],
      })
      onResult(result)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Simulation failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <Card title="Trade Simulator">
      <div className="space-y-3">
        <Field label="Trade Partner">
          <select
            value={otherTeamId ?? ''}
            onChange={(e) => {
              setOtherTeamId(Number(e.target.value))
              setInPlayerId(null)
            }}
            className={inputClass}
          >
            {otherTeams.map((t) => (
              <option key={t.id} value={t.id}>{t.name}</option>
            ))}
          </select>
        </Field>
        <Field label="You Send">
          <PlayerSelect players={ownRoster.data} value={outPlayerId} onChange={setOutPlayerId} />
        </Field>
        <Field label="You Receive">
          <PlayerSelect players={otherRoster.data} value={inPlayerId} onChange={setInPlayerId} />
        </Field>
        {error && <ErrorState message={error} />}
        <button onClick={submit} disabled={loading || !outPlayerId || !inPlayerId} className={buttonClass}>
          {loading ? 'Simulating…' : 'Simulate Trade'}
        </button>
      </div>
    </Card>
  )
}

function PlayerSelect({ players, value, onChange }: { players: Player[] | null; value: number | null; onChange: (id: number) => void }) {
  return (
    <select value={value ?? ''} onChange={(e) => onChange(Number(e.target.value))} className={inputClass}>
      <option value="">Select a player…</option>
      {(players ?? []).map((p) => (
        <option key={p.id} value={p.id}>{p.position} — {p.name} (age {p.age})</option>
      ))}
    </select>
  )
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs uppercase tracking-wide text-ink-500">{label}</span>
      {children}
    </label>
  )
}

const inputClass = 'w-full rounded-lg border border-surface-600 bg-surface-900 px-3 py-2 text-sm outline-none focus:border-brand-500'
const buttonClass = 'w-full rounded-lg bg-brand-500 px-4 py-2.5 text-sm font-semibold text-surface-950 transition-colors hover:bg-brand-400 disabled:cursor-not-allowed disabled:opacity-50'
