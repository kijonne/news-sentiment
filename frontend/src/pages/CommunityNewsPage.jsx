import { useState, useEffect, useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Loader2, PenLine, Search, Heart, MessageCircle, Bookmark, ChevronLeft, ChevronRight, Plus, ChevronDown, AlertCircle, Check, X, Trash2, Pencil } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import api from '../hooks/api'
import { useToast } from '../components/ToastProvider'
import CommentsSection from '../components/CommentsSection'
import { formatDistanceToNow, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

// Базовые вкладки. Доступность определяется ролью пользователя.
const TABS = [
  { id: 'all', label: 'Все публикации', roles: ['authorized', 'contributor', 'moderator', 'admin'] },
  { id: 'pending', label: 'На модерации', roles: ['moderator', 'admin'] },
  { id: 'complaints', label: 'Жалобы', roles: ['moderator', 'admin'] },
  { id: 'moderated', label: 'Одобренные мной', roles: ['moderator', 'admin'] },
  { id: 'published', label: 'Опубликовано', roles: ['admin'] },
  { id: 'my', label: 'Мои посты', roles: ['contributor', 'admin'] },
  { id: 'favorites', label: 'Избранное', roles: ['authorized', 'contributor', 'moderator', 'admin'] },
]

function getInitials(name) {
  if (!name) return 'МН'
  return name.trim().split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase()).join('')
}

function formatDate(date) {
  try {
    return formatDistanceToNow(parseISO(date), { addSuffix: true, locale: ru })
  } catch {
    return date
  }
}

function StatusBadge({ status }) {
  if (status === 'published' || status === 'approved') {
    return (
      <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[var(--success-bg)] text-[var(--success)]">
        Опубликовано
      </span>
    )
  }
  if (status === 'pending') {
    return (
      <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[var(--bg-card-active)] text-[var(--text-secondary)]">
        На модерации
      </span>
    )
  }
  if (status === 'rejected') {
    return (
      <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[var(--danger-bg)] text-[var(--negative)]">
        Отклонено
      </span>
    )
  }
  return (
    <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[var(--bg-card-active)] text-[var(--text-secondary)]">
      Черновик
    </span>
  )
}

