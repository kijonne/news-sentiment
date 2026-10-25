import { clsx } from 'clsx'
import { formatNumber, formatSigned } from '../utils/format'

function StatCard({ label, value, valueClassName, children, loading }) {
  return (
    <div className="rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <p className="text-[11px] font-medium uppercase tracking-[0.08em] text-[var(--text-muted)]">
        {label}
      </p>
      {loading ? (
        <div className="mt-3 h-8 w-24 animate-pulse rounded-lg bg-[var(--border-subtle)]" />
      ) : (
        <p
          className={clsx(
            'mt-3 text-[30px] font-bold leading-none tracking-tight tabular-nums',
            valueClassName,
          )}
        >
          {value}
        </p>
      )}
      <div className="mt-2.5 text-[11px] leading-4 text-[var(--text-muted)]">{children}</div>
    </div>
  )
}

/**
 * Три карточки со сводными показателями (Figma: «Текущий индекс настроения»,
 * «Изменение индекса», «Объём проанализированных новостей»).
 */
export default function AnalyticsStatCards({
  index,
  indexDelta,
  previousIndex,
  previousPeriodLabel,
  positivePercentage,
  negativePercentage,
  totalArticles,
  topicsCount,
  activeSources,
  loading,
}) {
  const isPositiveIndex = index > 0
  const isNegativeIndex = index < 0

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
      <StatCard
        label="Текущий индекс настроения"
        value={formatSigned(index)}
        valueClassName={clsx(
          isPositiveIndex
            ? 'text-[var(--mood-positive)]'
            : isNegativeIndex
              ? 'text-[var(--mood-negative)]'
              : 'text-[var(--text-primary)]',
        )}
        loading={loading}
      >
        <span className="text-[var(--mood-positive)]">
          {positivePercentage.toFixed(1)}% позитив
        </span>
        <span className="mx-1.5 text-[var(--text-muted)]">·</span>
        <span className="text-[var(--mood-negative)]">
          {negativePercentage.toFixed(1)}% негатив
        </span>
      </StatCard>

      <StatCard
        label="Изменение индекса"
        value={`${formatSigned(indexDelta)} п.п.`}
        valueClassName="text-[var(--mood-lilac)]"
        loading={loading}
      >
        Было{' '}
        <span className="font-semibold text-[var(--text-secondary)]">
          {formatSigned(previousIndex)}
        </span>{' '}
        за предыдущие {previousPeriodLabel}
      </StatCard>

      <StatCard
        label="Объём проанализированных новостей"
        value={formatNumber(totalArticles)}
        valueClassName="text-[var(--text-primary)]"
        loading={loading}
      >
        {formatNumber(topicsCount)} тематик · {formatNumber(activeSources)} активных источников
      </StatCard>
    </div>
  )
}
