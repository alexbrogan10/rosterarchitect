import { RadialBar, RadialBarChart } from 'recharts'
import type { Status } from '../types'
import { STATUS_COLORS } from '../utils/format'

export function ScoreRing({ score, status, size = 140 }: { score: number; status: Status; size?: number }) {
  const color = (STATUS_COLORS[status] ?? STATUS_COLORS.MODERATE).hex
  const data = [{ name: 'score', value: score, fill: color }]
  return (
    <div className="relative" style={{ width: size, height: size }}>
      <RadialBarChart
        width={size}
        height={size}
        cx="50%"
        cy="50%"
        innerRadius="72%"
        outerRadius="100%"
        barSize={10}
        data={data}
        startAngle={90}
        endAngle={-270}
      >
        <RadialBar dataKey="value" background={{ fill: 'var(--color-surface-700)' }} cornerRadius={8} max={100} />
      </RadialBarChart>
      <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold text-ink-100">{Math.round(score)}</span>
        <span className="text-[11px] uppercase tracking-wide text-ink-500">/ 100</span>
      </div>
    </div>
  )
}
