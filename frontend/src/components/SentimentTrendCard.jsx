import { useMemo } from 'react'
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatNumber } from '../utils/format'

const SERIES = [
  { key: 'positive', name: 'Позитив', color: 'var(--mood-positive)' },
  { key: 'negative', name: 'Негатив', color: 'var(--mood-negative)' },
  { key: 'neutral', name: 'Нейтрально', color: 'var(--mood-neutral)' },
]

const formatDay = (value) => new Date(value).toLocaleDateString('ru-RU', { day: 'numeric' })
const formatDayMonth = (value) =>
  new Date(value).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })

function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const date = payload[0]?.payload?.date
  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3 shadow-2xl">
      <p className="mb-2 text-xs font-semibold text-[var(--text-primary)]">
        {date ? new Date(date).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' }) : label}
      </p>
      <div className="space-y-1">
        {payload.map((item) => (
          <div key={item.dataKey} className="flex items-center justify-between gap-6 text-xs">
            <span className="flex items-center gap-1.5 text-[var(--text-secondary)]">
              <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }} />
              {item.name}
            </span>
            <span className="font-semibold tabular-nums text-[var(--text-primary)]">
              {Number(item.value).toFixed(1)}%
            </span>
          </div>
        ))}
      </div>
      <p className="mt-2 border-t border-[var(--border-subtle)] pt-2 text-[11px] text-[var(--text-muted)]">
        Всего публикаций: {formatNumber(payload[0]?.payload?.total ?? 0)}
      </p>
    </div>
  )
}

/**
 * Карточка «Динамика тональности» — доля публикаций по тонам за период.
 */
export default function SentimentTrendCard({ data, loading }) {
  const chartData = useMemo(() => {
    const rows = Array.isArray(data) ? data : []
    return rows.map((row) => {
      const positive = Number(row.positive) || 0
      const negative = Number(row.negative) || 0
      const neutral = Number(row.neutral) || 0
      const total = positive + negative + neutral
      const share = (value) => (total > 0 ? (value / total) * 100 : 0)
      return {
        date: row.date,
        label: row.date,
        positive: share(positive),
        negative: share(negative),
        neutral: share(neutral),
        total,
      }
    })
  }, [data])

  const { ticks, domainMax, useShortLabels } = useMemo(() => {
    const max = Math.max(
      60,
      ...chartData.map((row) => Math.max(row.positive, row.negative, row.neutral)),
    )
    const step = 20
    const domain = Math.ceil(max / step) * step
    const values = []
    for (let tick = 0; tick <= domain; tick += step) values.push(tick)
    return {
      ticks: values,
      domainMax: domain,
      useShortLabels: chartData.length <= 10,
    }
  }, [chartData])

  return (
    <section className="flex flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-4">
        <h2 className="text-[17px] font-bold leading-tight text-[var(--text-primary)]">
          Динамика тональности
        </h2>
        <span className="shrink-0 text-[10px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
          Доля публикаций, %
        </span>
      </div>

      <div className="mt-4 h-[230px] w-full">
        {loading ? (
          <div className="flex h-full items-center justify-center">
            <div className="h-7 w-7 animate-spin rounded-full border-2 border-[var(--brand-bright)] border-t-transparent" />
          </div>
        ) : chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 6, right: 10, left: 0, bottom: 0 }}>
              <defs>
                {SERIES.map((series) => (
                  <linearGradient key={series.key} id={`trend-${series.key}`} x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor={series.color} stopOpacity={0.28} />
                    <stop offset="100%" stopColor={series.color} stopOpacity={0.02} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid vertical={false} stroke="var(--border-subtle)" strokeDasharray="3 3" />
              <XAxis
                dataKey="label"
                tickFormatter={useShortLabels ? formatDay : formatDayMonth}
                tickLine={false}
                axisLine={false}
                minTickGap={12}
                tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
              />
              <YAxis
                domain={[0, domainMax]}
                ticks={ticks}
                tickFormatter={(value) => `${value}%`}
                tickLine={false}
                axisLine={false}
                width={42}
                tick={{ fontSize: 11, fill: 'var(--text-muted)' }}
              />
              <Tooltip
                content={<ChartTooltip />}
                cursor={{ stroke: 'var(--border)', strokeWidth: 1 }}
              />
              {SERIES.map((series) => (
                <Area
                  key={series.key}
                  type="monotone"
                  dataKey={series.key}
                  name={series.name}
                  stroke={series.color}
                  strokeWidth={2}
                  fill={`url(#trend-${series.key})`}
                  dot={false}
                  activeDot={{ r: 4, strokeWidth: 2, stroke: 'var(--bg-card)', fill: series.color }}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex h-full items-center justify-center text-sm text-[var(--text-muted)]">
            Нет данных за выбранный период
          </div>
        )}
      </div>
    </section>
  )
}
