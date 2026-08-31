import type { Status } from '../types'

export const STATUS_COLORS: Record<Status, { text: string; bg: string; ring: string; hex: string }> = {
  STRONG: { text: 'text-emerald-400', bg: 'bg-emerald-400/15', ring: 'ring-emerald-400/30', hex: '#34d399' },
  MODERATE: { text: 'text-amber-400', bg: 'bg-amber-400/15', ring: 'ring-amber-400/30', hex: '#fbbf24' },
  CONCERN: { text: 'text-orange-400', bg: 'bg-orange-400/15', ring: 'ring-orange-400/30', hex: '#fb923c' },
  CRITICAL: { text: 'text-red-400', bg: 'bg-red-400/15', ring: 'ring-red-400/30', hex: '#f87171' },
}

export const SEVERITY_COLORS: Record<string, { text: string; bg: string; hex: string }> = {
  CRITICAL: { text: 'text-red-400', bg: 'bg-red-400/15', hex: '#f87171' },
  MAJOR: { text: 'text-orange-400', bg: 'bg-orange-400/15', hex: '#fb923c' },
  MODERATE: { text: 'text-amber-400', bg: 'bg-amber-400/15', hex: '#fbbf24' },
  MINOR: { text: 'text-sky-400', bg: 'bg-sky-400/15', hex: '#38bdf8' },
}

export const CONFIDENCE_ICON: Record<string, string> = {
  HIGH: '🟢',
  MODERATE: '🟡',
  LOW: '🔴',
}

export function formatCurrency(value: number): string {
  if (Math.abs(value) >= 1_000_000) {
    return `$${(value / 1_000_000).toFixed(1)}M`
  }
  if (Math.abs(value) >= 1_000) {
    return `$${(value / 1_000).toFixed(0)}K`
  }
  return `$${value.toFixed(0)}`
}

export function formatScore(value: number): string {
  return Math.round(value).toString()
}

export function signed(value: number): string {
  return value > 0 ? `+${value.toFixed(1)}` : value.toFixed(1)
}
