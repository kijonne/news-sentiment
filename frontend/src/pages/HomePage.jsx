import { useMemo } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AlertCircle, Loader2, Search } from 'lucide-react'
import StatsGrid from '../components/StatsGrid'
import ChartsSection from '../components/ChartsSection'
import NewsFeed from '../components/NewsFeed'
import RightSidebar from '../components/RightSidebar'
import { useNewsFeed } from '../hooks/useNewsFeed'
import { useSentimentStats, useSentimentTrend, useSources, useSourceSummary } from '../hooks/useAnalytics'

const ErrorDisplay = ({ message, onRetry }) => (
  <div className="flex min-h-[300px] items-center justify-center rounded-2xl border border-[var(--danger-border)] bg-[var(--danger-bg)] p-8">
    <div className="text-center">
      <AlertCircle className="mx-auto h-12 w-12 text-[var(--danger)]" aria-hidden="true" />
      <h3 className="mt-4 text-lg font-semibold text-[var(--text-primary)]">Ошибка загрузки данных</h3>
      <p className="mt-2 text-sm text-[var(--text-secondary)]">{message || 'Не удалось подключиться к API'}</p>
      <button onClick={onRetry} className="btn-primary mt-4">
        Попробовать снова
      </button>
    </div>
  </div>
)

const LoadingDisplay = () => (
  <div className="flex min-h-[300px] items-center justify-center">
    <div className="flex flex-col items-center gap-4">
      <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-bright)]" aria-hidden="true" />
      <p className="text-sm text-[var(--text-muted)]">Загрузка аналитики новостей...</p>
    </div>
  </div>
)

export default function HomePage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const categoryId = searchParams.get('category') || ''
  const query = searchParams.get('q') || ''

  const feed = useNewsFeed({ categoryId, query })
  const { data: sentimentStats, loading: statsLoading } = useSentimentStats(7)
  const { data: sentimentTrend, loading: trendLoading } = useSentimentTrend(7, null, 'day')
  const { data: sourcesData } = useSources(true)
  const { data: sourcesSummary } = useSourceSummary()

  const isSearching = query.trim().length > 0
  const searchCount = Array.isArray(feed.searchResults) ? feed.searchResults.length : 0

  const openAllSources = useMemo(() => () => navigate('/sources'), [navigate])
  const handleKeywordClick = useMemo(
    () => (word) => navigate(`/?q=${encodeURIComponent(word)}`),
    [navigate],
  )

  const monitoringLabel = useMemo(() => {
    if (!categoryId) return ''
    return categoryId === '2' ? 'Технологии и ИИ' : categoryId === '1' ? 'Экономика' : `Категория #${categoryId}`
  }, [categoryId])

  if (feed.error && !isSearching) {
    return <ErrorDisplay message={feed.error} onRetry={feed.reload} />
  }

  if (isSearching) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">
            Результаты поиска
          </h1>
          <p className="mt-1 text-sm text-[var(--text-muted)]">
            По запросу &quot;{query}&quot; — найдено {searchCount}
          </p>
        </div>
        {feed.searchLoading ? (
          <LoadingDisplay />
        ) : searchCount === 0 ? (
          <div className="flex min-h-[300px] items-center justify-center">
            <div className="text-center">
              <Search className="mx-auto h-12 w-12 text-[var(--text-muted)]" aria-hidden="true" />
              <h3 className="mt-4 text-lg font-semibold text-[var(--text-primary)]">Ничего не найдено</h3>
              <p className="mt-2 text-sm text-[var(--text-muted)]">
                По запросу &quot;{query}&quot; ничего не найдено
              </p>
            </div>
          </div>
        ) : (
          <div className="grid grid-cols-12 gap-6">
            <div className="col-span-12 space-y-6 xl:col-span-9">
              <NewsFeed articles={feed.searchResults} />
            </div>
            <aside className="col-span-12 space-y-6 xl:col-span-3" aria-label="Дополнительная аналитика">
              <RightSidebar
                words={feed.words}
                sources={feed.topSources}
                loading={feed.loading}
                onKeywordClick={handleKeywordClick}
                onAllSources={openAllSources}
              />
            </aside>
          </div>
        )}
      </div>
    )
  }

  return (
    <>
      <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">Главная</h1>
          <p className="mt-1 text-sm text-[var(--text-muted)]">
            Обзор тональности новостей и активности источников
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] px-3.5 py-2.5 text-xs font-medium text-[var(--text-secondary)]">
          {feed.refreshing ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin text-[var(--brand-bright)]" aria-hidden="true" />
          ) : (
            <span className="h-2 w-2 rounded-full bg-[var(--brand-bright)]" aria-hidden="true" />
          )}
          {feed.refreshing ? 'Обновление…' : 'Обновление в реальном времени'}
        </div>
      </div>

      {categoryId ? (
        <div className="mb-5 flex items-start gap-2 rounded-xl border border-[var(--primary-border)] bg-[var(--primary-soft)] px-4 py-3 text-xs leading-5 text-[var(--text-secondary)]">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[var(--primary)]" aria-hidden="true" />
          <span>
            Выбран мониторинг «{monitoringLabel}». Категории статей пока не заполнены на сервере,
            поэтому фильтр может вернуть пустой список. Используйте «Все новости» для полной ленты.
          </span>
        </div>
      ) : null}

      {feed.warning ? (
        <p className="mb-4 text-xs text-[var(--text-muted)]">{feed.warning}</p>
      ) : null}

      <div className="grid grid-cols-12 gap-6">
        <div className="col-span-12 space-y-6 xl:col-span-9">
          <StatsGrid
            stats={sentimentStats}
            previousStats={null}
            sourcesSummary={sourcesSummary}
            days={7}
            loading={statsLoading || feed.loading}
          />
          <ChartsSection
            trendData={sentimentTrend}
            stats={sentimentStats}
            days={7}
            loading={trendLoading || feed.loading}
          />
          <NewsFeed
            articles={feed.articles}
            total={feed.totalCount}
            page={feed.page}
            pageSize={feed.pageSize}
            totalPages={feed.totalPages}
            loading={feed.loading}
            sources={sourcesData}
            filters={feed.filters}
            onFiltersChange={feed.handleFiltersChange}
            sort={feed.sort}
            onSortChange={feed.handleSortChange}
            onPageChange={feed.handlePageChange}
          />
        </div>
        <aside className="col-span-12 space-y-6 xl:col-span-3" aria-label="Дополнительная аналитика">
          <RightSidebar
            words={feed.words}
            sources={feed.topSources}
            loading={feed.loading}
            onKeywordClick={handleKeywordClick}
            onAllSources={openAllSources}
          />
        </aside>
      </div>
    </>
  )
}