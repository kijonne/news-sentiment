import { Gauge } from 'lucide-react'
import { formatDecimal, formatSigned } from '../utils/format'

const getIndexState = (index) => {
  if (index > 20) return { label: 'Сильно позитивный', tone: 'positive' }
  if (index > 5) return { label: 'Умеренный позитив', tone: 'positive' }
  if (index >= -5) return { label: 'Нейтральный', tone: 'neutral' }
  if (index >= -20) return { label: 'Умеренный негативный', tone: 'negative' }
  return { label: 'Сильно негативный', tone: 'negative' }
}

export default function SentimentIndexCard({ stats, days, loading }) {
  const index = (stats?.average_score ?? 0) * 100
  const state = getIndexState(index)
  const isPositive = index >= 0
  const markerPosition = `${Math.min(Math.max(50 + index / 2, 0), 100)}%`

  if (loading && !stats) {
    return (
      <div className="animate-pulse rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
        <div className="h-4 w-32 rounded bg-[var(--border-subtle)]" />
        <div className="mt-6 h-10 w-28 rounded bg-[var(--border-subtle)]" />
        <div className="mt-4 h-3 w-full rounded bg-[var(--border-subtle)]" />
        <div className="mt-6 h-2 w-full rounded bg-[var(--border-subtle)]" />
      </div>
    )
  }

  return (
    <section className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-2">
          <Gauge className="h-4 w-4 text-[var(--brand-bright)]" strokeWidth={2.3} />
          <h2 className="text-sm font-bold text-[var(--text-primary)]">Индекс настроения</h2>
        </div>
        <span className="rounded-full border border-[var(--border)] bg-[var(--bg-secondary)] px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.1em] text-[var(--text-secondary)]">
          {days} дней
        </span>
      </div>

      <p className={`mt-2 text-[28px] font-bold leading-none tracking-tight ${
        isPositive ? 'text-[var(--positive)]' : 'text-[var(--negative)]'
      } tabular-nums`}>
        {formatSigned(index)}
      </p>

      <span
        className={`mt-2 inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
          state.tone === 'positive'
            ? 'bg-[var(--positive)]/10 text-[var(--positive)]'
            : state.tone === 'negative'
              ? 'bg-[var(--negative)]/10 text-[var(--negative)]'
              : 'bg-[var(--chart-neutral)]/10 text-[var(--text-secondary)]'
        }`}
      >
        {state.label}
      </span>

      <p className="mt-2 text-xs leading-5 text-[var(--text-muted)]">
        {isPositive
          ? `Средний тон публикаций положительный: ${formatDecimal(index)} из +100.`
          : index < 0
            ? `Средний тон публикаций отрицательный: ${formatDecimal(index)} из −100.`
            : 'Средний тон публикаций нейтральный.'}
      </p>

      <div className="mt-3">
        <div className="relative h-2 w-full overflow-hidden rounded-full bg-[var(--border-subtle)]">
          <span className="absolute inset-y-0 left-0 w-1/3 bg-[var(--negative)]/30" />
          <span className="absolute inset-y-0 left-1/3 w-1/3 bg-[var(--border)]" />
          <span className="absolute inset-y-0 right-0 w-1/3 bg-[var(--positive)]/30" />
          <span
            className={`absolute inset-y-0 w-[3px] -translate-x-1/2 rounded-full ${
              isPositive ? 'bg-[var(--positive)]' : 'bg-[var(--negative)]'
            }`}
            style={{ left: markerPosition }}
            aria-hidden="true"
          />
        </div>
        <div className="mt-1.5 flex items-center justify-between text-[9px] font-medium text-[var(--text-muted)]">
          <span>-100</span>
          <span>0</span>
          <span>+100</span>
        </div>
      </div>
    </section>
  )
}
