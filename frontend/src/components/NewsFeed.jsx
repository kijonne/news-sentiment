import { useMemo, useState } from 'react'
import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  Clock3,
  ExternalLink,
  Rss,
} from 'lucide-react'

const getSourceName = (article) => {
  if (typeof article.source === 'string') return article.source
  return article.source?.name || 'Неизвестный источник'
}

const getSourceColor = (article) => {
  if (typeof article.source === 'object') return article.source?.color
  return article.source_color || '#0ea5e9'
}

const formatTime = (dateStr) => {
  if (!dateStr) return '02:00'
  try {
    const date = new Date(dateStr)
    return date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })
  } catch (e) {
    return '02:00'
  }
}

const getNewsImage = (title) => {
  const lowerTitle = (title || '').toLowerCase()
  const sportWords = ['us open', 'open', 'чемпион', 'спорт', 'теннис', 'матч']
  const weatherWords = ['заморозки', 'погода', 'синоптик', 'москва', 'осень']

  if (sportWords.some((w) => lowerTitle.includes(w))) {
    return 'https://images.unsplash.com/photo-1554060240-aa0669b7100c?auto=format&fit=crop&w=800&q=80'
  }
  if (weatherWords.some((w) => lowerTitle.includes(w))) {
    return 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=800&q=80'
  }
  return 'https://images.unsplash.com/photo-1504711434600-c8d5509ba58b?auto=format&fit=crop&w=800&q=80'
}

const getImage = (article) => article.image_url || article.imageUrl

const getDescription = (article) => {
  return article.description || article.summary || article.content || ''
}

const getPublishedTimestamp = (article) => {
  const value = article.published_at || article.publishedAt || article.date || article.createdAt
  if (!value) return 0
  if (value instanceof Date) return value.getTime()
  const numericValue = Number(value)
  if (Number.isFinite(numericValue)) return numericValue
  const parsedValue = Date.parse(value)
  return Number.isNaN(parsedValue) ? 0 : parsedValue
}

const getSentiment = (article) => {
  const score = Number(article.sentiment_score ?? article.sentimentScore)
  if (Number.isFinite(score)) {
    if (score > 0.1) return 'positive'
    if (score < -0.1) return 'negative'
  }
  return 'neutral'
}

const sortArticles = (articles, sortOrder) => {
  const sorted = [...articles]

  if (sortOrder === 'oldest') {
    return sorted.sort((a, b) => getPublishedTimestamp(a) - getPublishedTimestamp(b))
  }

  if (sortOrder === 'positive') {
    return sorted.sort((a, b) => {
      const order = { positive: 0, neutral: 1, negative: 2 }
      return order[getSentiment(a)] - order[getSentiment(b)]
    })
  }

  if (sortOrder === 'negative') {
    return sorted.sort((a, b) => {
      const order = { negative: 0, neutral: 1, positive: 2 }
      return order[getSentiment(a)] - order[getSentiment(b)]
    })
  }

  return sorted.sort((a, b) => getPublishedTimestamp(b) - getPublishedTimestamp(a))
}

const SentimentBadge = ({ sentiment }) => {
  if (sentiment === 'negative') {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg bg-red-500 px-2.5 py-1 text-xs font-bold text-white shadow-sm">
        <ArrowDown className="h-3.5 w-3.5" strokeWidth={2.5} />
        ▼ Негативный
      </span>
    )
  }

  if (sentiment === 'neutral') {
    return (
      <span className="inline-flex items-center gap-1 rounded-lg bg-slate-400 px-2.5 py-1 text-xs font-bold text-white shadow-sm">
        Нейтральный
      </span>
    )
  }

  return (
    <span className="inline-flex items-center gap-1 rounded-lg bg-emerald-500 px-2.5 py-1 text-xs font-bold text-white shadow-sm">
      <ArrowUp className="h-3.5 w-3.5" strokeWidth={2.5} />
      ▲ Позитивный
    </span>
  )
}

const NewsSkeleton = () => (
  <section className="space-y-4">
    <div className="h-9 w-64 animate-pulse rounded-lg bg-slate-200" />
    {[0, 1, 2].map((item) => (
      <div key={item} className="h-40 animate-pulse rounded-2xl bg-white" />
    ))}
  </section>
)

