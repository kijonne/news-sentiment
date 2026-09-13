import { useState, useEffect, useCallback } from 'react'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'
import { Activity, Loader2, AlertCircle, TrendingUp, Newspaper, Smile, TrendingDown } from 'lucide-react'
import api from '../hooks/api'

const formatDate = (dateStr) => {
  const d = new Date(dateStr)
  return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
}

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    const value = payload[0].value
    const emoji = value >= 0.5 ? '😊' : value >= 0 ? '🙂' : value >= -0.5 ? '😐' : '😞'
    return (
      <div className="bg-white border border-gray-200 rounded-xl shadow-lg p-4">
        <p className="text-gray-500 text-sm font-medium mb-1">{label}</p>
        <p className="text-gray-900 text-xl font-bold">{emoji} {Number(value).toFixed(3)}</p>
      </div>
    )
  }
  return null
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.get('/analytics/sentiment-trend')
      setData(response.data.trend || response.data)
      setStats(response.data.stats || null)
    } catch (err) {
      setError(err.message || 'Ошибка загрузки данных')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-32">
        <Loader2 className="h-10 w-10 animate-spin text-primary-500" />
        <p className="mt-4 text-gray-500 font-medium">Загрузка данных...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-32">
        <div className="bg-red-50 p-4 rounded-full mb-4">
          <AlertCircle className="h-8 w-8 text-red-500" />
        </div>
        <p className="text-gray-700 font-medium">Не удалось загрузить данные</p>
        <p className="text-gray-400 text-sm mt-1">{error}</p>
        <button
          onClick={fetchData}
          className="btn-primary mt-4"
        >
          Повторить
        </button>
      </div>
    )
  }

  const totalNews = stats?.total_articles ?? data?.length ?? 0
  const avgSentiment = stats?.average_sentiment ?? (data && data.length
    ? data.reduce((sum, d) => sum + (d.sentiment_score ?? 0), 0) / data.length
    : 0)
  const mostPositiveSource = stats?.most_positive_source ?? '—'

  const sentimentEmoji = avgSentiment >= 0.5 ? '😊' : avgSentiment >= 0 ? '🙂' : avgSentiment >= -0.5 ? '😐' : '😞'

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center gap-4 mb-2">
        <div className="p-3 bg-primary-50 rounded-2xl">
          <Activity className="h-7 w-7 text-primary-600" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Media Sentiment Pulse</h1>
          <p className="text-gray-500 text-sm">Анализ настроения медиа в реальном времени</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Всего новостей за неделю</p>
              <p className="mt-2 text-3xl font-bold text-gray-900">{totalNews}</p>
            </div>
            <div className="p-3 bg-blue-50 rounded-xl">
              <Newspaper className="h-6 w-6 text-blue-600" />
            </div>
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Среднее настроение медиа</p>
              <p className="mt-2 text-3xl font-bold text-gray-900">
                {avgSentiment.toFixed(3)} {sentimentEmoji}
              </p>
            </div>
            <div className="p-3 bg-green-50 rounded-xl">
              <Smile className="h-6 w-6 text-green-600" />
            </div>
          </div>
        </div>

        <div className="card p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500">Самый позитивный источник</p>
              <p className="mt-2 text-xl font-bold text-gray-900 truncate">{mostPositiveSource}</p>
            </div>
            <div className="p-3 bg-yellow-50 rounded-xl">
              <TrendingUp className="h-6 w-6 text-yellow-600" />
            </div>
          </div>
        </div>
      </div>

      <div className="card p-6">
        <div className="flex items-center gap-2 mb-4">
          <TrendingDown className="h-5 w-5 text-primary-600" />
          <h3 className="text-lg font-semibold text-gray-900">Тренд настроения</h3>
        </div>
        {data && data.length ? (
          <div className="h-80">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="sentimentGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#0ea5e9" stopOpacity={0.2} />
                    <stop offset="95%" stopColor="#0ea5e9" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" vertical={false} />
                <XAxis
                  dataKey="date"
                  tickFormatter={formatDate}
                  stroke="#9ca3af"
                  fontSize={12}
                  tickLine={false}
                  axisLine={false}
                />
                <YAxis
                  domain={[-1, 1]}
                  tickFormatter={(v) => v.toFixed(1)}
                  stroke="#9ca3af"
                  fontSize={12}
                  tickLine={false}
                  axisLine={false}
                  width={40}
                />
                <Tooltip content={<CustomTooltip />} />
                <Line
                  type="monotone"
                  dataKey="sentiment_score"
                  stroke="#0ea5e9"
                  strokeWidth={3}
                  dot={{ r: 4, fill: '#0ea5e9', strokeWidth: 2, stroke: '#fff' }}
                  activeDot={{ r: 6, stroke: '#0ea5e9', strokeWidth: 2, fill: '#fff' }}
                  fill="url(#sentimentGradient)"
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="flex items-center justify-center h-80 text-gray-400">Нет данных</div>
        )}
      </div>
    </div>
  )
}
