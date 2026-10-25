import { clsx } from 'clsx'
import { ChevronRight } from 'lucide-react'
import { formatNumber, formatSigned } from '../utils/format'

const BAR_COLORS = {
  positive: 'var(--mood-positive)',
  negative: 'var(--mood-negative)',
  neutral: 'var(--mood-neutral)',
}

const getInitials = (name = '') =>
  name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('') || '—'

/**
 * Карточка «Сравнение источников» — доля тональности и средний ат-балл
 * по каждому источнику за период.
 */
export default function SourceComparisonCard({ sources, loading, limit = 5, onOpenAll }) {
  const rows = (Array.isArray(sources) ? sources : []).slice(0, limit)

  return (
    <section className="flex flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[17px] font-bold leading-tight text-[var(--text-primary)]">
          Сравнение источников
        </h2>
        <span className="shrink-0 text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
          Средний ат-балл × 100
        </span>
      </div>

      {loading ? (
        <div className="mt-5 space-y-4">
          {[0, 1, 2, 3, 4].map((index) => (
            <div key={index} className="flex animate-pulse items-center gap-3">
              <div className="h-7 w-7 rounded-lg bg-[var(--border-subtle)]" />
              <div className="h-3 w-32 rounded bg-[var(--border-subtle)]" />
              <div className="h-1.5 flex-1 rounded-full bg-[var(--border-subtle)]" />
            </div>
          ))}
        </div>
      ) : rows.length === 0 ? (
        <div className="flex flex-1 items-center justify-center py-10 text-sm text-[var(--text-muted)]">
          Недостаточно данных за выбранный период
        </div>
      ) : (
        <ul className="mt-5 space-y-4">
          {rows.map((source) => {
            const positive = Number(source.positive_count) || 0
            const negative = Number(source.negative_count) || 0
            const neutral = Number(source.neutral_count) || 0
            const total = positive + negative + neutral
            const share = (value) => (total > 0 ? (value / total) * 100 : 0)
            const index = (Number(source.avg_score) || 0) * 100

            return (
              <li key={source.source_id ?? source.source_name} className="flex items-center gap-3">
                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[var(--mood-surface-2)] text-[10px] font-bold text-[var(--text-secondary)]">
                  {getInitials(source.source_name)}
                </span>

                <div className="w-[150px] shrink-0 min-w-0">
                  <p className="truncate text-[13px] font-semibold text-[var(--text-primary)]">
                    {source.source_name}
                  </p>
                  <p className="text-[11px] text-[var(--text-muted)]">
                    {formatNumber(total)} публикаций
                  </p>
                </div>

                <div className="flex h-1.5 min-w-0 flex-1 overflow-hidden rounded-full">
                  <div
                    className="h-full transition-all duration-500"
                    style={{ width: `${share(positive)}%`, backgroundColor: BAR_COLORS.positive }}
                    title={`Позитив: ${share(positive).toFixed(1)}%`}
                  />
                  <div
                    className="h-full transition-all duration-500"
                    style={{ width: `${share(negative)}%`, backgroundColor: BAR_COLORS.negative }}
                    title={`Негатив: ${share(negative).toFixed(1)}%`}
                  />
                  <div
                    className="h-full transition-all duration-500"
                    style={{ width: `${share(neutral)}%`, backgroundColor: BAR_COLORS.neutral }}
                    title={`Нейтрально: ${share(neutral).toFixed(1)}%`}
                  />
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
                  {formatSigned(index)}
                </span>
              </li>
            )
          })}
        </ul>
      )}

      <button
        type="button"
        onClick={onOpenAll}
        className="mt-5 inline-flex w-fit items-center gap-1 text-[12px] font-medium text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)]"
      >
        Открыть все источники
        <ChevronRight className="h-3.5 w-3.5" strokeWidth={2.2} />
      </button>
    </section>
  )
}
