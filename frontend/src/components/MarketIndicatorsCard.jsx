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

function formatValue(value, unit) {
  if (value === null || value === undefined) return '—'
  if (unit === 'RUB') {
    return new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 4 }).format(value)
  }
  return new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 4 }).format(value)
}

function formatDateSafe(value, options = {}) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  return date.toLocaleString('ru-RU', options)
}

function ChartTooltip({ active, payload, label, unit }) {
  if (!active || !payload?.length) return null
  const data = payload[0].payload
  return (
    <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3 shadow-2xl">
      <p className="mb-2 text-xs font-semibold text-[var(--text-primary)]">
        {data?.observedAt ? formatDateSafe(data.observedAt, { day: 'numeric', month: 'long' }) : label}
      </p>
      <div className="flex items-center justify-between gap-6 text-xs">
        <span className="text-[var(--text-secondary)]">Значение</span>
        <span className="font-semibold tabular-nums text-[var(--text-primary)]">
          {formatValue(payload[0].value, unit)} {unit === 'RUB' ? '₽' : unit || ''}
        </span>
      </div>
    </div>
  )
}

export default function MarketIndicatorsCard({ item, period }) {
  const chartData = useMemo(() => {
    const history = Array.isArray(item?.history) ? item.history : []
    return history.map((h) => ({
      observedAt: h.observed_at,
      value: Number(h.value),
      label: h.observed_at,
    }))
  }, [item?.history])

  const changeColor = useMemo(() => {
    if (item?.change_pct === null || item?.change_pct === undefined) return 'var(--text-muted)'
    if (item.change_pct > 0) return 'var(--mood-positive)'
    if (item.change_pct < 0) return 'var(--mood-negative)'
    return 'var(--text-muted)'
  }, [item?.change_pct])

  const formatChange = (val) => {
    if (val === null || val === undefined) return '—'
    const sign = val > 0 ? '+' : ''
    return `${sign}${val.toFixed(2)}%`
  }

  const formatAbs = (val) => {
    if (val === null || val === undefined) return ''
    const sign = val > 0 ? '+' : ''
    return `${sign}${val.toFixed(4)}`
  }

  return (
    <section className="flex flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-4">
        <div>
          <h3 className="text-base font-semibold text-[var(--text-primary)]">{item?.display_name}</h3>
          <p className="mt-0.5 text-xs text-[var(--text-muted)]">
            {item?.source_name}
            {item?.is_official === false ? ' · рыночная котировка' : ' · официальный курс/показатель'}
          </p>
          <p className="mt-0.5 text-[11px] text-[var(--text-muted)]">
            Источник: Банк России
            {item?.source_url ? ` · ${item.source_url}` : ''}
          </p>
        </div>
        {item?.latest_value !== null && item?.latest_value !== undefined ? (
          <div className="text-right">
            <div className="text-lg font-bold tabular-nums text-[var(--text-primary)]">
              {formatValue(item.latest_value, item.unit)} {item.unit === 'RUB' ? '₽' : item.unit || ''}
            </div>
            <div className="mt-0.5 text-xs" style={{ color: changeColor }}>
              {formatChange(item.change_pct)} {formatAbs(item.change_abs)}
            </div>
          </div>
        ) : (
          <div className="text-right text-xs text-[var(--text-muted)]">Нет данных</div>
        )}
      </div>

      {item?.latest_observed_at && (
        <div className="mt-2 text-[11px] text-[var(--text-muted)]">
          Дата наблюдения: {formatDateSafe(item.latest_observed_at)}
        </div>
      )}

      <div className="mt-4 h-[150px] w-full">
        {chartData.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 6, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id={`market-${item.symbol}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--brand-bright)" stopOpacity={0.22} />
                  <stop offset="100%" stopColor="var(--brand-bright)" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid vertical={false} stroke="var(--border-subtle)" strokeDasharray="3 3" />
              <XAxis
                dataKey="label"
                tickFormatter={(v) => {
                  const date = new Date(v)
                  if (Number.isNaN(date.getTime())) return v
                  return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
                }}
                tickLine={false}
                axisLine={false}
                minTickGap={10}
                tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
              />
              <YAxis
                tickFormatter={(v) => formatValue(v, item.unit)}
                tickLine={false}
                axisLine={false}
                width={60}
                tick={{ fontSize: 10, fill: 'var(--text-muted)' }}
              />
              <Tooltip content={<ChartTooltip unit={item.unit} />} cursor={{ stroke: 'var(--border)', strokeWidth: 1 }} />
              <Area
                type="monotone"
                dataKey="value"
                stroke="var(--brand-bright)"
                strokeWidth={2}
                fill={`url(#market-${item.symbol})`}
                dot={false}
                activeDot={{ r: 3, strokeWidth: 2, stroke: 'var(--bg-card)', fill: 'var(--brand-bright)' }}
              />
            </AreaChart>
          </ResponsiveContainer>
        ) : (
          <div className="flex h-full items-center justify-center text-xs text-[var(--text-muted)]">
            Недостаточно истории для графика
          </div>
        )}
      </div>
    </section>
  )
}
