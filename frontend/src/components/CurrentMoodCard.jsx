import { TrendingUp, ArrowUp, Smile } from 'lucide-react'

export default function CurrentMoodCard({ index, change, loading }) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-6 animate-pulse">
        <div className="h-4 w-32 bg-[var(--border-subtle)] rounded mb-4" />
        <div className="h-12 w-20 bg-[var(--border-subtle)] rounded mb-2" />
        <div className="h-4 w-24 bg-[var(--border-subtle)] rounded" />
      </div>
    )
  }

  const isPositive = index > 0
  const isNeutral = index === 0
  const color = isPositive ? 'text-emerald-500' : isNeutral ? 'text-slate-400' : 'text-red-500'
  const changeColor = change >= 0 ? 'text-emerald-500' : 'text-red-500'
  const TrendIcon = change >= 0 ? ArrowUp : TrendingUp

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-6">
      <div className="flex items-center gap-2 mb-4">
        <div className="p-1.5 rounded-lg bg-primary-50 dark:bg-[#132A4A]">
          <Smile className="h-4 w-4 text-primary" />
        </div>
        <p className="text-sm font-medium text-[var(--text-secondary)]">Текущий индекс настроения</p>
      </div>
      <div className="flex items-baseline gap-3">
        <span className={`text-4xl font-bold tracking-tight ${color}`}>
          {index > 0 ? '+' : ''}{index}
        </span>
      </div>
      <div className="mt-2 flex items-center gap-1.5">
        <TrendIcon className={`h-4 w-4 ${changeColor}`} />
        <span className={`text-sm font-semibold ${changeColor}`}>
          {change >= 0 ? '+' : ''}{change}
        </span>
        <span className="text-xs text-[var(--text-muted)]">по сравнению с вчерашним днём</span>
      </div>
    </div>
  )
}