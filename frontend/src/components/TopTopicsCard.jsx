import { useMemo } from 'react'
import { ArrowUp, ArrowDown } from 'lucide-react'

export default function TopTopicsCard({ topics, loading }) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
        <div className="flex justify-between mb-4">
          <div className="h-5 w-32 bg-[var(--border-subtle)] rounded animate-pulse" />
          <div className="h-4 w-20 bg-[var(--border-subtle)] rounded animate-pulse" />
        </div>
        <div className="space-y-3">
          {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (
            <div key={i} className="flex items-center gap-4 animate-pulse">
              <div className="h-4 w-4 bg-[var(--border-subtle)] rounded" />
              <div className="h-4 w-32 bg-[var(--border-subtle)] rounded" />
              <div className="h-4 w-12 bg-[var(--border-subtle)] rounded" />
              <div className="h-4 w-8 bg-[var(--border-subtle)] rounded" />
            </div>
          ))}
        </div>
      </div>
    )
  }

  const displayTopics = (Array.isArray(topics) ? topics : []).slice(0, 8)

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-bold text-[var(--text-primary)]">Топ тем</h3>
        <button type="button" className="text-xs font-medium text-primary hover:text-primary-hover transition-colors">
          Все темы →
        </button>
      </div>

      {displayTopics.length === 0 ? (
        <div className="flex items-center justify-center h-40 text-sm text-[var(--text-muted)]">
          Недостаточно данных
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-[var(--border)]">
                <th className="pb-2 pl-2 text-left text-xs font-medium text-[var(--text-muted)] w-8">#</th>
                <th className="pb-2 text-left text-xs font-medium text-[var(--text-muted)]">Тема</th>
                <th className="pb-2 text-right text-xs font-medium text-[var(--text-muted)]">Индекс</th>
                <th className="pb-2 text-right text-xs font-medium text-[var(--text-muted)]">Trend</th>
              </tr>
            </thead>
            <tbody>
              {displayTopics.map((topic, index) => {
                const isPositive = topic.index > 0
                const isNegative = topic.index < 0
                const indexColor = isPositive ? 'text-emerald-500' : isNegative ? 'text-red-500' : 'text-slate-400'
                const TrendIcon = topic.trend >= 0 ? ArrowUp : ArrowDown
                const trendColor = topic.trend >= 0 ? 'text-emerald-500' : 'text-red-500'

                return (
                  <tr key={topic.topic || index} className="border-b border-[var(--border-subtle)] last:border-0">
                    <td className="py-2.5 pl-2 text-[var(--text-muted)]">{index + 1}</td>
                    <td className="py-2.5 font-medium text-[var(--text-primary)] truncate">
                      {topic.topic || '—'}
                    </td>
                    <td className={`py-2.5 text-right font-semibold ${indexColor}`}>
                      {topic.index > 0 ? '+' : ''}{topic.index}
                    </td>
                    <td className={`py-2.5 text-right ${trendColor}`}>
                      <span className="inline-flex items-center gap-0.5">
                        {topic.trend > 0 ? '+' : ''}{topic.trend}
                        <TrendIcon className="h-3 w-3" />
                      </span>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}