import { useCallback, useMemo, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { clsx } from 'clsx'
import { format, formatDistanceToNow } from 'date-fns'
import { ru } from 'date-fns/locale'
import { ChevronDown, ChevronLeft, ChevronRight, Filter, LayoutList, SlidersHorizontal, Tag, User } from 'lucide-react'
import {
  formatNumber,
  formatSigned,
  getArticleSentiment,
  getSentimentLabel,
  getTopicTag,
} from '../utils/format'
import { safeHref } from '../utils/url'
import { useAuth } from '../hooks/useAuth'

const SENTIMENT_FILTERS = [
  { value: '', label: 'Все' },
  { value: 'positive', label: 'Позитивные' },
  { value: 'negative', label: 'Негативные' },
  { value: 'neutral', label: 'Нейтральные' },
]

const SORT_OPTIONS = [
  { value: 'newest', label: 'Сначала новые' },
  { value: 'oldest', label: 'Сначала старые' },
  { value: 'positive', label: 'Сначала позитивные' },
  { value: 'negative', label: 'Сначала негативные' },
]

const getSourceName = (article) => {
  if (typeof article?.source === 'string') return article.source
  return article?.source?.name || 'Неизвестный источник'
}

const getScore = (article) => {
  const score = Number(article?.sentiment_score ?? article?.sentimentScore)
  return Number.isFinite(score) ? score : 0
}

const getPublishedDate = (article) => {
  const value = article?.published_at || article?.publishedAt || article?.createdAt
  if (!value) return null
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? null : date
}

const formatRelativeTime = (date) => {
  if (!date) return ''
  const diffMs = Date.now() - date.getTime()
  if (diffMs < 60 * 1000) return 'только что'
  return formatDistanceToNow(date, { addSuffix: true, locale: ru })
}

const formatClock = (date) => (date ? format(date, 'HH:mm') : '')

const SENTIMENT_TEXT = {
  positive: 'text-[var(--positive)]',
  negative: 'text-[var(--negative)]',
  neutral: 'text-[var(--chart-neutral)]',
}

const NewsCard = ({ article }) => {
  const source = getSourceName(article)
  const score = getScore(article)
  const sentiment = getArticleSentiment(article)
  const publishedAt = getPublishedDate(article)
  const title = article?.title || 'Без названия'
  const articleUrl = safeHref(article?.url)
  const topic = getTopicTag(title)

  return (
    <article className="group relative rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-4 transition-colors hover:border-[var(--primary-border)] sm:p-5">
      <div className="flex gap-4">
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-[var(--bg-card-active)] text-[11px] font-bold text-[var(--text-secondary)]">
              {source.charAt(0).toUpperCase()}
            </span>
            <span className="text-base font-semibold text-[var(--text-primary)]">{source}</span>
            <span className="text-sm text-[var(--text-muted)]">
              {formatRelativeTime(publishedAt)} · {formatClock(publishedAt)}
            </span>
            {topic ? (
              <span className="inline-flex items-center gap-1 rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] px-2 py-0.5 text-[11px] font-semibold text-[var(--text-muted)]">
                <Tag aria-hidden="true" className="h-3 w-3" strokeWidth={2.6} />
                {topic}
              </span>
            ) : null}
          </div>

          {articleUrl ? (
            <a
              href={articleUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-2.5 block text-[17px] font-semibold leading-snug text-[var(--text-primary)] transition-colors hover:text-[var(--brand-bright)]"
            >
              {title}
            </a>
          ) : (
            <h3 className="mt-2.5 text-[17px] font-semibold leading-snug text-[var(--text-primary)]">
              {title}
            </h3>
          )}
        </div>

        <div className="flex w-16 shrink-0 flex-col items-end justify-between">
          <span className={clsx('text-base font-bold', SENTIMENT_TEXT[sentiment])}>
            {formatSigned(score, 2)}
          </span>
          <span className="text-[10px] font-medium uppercase tracking-wide text-[var(--text-muted)]">
            {getSentimentLabel(sentiment)}
          </span>
        </div>
      </div>
    </article>
  )
}

const NewsSkeleton = ({ count = 5 }) => (
  <div className="space-y-3" aria-hidden="true">
    {Array.from({ length: count }).map((_, index) => (
      <div
        key={index}
        className="animate-pulse rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5"
      >
        <div className="h-3 w-48 rounded bg-[var(--border-subtle)]" />
        <div className="mt-3 h-5 w-4/5 rounded bg-[var(--border-subtle)]" />
        <div className="mt-2 h-3 w-full rounded bg-[var(--border-subtle)]" />
        <div className="mt-2 h-3 w-2/3 rounded bg-[var(--border-subtle)]" />
      </div>
    ))}
  </div>
)

const Pagination = ({ page, totalPages, onPageChange }) => {
  if (!totalPages || totalPages <= 1) return null

  const pages = []
  const push = (value) => pages.push(value)

  push(1)
  if (page > 3) push('…')
  for (let value = Math.max(2, page - 1); value <= Math.min(totalPages - 1, page + 1); value += 1) {
    push(value)
  }
  if (page < totalPages - 2) push('…')
  if (totalPages > 1) push(totalPages)

  return (
    <nav className="flex flex-wrap items-center justify-center gap-1.5 pt-2" aria-label="Пагинация">
      <button
        type="button"
        onClick={() => onPageChange(page - 1)}
        disabled={page <= 1}
        aria-label="Предыдущая страница"
        className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border)] text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)] disabled:cursor-not-allowed disabled:opacity-40"
      >
        <ChevronLeft aria-hidden="true" className="h-4 w-4" strokeWidth={2.4} />
      </button>

      {pages.map((value, index) =>
        value === '…' ? (
          <span key={`gap-${index}`} className="px-1.5 text-sm text-[var(--text-muted)]">
            …
          </span>
        ) : (
          <button
            key={value}
            type="button"
            onClick={() => onPageChange(value)}
            aria-current={value === page ? 'page' : undefined}
            className={clsx(
              'h-9 min-w-9 rounded-lg border px-2.5 text-sm font-semibold transition-colors',
              value === page
                ? 'border-transparent bg-[var(--brand)] text-white'
                : 'border-[var(--border)] text-[var(--text-secondary)] hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]',
            )}
          >
            {value}
          </button>
        ),
      )}

      <button
        type="button"
        onClick={() => onPageChange(page + 1)}
        disabled={page >= totalPages}
        aria-label="Следующая страница"
        className="flex h-9 w-9 items-center justify-center rounded-lg border border-[var(--border)] text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)] disabled:cursor-not-allowed disabled:opacity-40"
      >
        <ChevronRight aria-hidden="true" className="h-4 w-4" strokeWidth={2.4} />
      </button>
    </nav>
  )
}

