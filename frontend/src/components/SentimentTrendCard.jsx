import { useMemo } from 'react'
import { ArrowUp, ArrowDown, Smile } from 'lucide-react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart } from 'recharts'
import { getDaysFromPeriod } from '../hooks/useAnalytics'

export default function SentimentTrendCard({ data, loading, period, customRange }) {
  const days = getDaysFromPeriod(period, customRange)

  const chartData = useMemo(() => {
    return (Array.isArray(data) ? data : []).map((d) => ({
      date: d.date,
      positive: d.positive ?? 0,
      negative: d.negative ?? 0,
    }))
  }, [data])

  const formatDate = (dateStr) => {
    const d = new Date(dateStr)
    return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
  }

  const CustomTooltip = ({ active, payload, label }) => {
    if (!active || !payload?.length) return null
    return (
      <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3 shadow-lg">
        <p className="text-xs font-medium text-[var(--text-muted)] mb-1.5">{label}</p>
        <div className="space-y-1">
          {payload.map((item) => (
            <div key={item.dataKey} className="flex items-center justify-between gap-4 text-xs">
              <span className="flex items-center gap-1.5 text-[var(--text-secondary)]">
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: item.color }} />
                {item.name}
              </span>
              <span className="font-bold text-[var(--text-primary)]">{item.value}</span>
            </div>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <Smile className="h-5 w-5 text-primary" />
            <h2 className="text-lg font-bold text-[var(--text-primary)]">Динамика индекса настроения</h2>
          </div>
          <p className="text-sm text-[var(--text-muted)]">
            Позитивный и негативный тренд за период
          </p>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-4">
        <div className="h-72 w-full lg:col-span-3">
          {loading ? (
            <div className="flex h-full items-center justify-center">
              <div className="flex flex-col items-center gap-3">
                <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
                <p className="text-xs text-[var(--text-muted)]">Загрузка данных...</p>
              </div>
            </div>
          ) : chartData.length > 0 ? (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <defs>
                  <linearGradient id="positiveGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#22C55E" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#22C55E" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="negativeGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#EF4444" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#EF4444" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border-subtle)" vertical={false} />
                <XAxis
                  dataKey="date"
                  tickFormatter={formatDate}
                  tickLine={false}
                  axisLine={false}
                  stroke="var(--text-muted)"
                  fontSize={12}
                />
                <YAxis
                  tickLine={false}
                  axisLine={false}
                  stroke="var(--text-muted)"
                  fontSize={12}
                  width={38}
                />
                <Tooltip content={<CustomTooltip />} />
                <Area
                  type="monotone"
                  dataKey="positive"
                  name="Позитивный"
                  stroke="#22C55E"
                  strokeWidth={2.5}
                  fill="url(#positiveGradient)"
                  dot={false}
                  activeDot={{ r: 5, strokeWidth: 2, stroke: '#fff', fill: '#22C55E' }}
                />
                <Area
                  type="monotone"
                  dataKey="negative"
                  name="Негативный"
                  stroke="#EF4444"
                  strokeWidth={2.5}
                  fill="url(#negativeGradient)"
                  dot={false}
                  activeDot={{ r: 5, strokeWidth: 2, stroke: '#fff', fill: '#EF4444' }}
                />
              </AreaChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center text-sm text-[var(--text-muted)]">
              Нет данных
            </div>
          )}
        </div>
      </div>
    </div>
  )
}