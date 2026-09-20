import { useMemo } from 'react'
import { TrendingUp, TrendingDown, Smile, Frown, Meh, ArrowUp } from 'lucide-react'

export default function SentimentSummaryCards({ positive, negative, neutral, loading }) {
  const config = useMemo(() => {
    const values = loading ? [0, 0, 0] : [positive, negative, neutral]
    return [
      { label: 'Позитивные', icon: Smile, value: values[0], color: 'text-emerald-500', bgColor: 'bg-emerald-50 dark:bg-[#0D2A1C]', progressColor: 'bg-emerald-500', trendDir: 'up', trendValue: 4 },
      { label: 'Негативные', icon: Frown, value: values[1], color: 'text-red-500', bgColor: 'bg-red-50 dark:bg-[#2A1217]', progressColor: 'bg-red-500', trendDir: 'down', trendValue: 2 },
      { label: 'Нейтральные', icon: Meh, value: values[2], color: 'text-slate-400', bgColor: 'bg-slate-100 dark:bg-[#1E293B]', progressColor: 'bg-slate-400', trendDir: 'down', trendValue: 2 },
    ]
  }, [positive, negative, neutral, loading])

  if (loading) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[0, 1, 2].map((i) => (
          <div key={i} className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-6 animate-pulse">
            <div className="h-4 w-24 bg-[var(--border-subtle)] rounded mb-4" />
            <div className="h-8 w-16 bg-[var(--border-subtle)] rounded mb-4" />
            <div className="h-2 w-full bg-[var(--border-subtle)] rounded" />
          </div>
        ))}
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      {config.map(({ label, icon: Icon, value, color, bgColor, progressColor, trendDir, trendValue }) => {
        const TrendIcon = trendDir === 'up' ? TrendingUp : TrendingDown
        const rounded = Math.min(Math.max(value, 0), 100)
        return (
          <div key={label} className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-6">
            <div className="flex items-center gap-3 mb-4">
              <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${bgColor} ${color}`}>
                <Icon className="h-5 w-5" strokeWidth={2.2} />
              </div>
              <div>
                <p className="text-sm font-medium text-[var(--text-secondary)]">{label}</p>
                <p className={`text-2xl font-bold tracking-tight ${color}`}>{Math.round(rounded)}%</p>
              </div>
            </div>
            <div className="flex items-center gap-1.5 mb-3">
              <TrendIcon className={`h-3.5 w-3.5 ${color}`} />
              <span className={`text-xs font-semibold ${color}`}>
                {trendDir === 'up' ? '+' : '-'}{trendValue}%
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--neutral-bg)]" role="progressbar" aria-label={`${label}: ${Math.round(rounded)}%`} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(rounded)}>
              <div className={`h-full rounded-full transition-all duration-500 ${progressColor}`} style={{ width: `${rounded}%` }} />
            </div>
          </div>
        )
      })}
    </div>
  )
}