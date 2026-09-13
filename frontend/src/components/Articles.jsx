import { useState, useMemo } from 'react'
import { useArticles, useSources } from '../hooks/useAnalytics'
import { formatDistanceToNow, parseISO } from 'date-fns'
import { ChevronLeft, ChevronRight, Search, Filter, X, ExternalLink, Loader2 } from 'lucide-react'
import { clsx } from 'clsx'

const SentimentBadge = ({ label }) => {
  const config = {
    positive: 'badge-positive',
    negative: 'badge-negative',
    neutral: 'badge-neutral',
  }
  return <span className={clsx('badge', config[label])}>{label}</span>
}

const ArticleCard = ({ article }) => (
  <article className="card p-4 hover:shadow-md transition-shadow">
    <div className="flex gap-4">
      {article.image_url && (
        <img
          src={article.image_url}
          alt=""
          className="w-24 h-24 object-cover rounded-lg flex-shrink-0"
          loading="lazy"
        />
      )}
      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-2">
          <h3 className="text-lg font-semibold text-gray-900 line-clamp-2">{article.title}</h3>
          {article.sentiment_label && <SentimentBadge label={article.sentiment_label} />}
        </div>
        <p className="mt-2 text-sm text-gray-600 line-clamp-2">
          {article.summary || article.content?.slice(0, 200) || 'No summary available'}
        </p>
        <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-gray-500">
          <span className="flex items-center gap-1">
            {article.source?.name || 'Unknown source'}
          </span>
          <span>{formatDistanceToNow(parseISO(article.published_at), { addSuffix: true })}</span>
          {article.sentiment_score !== null && (
            <span className="flex items-center gap-1">
              Score: <span className="font-mono font-medium">{article.sentiment_score.toFixed(2)}</span>
            </span>
          )}
        </div>
        <div className="mt-3 flex gap-2">
          <a
            href={article.url}
            target="_blank"
            rel="noopener noreferrer"
            className="btn-secondary text-sm flex items-center gap-1"
          >
            <ExternalLink className="h-3.5 w-3.5" />
            Read article
          </a>
        </div>
      </div>
    </div>
  </article>
)

export default function Articles() {
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [search, setSearch] = useState('')
  const [sentimentFilter, setSentimentFilter] = useState('')
  const [sourceFilter, setSourceFilter] = useState('')
  const [days, setDays] = useState(30)

  const { data, loading, error, refetch } = useArticles({
    page,
    page_size: pageSize,
    search: search || undefined,
    sentiment_label: sentimentFilter || undefined,
    source_id: sourceFilter ? Number(sourceFilter) : undefined,
    days,
  })

  const { data: sources } = useSources()

  const handleSearch = (e) => {
    e.preventDefault()
    setPage(1)
    refetch()
  }

  const clearFilters = () => {
    setSearch('')
    setSentimentFilter('')
    setSourceFilter('')
    setPage(1)
    refetch()
  }

  const hasFilters = search || sentimentFilter || sourceFilter

  if (loading && !data?.items?.length) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Articles</h1>
          <p className="text-gray-500 mt-1">Browse and filter scraped news articles</p>
        </div>
      </div>

      <form onSubmit={handleSearch} className="card p-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
          <div className="relative lg:col-span-2">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-gray-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search articles..."
              className="input pl-10"
            />
          </div>
          <select
            value={sentimentFilter}
            onChange={(e) => { setSentimentFilter(e.target.value); setPage(1); }}
            className="input"
          >
            <option value="">All Sentiments</option>
            <option value="positive">Positive</option>
            <option value="negative">Negative</option>
            <option value="neutral">Neutral</option>
          </select>
          <select
            value={sourceFilter}
            onChange={(e) => { setSourceFilter(e.target.value); setPage(1); }}
            className="input"
          >
            <option value="">All Sources</option>
            {sources?.map((s) => (
              <option key={s.id} value={s.id}>{s.name}</option>
            ))}
          </select>
          <div className="flex gap-2">
            <select
              value={days}
              onChange={(e) => { setDays(Number(e.target.value)); setPage(1); }}
              className="input w-auto"
            >
              <option value={7}>7 days</option>
              <option value={30}>30 days</option>
              <option value={90}>90 days</option>
            </select>
            <button type="submit" className="btn-primary">
              <Filter className="h-4 w-4" />
            </button>
          </div>
        </div>
        {hasFilters && (
          <button type="button" onClick={clearFilters} className="mt-4 btn-secondary text-sm flex items-center gap-1">
            <X className="h-4 w-4" />
            Clear filters
          </button>
        )}
      </form>

      {error && (
        <div className="card p-4 bg-red-50 border-red-200 text-red-800">
          Error loading articles: {error}
        </div>
      )}

      <div className="space-y-3">
        {data?.items?.length > 0 ? (
          data.items.map((article) => (
            <ArticleCard key={article.id} article={article} />
          ))
        ) : (
          <div className="card p-12 text-center text-gray-500">
            No articles found matching your criteria.
          </div>
        )}
      </div>

      {data && data.total_pages > 1 && (
        <div className="card p-4">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <p className="text-sm text-gray-600">
              Showing {((page - 1) * pageSize) + 1} to {Math.min(page * pageSize, data.total)} of {data.total} articles
            </p>
            <div className="flex items-center gap-2">
              <button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                className="btn-secondary"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <span className="px-3 text-sm font-medium text-gray-700">
                Page {page} of {data.total_pages}
              </span>
              <button
                onClick={() => setPage(p => Math.min(data.total_pages, p + 1))}
                disabled={page === data.total_pages}
                className="btn-secondary"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}