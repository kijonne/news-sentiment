import { clsx } from 'clsx'
import { ArrowDown, ArrowUp, Gauge, Newspaper, TrendingDown, TrendingUp } from 'lucide-react'
import { formatNumber, formatSigned } from '../utils/format'

const getIndexState = (index) => {
  if (index > 20) return { label: 'Сильно позитивный', tone: 'positive' }
  if (index > 5) return { label: 'Умеренно позитивный', tone: 'positive' }
  if (index >= -5) return { label: 'Нейтральный', tone: 'neutral' }
  if (index >= -20) return { label: 'Умеренно негативный', tone: 'negative' }
  return { label: 'Сильно негативный', tone: 'negative' }
}

const KPICard = ({
  icon,
  iconBg,
  label,
  value,
  valueColor,
  caption,
  badge,
  loading,
}) => {
  if (loading) {
    return (
      <div className="flex flex-col h-full rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-6 animate-pulse">
        <div className="h-4 w-28 rounded bg-[var(--border-subtle)] mb-3" />
        <div className="mt-4 h-10 w-24 rounded bg-[var(--border-subtle)]" />
        <div className="mt-3 h-4 w-full rounded bg-[var(--border-subtle)]" />
      </div>
    )
  }

  return (
    <article className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 transition-colors hover:border-[var(--primary-border)]">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <span className={`flex h-8 w-8 items-center justify-center rounded-lg ${iconBg}`}>
            {icon}
          </span>
          <p className="text-[16px] font-bold tracking-tight text-[var(--text-primary)]">
            {label}
          </p>
        </div>
      </div>

      <p className={`mt-1 text-[34px] font-bold leading-none tracking-tight tabular-nums ${valueColor}`}>
        {value}
      </p>

      <p className="mt-3 text-[13px] leading-5 text-[var(--text-secondary)]">
        {caption}
      </p>
    </article>
  )
}

/**
 * Три KPI-карточки страницы аналитики (Figma: «Текущий индекс настроения»,
 * «Изменение индекса», «Объём проанализированных новостей»).
 *
 * Единая визуальная система: одинаковая высота, отступы, типографическая
 * иерархия, расположение иконок, скругления и лёгкие цветовые акценты.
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
  const indexState = getIndexState(index)

  const indexTone = isPositiveIndex
    ? 'positive'
    : isNegativeIndex
      ? 'negative'
      : 'neutral'

  const deltaIcon = indexDelta > 0 ? <TrendingUp className="h-4 w-4" strokeWidth={2.2} /> : indexDelta < 0 ? <TrendingDown className="h-4 w-4" strokeWidth={2.2} /> : <Gauge className="h-4 w-4" strokeWidth={2.2} />

  const indexBg = indexTone === 'positive' ? 'bg-[var(--mood-positive)]/10' : indexTone === 'negative' ? 'bg-[var(--mood-negative)]/10' : 'bg-[var(--primary)]/10'
  const indexIconColor = indexTone === 'positive' ? 'text-[var(--mood-positive)]' : indexTone === 'negative' ? 'text-[var(--mood-negative)]' : 'text-[var(--text-primary)]'

  const badgeConfig = {
    positive: {
      label: indexState.label,
      text: 'text-[var(--mood-positive)]',
      bg: 'border-[var(--mood-positive)]/30 bg-[var(--mood-positive)]/10',
      icon: <ArrowUp className="h-3 w-3" strokeWidth={2} />,
    },
    negative: {
      label: indexState.label,
      text: 'text-[var(--mood-negative)]',
      bg: 'border-[var(--mood-negative)]/30 bg-[var(--mood-negative)]/10',
      icon: <ArrowDown className="h-3 w-3" strokeWidth={2} />,
    },
    neutral: {
      label: indexState.label,
      text: 'text-[var(--text-secondary)]',
      bg: 'border-[var(--border)] bg-[var(--border-subtle)]',
      icon: null,
    },
  }[indexTone]

  return (
    <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" aria-label="Ключевые показатели">
      <KPICard
        icon={<Gauge className={`h-4 w-4 stroke-width-2.2 ${indexIconColor}`} strokeWidth={2.2} />}
        iconBg={indexBg}
        label="Индекс настроения"
        value={formatSigned(index)}
        valueColor={
          isPositiveIndex
            ? 'text-[var(--mood-positive)]'
            : isNegativeIndex
              ? 'text-[var(--mood-negative)]'
              : 'text-[var(--text-primary)]'
        }
        caption="Текущий эмоциональный фон"
        loading={loading}
      />

      <KPICard
        icon={deltaIcon}
        iconBg="bg-[var(--mood-accent-soft)]"
        label="Изменение индекса"
        value={`${formatSigned(indexDelta)} п.п.`}
        valueColor="text-[var(--mood-lilac)]"
        caption="Сравнение с предыдущими 7 днями"
        loading={loading}
      />

      <KPICard
        icon={<Newspaper className="h-4 w-4" strokeWidth={2.2} />}
        iconBg="bg-[var(--primary-soft)]"
        label="Проанализировано публикаций"
        value={formatNumber(totalArticles)}
        valueColor="text-[var(--text-primary)]"
        caption={
          `${formatNumber(topicsCount)} тематик · ${formatNumber(activeSources)} активных источников`
        }
        loading={loading}
      />
    </section>
  )
}
