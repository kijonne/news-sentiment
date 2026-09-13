import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

const COLORS = {
  positive: '#10b981',
  negative: '#ef4444',
}

const getNumber = (value) => {
  const number = Number(value)
  return Number.isFinite(number) ? number : 0
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null

  return (
    <div className="rounded-xl border border-slate-200/80 bg-white/95 p-4 shadow-xl shadow-slate-200/50 backdrop-blur">
      <p className="mb-2 border-b border-slate-100 pb-1.5 text-xs font-semibold text-slate-500">
        {label}
      </p>
      <div className="space-y-1.5">
        {payload.map((item) => {
          const name = item.name || item.dataKey
          const color = item.stroke || item.color || COLORS[item.dataKey] || '#64748b'

          return (
            <div key={item.dataKey} className="flex items-center justify-between gap-6 text-xs">
              <span className="flex items-center gap-2 text-slate-500">
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: color }} />
                {name}
              </span>
              <span className="font-bold text-slate-800">{getNumber(item.value)}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

const SourceBarTooltip = ({ active, payload }) => {
  if (!active || !payload?.length) return null

  return (
    <div className="rounded-xl border border-slate-200/80 bg-white/95 p-3 shadow-xl shadow-slate-200/50 backdrop-blur">
      {payload.map((item) => (
        <div key={item.dataKey} className="flex items-center justify-between gap-4 text-xs">
          <span className="text-slate-500">{item.name}</span>
          <span className="font-bold text-slate-800">{getNumber(item.value)}</span>
        </div>
      ))}
    </div>
  )
}

const SourceMiniBar = ({ sourceData }) => {
  const data = Array.isArray(sourceData) && sourceData.length ? sourceData : []

  if (!data.length) {
    return (
      <div className="flex h-full min-h-[200px] items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-400">
        Нет данных
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
        <CartesianGrid stroke="#F1F5F9" vertical={false} />
        <XAxis
          dataKey="name"
          tickLine={false}
          axisLine={false}
          stroke="#94a3b8"
          fontSize={10}
          tick={{ fill: '#64748b' }}
        />
        <YAxis
          tickLine={false}
          axisLine={false}
          stroke="#94a3b8"
          fontSize={10}
          width={28}
          tick={{ fill: '#64748b' }}
        />
        <Tooltip content={<SourceBarTooltip />} />
        <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={32} />
      </BarChart>
    </ResponsiveContainer>
  )
}

export default function ChartsSection({ trendData, sourceData }) {
  const chartData = Array.isArray(trendData) && trendData.length > 0 ? trendData : []
  const hasData = chartData.length > 0

  return (
    <section
      className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6"
      aria-labelledby="trend-chart-title"
    >
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <h2 id="trend-chart-title" className="text-lg font-bold text-slate-900">
            Динамика настроения за 7 дней
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Средний позитивный и негативный тренд по датам
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-700">
            <span className="h-1.5 w-1.5 rounded-full bg-slate-400" />
            Тональность
          </span>
        </div>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-4">
        <div className="h-72 w-full lg:col-span-3">
          {hasData ? (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                <CartesianGrid stroke="#E5E7EB" vertical={false} />
                <XAxis
                  dataKey="date"
                  tickLine={false}
                  axisLine={false}
                  stroke="#94a3b8"
                  fontSize={12}
                  tick={{ fill: '#64748b' }}
                />
                <YAxis
                  domain={[-1, 1]}
                  tickFormatter={(value) => `${value}`}
                  tickLine={false}
                  axisLine={false}
                  stroke="#94a3b8"
                  fontSize={12}
                  width={38}
                  tick={{ fill: '#64748b' }}
                />
                <Tooltip content={<CustomTooltip />} />
                <Line
                  type="monotone"
                  dataKey="sentiment_score"
                  name="Тональность"
                  stroke="#6366f1"
                  strokeWidth={3}
                  isAnimationActive={true}
                  animationDuration={800}
                  dot={{ r: 4, fill: '#6366f1', strokeWidth: 2, stroke: '#fff' }}
                  activeDot={{ r: 6, strokeWidth: 2, stroke: '#fff', fill: '#6366f1' }}
                />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-full items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-400">
              Нет данных для отображения
            </div>
          )}
        </div>

        <div className="h-72 w-full rounded-xl border border-slate-100 bg-slate-50/50 p-3 lg:col-span-1">
          <p className="mb-2 text-center text-xs font-semibold text-slate-500">
            РБК vs Лента
          </p>
          <div className="h-[calc(100%-1.5rem)]">
            <SourceMiniBar sourceData={sourceData} />
          </div>
        </div>
      </div>
    </section>
  )
}
