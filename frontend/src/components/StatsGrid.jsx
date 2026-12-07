import { Newspaper, Server, TrendingDown, TrendingUp } from 'lucide-react'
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
      className={`inline-flex items-center gap-1 text-sm font-semibold ${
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

const TONE_ICONS = {
  positive: <TrendingUp className="h-4 w-4 text-[var(--mood-positive)]" strokeWidth={2.2} />,
  negative: <TrendingDown className="h-4 w-4 text-[var(--mood-negative)]" strokeWidth={2.2} />,
  sources: <Server className="h-4 w-4 text-[var(--primary)]" strokeWidth={2.2} />,
  neutral: <Newspaper className="h-4 w-4 text-[var(--primary)]" strokeWidth={2.2} />,
}

const StatCard = ({ label, value, caption, delta, deltaSuffix, tone = 'neutral', loading }) => {
  const toneColors = {
    positive: 'text-[var(--mood-positive)]',
    negative: 'text-[var(--mood-negative)]',
    neutral: 'text-[var(--text-primary)]',
    sources: 'text-[var(--primary)]',
  }

  const toneBg = {
    positive: 'bg-[var(--mood-positive)]/15',
    negative: 'bg-[var(--mood-negative)]/15',
    neutral: 'bg-[var(--primary)]/15',
    sources: 'bg-[var(--primary)]/15',
  }

  const toneText = {
    positive: 'text-[var(--mood-positive)]',
    negative: 'text-[var(--mood-negative)]',
    neutral: 'text-[var(--primary)]',
    sources: 'text-[var(--primary)]',
  }

  if (loading) return <CardSkeleton />

  return (
    <article className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 transition-colors hover:border-[var(--primary-border)]">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className={`flex h-8 w-8 items-center justify-center rounded-lg ${toneBg[tone]}`}>
            {TONE_ICONS[tone]}
          </span>
          <p className="text-[16px] font-bold tracking-tight text-[var(--text-primary)]">
            {label}
          </p>
        </div>
      </div>

      <p className={`mt-1 text-[34px] font-bold leading-none tracking-tight tabular-nums ${toneColors[tone]}`}>
        {value}
      </p>

      <div className="mt-3 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-[var(--text-secondary)]">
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
        tone="sources"
      />
    </section>
  )
}
