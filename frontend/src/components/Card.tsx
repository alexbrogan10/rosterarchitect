import type { PropsWithChildren, ReactNode } from 'react'
import clsx from 'clsx'

export function Card({
  children,
  className,
  title,
  action,
}: PropsWithChildren<{ className?: string; title?: ReactNode; action?: ReactNode }>) {
  return (
    <div
      className={clsx(
        'rounded-xl border border-surface-700 bg-surface-800/60 p-5 shadow-lg shadow-black/20',
        className,
      )}
    >
      {(title || action) && (
        <div className="mb-4 flex items-center justify-between gap-3">
          {title && <h3 className="text-sm font-semibold uppercase tracking-wide text-ink-500">{title}</h3>}
          {action}
        </div>
      )}
      {children}
    </div>
  )
}
