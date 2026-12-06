import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { format, formatDistanceToNow } from 'date-fns'
import { ru } from 'date-fns/locale'
import { AlertCircle, ArrowLeft, Calendar, ExternalLink, Loader2, Tag, TrendingUp } from 'lucide-react'
import api from '../hooks/api'
import { getArticleSentiment, getSentimentLabel } from '../utils/format'
import { safeHref } from '../utils/url'

const SENTIMENT_TEXT = {
  positive: 'text-[var(--positive)]',
  negative: 'text-[var(--negative)]',
  neutral: 'text-[var(--chart-neutral)]',
}

function formatDate(value) {
  if (!value) return null
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  return {
    absolute: format(date, 'd MMMM yyyy, HH:mm', { locale: ru }),
    relative: formatDistanceToNow(date, { addSuffix: true, locale: ru }),
  }
}

function Field({ label, children }) {
  return (
    <div className="min-w-0">
      <p className="text-[11px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">{label}</p>
      <div className="mt-1 text-sm text-[var(--text-secondary)]">{children}</div>
    </div>
  )
}

export default function NewsDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [article, setArticle] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [notFound, setNotFound] = useState(false)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    setNotFound(false)
    try {
      const response = await api.get(`/analytics/articles/${id}`)
      setArticle(response.data)
    } catch (err) {
      if (err?.response?.status === 404) {
        setNotFound(true)
      } else if (err?.response) {
        setError(err?.response?.data?.detail || 'Не удалось загрузить новость')
      } else {
        setError('Сервер недоступен. Проверьте соединение и попробуйте снова.')
      }
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  const goBack = () => {
    if (window.history.length > 1) {
      navigate(-1)
    } else {
      navigate('/')
    }
  }

  if (loading) {
    return (
      <div className="flex min-h-[320px] items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-bright)]" aria-hidden="true" />
          <p className="text-sm text-[var(--text-muted)]">Загрузка новости…</p>
        </div>
      </div>
    )
  }

  if (notFound) {
    return (
      <div className="flex min-h-[320px] flex-col items-center justify-center rounded-2xl border border-dashed border-[var(--border)] bg-[var(--bg-card)] p-8 text-center">
        <AlertCircle className="h-12 w-12 text-[var(--text-muted)]" aria-hidden="true" />
        <h1 className="mt-4 text-xl font-semibold text-[var(--text-primary)]">Новость не найдена</h1>
        <p className="mt-2 text-sm text-[var(--text-muted)]">
          Возможно, материал был удалён или ссылка устарела.
        </p>
        <Link to="/" className="btn-primary mt-5">
          Вернуться к ленте
        </Link>
      </div>
    )
  }

  if (error || !article) {
    return (
      <div className="flex min-h-[320px] flex-col items-center justify-center rounded-2xl border border-[var(--danger-border)] bg-[var(--danger-bg)] p-8 text-center">
        <AlertCircle className="h-12 w-12 text-[var(--danger)]" aria-hidden="true" />
        <h1 className="mt-4 text-xl font-semibold text-[var(--text-primary)]">Не удалось загрузить новость</h1>
        <p className="mt-2 max-w-md text-sm text-[var(--text-secondary)]">{error}</p>
        <div className="mt-5 flex gap-3">
          <button type="button" onClick={load} className="btn-primary">
            Попробовать снова
          </button>
          <button type="button" onClick={goBack} className="btn-secondary">
            Назад
          </button>
        </div>
      </div>
    )
  }

  const published = formatDate(article.published_at)
  const sentiment = getArticleSentiment(article)
  const score = Number(article.sentiment_score)
  const sourceName = typeof article.source === 'string' ? article.source : article.source?.name
  const categoryName = article.category?.name

  return (
    <article className="mx-auto max-w-3xl space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={goBack}
          className="inline-flex items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] px-3.5 py-2 text-sm font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]"
        >
          <ArrowLeft className="h-4 w-4" aria-hidden="true" />
          К новостной ленте
        </button>
        {safeHref(article.url) ? (
          <a
            href={safeHref(article.url)}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-2 rounded-xl border border-[var(--primary-border)] px-3.5 py-2 text-sm font-medium text-[var(--primary)] transition-colors hover:bg-[var(--primary-soft)]"
          >
            <ExternalLink className="h-4 w-4" aria-hidden="true" />
            Открыть оригинал
          </a>
        ) : null}
      </div>

      <header className="space-y-3">
        <h1 className="text-2xl font-bold leading-tight tracking-tight text-[var(--text-primary)] sm:text-3xl">
          {article.title || 'Без названия'}
        </h1>
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-[var(--text-muted)]">
          <span className="font-medium text-[var(--text-secondary)]">{sourceName || 'Неизвестный источник'}</span>
          {published ? (
            <span className="inline-flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5" aria-hidden="true" />
              {published.absolute}
            </span>
          ) : (
            <span>Дата публикации не указана</span>
          )}
          <span
            className={`inline-flex items-center gap-1.5 font-semibold ${SENTIMENT_TEXT[sentiment]}`}
          >
            <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
            {getSentimentLabel(sentiment)}
            {Number.isFinite(score) ? ` (${score > 0 ? '+' : ''}${score.toFixed(2)})` : ''}
          </span>
        </div>
      </header>

      {article.summary ? (
        <p className="rounded-2xl border border-[var(--border)] bg-[var(--bg-secondary)] p-4 text-sm leading-6 text-[var(--text-secondary)]">
          {article.summary}
        </p>
      ) : null}

      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
        {article.content ? (
          <p className="whitespace-pre-line text-[15px] leading-7 text-[var(--text-primary)]">
            {article.content}
          </p>
        ) : (
          <p className="text-sm text-[var(--text-muted)]">Полный текст пока недоступен.</p>
        )}
      </div>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Field label="Источник">{sourceName || '—'}</Field>
        <Field label="Категория">
          {categoryName ? (
            <span className="inline-flex items-center gap-1.5">
              <Tag className="h-3.5 w-3.5" aria-hidden="true" />
              {categoryName}
            </span>
          ) : (
            '—'
          )}
        </Field>
        <Field label="Оценка тональности">
          {Number.isFinite(score) ? `${score > 0 ? '+' : ''}${score.toFixed(2)}` : '—'}
        </Field>
      </div>

      {published ? (
        <p className="text-xs text-[var(--text-muted)]">Опубликовано {published.relative}</p>
      ) : null}
    </article>
  )
}