import { useState, useEffect, useCallback } from 'react'
import { Loader2, Send, Trash2 } from 'lucide-react'
import api from '../hooks/api'
import { formatDistanceToNow, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

function getInitials(name) {
  if (!name) return 'П'
  return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase()).join('')
}

function formatDate(date) {
  try {
    return formatDistanceToNow(parseISO(date), { addSuffix: true, locale: ru })
  } catch {
    return date
  }
}

// Проверка комментария на клиенте (дублирует серверную валидацию).
function validateComment(text) {
  const value = text.trim()
  if (!value) return 'Введите текст комментария'
  if (/<\s*script|javascript\s*:|<\s*iframe/i.test(value)) {
    return 'Комментарий содержит недопустимые конструкции'
  }
  if ((value.match(/[A-Za-zА-Яа-яЁё]/g) || []).length < 2) {
    return 'Комментарий должен содержать хотя бы 2 буквы'
  }
  return null
}

/**
 * Секция комментариев к публикации сообщества.
 * Используется и в ленте, и на отдельной странице публикации.
 */
export default function CommentsSection({
  articleId,
  initialCount = 0,
  onCountChange,
  currentUser,
  canDeleteAny = false,
}) {
  const [comments, setComments] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [text, setText] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [deletingId, setDeletingId] = useState(null)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.get(`/comments/article/${articleId}`)
      setComments(res.data.items || [])
      onCountChange?.(res.data.total || 0)
    } catch {
      setError('Не удалось загрузить комментарии')
    } finally {
      setLoading(false)
    }
  }, [articleId, onCountChange])

  useEffect(() => {
    load()
  }, [load])

  const submit = async (e) => {
    e.preventDefault()
    if (submitting) return
    const validationError = validateComment(text)
    if (validationError) {
      setError(validationError)
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const res = await api.post('/comments', { user_article_id: articleId, content: text.trim() })
      setComments((prev) => [...prev, res.data])
      setText('')
      onCountChange?.((comments.length || 0) + 1)
    } catch (err) {
      const detail = err?.response?.data?.detail
      const message = Array.isArray(detail)
        ? detail[0]?.msg || 'Проверьте правильность заполнения'
        : detail || 'Не удалось отправить комментарий'
      setError(message)
    } finally {
      setSubmitting(false)
    }
  }

  const remove = async (id) => {
    setDeletingId(id)
    setError(null)
    try {
      await api.delete(`/comments/${id}`)
      setComments((prev) => prev.filter((c) => c.id !== id))
      onCountChange?.(Math.max(0, (comments.length || 1) - 1))
    } catch (err) {
      const detail = err?.response?.data?.detail
      const message = Array.isArray(detail)
        ? detail[0]?.msg || 'Проверьте правильность заполнения'
        : detail || 'Не удалось удалить комментарий'
      setError(message)
    } finally {
      setDeletingId(null)
    }
  }

  const canDelete = (comment) =>
    canDeleteAny || (currentUser && comment.user_id === currentUser.id)

  return (
    <div className="space-y-3">
      <div className="text-[12px] font-medium text-[var(--text-primary)]">Комментарии</div>

      {loading ? (
        <div className="flex justify-center py-3">
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin text-[var(--brand-bright)]" />
        </div>
      ) : comments.length === 0 ? (
        <div className="text-[12px] text-[var(--text-muted)]">Пока нет комментариев. Будьте первым!</div>
      ) : (
        <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
          {comments.map((c) => (
            <div key={c.id} className="flex gap-2">
              <div className="flex h-[26px] w-[26px] shrink-0 items-center justify-center rounded-full bg-[var(--mood-accent-soft)] text-[9px] text-[var(--brand-bright)]">
                {getInitials(c.author?.name)}
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-[11px] text-[var(--text-primary)]">
                    {c.author?.name || 'Пользователь'}
                    <span className="ml-2 text-[10px] text-[var(--text-muted)]">{formatDate(c.created_at)}</span>
                  </div>
                  {canDelete(c) ? (
                    <button
                      type="button"
                      onClick={() => remove(c.id)}
                      disabled={deletingId === c.id}
                      aria-label="Удалить комментарий"
                      title="Удалить комментарий"
                      className="shrink-0 text-[var(--text-muted)] transition-colors hover:text-[var(--negative)] disabled:opacity-50"
                    >
                      {deletingId === c.id ? (
                        <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" />
                      ) : (
                        <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
                      )}
                    </button>
                  ) : null}
                </div>
                <div className="text-[12px] leading-[150%] text-[var(--text-secondary)] whitespace-pre-line">{c.content}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {error ? <div className="text-[12px] text-[var(--negative)]">{error}</div> : null}

      <form onSubmit={submit} className="flex items-center gap-2">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Написать комментарий..."
          maxLength={2000}
          className="flex-1 rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-2 text-[12px] outline-none focus:border-[var(--brand-bright)]"
        />
        <button
          type="submit"
          disabled={submitting || !text.trim()}
          className="inline-flex items-center gap-1.5 rounded-md bg-[var(--brand)] px-3 py-2 text-[12px] text-white disabled:opacity-50"
        >
          {submitting ? <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" /> : <Send aria-hidden="true" className="h-3.5 w-3.5" />}
          Отправить
        </button>
      </form>
    </div>
  )
}