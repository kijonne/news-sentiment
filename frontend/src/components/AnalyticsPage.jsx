import { useCallback, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import AnalyticsHeader from './AnalyticsHeader'
import AnalyticsStatCards from './AnalyticsStatCards'
import MoodHeatmapCard from './MoodHeatmapCard'
import PeriodSelector from './PeriodSelector'
import SentimentDistributionCard from './SentimentDistributionCard'
import SentimentTrendCard from './SentimentTrendCard'
import SourceComparisonCard from './SourceComparisonCard'
import TopTopicsCard from './TopTopicsCard'
import WordCloudCard from './WordCloudCard'
import MarketIndicatorsSection from './MarketIndicatorsSection'
import {
  getDaysFromPeriod,
  useAnalyticsArticles,
  useAnalyticsTopics,
  useAnalyticsTopicCounts,
  useAnalyticsWordCloud,
  useSentimentBySource,
  useSentimentStats,
  useSentimentTrend,
  useSourceSummary,
  useSources,
} from '../hooks/useAnalytics'
import { formatNumber } from '../utils/format'
import api from '../hooks/api'
import ExportPanel from './ExportPanel'

const MONTHS = [
  'янв',
  'фев',
  'мар',
  'апр',
  'мая',
  'июн',
  'июл',
  'авг',
  'сен',
  'окт',
  'ноя',
  'дек',
]

const PERIOD_LABELS = {
  '7d': '7 дней',
  '30d': '30 дней',
  '90d': '90 дней',
  today: 'Сегодня',
  custom: 'Свой период',
}

const buildRangeLabel = (period, customRange, days) => {
  const end = new Date()
  let start = new Date(end)
  if (period === 'custom' && customRange?.from && customRange?.to) {
    start = new Date(customRange.from)
    end.setTime(new Date(customRange.to).getTime())
  } else {
    start.setDate(end.getDate() - (days - 1))
  }

  const sameMonth = start.getMonth() === end.getMonth() && start.getFullYear() === end.getFullYear()
  const year = end.getFullYear()
  if (sameMonth) {
    return `${start.getDate()}-${end.getDate()} ${MONTHS[end.getMonth()]} ${year}`
  }
  return `${start.getDate()} ${MONTHS[start.getMonth()]} — ${end.getDate()} ${MONTHS[end.getMonth()]} ${year}`
}

const buildCsv = (trendRows, stats) => {
  const header = ['Дата', 'Позитив, %', 'Негатив, %', 'Нейтрально, %', 'Публикаций', 'Индекс']
  const lines = [
    ['Отчёт аналитики MoodNews'],
    ['Индекс настроения', (stats?.average_score ?? 0) * 100],
    ['Публикаций', stats?.total_articles ?? 0],
    [],
    header,
    ...trendRows.map((row) => [
      row.date,
      row.positive.toFixed(1),
      row.negative.toFixed(1),
      row.neutral.toFixed(1),
      row.total,
      row.index ?? '',
    ]),
  ]
  return lines
    .map((line) =>
      (Array.isArray(line) ? line : [line])
        .map((cell) => `"${String(cell ?? '').replace(/"/g, '""')}"`)
        .join(';'),
    )
    .join('\n')
}

export default function AnalyticsPage() {
  const navigate = useNavigate()
  const [period, setPeriod] = useState('7d')
  const [customRange, setCustomRange] = useState({ from: '', to: '' })
  const [sourceFilter, setSourceFilter] = useState('')
  const [topicFilter, setTopicFilter] = useState('')
  const [exporting, setExporting] = useState(false)
  const [exportPanelOpen, setExportPanelOpen] = useState(false)
  const [exportTone, setExportTone] = useState('all')

  const { data: exportSources } = useSources(true)

  const days = getDaysFromPeriod(period, customRange)
  const sourceId = sourceFilter ? Number(sourceFilter) : null

  const stats = useSentimentStats(days, sourceId)
  const wideStats = useSentimentStats(days * 2, sourceId)
  const trend = useSentimentTrend(days, sourceId)
  const topics = useAnalyticsTopics(period, customRange)
  const bySource = useSentimentBySource(days, 5)
  const keywords = useAnalyticsWordCloud(period, customRange)
  const summary = useSourceSummary()
  const articles = useAnalyticsArticles(days, 200, {
    sourceId,
    search: topicFilter || null,
  })

  const topicNames = useMemo(
    () => (Array.isArray(topics.data) ? topics.data : []).slice(0, 5).map((topic) => topic.topic),
    [topics.data],
  )
  const topicCounts = useAnalyticsTopicCounts(topicNames, days, { sourceId })

  const rangeLabel = useMemo(
    () => buildRangeLabel(period, customRange, days),
    [period, customRange, days],
  )
  const periodLabel = useMemo(
    () => (period === 'custom' ? `${days} дней` : PERIOD_LABELS[period] ?? 'Период'),
    [period, days],
  )

  const currentStats = stats.data
  const currentIndex = (currentStats?.average_score ?? 0) * 100

  const previousStats = useMemo(() => {
    const wide = wideStats.data
    if (!wide || !currentStats) return null
    const total = Math.max((wide.total_articles ?? 0) - (currentStats.total_articles ?? 0), 0)
    if (total <= 0) return null
    const wideSum = (wide.average_score ?? 0) * (wide.total_articles ?? 0)
    const currentSum = (currentStats.average_score ?? 0) * (currentStats.total_articles ?? 0)
    return { total, average_score: (wideSum - currentSum) / total }
  }, [wideStats.data, currentStats])

  const previousIndex = (previousStats?.average_score ?? 0) * 100
  const indexDelta = currentIndex - previousIndex

  const trendRows = useMemo(() => {
    const rows = Array.isArray(trend.data) ? trend.data : []
    return rows.map((row) => {
      const positive = Number(row.positive) || 0
      const negative = Number(row.negative) || 0
      const neutral = Number(row.neutral) || 0
      const total = positive + negative + neutral
      const share = (value) => (total > 0 ? (value / total) * 100 : 0)
      return {
        date: row.date,
        positive: share(positive),
        negative: share(negative),
        neutral: share(neutral),
        total,
        index: Math.round((share(positive) - share(negative)) * 100),
      }
    })
  }, [trend.data])

  const heatmapDays = useMemo(
    () => (Array.isArray(trend.data) ? trend.data : []).map((row) => row.date).slice(-7),
    [trend.data],
  )

  const heatmapCells = useMemo(() => {
    const items = Array.isArray(articles.data?.items) ? articles.data.items : []
    const buckets = new Map()
    items.forEach((article) => {
      const published = new Date(article.published_at)
      if (Number.isNaN(published.getTime())) return
      const date = published.toISOString().slice(0, 10)
      const hour = Math.floor(published.getUTCHours() / 4) * 4
      const key = `${date}|${hour}`
      const bucket = buckets.get(key) ?? { date, hour, total: 0, positive: 0, negative: 0 }
      bucket.total += 1
      if (article.sentiment_label === 'positive') bucket.positive += 1
      if (article.sentiment_label === 'negative') bucket.negative += 1
      buckets.set(key, bucket)
    })
    return Array.from(buckets.values()).map((bucket) => ({
      date: bucket.date,
      hour: bucket.hour,
      value:
        bucket.total > 0
          ? Math.round(((bucket.positive - bucket.negative) / bucket.total) * 100)
          : 0,
    }))
  }, [articles.data])

  const wordTones = useMemo(() => {
    const items = Array.isArray(articles.data?.items) ? articles.data.items : []
    const tones = {}
    ;(Array.isArray(keywords.data) ? keywords.data : []).forEach((keyword) => {
      const needle = String(keyword.word ?? '').toLowerCase()
      if (!needle) return
      let sum = 0
      let count = 0
      items.forEach((article) => {
        const title = String(article.title ?? '').toLowerCase()
        if (!title.includes(needle)) return
        if (typeof article.sentiment_score === 'number') {
          sum += article.sentiment_score
          count += 1
        }
      })
      tones[keyword.word] = count > 0 ? sum / count : 0
    })
    return tones
  }, [articles.data, keywords.data])

  const visibleTopics = useMemo(() => {
    const list = Array.isArray(topics.data) ? topics.data : []
    if (!topicFilter) return list
    return list.filter((topic) => topic.topic === topicFilter)
  }, [topics.data, topicFilter])

  const handleExport = useCallback(() => {
    const sourceId = sourceFilter ? Number(sourceFilter) : null
    const params = new URLSearchParams({
      days: String(days),
    })
    if (sourceId) params.set('source_id', String(sourceId))
    if (exportTone !== 'all') params.set('sentiment_label', exportTone)
    if (customRange.from) params.set('date_from', customRange.from)
    if (customRange.to) params.set('date_to', customRange.to)

    setExporting(true)
    api
      .get(`/analytics/export?${params.toString()}`, {
        responseType: 'blob',
        timeout: 60000,
      })
      .then((response) => {
        const url = window.URL.createObjectURL(new Blob([response.data]))
        const link = document.createElement('a')
        link.href = url
        const filename = response.headers['content-disposition']
          ?.match(/filename="(.+)"/)?.[1]
          || `moodnews-analytics-${days}d.xlsx`
        link.download = filename
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        window.URL.revokeObjectURL(url)
      })
      .catch((err) => {
        console.error('Export failed:', err)
      })
      .finally(() => {
        setExporting(false)
      })
  }, [days, sourceFilter, exportTone, customRange.from, customRange.to])

  const handleExportFromPanel = useCallback(
    (filters) => {
      setPeriod(filters.period)
      if (filters.customRange) {
        setCustomRange(filters.customRange)
      } else {
        setCustomRange({ from: '', to: '' })
      }
      if (filters.sourceId) {
        setSourceFilter(filters.sourceId.toString())
      } else {
        setSourceFilter('')
      }
      if (filters.tone) {
        setExportTone(filters.tone)
      }
      setExportPanelOpen(false)
      handleExport()
    },
    [handleExport]
  )

  const error = stats.error

  if (error) {
    return (
      <div className="flex min-h-[320px] flex-col items-center justify-center rounded-2xl border border-red-500/30 bg-[var(--bg-card)] p-8 text-center">
        <h2 className="text-lg font-semibold text-[var(--text-primary)]">
          Не удалось загрузить данные
        </h2>
        <p className="mt-2 max-w-md text-sm text-[var(--text-muted)]">{error}</p>
        <button
          type="button"
          onClick={stats.refetch}
          className="mt-5 rounded-xl bg-[var(--brand)] px-4 py-2 text-sm font-semibold text-white"
        >
          Попробовать снова
        </button>
      </div>
    )
  }

  return (
    <div className="animate-fade-in space-y-7">
      <AnalyticsHeader
        rangeLabel={rangeLabel}
        period={period}
        onPeriodChange={(next) => {
          setPeriod(next)
          if (next !== 'custom') setCustomRange({ from: '', to: '' })
        }}
        onExport={() => setExportPanelOpen(!exportPanelOpen)}
        exporting={exporting}
      />

      {exportPanelOpen && (
        <ExportPanel
          open={exportPanelOpen}
          onClose={() => setExportPanelOpen(false)}
          onExport={handleExportFromPanel}
          sources={exportSources ?? []}
        />
      )}

      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <PeriodSelector
          period={period}
          onChange={(next) => {
            setPeriod(next)
            if (next !== 'custom') setCustomRange({ from: '', to: '' })
          }}
          customRange={customRange}
          onCustomRangeChange={setCustomRange}
        />

        <div className="flex flex-wrap items-center gap-3">
          <span className="text-xs font-medium text-[var(--text-muted)]">
            {stats.loading && !currentStats ? '…' : `${formatNumber(currentStats?.total_articles ?? 0)} публикаций`}
          </span>
        </div>
      </div>

      <AnalyticsStatCards
        index={currentIndex}
        indexDelta={indexDelta}
        previousIndex={previousIndex}
        previousPeriodLabel={periodLabel}
        positivePercentage={currentStats?.positive_percentage ?? 0}
        negativePercentage={currentStats?.negative_percentage ?? 0}
        totalArticles={currentStats?.total_articles ?? 0}
        topicsCount={topicNames.length}
        activeSources={summary.data?.active_sources ?? 0}
        loading={stats.loading && !currentStats}
      />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,2.48fr)_minmax(0,1fr)]">
        <SentimentTrendCard data={trend.data} loading={trend.loading && !trendRows.length} />
        <SentimentDistributionCard
          positivePercentage={currentStats?.positive_percentage ?? 0}
          negativePercentage={currentStats?.negative_percentage ?? 0}
          neutralPercentage={currentStats?.neutral_percentage ?? 0}
          positiveCount={currentStats?.positive_count ?? 0}
          negativeCount={currentStats?.negative_count ?? 0}
          neutralCount={currentStats?.neutral_count ?? 0}
          totalArticles={currentStats?.total_articles ?? 0}
          periodLabel={periodLabel}
          loading={stats.loading && !currentStats}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <TopTopicsCard
          topics={visibleTopics}
          counts={topicCounts.counts}
          totalArticles={currentStats?.total_articles ?? 0}
          loading={topics.loading || topicCounts.loading}
        />
        <SourceComparisonCard
          sources={bySource.data}
          loading={bySource.loading && !bySource.data?.length}
          onOpenAll={() => navigate('/sources')}
        />
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,3fr)_minmax(0,5fr)]">
        <WordCloudCard
          words={keywords.data}
          tones={wordTones}
          loading={keywords.loading && !keywords.data?.length}
        />
        <MoodHeatmapCard
          days={heatmapDays}
          cells={heatmapCells}
          loading={articles.loading && !heatmapCells.length}
        />
      </div>

      <MarketIndicatorsSection />

      <p className="text-center text-[11px] text-[var(--text-muted)]">
        Данные обновлены {new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })} ·
        обработано {formatNumber(currentStats?.total_articles ?? 0)} публикаций
      </p>
    </div>
  )
}