function PostCard({ post, showImageInFeed = false, canModerate = false, onModerate, onUpdate, onDeleted, currentUser, canDeleteAny = false }) {
  const navigate = useNavigate()
  const [rejecting, setRejecting] = useState(false)
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)

  // Лайк / избранное (локальное состояние, инициализируется из props)
  const [liked, setLiked] = useState(Boolean(post.is_liked))
  const [likesCount, setLikesCount] = useState(post.likes_count || 0)
  const [bookmarked, setBookmarked] = useState(Boolean(post.is_bookmarked))
  const [likeBusy, setLikeBusy] = useState(false)
  const [favBusy, setFavBusy] = useState(false)

  // Комментарии (загрузка/отправка — в компоненте CommentsSection)
  const [commentsOpen, setCommentsOpen] = useState(false)
  const [commentsCount, setCommentsCount] = useState(post.comments_count || 0)

  // Меню действий с публикацией
  const [menuOpen, setMenuOpen] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [menuError, setMenuError] = useState(null)
  const menuRef = useRef(null)

  // Редактирование публикации
  const [editing, setEditing] = useState(false)
  const [editForm, setEditForm] = useState({ title: post.title, excerpt: post.excerpt || '', content: post.content, tags: post.tags || '', image_url: post.image_url || '' })
  const [savingEdit, setSavingEdit] = useState(false)
  const [editError, setEditError] = useState(null)

  const authorName = post.author?.name || 'Пользователь'
  const initials = getInitials(authorName)
  const excerpt = post.excerpt || post.content?.slice(0, 200)
  // Картинка видна в ленте только у самой популярной публикации.
  const showImage = showImageInFeed
  const canReview = canModerate && post.status === 'pending'
  // Удалять/редактировать публикацию может только её автор (а также модератор/админ).
  const isOwn = Boolean(currentUser && post.author && post.author.id === currentUser.id)
  const canManagePost = isOwn || canDeleteAny

  useEffect(() => {
    if (!menuOpen) return undefined
    const handleClickOutside = (event) => {
      if (menuRef.current && !menuRef.current.contains(event.target)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [menuOpen])

  const handleDeletePost = async () => {
    if (deleting) return
    setDeleting(true)
    setMenuError(null)
    try {
      await api.delete(`/community/posts/${post.id}`)
      setMenuOpen(false)
      if (onDeleted) onDeleted(post.id)
    } catch (err) {
      const detail = err?.response?.data?.detail
      setMenuError(Array.isArray(detail) ? detail[0]?.msg || 'Не удалось удалить' : detail || 'Не удалось удалить публикацию')
    } finally {
      setDeleting(false)
    }
  }

  const patchPost = (patch) => {
    if (onUpdate) onUpdate(post.id, patch)
  }

  const openEdit = () => {
    setMenuOpen(false)
    setEditError(null)
    setEditForm({ title: post.title, excerpt: post.excerpt || '', content: post.content, tags: post.tags || '', image_url: post.image_url || '' })
    setEditing(true)
  }

  const handleSaveEdit = async (e) => {
    e.preventDefault()
    if (savingEdit) return
    setEditError(null)
    const title = editForm.title.trim()
    const content = editForm.content.trim()
    if (/<\s*script|javascript\s*:|<\s*iframe/i.test(title + ' ' + content)) {
      setEditError('Публикация содержит недопустимые конструкции')
      return
    }
    if ((title.match(/[A-Za-zА-Яа-яЁё]/g) || []).length < 3 || new Set(title.toLowerCase()).size <= 1) {
      setEditError('Заголовок должен быть осмысленным: минимум 3 буквы, а не набор повторяющихся символов')
      return
    }
    if (!content) {
      setEditError('Введите текст публикации')
      return
    }
    setSavingEdit(true)
    try {
      const res = await api.put(`/community/posts/${post.id}`, {
        title,
        excerpt: editForm.excerpt || undefined,
        content,
        image_url: editForm.image_url || undefined,
        tags: editForm.tags || undefined,
      })
      patchPost({
        title: res.data.title,
        excerpt: res.data.excerpt,
        content: res.data.content,
        image_url: res.data.image_url,
        tags: res.data.tags,
      })
      setEditing(false)
    } catch (err) {
      const detail = err?.response?.data?.detail
      setEditError(Array.isArray(detail) ? detail[0]?.msg || 'Не удалось сохранить' : detail || 'Не удалось сохранить изменения')
    } finally {
      setSavingEdit(false)
    }
  }

  const handleDecision = async (action) => {
    if (!onModerate) return
    const reason = comment.trim()
    if (action === 'reject' && !reason) return
    setBusy(true)
    try {
      await onModerate(post.id, action, action === 'reject' ? reason : undefined)
      setRejecting(false)
      setComment('')
    } finally {
      setBusy(false)
    }
  }

  const toggleLike = async () => {
    if (likeBusy) return
    setLikeBusy(true)
    const nextLiked = !liked
    // Оптимистичное обновление
    setLiked(nextLiked)
    setLikesCount((c) => Math.max(0, c + (nextLiked ? 1 : -1)))
    try {
      if (nextLiked) {
        await api.post('/likes', { user_article_id: post.id })
      } else {
        await api.delete(`/likes/${post.id}`)
      }
      patchPost({ is_liked: nextLiked, likes_count: Math.max(0, likesCount + (nextLiked ? 1 : -1)) })
    } catch {
      // Откат при ошибке
      setLiked(!nextLiked)
      setLikesCount((c) => Math.max(0, c + (nextLiked ? -1 : 1)))
    } finally {
      setLikeBusy(false)
    }
  }

  const toggleBookmark = async () => {
    if (favBusy) return
    setFavBusy(true)
    const nextBookmarked = !bookmarked
    setBookmarked(nextBookmarked)
    try {
      if (nextBookmarked) {
        await api.post('/favorites', { user_article_id: post.id })
      } else {
        await api.delete(`/favorites/${post.id}`)
      }
      patchPost({ is_bookmarked: nextBookmarked })
    } catch {
      setBookmarked(!nextBookmarked)
    } finally {
      setFavBusy(false)
    }
  }

  const toggleComments = () => {
    setCommentsOpen((v) => !v)
  }

  if (editing) {
    return (
      <form onSubmit={handleSaveEdit} className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] p-6 space-y-4">
        <div className="flex items-center justify-between">
          <div className="text-[15px] font-medium text-[var(--text-primary)]">Редактирование публикации</div>
          <button
            type="button"
            onClick={() => setEditing(false)}
            aria-label="Закрыть редактирование"
            className="text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)]"
          >
            <X aria-hidden="true" className="h-4 w-4" />
          </button>
        </div>
        {editError ? <div className="text-[12px] text-[var(--negative)]">{editError}</div> : null}
        <div className="space-y-2">
          <label className="text-[12px] text-[var(--text-secondary)]">Заголовок</label>
          <input
            value={editForm.title}
            onChange={(e) => setEditForm((f) => ({ ...f, title: e.target.value }))}
            required
            maxLength={500}
            className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none focus:border-[var(--brand-bright)]"
          />
        </div>
        <div className="space-y-2">
          <label className="text-[12px] text-[var(--text-secondary)]">Краткое описание</label>
          <input
            value={editForm.excerpt}
            onChange={(e) => setEditForm((f) => ({ ...f, excerpt: e.target.value }))}
            maxLength={500}
            className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
          />
        </div>
        <div className="space-y-2">
          <label className="text-[12px] text-[var(--text-secondary)]">Текст публикации</label>
          <textarea
            value={editForm.content}
            onChange={(e) => setEditForm((f) => ({ ...f, content: e.target.value }))}
            required
            rows={8}
            className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
          />
        </div>
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-2">
            <label className="text-[12px] text-[var(--text-secondary)]">Теги/рубрика</label>
            <input
              value={editForm.tags}
              onChange={(e) => setEditForm((f) => ({ ...f, tags: e.target.value }))}
              maxLength={500}
              className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
            />
          </div>
          <div className="space-y-2">
            <label className="text-[12px] text-[var(--text-secondary)]">Обложка (URL)</label>
            <input
              value={editForm.image_url}
              onChange={(e) => setEditForm((f) => ({ ...f, image_url: e.target.value }))}
              maxLength={1000}
              className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
            />
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="submit"
            disabled={savingEdit}
            className="inline-flex items-center gap-2 rounded-md bg-[var(--brand)] px-4 py-[8px] text-[12px] text-white disabled:opacity-60"
          >
            {savingEdit ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : <Check aria-hidden="true" className="h-4 w-4" />}
            Сохранить изменения
          </button>
          <button
            type="button"
            onClick={() => setEditing(false)}
            className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] px-4 py-[8px] text-[12px] text-[var(--text-secondary)]"
          >
            Отмена
          </button>
        </div>
      </form>
    )
  }

  return (
    <article className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] overflow-hidden">
      {post.image_url && showImage ? (
        <div className="h-[170px] w-full bg-cover bg-center" style={{ backgroundImage: `url(${post.image_url})` }} />
      ) : null}
      <div className="flex flex-col gap-[17px] p-6">
        <div className="flex items-center gap-[11px]">
          <div className="flex h-[34px] w-[34px] items-center justify-center rounded-full bg-[var(--mood-accent-soft)] text-[10px] text-[var(--brand-bright)]">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-[12px] font-medium text-[var(--text-primary)] truncate">{authorName}</div>
            <div className="text-[10px] text-[var(--text-muted)]">
              {post.published_at ? formatDate(post.published_at) : formatDate(post.created_at)}
            </div>
          </div>
          {canManagePost ? (
            <div className="relative" ref={menuRef}>
              <button
                type="button"
                aria-label="Действия с публикацией"
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((v) => !v)}
                className="text-[var(--text-secondary)] hover:text-[var(--text-primary)]"
              >
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
                  <circle cx="12" cy="12" r="1" />
                  <circle cx="19" cy="12" r="1" />
                  <circle cx="5" cy="12" r="1" />
                </svg>
              </button>
              {menuOpen ? (
                <div className="absolute right-0 top-full z-10 mt-1 w-48 rounded-md border border-[var(--border)] bg-[var(--bg-card)] py-1 shadow-lg">
                  <button
                    type="button"
                    onClick={openEdit}
                    disabled={deleting}
                    className="flex w-full items-center gap-2 px-3 py-2 text-left text-[12px] text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-hover)] disabled:opacity-60"
                  >
                    <Pencil aria-hidden="true" className="h-3.5 w-3.5" />
                    Редактировать
                  </button>
                  <button
                    type="button"
                    onClick={handleDeletePost}
                    disabled={deleting}
                    className="flex w-full items-center gap-2 px-3 py-2 text-left text-[12px] text-[var(--negative)] transition-colors hover:bg-[var(--bg-card-hover)] disabled:opacity-60"
                  >
                    {deleting ? (
                      <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <Trash2 aria-hidden="true" className="h-3.5 w-3.5" />
                    )}
                    Удалить публикацию
                  </button>
                  {menuError ? <div className="px-3 py-1 text-[11px] text-[var(--negative)]">{menuError}</div> : null}
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
        <h3 className="text-[25px] leading-[125%] text-[var(--text-primary)]">{post.title}</h3>
        {excerpt ? (
          <p className="text-[13px] leading-[150%] text-[var(--text-secondary)] line-clamp-3">{excerpt}</p>
        ) : null}
        <div className="flex items-center justify-between">
          <div className="text-[11px] text-[var(--brand-bright)]">{post.tags || 'Сообщество'}</div>
          <StatusBadge status={post.status} />
        </div>
        <div className="h-px w-full bg-[var(--border)]" />
        <div className="flex items-center justify-between text-[11px] text-[var(--text-secondary)]">
          <div className="flex items-center gap-[18px]">
            <button
              type="button"
              onClick={toggleLike}
              disabled={likeBusy}
              aria-pressed={liked}
              aria-label={liked ? 'Убрать лайк' : 'Нравится'}
              className={`flex items-center gap-[6px] transition-colors disabled:opacity-60 ${liked ? 'text-[var(--negative)]' : 'hover:text-[var(--negative)]'}`}
              title={liked ? 'Убрать лайк' : 'Нравится'}
            >
              <Heart aria-hidden="true" className={`h-[15px] w-[15px] ${liked ? 'fill-current' : ''}`} />
              <span>{likesCount}</span>
            </button>
            <button
              type="button"
              onClick={toggleComments}
              className="flex items-center gap-[6px] hover:text-[var(--text-primary)]"
            >
              <MessageCircle aria-hidden="true" className="h-[15px] w-[15px]" />
              <span>{commentsCount}</span>
            </button>
          </div>
          <div className="flex items-center gap-[12px]">
            <button
              type="button"
              onClick={() => navigate(`/community/posts/${post.id}`)}
              className="text-[var(--brand-bright)] hover:underline"
            >
              Читать полностью
            </button>
            <button
              type="button"
              onClick={toggleBookmark}
              disabled={favBusy}
              aria-pressed={bookmarked}
              aria-label={bookmarked ? 'Убрать из избранного' : 'В избранное'}
              className={`transition-colors disabled:opacity-60 ${bookmarked ? 'text-[var(--brand-bright)]' : 'hover:text-[var(--brand-bright)]'}`}
              title={bookmarked ? 'Убрать из избранного' : 'В избранное'}
            >
              <Bookmark aria-hidden="true" className={`h-[15px] w-[15px] ${bookmarked ? 'fill-current' : ''}`} />
            </button>
          </div>
        </div>

        {commentsOpen ? (
          <div className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] p-3">
            <CommentsSection
              articleId={post.id}
              initialCount={commentsCount}
              onCountChange={(next) => {
                setCommentsCount(next)
                patchPost({ comments_count: next })
              }}
              currentUser={currentUser}
              canDeleteAny={canDeleteAny}
            />
          </div>
        ) : null}

        {canReview ? (
          <div className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] p-3 space-y-3">
            {rejecting ? (
              <div className="space-y-2">
                <label className="text-[12px] text-[var(--text-secondary)]">Причина отклонения <span className="text-[var(--negative)]">*</span></label>
                <textarea
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  rows={2}
                  required
                  placeholder="Обязательно укажите, что нужно исправить автору"
                  className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-2 text-[12px] outline-none focus:border-[var(--brand-bright)]"
                />
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={busy || !comment.trim()}
                    onClick={() => handleDecision('reject')}
                    className="inline-flex items-center gap-1.5 rounded-md bg-[#F07A88] px-3 py-[7px] text-[12px] text-white disabled:opacity-60"
                  >
                    {busy ? <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" /> : <X aria-hidden="true" className="h-3.5 w-3.5" />}
                    Отклонить
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => { setRejecting(false); setComment('') }}
                    className="rounded-md border border-[var(--border)] bg-[var(--bg-card)] px-3 py-[7px] text-[12px] text-[var(--text-secondary)]"
                  >
                    Отмена
                  </button>
                </div>
              </div>
            ) : (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="text-[11px] text-[var(--text-muted)]">Материал ожидает решения модератора</div>
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => setRejecting(true)}
                    className="inline-flex items-center gap-1.5 rounded-md border border-[#F07A88]/50 bg-[var(--danger-bg)]/40 px-3 py-[7px] text-[12px] text-[var(--negative)] hover:bg-[var(--danger-bg)]/70 disabled:opacity-60"
                  >
                    <X aria-hidden="true" className="h-3.5 w-3.5" />
                    Отклонить
                  </button>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => handleDecision('approve')}
                    className="inline-flex items-center gap-1.5 rounded-md bg-[#45D694] px-3 py-[7px] text-[12px] text-[#06281C] hover:bg-[#3bc488] disabled:opacity-60"
                  >
                    {busy ? <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" /> : <Check aria-hidden="true" className="h-3.5 w-3.5" />}
                    Одобрить
                  </button>
                </div>
              </div>
            )}
          </div>
        ) : null}
      </div>
    </article>
  )
}

