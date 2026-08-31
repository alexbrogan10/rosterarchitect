export function LoadingState({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 text-ink-500">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-surface-600 border-t-brand-400" />
      <span className="text-sm">{label}</span>
    </div>
  )
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-red-400/30 bg-red-400/10 px-5 py-4 text-sm text-red-300">
      {message}
    </div>
  )
}

export function EmptyState({ message }: { message: string }) {
  return <div className="rounded-xl border border-dashed border-surface-600 px-5 py-8 text-center text-sm text-ink-500">{message}</div>
}