export default function NewsFeed({
  articles,
  total,
  page,
  pageSize,
  totalPages,
  loading,
  sources,
  filters = {},
  onFiltersChange = () => {},
  sort = 'newest',
  onSortChange = () => {},
  onPageChange = () => {},
}) {
  const [openPanel, setOpenPanel] = useState(null)
  const [switchAccountOpen, setSwitchAccountOpen] = useState(false)
  const navigate = useNavigate()
  const { user, login, logout } = useAuth()
  const [searchParams] = useSearchParams()
  const items = Array.isArray(articles) ? articles : []

  const testAccounts = [
    { email: 'user@example.com', password: 'user123', label: 'Авторизованный (user)' },
    { email: 'contributor@example.com', password: 'contributor123', label: 'Контрибьютор' },
    { email: 'moder@example.com', password: 'moder123', label: 'Модератор' },
    { email: 'admin@example.com', password: 'admin123', label: 'Администратор' },
  ]

  const handleSwitchAccount = async (account) => {
    await logout()
    await login(account.email, account.password)
    setSwitchAccountOpen(false)
    window.location.reload()
  }

  const hasActiveFilters = Boolean(filters?.sentiment || filters?.sourceId || filters?.categoryId)

  const handleClearFilters = useCallback(() => {
    onFiltersChange({ ...(filters || {}), sentiment: '', sourceId: '', categoryId: '' })
    onSortChange('newest')
    onPageChange(1)
    const next = new URLSearchParams(searchParams)
    next.delete('category')
    next.delete('q')
    navigate(next.toString() ? `/?${next.toString()}` : '/', { replace: true })
  }, [navigate, onFiltersChange, onSortChange, onPageChange, filters, searchParams])

  const hasFilters = Boolean(filters?.sentiment || filters?.sourceId)
  const rangeStart = total > 0 ? (page - 1) * pageSize + 1 : 0
  const rangeEnd = Math.min(page * pageSize, total)

  const sourceOptions = useMemo(
    () => (Array.isArray(sources) ? sources : []).filter((source) => source?.id || source?.source_id),
    [sources],
  )

  const togglePanel = (panel) => setOpenPanel((current) => (current === panel ? null : panel))

  const chipClass = (active) =>
    clsx(
      'inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 text-sm font-semibold transition-colors',
      active
        ? 'border-transparent bg-[var(--brand)] text-white'
        : 'border-[var(--border)] text-[var(--text-secondary)] hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]',
    )

  return (
    <section className="min-w-0 space-y-4" aria-labelledby="news-feed-title">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <h2 id="news-feed-title" className="text-lg font-bold tracking-tight text-[var(--text-primary)]">
          Новостная лента
        </h2>
        <p className="text-sm text-[var(--text-muted)]">
          {rangeStart}-{rangeEnd} из {formatNumber(total)} публикаций
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-2 sm:flex-nowrap">
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => {
              onFiltersChange({ sentiment: '', sourceId: '' })
              setOpenPanel(null)
            }}
            aria-pressed={!hasFilters}
            className={chipClass(!hasFilters)}
          >
            <LayoutList aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={2.3} />
            Все новости
          </button>

          <button
            type="button"
            onClick={() => togglePanel('sentiment')}
            aria-expanded={openPanel === 'sentiment'}
            aria-controls="news-panel-sentiment"
            aria-pressed={Boolean(filters?.sentiment)}
            className={chipClass(Boolean(filters?.sentiment))}
          >
            <SlidersHorizontal aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={2.3} />
            Тональность
          </button>

          <button
            type="button"
            onClick={() => togglePanel('source')}
            aria-expanded={openPanel === 'source'}
            aria-controls="news-panel-source"
            aria-pressed={Boolean(filters?.sourceId)}
            className={chipClass(Boolean(filters?.sourceId))}
          >
            <Filter aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={2.3} />
            Источник
          </button>

          <button
            type="button"
            onClick={() => togglePanel('sort')}
            aria-expanded={openPanel === 'sort'}
            aria-controls="news-panel-sort"
            aria-pressed={sort !== 'newest'}
            className={chipClass(sort !== 'newest')}
          >
            <Tag aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={2.3} />
            Фильтры
          </button>
        </div>
        {hasActiveFilters ? (
          <button
            type="button"
            onClick={handleClearFilters}
            aria-label="Очистить все фильтры"
            className="ml-auto flex items-center gap-1.5 rounded-lg border border-[var(--border)] px-3 py-1.5 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)] sm:ml-0"
          >
            Очистить фильтры
          </button>
        ) : null}
      </div>

      {openPanel === 'sentiment' && (
        <div
          id="news-panel-sentiment"
          role="region"
          aria-label="Фильтр по тональности"
          className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3"
        >
          {SENTIMENT_FILTERS.map((option) => (
            <button
              key={option.value || 'all'}
              type="button"
              onClick={() => onFiltersChange({ ...(filters || {}), sentiment: option.value })}
              className={chipClass(filters?.sentiment === option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>
      )}

      {openPanel === 'source' && (
        <div
          id="news-panel-source"
          role="region"
          aria-label="Фильтр по источнику"
          className="flex max-h-40 flex-wrap items-center gap-2 overflow-y-auto rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3"
        >
          {sourceOptions.length === 0 ? (
            <span className="text-xs text-[var(--text-muted)]">Источники не найдены</span>
          ) : (
            sourceOptions.map((source) => {
              const id = source.id ?? source.source_id
              const name = source.name ?? source.source_name
              return (
                <button
                  key={id}
                  type="button"
                  onClick={() => onFiltersChange({ ...(filters || {}), sourceId: String(id) })}
                  className={chipClass(filters?.sourceId === String(id))}
                >
                  {name}
                </button>
              )
            })
          )}
        </div>
      )}

      {openPanel === 'sort' && (
        <div
          id="news-panel-sort"
          role="region"
          aria-label="Сортировка новостей"
          className="flex flex-wrap items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3"
        >
          {SORT_OPTIONS.map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => {
                onSortChange(option.value)
                setOpenPanel(null)
              }}
              className={chipClass(sort === option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>
      )}

      {loading ? (
        <NewsSkeleton />
      ) : items.length === 0 ? (
        <div className="flex min-h-[240px] flex-col items-center justify-center rounded-2xl border border-dashed border-[var(--border)] bg-[var(--bg-card)] px-6 text-center">
          <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[var(--bg-secondary)] text-[var(--text-muted)]">
            <LayoutList aria-hidden="true" className="h-5 w-5" />
          </span>
          <p className="mt-3 text-sm font-semibold text-[var(--text-primary)]">Новости не найдены</p>
          <p className="mt-1 text-xs text-[var(--text-muted)]">
            Измените фильтры тональности, источника или периода
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {items.map((article) => (
            <NewsCard key={article?.id ?? article?.url ?? article?.title} article={article} />
          ))}
        </div>
      )}

      <Pagination page={page} totalPages={totalPages} onPageChange={onPageChange} />

      {/* Кнопка смены учетной записи внизу каталога */}
      <div className="mt-6 flex items-center gap-2">
        <button
          type="button"
          onClick={() => setSwitchAccountOpen((prev) => !prev)}
          className="flex items-center gap-2 rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-3 py-2 text-sm text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-hover)] hover:text-[var(--text-primary)]"
        >
          <User className="h-4 w-4" aria-hidden="true" />
          Сменить учетную запись
          <ChevronDown className="h-3 w-3 ml-1 text-[var(--text-muted)]" aria-hidden="true" />
        </button>
      </div>

      {switchAccountOpen && (
        <div className="mt-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] shadow-lg z-50 w-64">
          <div className="p-3 border-b border-[var(--border)]">
            <p className="text-xs font-semibold text-[var(--text-muted)] uppercase tracking-wider">
              Выберите аккаунт
            </p>
          </div>
          <div className="py-2">
            {testAccounts.map((acc) => (
              <button
                key={acc.email}
                type="button"
                onClick={() => handleSwitchAccount(acc)}
                className="flex w-full items-center gap-2 px-3 py-2 text-sm text-[var(--text-primary)] hover:bg-[var(--bg-card-hover)] transition-colors border-b border-[var(--border-subtle)] last:border-0"
              >
                <span className="w-3 h-3 rounded-full bg-[var(--primary)]" />
                <span>{acc.label}</span>
                <span className="ml-auto text-xs text-[var(--text-muted)]">{acc.email}</span>
              </button>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
