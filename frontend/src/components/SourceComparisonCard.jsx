import { useMemo } from 'react'
import { Newspaper } from 'lucide-react'

export default function SourceComparisonCard({ sources, loading }) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
        <div className="h-5 w-48 bg-[var(--border-subtle)] rounded mb-4 animate-pulse" />
        <div className="space-y-3">
          {[0, 1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="flex items-center gap-3 animate-pulse">
              <div className="h-4 w-24 bg-[var(--border-subtle)] rounded" />
              <div className="flex-1 h-4 bg-[var(--border-subtle)] rounded" />
            </div>
          ))}
        </div>
      </div>
    )
  }

  const displaySources = (Array.isArray(sources) ? sources : []).slice(0, 7)
  const maxTotal = Math.max(1, ...(Array.isArray(sources) ? sources : []).map((s) => s.positive + s.neutral + s.negative))

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Newspaper className="h-5 w-5 text-primary" />
          <h3 className="text-lg font-bold text-[var(--text-primary)]">Сравнение источников по тональности</h3>
        </div>
        <button type="button" className="text-xs font-medium text-primary hover:text-primary-hover transition-colors">
          Все источники →
        </button>
      </div>

      {displaySources.length === 0 ? (
        <div className="flex items-center justify-center h-40 text-sm text-[var(--text-muted)]">
          Недостаточно данных
        </div>
      ) : (
        <div className="space-y-3">
          {displaySources.map((source) => {
            const total = source.positive + source.neutral + source.negative
            const posPct = total > 0 ? (source.positive / total) * 100 : 0
            const neuPct = total > 0 ? (source.neutral / total) * 100 : 0
            const negPct = total > 0 ? (source.negative / total) * 100 : 0

            return (
              <div key={source.sourceName} className="flex items-center gap-3">
                <div className="w-28 min-w-[100px] text-xs font-medium text-[var(--text-secondary)] truncate" title={source.sourceName}>
                  {source.sourceName}
                </div>
                <div className="flex-1 h-5 overflow-hidden rounded-lg flex">
                  <div
                    className="h-full bg-emerald-500 transition-all duration-500"
                    style={{ width: `${posPct}%` }}
                    title={`Позитив: ${posPct.toFixed(1)}%`}
                  />
                  <div
                    className="h-full bg-slate-400 transition-all duration-500"
                    style={{ width: `${neuPct}%` }}
                    title={`Нейтральный: ${neuPct.toFixed(1)}%`}
                  />
                  <div
                    className="h-full bg-red-500 transition-all duration-500"
                    style={{ width: `${negPct}%` }}
                    title={`Негативный: ${negPct.toFixed(1)}%`}
                  />
                </div>
                <div className="w-12 text-right text-xs text-[var(--text-muted)] tabular-nums">
                  {total}
                </div>
              </div>
            )
          })}
          <div className="flex items-center justify-center gap-6 pt-3 border-t border-[var(--border-subtle)]">
            <span className="flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
              <span className="h-2 w-2 rounded-sm bg-emerald-500" />
              Позитивный
            </span>
            <span className="flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
              <span className="h-2 w-2 rounded-sm bg-slate-400" />
              Нейтральный
            </span>
            <span className="flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
              <span className="h-2 w-2 rounded-sm bg-red-500" />
              Негативный
            </span>
          </div>
        </div>
      )}
    </div>
  )
}