import clsx from 'clsx'
import type { Status } from '../types'
import { STATUS_COLORS } from '../utils/format'

const LABELS: Record<Status, string> = {
  STRONG: 'Strong',
  MODERATE: 'Moderate',
  CONCERN: 'Concern',
  CRITICAL: 'Critical',
}

export function StatusBadge({ status, className }: { status: Status; className?: string }) {
  const colors = STATUS_COLORS[status] ?? STATUS_COLORS.MODERATE
  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ring-1',
        colors.text,
        colors.bg,
        colors.ring,
        className,
      )}
    >
      <span className="h-1.5 w-1.5 rounded-full" style={{ backgroundColor: colors.hex }} />
      {LABELS[status] ?? status}
    </span>
  )
}