function ComplaintCard({ complaint, onResolve }) {
  const navigate = useNavigate()
  const toast = useToast()
  const [showPost, setShowPost] = useState(false)
  const [post, setPost] = useState(null)
  const [postLoading, setPostLoading] = useState(false)
  const [postError, setPostError] = useState(null)
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)

  const statusLabel = complaint.status === 'accepted' ? 'Принята' : complaint.status === 'rejected' ? 'Отклонена' : complaint.status === 'in_review' ? 'На рассмотрении' : 'Новая'
  const resolved = complaint.status === 'accepted' || complaint.status === 'rejected'

  const loadPost = async () => {
    setPostLoading(true)
    setPostError(null)
    try {
      const res = await api.get(`/community/posts/${complaint.user_article_id}`)
      setPost(res.data)
    } catch (err) {
      setPostError(err?.response?.data?.detail || 'Не удалось загрузить публикацию')
    } finally {
      setPostLoading(false)
    }
  }

  const togglePost = () => {
    const next = !showPost
    setShowPost(next)
    if (next && !post) loadPost()
  }

  const resolve = async (status) => {
    if (busy) return
    const reason = comment.trim()
    if (!reason) {
      setError('Укажите комментарий-причину')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await api.patch(`/complaints/${complaint.id}`, { status, resolution: reason })
      toast.push(status === 'accepted' ? 'Жалоба принята, статья удалена' : 'Жалоба отклонена', 'success')
      if (onResolve) onResolve(complaint.id, status)
    } catch (err) {
      const detail = err?.response?.data?.detail
      setError(Array.isArray(detail) ? detail[0]?.msg || 'Не удалось обработать жалобу' : detail || 'Не удалось обработать жалобу')
    } finally {
      setBusy(false)
    }
  }

  return (
    <article className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] p-6 space-y-3">
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-[11px] text-[var(--text-muted)]">
          <AlertCircle aria-hidden="true" className="h-4 w-4 text-[var(--negative)]" />
          Жалоба #{complaint.id}
        </div>
        <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[var(--bg-card-active)] text-[var(--text-secondary)]">
          {statusLabel}
        </span>
      </div>
      <p className="text-[13px] leading-[150%] text-[var(--text-secondary)]">{complaint.reason}</p>
      <div className="text-[10px] text-[var(--text-muted)]">
        {complaint.created_at ? formatDate(complaint.created_at) : ''}
        {complaint.user_article_id ? ` · Публикация #${complaint.user_article_id}` : ''}
      </div>

      {complaint.user_article_id && !resolved ? (
        <div className="space-y-3 border-t border-[var(--border)] pt-3">
          <button
            type="button"
            onClick={togglePost}
            className="text-[12px] text-[var(--brand-bright)] hover:underline"
          >
            {showPost ? 'Скрыть публикацию' : 'Посмотреть публикацию автора'}
          </button>

          {showPost ? (
            <div className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] p-3 space-y-2">
              {postLoading ? (
                <div className="flex justify-center py-3">
                  <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin text-[var(--brand-bright)]" />
                </div>
              ) : postError ? (
                <div className="text-[12px] text-[var(--negative)]">{postError}</div>
              ) : post ? (
                <>
                  <div className="text-[13px] font-medium text-[var(--text-primary)]">{post.title}</div>
                  <p className="text-[12px] leading-[150%] text-[var(--text-secondary)] whitespace-pre-line line-clamp-6">{post.content}</p>
                  <button
                    type="button"
                    onClick={() => navigate(`/community/posts/${post.id}`)}
                    className="text-[11px] text-[var(--brand-bright)] hover:underline"
                  >
                    Открыть полностью →
                  </button>
                </>
              ) : null}
            </div>
          ) : null}

          <div className="space-y-2">
            <label className="text-[12px] text-[var(--text-secondary)]">Комментарий-причина <span className="text-[var(--negative)]">*</span></label>
            <textarea
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              rows={2}
              placeholder="Причина принятия или отклонения жалобы"
              className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-2 text-[12px] outline-none focus:border-[var(--brand-bright)]"
            />
            {error ? <div className="text-[12px] text-[var(--negative)]">{error}</div> : null}
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={busy || !comment.trim()}
                onClick={() => resolve('accepted')}
                className="inline-flex items-center gap-1.5 rounded-md bg-[#F07A88] px-3 py-[7px] text-[12px] text-white disabled:opacity-60"
              >
                {busy ? <Loader2 aria-hidden="true" className="h-3.5 w-3.5 animate-spin" /> : <X aria-hidden="true" className="h-3.5 w-3.5" />}
                Принять жалобу (удалить статью)
              </button>
              <button
                type="button"
                disabled={busy || !comment.trim()}
                onClick={() => resolve('rejected')}
                className="inline-flex items-center gap-1.5 rounded-md border border-[var(--border)] bg-[var(--bg-card)] px-3 py-[7px] text-[12px] text-[var(--text-secondary)] disabled:opacity-60"
              >
                Отклонить жалобу
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {resolved && complaint.resolution ? (
        <div className="border-t border-[var(--border)] pt-2 text-[11px] text-[var(--text-muted)]">
          Решение: {complaint.resolution}
        </div>
      ) : null}
    </article>
  )
}

