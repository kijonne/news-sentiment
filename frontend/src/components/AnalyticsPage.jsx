import { useState, useEffect, useCallback } from 'react'
import { clsx } from 'clsx'
import { useAuth } from '../hooks/useAuth'
import { useTheme } from '../hooks/useTheme'
import { useAnalyticsSummary, useAnalyticsTrend, useAnalyticsTopics, useAnalyticsSources, useAnalyticsWordCloud, useAnalyticsHeatmap } from '../hooks/useAnalytics'
import AnalyticsHeader from './AnalyticsHeader'
import SentimentTrendCard from './SentimentTrendCard'
import CurrentMoodCard from './CurrentMoodCard'
import SentimentSummaryCards from './SentimentSummaryCards'
import TopTopicsCard from './TopTopicsCard'
import SourceComparisonCard from './SourceComparisonCard'
import WordCloudCard from './WordCloudCard'
import MoodHeatmapCard from './MoodHeatmapCard'
import { AlertCircle, Loader2 } from 'lucide-react'

export default function AnalyticsPage({ activeItem, onSetActiveItem }) {
  const { user } = useAuth()
  const { theme } = useTheme()
  const [period, setPeriod] = useState('7d')
  const [customRange, setCustomRange] = useState(null)
  const [lastUpdated, setLastUpdated] = useState('')

  const summary = useAnalyticsSummary(period, customRange || undefined)
  const trend = useAnalyticsTrend(period, customRange || undefined)
  const topics = useAnalyticsTopics(period, customRange || undefined)
  const sources = useAnalyticsSources(period, customRange || undefined)
  const wordCloud = useAnalyticsWordCloud(period, customRange || undefined)
  const heatmap = useAnalyticsHeatmap(period, customRange || undefined)

  useEffect(() => {
    setLastUpdated(new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }))
  }, [period, customRange, summary.data, trend.data])

  const handlePeriodChange = useCallback((newPeriod, custom) => {
    setPeriod(newPeriod)
    setCustomRange(custom || null)
  }, [])

  const anyLoading = summary.loading || trend.loading || topics.loading || sources.loading || wordCloud.loading || heatmap.loading
  const anyError = summary.error || trend.error || topics.error || sources.error || wordCloud.error || heatmap.error

  if (anyError && !anyLoading) {
    return (
      <div className="space-y-6">
        <AnalyticsHeader period={period} onPeriodChange={handlePeriodChange} lastUpdated={lastUpdated} />
        <div className="flex flex-col items-center justify-center rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] py-20">
          <AlertCircle className="h-10 w-10 text-red-400 mb-3" />
          <h3 className="text-lg font-semibold text-[var(--text-primary)]">Не удалось загрузить аналитику</h3>
          <p className="mt-1 text-sm text-[var(--text-muted)]">{summary.error || trend.error || 'Произошла ошибка'}</p>
          <button
            onClick={() => {
              summary.refetch()
              trend.refetch()
              topics.refetch()
              sources.refetch()
              wordCloud.refetch()
              heatmap.refetch()
            }}
            className="mt-4 btn-primary"
          >
            Повторить
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in-down">
      <AnalyticsHeader period={period} onPeriodChange={handlePeriodChange} lastUpdated={lastUpdated} />

      {anyLoading ? (
        <div className="flex flex-col items-center justify-center py-32">
          <Loader2 className="h-10 w-10 animate-spin text-primary" />
          <p className="mt-4 text-sm text-[var(--text-muted)] font-medium">Загрузка аналитики...</p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-4">
            <div className="lg:col-span-3">
              <SentimentTrendCard
                data={trend.data}
                loading={trend.loading}
                period={period}
                customRange={customRange || undefined}
              />
            </div>
            <div className="lg:col-span-1">
              <CurrentMoodCard
                index={summary.data?.currentIndex ?? 0}
                change={summary.data?.change ?? 0}
                loading={summary.loading}
              />
            </div>
          </div>

          <SentimentSummaryCards
            positive={summary.data?.positive ?? 0}
            negative={summary.data?.negative ?? 0}
            neutral={summary.data?.neutral ?? 0}
            loading={summary.loading}
          />

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <TopTopicsCard topics={topics.data} loading={topics.loading} />
            <SourceComparisonCard sources={sources.data} loading={sources.loading} />
          </div>

          <WordCloudCard words={wordCloud.data} loading={wordCloud.loading} />

          <MoodHeatmapCard data={heatmap.data} loading={heatmap.loading} />
        </>
      )}
    </div>
  )
}