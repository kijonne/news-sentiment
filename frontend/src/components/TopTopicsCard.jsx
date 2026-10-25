import { useMemo } from 'react'
import { Hash } from 'lucide-react'
import { clsx } from 'clsx'
import { formatNumber, formatSigned } from '../utils/format'

/**
 * Карточка «Темы, формирующие повестку» — топ-5 тем с долей публикаций
 * и средним ат-баллом тональности.
 */
export default function TopTopicsCard({ topics, counts, totalArticles, loading, limit = 5 }) {
  const rows = useMemo(() => {
    const list = (Array.isArray(topics) ? topics : []).slice(0, limit)
    const total = Number(totalArticles) || 0
    return list.map((topic) => {
      const count = Number(counts?.[topic.topic]) || 0
      const share = total > 0 ? (count / total) * 100 : 0
      return { ...topic, count, share }
    })
  }, [topics, counts, totalArticles, limit])

  const maxShare = useMemo(
    () => Math.max(...rows.map((row) => row.share), 0),
    [rows],
  )

  return (
    <section className="flex flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[17px] font-bold leading-tight text-[var(--text-primary)]">
          Темы, формирующие повестку
        </h2>
        <span className="shrink-0 rounded-full border border-[var(--border)] px-2.5 py-1 text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
          Топ-{limit}
        </span>
      </div>

      {loading ? (
        <div className="mt-5 space-y-4">
          {[0, 1, 2, 3, 4].map((index) => (
            <div key={index} className="animate-pulse space-y-2">
              <div className="h-3 w-40 rounded bg-[var(--border-subtle)]" />
              <div className="h-1 w-full rounded bg-[var(--border-subtle)]" />
            </div>
          ))}
        </div>
      ) : rows.length === 0 ? (
        <div className="flex flex-1 items-center justify-center py-10 text-sm text-[var(--text-muted)]">
          Недостаточно данных за выбранный период
        </div>
      ) : (
        <ul className="mt-4 flex-1 space-y-3.5">
          {rows.map((row) => {
            const index = Number(row.index) || 0
            const ratio = maxShare > 0 ? (row.share / maxShare) * 100 : 0
            return (
              <li key={row.topic} className="flex items-center gap-3">
                <Hash
                  className="h-3 w-3 shrink-0 text-[var(--text-muted)]"
                  strokeWidth={2.4}
                  aria-hidden="true"
                />
                <div className="min-w-0 flex-1">
                  <div className="flex items-baseline justify-between gap-3">
                    <span className="truncate text-[13px] font-semibold text-[var(--text-primary)]">
                      {row.topic}
                    </span>
                    <span className="shrink-0 whitespace-nowrap text-[12px] tabular-nums text-[var(--text-muted)]">
                      <span className="text-[var(--text-secondary)]">{formatNumber(row.count)}</span>
                      <span className="mx-1">/</span>
                      {row.share.toFixed(1)}%
                    </span>
                  </div>
                  <div className="mt-1.5 h-1 w-full max-w-[195px] overflow-hidden rounded-full bg-[var(--mood-track)]">
                    <div
                      className="h-full rounded-full bg-[var(--mood-accent)] transition-all duration-500"
                      style={{ width: `${ratio}%` }}
                    />
                  </div>
                </div>
                <span
                  className={clsx(
                    'w-[52px] shrink-0 text-right text-[13px] font-semibold tabular-nums',
                    index > 0
                      ? 'text-[var(--mood-positive)]'
                      : index < 0
                        ? 'text-[var(--mood-negative)]'
                        : 'text-[var(--text-muted)]',
                  )}
                >
                  {formatSigned(index, 0)}
                </span>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