export default function CommunityNewsPage() {
  const { user } = useAuth()
  const toast = useToast()
  const role = user?.role || 'authorized'
  const isAdmin = role === 'admin'
  // Писать публикации могут контрибьютор и админ (модератор — только проверяет).
  const canWrite = role === 'contributor' || isAdmin
  // Одобрять/отклонять публикации могут модератор и админ.
  const canModerate = role === 'moderator' || isAdmin
  // Обычный пользователь видит гайд с приглашением стать контрибьютором.
  const showEmailGuide = role === 'authorized'

  const [activeTab, setActiveTab] = useState('all')
  const [posts, setPosts] = useState([])
  const [complaints, setComplaints] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(1)
  const [total, setTotal] = useState(0)
  const [search, setSearch] = useState('')
  const [appliedSearch, setAppliedSearch] = useState('')
  const [showComposer, setShowComposer] = useState(false)
  const [guideOpen, setGuideOpen] = useState(false)
  const [form, setForm] = useState({ title: '', excerpt: '', content: '', image_url: '', tags: '' })
  const [creating, setCreating] = useState(false)
  const [savingDraft, setSavingDraft] = useState(false)
  const [createError, setCreateError] = useState(null)

  const visibleTabs = TABS.filter((tab) => tab.roles.includes(role))

  const fetchPosts = useCallback(async () => {
    setLoading(true)
    setError(null)
    setComplaints([])
    try {
      const params = new URLSearchParams({ page: String(page), page_size: '10' })
      if (appliedSearch) params.set('search', appliedSearch)
      let url = `/community/posts?${params.toString()}`
      if (activeTab === 'my') {
        url = `/community/me/posts?${params.toString()}`
      } else if (activeTab === 'favorites') {
        url = `/favorites/me?${params.toString()}`
      } else if (activeTab === 'pending') {
        params.set('status', 'pending')
        url = `/community/posts?${params.toString()}`
      } else if (activeTab === 'moderated') {
        url = `/community/posts/moderated-by-me?${params.toString()}`
      } else if (activeTab === 'complaints') {
        url = `/complaints?${params.toString()}`
      }
      const res = await api.get(url)
      if (activeTab === 'complaints') {
        setComplaints(res.data.items || [])
        setTotal(res.data.total || 0)
        setTotalPages(res.data.total_pages || 1)
      } else {
        setPosts(res.data.items || [])
        setTotal(res.data.total || 0)
        setTotalPages(res.data.total_pages || 1)
      }
    } catch (err) {
      setError('Не удалось загрузить публикации сообщества')
    } finally {
      setLoading(false)
    }
  }, [page, appliedSearch, activeTab])

  useEffect(() => {
    fetchPosts()
  }, [fetchPosts])

  const handleSearch = (e) => {
    e.preventDefault()
    setAppliedSearch(search.trim())
    setPage(1)
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    if (!user) return
    setCreateError(null)

    // Клиентская валидация (дублирует серверную).
    const title = form.title.trim()
    const content = form.content.trim()
    if (/<\s*script|javascript\s*:|<\s*iframe/i.test(title + ' ' + content)) {
      setCreateError('Публикация содержит недопустимые конструкции')
      return
    }
    if ((title.match(/[A-Za-zА-Яа-яЁё]/g) || []).length < 3 || new Set(title.toLowerCase()).size <= 1) {
      setCreateError('Заголовок должен быть осмысленным: минимум 3 буквы, а не набор повторяющихся символов')
      return
    }
    if (content.length < 1) {
      setCreateError('Введите текст публикации')
      return
    }

    setCreating(true)
    try {
      await api.post('/community/posts', {
        title,
        excerpt: form.excerpt || undefined,
        content,
        image_url: form.image_url || undefined,
        tags: form.tags || undefined,
        status: 'pending',
      })
      setForm({ title: '', excerpt: '', content: '', image_url: '', tags: '' })
      setShowComposer(false)
      setActiveTab('my')
      setPage(1)
      fetchPosts()
      toast.push('Публикация отправлена на модерацию', 'success')
    } catch (err) {
      const detail = err?.response?.data?.detail
      const message = Array.isArray(detail)
        ? detail[0]?.msg || 'Проверьте правильность заполнения'
        : detail || 'Не удалось создать публикацию'
      setCreateError(message)
    } finally {
      setCreating(false)
    }
  }

  const handleSaveDraft = async () => {
    if (!user) return
    setCreateError(null)
    const title = form.title.trim()
    const content = form.content.trim()
    if (!title) {
      setCreateError('Введите заголовок черновика')
      return
    }
    if (!content) {
      setCreateError('Введите текст черновика')
      return
    }
    setSavingDraft(true)
    try {
      await api.post('/community/posts', {
        title,
        excerpt: form.excerpt || undefined,
        content,
        image_url: form.image_url || undefined,
        tags: form.tags || undefined,
        status: 'draft',
      })
      setForm({ title: '', excerpt: '', content: '', image_url: '', tags: '' })
      setShowComposer(false)
      setActiveTab('my')
      setPage(1)
      fetchPosts()
      toast.push('Черновик сохранён', 'success')
    } catch (err) {
      const detail = err?.response?.data?.detail
      const message = Array.isArray(detail)
        ? detail[0]?.msg || 'Не удалось сохранить черновик'
        : detail || 'Не удалось сохранить черновик'
      setCreateError(message)
    } finally {
      setSavingDraft(false)
    }
  }

  const handleModerate = async (postId, action, comment) => {
    try {
      await api.post(`/community/posts/${postId}/moderate`, {
        action,
        comment: comment || undefined,
      })
      // После решения обновляем ленту (пост уходит из «На модерации»).
      if (page === 1) {
        fetchPosts()
      } else {
        setPage(1)
      }
      toast.push(action === 'approve' ? 'Публикация одобрена' : 'Публикация отклонена', 'success')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Не удалось принять решение по публикации')
    }
  }

  const handlePostUpdate = (postId, patch) => {
    // На вкладке «Избранное» удаление из избранного убирает карточку из списка.
    if (activeTab === 'favorites' && patch.is_bookmarked === false) {
      setPosts((prev) => prev.filter((p) => p.id !== postId))
      setTotal((t) => Math.max(0, t - 1))
      return
    }
    setPosts((prev) => prev.map((p) => (p.id === postId ? { ...p, ...patch } : p)))
  }

  const handlePostDeleted = (postId) => {
    setPosts((prev) => prev.filter((p) => p.id !== postId))
    setTotal((t) => Math.max(0, t - 1))
    toast.push('Публикация удалена', 'success')
  }

  const isComplaintsTab = activeTab === 'complaints'
  const guideEmailText = 'Хотите стать контрибьютером? Напишите нам на почту: contributors@moodnews.ru'
  // ID самой популярной публикации (по лайкам) — только у неё фото видно в ленте.
  const mostPopularPost = posts.reduce((best, p) => {
    if (!best) return p
    return (p.likes_count || 0) > (best.likes_count || 0) ? p : best
  }, null)
  const mostPopularId = mostPopularPost?.id ?? null

  return (
    <div className="space-y-6 text-[var(--text-primary)]">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="space-y-1">
          <h1 className="text-[30px] font-bold leading-[1.15] tracking-tight text-[var(--text-primary)] sm:text-[36px]">Новости сообщества</h1>
          <p className="text-[13px] text-[var(--text-secondary)]">
            Обсуждения, аналитические заметки и пользовательские материалы от сообщества MoodNews.
          </p>
        </div>
        {canWrite ? (
          <button
            type="button"
            onClick={() => setShowComposer((v) => !v)}
            className="inline-flex items-center gap-2 rounded-md bg-[var(--brand)] px-[18px] py-[12px] text-[13px] text-white border border-[var(--brand)]"
          >
            <PenLine aria-hidden="true" className="h-[15px] w-[15px]" />
            Написать публикацию
          </button>
        ) : null}
      </div>

      {/* Publication guide */}
      <div className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)]">
        <button
          type="button"
          onClick={() => setGuideOpen((v) => !v)}
          aria-expanded={guideOpen}
          className="flex w-full items-center justify-between gap-3 px-6 py-4 text-left"
        >
          <div className="flex items-center gap-3">
            <span className="rounded-full bg-[var(--mood-accent-soft)] px-2.5 py-1 text-[10px] font-medium uppercase tracking-wide text-[var(--brand-bright)]">
              Гайд
            </span>
            <span className="text-[16px] font-semibold text-[var(--text-primary)]">Как начать публикацию</span>
          </div>
          <ChevronDown aria-hidden="true" className={`h-5 w-5 text-[var(--text-secondary)] transition-transform ${guideOpen ? 'rotate-180' : ''}`} />
        </button>
        {showEmailGuide ? (
          <p className="px-6 pb-2 text-[13px] leading-[150%] text-[var(--text-secondary)]">
            {guideEmailText}
          </p>
        ) : (
          <p className="px-6 pb-2 text-[13px] leading-[150%] text-[var(--text-secondary)]">
            Делитесь наблюдениями, факт-чеками, подборками источников и выводами по медийной повестке. Краткий контекст помогает сообществу лучше понять материал.
          </p>
        )}
        {guideOpen ? (
          <div className="border-t border-[var(--border)] px-6 py-4">
            <h3 className="mb-3 text-[13px] font-semibold text-[var(--text-primary)]">Рекомендации по публикациям</h3>
            <ol className="space-y-2 text-[13px] leading-[150%] text-[var(--text-secondary)]">
              <li><span className="font-medium text-[var(--text-primary)]">Начинайте с главного.</span> Сформулируйте основную мысль в заголовке и кратко объясните, о чём публикация.</li>
              <li><span className="font-medium text-[var(--text-primary)]">Добавляйте контекст.</span> Укажите, что произошло, когда это случилось и почему событие важно.</li>
              <li><span className="font-medium text-[var(--text-primary)]">Проверяйте факты.</span> Отделяйте подтверждённую информацию от предположений и личных оценок.</li>
              <li><span className="font-medium text-[var(--text-primary)]">Прикладывайте источники.</span> Добавляйте ссылки на первоисточники и другие материалы, которые помогают проверить информацию.</li>
              <li><span className="font-medium text-[var(--text-primary)]">Соблюдайте нейтральность.</span> Избегайте оскорблений, необоснованных обвинений и манипулятивных формулировок.</li>
              <li><span className="font-medium text-[var(--text-primary)]">Обозначайте личное мнение.</span> Если публикация содержит вашу интерпретацию события, явно отделяйте её от фактов.</li>
            </ol>
          </div>
        ) : null}
      </div>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          {visibleTabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => {
                setActiveTab(tab.id)
                setPage(1)
              }}
              className={`rounded-md px-3 py-[8px] text-[12px] border ${
                activeTab === tab.id
                  ? 'bg-[var(--mood-accent-soft)] text-[var(--brand-bright)] border-[var(--border)]'
                  : 'bg-[var(--bg-secondary)] text-[var(--text-primary)] border-[var(--border)]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <form onSubmit={handleSearch} className="flex items-center gap-1.5 rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] px-2.5 py-[6px]">
          <Search aria-hidden="true" className="h-[14px] w-[14px] text-[var(--text-secondary)]" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Поиск по сообществу"
            className="w-full bg-transparent text-[13px] text-[var(--text-primary)] placeholder:text-[var(--text-muted)] outline-none lg:w-[260px]"
          />
        </form>
      </div>

      {showComposer && canWrite ? (
        <form onSubmit={handleCreate} className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[15px]">Новая публикация</div>
              <div className="text-[12px] text-[var(--text-secondary)]">Материалы проходят модерацию перед публикацией.</div>
            </div>
          </div>
          {createError ? <div className="text-[12px] text-[var(--negative)]">{createError}</div> : null}
          <div className="space-y-2">
            <label className="text-[12px] text-[var(--text-secondary)]">Заголовок</label>
            <input
              value={form.title}
              onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
              required
              className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none focus:border-[var(--brand-bright)]"
            />
          </div>
          <div className="space-y-2">
            <label className="text-[12px] text-[var(--text-secondary)]">Краткое описание</label>
            <input
              value={form.excerpt}
              onChange={(e) => setForm((f) => ({ ...f, excerpt: e.target.value }))}
              className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
            />
          </div>
          <div className="space-y-2">
            <label className="text-[12px] text-[var(--text-secondary)]">Текст публикации</label>
            <textarea
              value={form.content}
              onChange={(e) => setForm((f) => ({ ...f, content: e.target.value }))}
              required
              rows={8}
              className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
            />
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-[12px] text-[var(--text-secondary)]">Теги/рубрика</label>
              <input
                value={form.tags}
                onChange={(e) => setForm((f) => ({ ...f, tags: e.target.value }))}
                className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
              />
            </div>
            <div className="space-y-2">
              <label className="text-[12px] text-[var(--text-secondary)]">Обложка (URL)</label>
              <input
                value={form.image_url}
                onChange={(e) => setForm((f) => ({ ...f, image_url: e.target.value }))}
                className="w-full rounded-md border border-[var(--border)] bg-[var(--bg-primary)] px-3 py-[12px] text-[13px] outline-none"
              />
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" onClick={handleSaveDraft} disabled={savingDraft} className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] px-4 py-[8px] text-[12px] disabled:opacity-60">
              Сохранить черновик
            </button>
            <button type="submit" disabled={creating} className="inline-flex items-center gap-2 rounded-md bg-[var(--brand)] px-4 py-[8px] text-[12px] disabled:opacity-60">
              {creating ? <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" /> : <Plus aria-hidden="true" className="h-4 w-4" />}
              Отправить на модерацию
            </button>
          </div>
        </form>
      ) : null}

      <div>
        <div className="space-y-5">
          {loading ? (
            <div className="flex items-center justify-center rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] py-12">
              <Loader2 aria-hidden="true" className="h-6 w-6 animate-spin text-[var(--brand-bright)]" />
            </div>
          ) : error ? (
            <div className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] px-6 py-6 text-center">
              <p className="text-[13px] text-[var(--negative)]">{error}</p>
              <button
                type="button"
                onClick={fetchPosts}
                className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] px-3 py-1.5 text-[12px] text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)]"
              >
                Повторить загрузку
              </button>
            </div>
          ) : isComplaintsTab ? (
            complaints.length === 0 ? (
              <div className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] px-6 py-10 text-center text-[13px] text-[var(--text-secondary)]">
                Жалоб пока нет.
              </div>
            ) : (
              complaints.map((complaint) => (
                <ComplaintCard
                  key={complaint.id}
                  complaint={complaint}
                  onResolve={(id, status) => {
                    setComplaints((prev) => prev.filter((c) => c.id !== id))
                    setTotal((t) => Math.max(0, t - 1))
                  }}
                />
              ))
            )
          ) : posts.length === 0 ? (
            <div className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] px-6 py-10 text-center text-[13px] text-[var(--text-secondary)]">
              {activeTab === 'favorites' ? 'В избранном пока ничего нет. Добавляйте публикации с помощью закладки.' : 'Пока нет публикаций в этой ленте.'}
            </div>
          ) : (
            posts.map((post) => (
              <PostCard
                key={post.id}
                post={post}
                showImageInFeed={post.id === mostPopularId}
                canModerate={canModerate}
                onModerate={handleModerate}
                onUpdate={handlePostUpdate}
                onDeleted={handlePostDeleted}
                currentUser={user}
                canDeleteAny={canModerate}
              />
            ))
          )}
          {totalPages > 1 ? (
            <div className="flex items-center justify-between rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] px-5 py-3">
              <div className="text-[11px] text-[var(--text-muted)]">
                Показано {isComplaintsTab ? complaints.length : posts.length} из {total}
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page === 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] p-2 disabled:opacity-40"
                >
                  <ChevronLeft aria-hidden="true" className="h-4 w-4" />
                </button>
                <div className="text-[12px] text-[var(--text-secondary)]">
                  {page} / {totalPages}
                </div>
                <button
                  type="button"
                  disabled={page === totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="rounded-md border border-[var(--border)] bg-[var(--bg-secondary)] p-2 disabled:opacity-40"
                >
                  <ChevronRight aria-hidden="true" className="h-4 w-4" />
                </button>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}