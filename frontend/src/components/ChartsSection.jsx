import { useMemo } from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Activity, Gauge } from 'lucide-react'
import { formatDecimal, formatPercent, formatSigned } from '../utils/format'

const SERIES = [
  { key: 'positive', label: 'Позитив', color: 'var(--chart-positive)' },
  { key: 'negative', label: 'Негатив', color: 'var(--chart-negative)' },
  { key: 'neutral', label: 'Нейтрально', color: 'var(--chart-neutral)' },
]

const formatDate = (value) => {
  if (!value) return ''
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
}

const TrendTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card-hover)] px-3.5 py-3 shadow-xl">
      <p className="mb-2 border-b border-[var(--border-subtle)] pb-1.5 text-xs font-semibold text-[var(--text-muted)]">
        {formatDate(label)}
      </p>
      <div className="space-y-1">
        {payload.map((item) => (
          <div key={item.dataKey} className="flex items-center justify-between gap-6 text-xs">
            <span className="flex items-center gap-1.5 text-[var(--text-secondary)]">
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }} />
              {SERIES.find((series) => series.key === item.dataKey)?.label ?? item.name}
            </span>
            <span className="font-bold text-[var(--text-primary)]">
              {formatPercent(item.value)}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}

const getIndexState = (index) => {
  if (index > 20) return { label: 'Сильно позитивный', tone: 'positive' }
  if (index > 5) return { label: 'Умеренный позитив', tone: 'positive' }
  if (index >= -5) return { label: 'Нейтральный', tone: 'neutral' }
  if (index >= -20) return { label: 'Умеренный негативный', tone: 'negative' }
  return { label: 'Сильно негативный', tone: 'negative' }
}

const SentimentIndexCard = ({ stats, days, loading }) => {
  const positivePercentage = stats?.positive_percentage ?? 0
  const negativePercentage = stats?.negative_percentage ?? 0
  const index = positivePercentage - negativePercentage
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
    <div className="flex h-full flex-col rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2">
          <Gauge className="h-4 w-4 text-[var(--brand-bright)]" strokeWidth={2.3} />
          <h2 className="text-base font-bold text-[var(--text-primary)]">Индекс настроения</h2>
        </div>
        <span className="rounded-full border border-[var(--border)] bg-[var(--bg-secondary)] px-2.5 py-1 text-[10px] font-bold uppercase tracking-[0.1em] text-[var(--text-secondary)]">
          {days} дней
        </span>
      </div>

      <p
        className={`mt-6 text-[44px] font-bold leading-none tracking-tight ${
          isPositive ? 'text-[var(--positive)]' : 'text-[var(--negative)]'
        }`}
      >
        {formatSigned(index)}
      </p>

      <span
        className={`mt-3 inline-flex w-fit items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${
          state.tone === 'positive'
            ? 'bg-[var(--positive)]/10 text-[var(--positive)]'
            : state.tone === 'negative'
              ? 'bg-[var(--negative)]/10 text-[var(--negative)]'
              : 'bg-[var(--chart-neutral)]/10 text-[var(--text-secondary)]'
        }`}
      >
        {state.label}
      </span>

      <p className="mt-4 text-sm leading-6 text-[var(--text-muted)]">
        {isPositive
          ? `Позитивных публикаций на ${formatDecimal(index)} п.п. больше, чем негативных.`
          : `Негативных публикаций на ${formatDecimal(Math.abs(index))} п.п. больше, чем позитивных.`}
      </p>

      <div className="mt-auto pt-8">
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
        <div className="mt-2 flex items-center justify-between text-[10px] font-medium text-[var(--text-muted)]">
          <span>-100</span>
          <span>0</span>
          <span>+100</span>
        </div>
      </div>
    </div>
  )
}

export default function ChartsSection({ trendData, stats, days = 7, loading }) {
  const chartData = useMemo(() => {
    const list = Array.isArray(trendData) ? trendData : []
    return list.map((item) => {
      const positive = Number(item.positive) || 0
      const negative = Number(item.negative) || 0
      const neutral = Number(item.neutral) || 0
      const total = positive + negative + neutral
      const toPercent = (value) => (total > 0 ? (value / total) * 100 : 0)
      return {
        date: item.date,
        positive: toPercent(positive),
        negative: toPercent(negative),
        neutral: toPercent(neutral),
      }
    })
  }, [trendData])

  return (
    <section aria-label="Графики" className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,2.48fr)_minmax(0,1fr)]">
      <div className="min-w-0 rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
        <div className="flex flex-col justify-between gap-2 sm:flex-row sm:items-start">
          <div>
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-[var(--brand-bright)]" strokeWidth={2.3} />
              <h2 className="text-base font-bold text-[var(--text-primary)]">
                Тональность за {days} дней
              </h2>
            </div>
            <p className="mt-1 text-sm text-[var(--text-muted)]">
              Доля публикаций по тональности в разрезе дней
            </p>
          </div>
          <span className="self-start text-[10px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
            Доля публикаций, %
          </span>
        </div>
        <div className="mt-5 h-[260px] w-full">
          {loading && chartData.length === 0 ? (
            <div className="h-full w-full animate-pulse rounded-xl bg-[var(--bg-secondary)]" />
          ) : chartData.length === 0 ? (
            <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-[var(--border)] text-sm text-[var(--text-muted)]">
              Нет данных за выбранный период
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" vertical={false} />
                <XAxis
                  dataKey="date"
                  tickFormatter={formatDate}
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                  tick={{ fill: 'var(--text-muted)' }}
                />
                <YAxis
                  domain={[0, 100]}
                  ticks={[0, 20, 40, 60, 80, 100]}
                  tickFormatter={(value) => `${value}%`}
                  tickLine={false}
                  axisLine={false}
                  fontSize={11}
                  width={46}
                  tick={{ fill: 'var(--text-muted)' }}
                />
                <Tooltip content={<TrendTooltip />} />
                {SERIES.map((series) => (
                  <Line
                    key={series.key}
                    type="monotone"
                    dataKey={series.key}
                    name={series.label}
                    stroke={series.color}
                    strokeWidth={2.4}
                    dot={false}
                    activeDot={{ r: 4.5, strokeWidth: 2, stroke: 'var(--bg-card)' }}
                    animationDuration={700}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2">
          {SERIES.map((series) => (
            <span key={series.key} className="inline-flex items-center gap-2 text-xs text-[var(--text-secondary)]">
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: series.color }} />
              {series.label === 'Позитив' ? 'Положительные' : series.label === 'Негатив' ? 'Негативные' : 'Нейтральные'}
            </span>
          ))}
        </div>
      </div>

      <SentimentIndexCard stats={stats} days={days} loading={loading} />
    </section>
  )
}
