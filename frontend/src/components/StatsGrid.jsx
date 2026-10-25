import { TrendingDown, TrendingUp } from 'lucide-react'
import { formatNumber, formatPercent, formatSignedPoints, formatSignedPercent } from '../utils/format'

const CardSkeleton = () => (
  <div className="animate-pulse rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
    <div className="h-4 w-32 rounded bg-[var(--border-subtle)]" />
    <div className="mt-4 h-9 w-24 rounded bg-[var(--border-subtle)]" />
    <div className="mt-4 h-3 w-40 rounded bg-[var(--border-subtle)]" />
  </div>
)

const DeltaBadge = ({ value, suffix, positive }) => {
  if (value === null || value === undefined || Number.isNaN(value)) return null
  const isPositive = positive ?? value >= 0
  return (
    <span
      className={`inline-flex items-center gap-1 text-xs font-semibold ${
        isPositive ? 'text-[var(--positive)]' : 'text-[var(--negative)]'
      }`}
    >
      {isPositive ? (
        <TrendingUp className="h-3.5 w-3.5" strokeWidth={2.6} />
      ) : (
        <TrendingDown className="h-3.5 w-3.5" strokeWidth={2.6} />
      )}
      {suffix === 'п.п.' ? formatSignedPoints(value) : formatSignedPercent(value)}
    </span>
  )
}

const StatCard = ({ label, value, caption, delta, deltaSuffix, tone = 'neutral', loading }) => {
  const toneClasses = {
    positive: 'text-[var(--positive)]',
    negative: 'text-[var(--negative)]',
    neutral: 'text-[var(--text-primary)]',
  }

  if (loading) return <CardSkeleton />

  return (
    <article className="flex flex-col justify-between rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 transition-colors hover:border-[var(--primary-border)]">
      <p className="text-[13px] font-medium text-[var(--text-muted)]">{label}</p>

      <p className={`mt-4 text-[34px] font-bold leading-none tracking-tight ${toneClasses[tone]}`}>
        {value}
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-[var(--text-muted)]">
        {caption ? <span>{caption}</span> : null}
        <DeltaBadge value={delta} suffix={deltaSuffix} />
      </div>
    </article>
  )
}

export default function StatsGrid({ stats, previousStats, sourcesSummary, days = 7, loading }) {
  const total = stats?.total_articles ?? 0
  const previousTotal = previousStats?.total_articles ?? 0
  const totalDelta = previousTotal > 0 ? ((total - previousTotal) / previousTotal) * 100 : null

  const positiveCount = stats?.positive_count ?? 0
  const negativeCount = stats?.negative_count ?? 0
  const positivePercentage = stats?.positive_percentage ?? 0
  const negativePercentage = stats?.negative_percentage ?? 0

  const previousPositive = previousStats?.positive_percentage ?? 0
  const previousNegative = previousStats?.negative_percentage ?? 0
  const positiveDelta = previousStats ? positivePercentage - previousPositive : null
  const negativeDelta = previousStats ? negativePercentage - previousNegative : null

  const totalSources = sourcesSummary?.total_sources ?? 0
  const activeSources = sourcesSummary?.active_sources ?? 0

  return (
    <section aria-label="Статистика новостей" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard
        loading={loading}
        label={`Публикации за ${days} дней`}
        value={formatNumber(total)}
        caption="к предыдущему периоду"
        delta={totalDelta}
        tone="neutral"
      />
      <StatCard
        loading={loading}
        label="Позитивные новости"
        value={formatPercent(positivePercentage)}
        caption={`${formatNumber(positiveCount)} публикаций`}
        delta={positiveDelta}
        deltaSuffix="п.п."
        tone="positive"
      />
      <StatCard
        loading={loading}
        label="Негативные новости"
        value={formatPercent(negativePercentage)}
        caption={`${formatNumber(negativeCount)} публикаций`}
        delta={negativeDelta}
        deltaSuffix="п.п."
        tone="negative"
      />
      <StatCard
        loading={loading}
        label="Подключено источников"
        value={formatNumber(totalSources)}
        caption={`${formatNumber(activeSources)} активны`}
        tone="neutral"
      />
    </section>
  )
}
