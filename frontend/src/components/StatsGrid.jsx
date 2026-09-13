import { useMemo } from 'react'
import { TrendingUp, Smile, Frown, Meh } from 'lucide-react'

const getScore = (article) => {
  const value = article.sentiment_score ?? article.sentimentScore
  const score = Number(value)
  return Number.isFinite(score) ? score : 0
}

const calculateStats = (articles) => {
  const total = articles.length
  if (total === 0) {
    return {
      total: 0,
      positiveCount: 0,
      negativeCount: 0,
      neutralCount: 0,
      positivePercentage: 0,
      negativePercentage: 0,
      neutralPercentage: 0,
      avgScore: 0,
      index: 0,
    }
  }

  let positiveCount = 0
  let negativeCount = 0
  let neutralCount = 0
  let scoreSum = 0

  for (const article of articles) {
    const score = getScore(article)
    scoreSum += score
    if (score > 0.1) positiveCount++
    else if (score < -0.1) negativeCount++
    else neutralCount++
  }

  const positivePercentage = (positiveCount / total) * 100
  const negativePercentage = (negativeCount / total) * 100
  const neutralPercentage = (neutralCount / total) * 100
  const avgScore = scoreSum / total
  const index = Math.round(avgScore * 100)

  return {
    total,
    positiveCount,
    negativeCount,
    neutralCount,
    positivePercentage,
    negativePercentage,
    neutralPercentage,
    avgScore,
    index,
  }
}

const formatIndex = (value) => {
  const rounded = Math.round(value)
  if (rounded === 0) return '0'
  return `${rounded > 0 ? '+' : ''}${rounded}`
}

const EmptyState = () => (
  <section aria-label="Показатели настроения" className="w-full">
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
      <div className="flex min-h-[220px] items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white lg:col-span-2">
        <p className="text-sm text-slate-400">Ожидание новостей</p>
      </div>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        {[0, 1, 2].map((item) => (
          <div key={item} className="h-[220px] animate-pulse rounded-2xl bg-white" />
        ))}
      </div>
    </div>
  </section>
)

const categories = [
  { label: 'Позитивные', icon: Smile, tone: 'positive' },
  { label: 'Негативные', icon: Frown, tone: 'negative' },
  { label: 'Нейтральные', icon: Meh, tone: 'neutral' },
]

const TONE_STYLES = {
  positive: {
    iconContainer: 'bg-emerald-50 text-emerald-600',
    value: 'text-emerald-700',
    progress: 'bg-emerald-500',
    badge: 'bg-emerald-50 text-emerald-700',
    dot: 'bg-emerald-500',
  },
  negative: {
    iconContainer: 'bg-red-50 text-red-600',
    value: 'text-red-700',
    progress: 'bg-red-500',
    badge: 'bg-red-50 text-red-700',
    dot: 'bg-red-500',
  },
  neutral: {
    iconContainer: 'bg-sky-50 text-sky-600',
    value: 'text-sky-700',
    progress: 'bg-sky-500',
    badge: 'bg-slate-100 text-slate-600',
    dot: 'bg-slate-400',
  },
}

export default function StatsGrid({ articles }) {
  const newsItems = Array.isArray(articles) ? articles : []
  const stats = useMemo(() => calculateStats(newsItems), [newsItems])

  if (newsItems.length === 0) return <EmptyState />

  const isPositiveIndex = stats.index > 0
  const isNeutralIndex = stats.index === 0
  const indexTone = isPositiveIndex ? 'positive' : isNeutralIndex ? 'neutral' : 'negative'
  const toneStyle = TONE_STYLES[indexTone]

  const balanceText = isNeutralIndex
    ? 'Позитивных и негативных публикаций поровну'
    : `${isPositiveIndex ? 'Позитивных' : 'Негативных'} публикаций больше на ${Math.abs(stats.index)}%`

  const message = isNeutralIndex
    ? 'Новости сегодня имеют сбалансированную тональность'
    : isPositiveIndex
      ? 'Хорошее настроение в новостях'
      : 'В новостях преобладает настороженный фон'

  return (
    <section aria-label="Показатели настроения" className="w-full">
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-5">
        <article className="relative flex h-full min-h-[220px] flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6 lg:col-span-2">
          <div className="absolute inset-x-0 top-0 h-1 bg-gradient-to-r from-primary-500 to-emerald-400" />
          <div className="flex items-start justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-slate-500">Индекс настроения сегодня</p>
              <p
                className={`mt-3 text-5xl font-bold tracking-tight ${toneStyle.value} sm:text-6xl`}
              >
                {formatIndex(stats.index)}
              </p>
            </div>
            <div className="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-2xl bg-primary-50 text-primary-600">
              <TrendingUp className="h-6 w-6" strokeWidth={2.2} />
            </div>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-2">
            <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-semibold ${toneStyle.badge}`}>
              <span className={`h-1.5 w-1.5 rounded-full ${toneStyle.dot}`} />
              {balanceText}
            </span>
          </div>
          <p className="mt-4 text-sm leading-6 text-slate-500">{message}</p>
        </article>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3 lg:col-span-3">
          {categories.map((category) => {
            const toneStyle = TONE_STYLES[category.tone]
            const Icon = category.icon || Meh
            const percentage =
              category.tone === 'positive'
                ? stats.positivePercentage
                : category.tone === 'negative'
                  ? stats.negativePercentage
                  : stats.neutralPercentage
            const width = `${Math.min(Math.max(percentage, 0), 100)}%`
            const count =
              category.tone === 'positive'
                ? stats.positiveCount
                : category.tone === 'negative'
                  ? stats.negativeCount
                  : stats.neutralCount

            return (
              <article
                key={category.label}
                className="flex h-full min-h-[220px] flex-col rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition-shadow hover:shadow-md sm:p-6"
              >
                <div className="flex items-center gap-3">
                  <div className={`flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-xl ${toneStyle.iconContainer}`}>
                    <Icon className="h-5 w-5" strokeWidth={2.2} />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-medium text-slate-500">{category.label}</p>
                    <p className={`mt-0.5 text-2xl font-bold tracking-tight ${toneStyle.value}`}>
                      {Math.round(percentage)}%
                    </p>
                  </div>
                </div>

                <div className="mt-auto pt-6">
                  <div
                    className="h-2 overflow-hidden rounded-full bg-slate-100"
                    role="progressbar"
                    aria-label={`${category.label}: ${Math.round(percentage)}%`}
                    aria-valuemin="0"
                    aria-valuemax="100"
                    aria-valuenow={Math.round(percentage)}
                  >
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${toneStyle.progress}`}
                      style={{ width }}
                    />
                  </div>
                  <p className="mt-3 text-xs font-medium text-slate-400">
                    {count} из {stats.total} материалов
                  </p>
                </div>
              </article>
            )
          })}
        </div>
      </div>
    </section>
  )
}