export default function NewsFeed({ articles, total = 124, onSortChange }) {
  const [sortOrder, setSortOrder] = useState('newest')
  const newsItems = Array.isArray(articles) ? articles : []
  const sortedArticles = useMemo(() => sortArticles(newsItems, sortOrder), [newsItems, sortOrder])

  const handleSortChange = (event) => {
    const nextSortOrder = event.target.value
    setSortOrder(nextSortOrder)
    onSortChange?.(nextSortOrder)
  }

  return (
    <section className="space-y-4" aria-labelledby="news-feed-title">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h2 id="news-feed-title" className="text-xl font-bold text-slate-900">
            Лента новостей ({total})
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Последние публикации из выбранных источников
          </p>
        </div>

        <div className="relative w-full sm:w-44">
          <ChevronDown className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <label htmlFor="news-sort" className="sr-only">
            Сортировка новостей
          </label>
          <select
            id="news-sort"
            value={sortOrder}
            onChange={handleSortChange}
            className="h-10 w-full appearance-none rounded-xl border border-slate-200 bg-white px-3.5 pr-9 text-sm font-medium text-slate-700 outline-none transition hover:border-slate-300 focus:border-primary-300 focus:ring-4 focus:ring-primary-100"
          >
            <option value="newest">Сначала новые</option>
            <option value="oldest">Сначала старые</option>
            <option value="positive">Сначала позитивные</option>
            <option value="negative">Сначала негативные</option>
          </select>
        </div>
      </div>

      <div className="space-y-3">
        {sortedArticles.map((article, index) => {
          const source = getSourceName(article)
          const sentiment = getSentiment(article)
          const image = getImage(article)
          const title = article.title || 'Без названия'
          const description = getDescription(article)
          const articleUrl = article.url || article.article_url
          const isNew = index === 0 && articles.length > 1

          return (
            <article
              key={article.id ?? articleUrl ?? index}
              className={`flex flex-col rounded-2xl border border-gray-100 bg-white p-5 shadow-sm transition-shadow hover:shadow-md ${
                isNew ? 'animate-fade-in-down' : ''
              }`}
            >
              <div className="flex justify-between items-start gap-4">
                <div className="flex min-w-0 flex-1 items-start gap-3">
                  <div
                    className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-red-100 text-xs font-bold text-red-600 mr-2"
                    aria-hidden="true"
                  >
                    {source.charAt(0).toUpperCase()}
                  </div>

                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
                      <span className="truncate text-sm font-semibold text-slate-800">
                        {source}
                      </span>
                      <span className="flex items-center gap-1 text-xs text-slate-400">
                        <Clock3 className="h-3.5 w-3.5" strokeWidth={2.2} />
                        {formatTime(article.published_at)}
                      </span>
                    </div>

                    {articleUrl ? (
                      <a
                        href={articleUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="group/title mt-2 block text-lg font-semibold leading-snug text-gray-900 transition-colors hover:text-primary-600 line-clamp-2"
                      >
                        {title}
                        <ExternalLink className="mb-0.5 ml-1.5 inline h-3.5 w-3.5 text-slate-300 transition-colors group-hover/title:text-primary-400" />
                      </a>
                    ) : (
                      <h3 className="mt-2 text-lg font-semibold leading-snug text-gray-900 line-clamp-2">
                        {title}
                      </h3>
                    )}

                    {description && (
                      <p className="mt-2 text-sm leading-6 text-slate-500 line-clamp-2">
                        {description}
                      </p>
                    )}
                  </div>
                </div>

                <div className="w-[140px] min-w-[140px] h-[90px] rounded-xl overflow-hidden">
                  <img
                    src={getNewsImage(article.title)}
                    alt=""
                    className="h-full w-full object-cover"
                    loading="lazy"
                    decoding="async"
                  />
                </div>
              </div>

              <div className="mt-3 flex justify-end">
                <SentimentBadge sentiment={sentiment} />
              </div>
            </article>
          )
        })}
      </div>

      {sortedArticles.length === 0 && (
        <div className="flex min-h-[180px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-200 bg-white text-center" style={{ display: 'none' }}>
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-slate-50 text-slate-400">
            <Rss className="h-5 w-5" />
          </div>
          <p className="mt-3 text-sm font-medium text-slate-600">Новости не найдены</p>
          <p className="mt-1 text-xs text-slate-400">Попробуйте изменить параметры ленты</p>
        </div>
      )}
    </section>
  )
}
