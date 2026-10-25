import { useMemo } from 'react'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { formatNumber } from '../utils/format'

const SEGMENTS = [
  { key: 'positive', name: 'Позитив', sign: '+', color: 'var(--mood-positive)' },
  { key: 'negative', name: 'Негатив', sign: '−', color: 'var(--mood-negative)' },
  { key: 'neutral', name: 'Нейтрально', sign: '=', color: 'var(--mood-neutral)' },
]

function DonutTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const item = payload[0]
  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] px-3 py-2 text-xs shadow-2xl">
      <span className="font-semibold text-[var(--text-primary)]">{item.name}</span>
      <span className="ml-2 tabular-nums text-[var(--text-secondary)]">
        {Number(item.value).toFixed(1)}% · {formatNumber(item.payload?.count ?? 0)}
      </span>
    </div>
  )
}

/**
 * Карточка «Распределение» — кольцевая диаграмма по доле публикаций.
 */
export default function SentimentDistributionCard({
  positivePercentage,
  negativePercentage,
  neutralPercentage,
  positiveCount,
  negativeCount,
  neutralCount,
  totalArticles,
  periodLabel,
  loading,
}) {
  const data = useMemo(
    () => [
      { key: 'positive', name: 'Позитив', value: positivePercentage, count: positiveCount },
      { key: 'negative', name: 'Негатив', value: negativePercentage, count: negativeCount },
      { key: 'neutral', name: 'Нейтрально', value: neutralPercentage, count: neutralCount },
    ],
    [positivePercentage, negativePercentage, neutralPercentage, positiveCount, negativeCount, neutralCount],
  )

  const hasData = totalArticles > 0

  return (
    <section className="flex flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[17px] font-bold leading-tight text-[var(--text-primary)]">
          Распределение
        </h2>
        <span className="shrink-0 rounded-full border border-[var(--border)] px-2.5 py-1 text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
          {periodLabel}
        </span>
      </div>

      <div className="relative mx-auto mt-4 h-[150px] w-[150px]">
        {loading ? (
          <div className="flex h-full items-center justify-center">
            <div className="h-7 w-7 animate-spin rounded-full border-2 border-[var(--brand-bright)] border-t-transparent" />
          </div>
        ) : hasData ? (
          <>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Tooltip content={<DonutTooltip />} />
                <Pie
                  data={data}
                  dataKey="value"
                  nameKey="name"
                  startAngle={90}
                  endAngle={-270}
                  innerRadius={52}
                  outerRadius={66}
                  paddingAngle={2}
                  stroke="none"
                  isAnimationActive={false}
                >
                  {data.map((entry) => (
                    <Cell key={entry.key} fill={SEGMENTS.find((s) => s.key === entry.key)?.color} />
                  ))}
                </Pie>
              </PieChart>
            </ResponsiveContainer>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-[20px] font-bold leading-none tabular-nums text-[var(--text-primary)]">
                {formatNumber(totalArticles)}
              </span>
              <span className="mt-1 text-[11px] text-[var(--text-muted)]">публикаций</span>
            </div>
          </>
        ) : (
          <div className="flex h-full items-center justify-center text-center text-xs text-[var(--text-muted)]">
            Нет данных
          </div>
        )}
      </div>

      <ul className="mt-auto space-y-2 pt-4">
        {data.map((item) => {
          const segment = SEGMENTS.find((s) => s.key === item.key)
          return (
            <li key={item.key} className="flex items-center gap-2 text-xs">
              <span
                className="w-3 text-center text-[13px] font-bold leading-none"
                style={{ color: segment.color }}
              >
                {segment.sign}
              </span>
              <span className="truncate text-[var(--text-secondary)]">{item.name}</span>
              <span className="ml-auto tabular-nums text-[var(--text-primary)]">
                {Number(item.value).toFixed(1)}%
              </span>
              <span className="text-[var(--text-muted)]">/</span>
              <span className="w-10 text-right tabular-nums text-[var(--text-muted)]">
                {formatNumber(item.count)}
              </span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
