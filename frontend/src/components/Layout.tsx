import { NavLink, Outlet } from 'react-router-dom'
import clsx from 'clsx'
import { useTeamContext } from '../context/TeamContext'

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', icon: '📊' },
  { to: '/roster', label: 'Team Roster', icon: '📋' },
  { to: '/positions', label: 'Position Analysis', icon: '🧩' },
  { to: '/forecast', label: 'Future Forecast', icon: '📈' },
  { to: '/needs', label: 'Organizational Needs', icon: '🎯' },
  { to: '/contracts', label: 'Contract Decisions', icon: '📝' },
  { to: '/simulator', label: 'Roster Simulator', icon: '🧪' },
  { to: '/scenarios', label: 'Scenario Comparison', icon: '⚖️' },
]

export function Layout() {
  const { teams, selectedTeamId, setSelectedTeamId, loading } = useTeamContext()

  return (
    <div className="flex min-h-screen bg-surface-950 text-ink-100">
      <aside className="flex w-64 shrink-0 flex-col border-r border-surface-700 bg-surface-900">
        <div className="flex items-center gap-2 border-b border-surface-700 px-5 py-5">
          <span className="text-2xl">🏈</span>
          <div>
            <div className="text-lg font-bold leading-tight text-ink-100">Roster Architect</div>
            <div className="text-[11px] leading-tight text-ink-500">Front Office Intelligence</div>
          </div>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) =>
                clsx(
                  'flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-brand-500/15 text-brand-400'
                    : 'text-ink-300 hover:bg-surface-800 hover:text-ink-100',
                )
              }
            >
              <span className="text-base">{item.icon}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="border-t border-surface-700 px-5 py-4 text-[11px] leading-snug text-ink-600">
          Independent analytics portfolio project. Not affiliated with the NFL. See disclaimer in README.
        </div>
      </aside>

      <div className="flex min-h-screen flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-surface-700 bg-surface-900/60 px-8 py-4 backdrop-blur">
          <div>
            <h1 className="text-sm font-semibold uppercase tracking-wide text-ink-500">
              NFL Front Office Decision Intelligence
            </h1>
          </div>
          <div className="flex items-center gap-3">
            <label htmlFor="team-select" className="text-xs uppercase tracking-wide text-ink-500">
              Team
            </label>
            <select
              id="team-select"
              disabled={loading}
              value={selectedTeamId ?? ''}
              onChange={(e) => setSelectedTeamId(Number(e.target.value))}
              className="rounded-lg border border-surface-600 bg-surface-800 px-3 py-2 text-sm font-medium text-ink-100 outline-none focus:border-brand-500"
            >
              {teams.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name} ({t.abbreviation})
                </option>
              ))}
            </select>
          </div>
        </header>
        <main className="flex-1 px-8 py-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
