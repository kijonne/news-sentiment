import { useState, useEffect, useCallback } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { Loader2, ChevronLeft, Heart, Bookmark } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import api from '../hooks/api'
import { useToast } from '../components/ToastProvider'
import CommentsSection from '../components/CommentsSection'
import { formatDistanceToNow, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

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

export default function CommunityPostPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { user } = useAuth()
  const toast = useToast()
  const role = user?.role || 'authorized'
  const canDeleteAny = role === 'moderator' || role === 'admin'

  const [post, setPost] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [liked, setLiked] = useState(false)
  const [likesCount, setLikesCount] = useState(0)
  const [bookmarked, setBookmarked] = useState(false)
  const [likeBusy, setLikeBusy] = useState(false)
  const [favBusy, setFavBusy] = useState(false)
  const [commentsCount, setCommentsCount] = useState(0)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.get(`/community/posts/${id}`)
      const p = res.data
      setPost(p)
      setLiked(Boolean(p.is_liked))
      setLikesCount(p.likes_count || 0)
      setBookmarked(Boolean(p.is_bookmarked))
      setCommentsCount(p.comments_count || 0)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Не удалось загрузить публикацию')
    } finally {
      setLoading(false)
    }
  }, [id])

  useEffect(() => {
    load()
  }, [load])

  const toggleLike = async () => {
    if (likeBusy || !post) return
    setLikeBusy(true)
    const nextLiked = !liked
    setLiked(nextLiked)
    setLikesCount((c) => Math.max(0, c + (nextLiked ? 1 : -1)))
    try {
      if (nextLiked) {
        await api.post('/likes', { user_article_id: post.id })
      } else {
        await api.delete(`/likes/${post.id}`)
      }
    } catch {
      setLiked(!nextLiked)
      setLikesCount((c) => Math.max(0, c + (nextLiked ? -1 : 1)))
    } finally {
      setLikeBusy(false)
    }
  }

  const toggleBookmark = async () => {
    if (favBusy || !post) return
    setFavBusy(true)
    const nextBookmarked = !bookmarked
    setBookmarked(nextBookmarked)
    try {
      if (nextBookmarked) {
        await api.post('/favorites', { user_article_id: post.id })
      } else {
        await api.delete(`/favorites/${post.id}`)
      }
      toast.push(nextBookmarked ? 'Добавлено в избранное' : 'Убрано из избранного', 'success')
    } catch {
      setBookmarked(!nextBookmarked)
    } finally {
      setFavBusy(false)
    }
  }

  const authorName = post?.author?.name || 'Пользователь'
  const initials = getInitials(authorName)

  return (
    <div className="mx-auto w-full max-w-[900px] space-y-5 text-[var(--text-primary)]">
      <button
        type="button"
        onClick={() => navigate('/community')}
        className="inline-flex items-center gap-1.5 text-[13px] text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)]"
      >
        <ChevronLeft aria-hidden="true" className="h-4 w-4" />
        Назад к новостям сообщества
      </button>

      {loading ? (
        <div className="flex items-center justify-center rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] py-16">
          <Loader2 aria-hidden="true" className="h-6 w-6 animate-spin text-[var(--brand-bright)]" />
        </div>
      ) : error || !post ? (
        <div className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] px-6 py-10 text-center">
          <p className="text-[13px] text-[var(--negative)]">{error || 'Публикация не найдена'}</p>
          <button
            type="button"
            onClick={load}
            className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] px-3 py-1.5 text-[12px] text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)]"
          >
            Повторить загрузку
          </button>
        </div>
      ) : (
        <>
          <article className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] overflow-hidden">
            {post.image_url ? (
              <div className="h-[260px] w-full bg-cover bg-center" style={{ backgroundImage: `url(${post.image_url})` }} />
            ) : null}
            <div className="flex flex-col gap-[17px] p-6 sm:p-8">
              <div className="flex items-center gap-[11px]">
                <div className="flex h-[36px] w-[36px] items-center justify-center rounded-full bg-[var(--mood-accent-soft)] text-[11px] text-[var(--brand-bright)]">
                  {initials}
                </div>
                <div className="min-w-0 flex-1">
                  <div className="text-[13px] font-medium text-[var(--text-primary)] truncate">{authorName}</div>
                  <div className="text-[11px] text-[var(--text-muted)]">
                    {post.published_at ? formatDate(post.published_at) : formatDate(post.created_at)}
                  </div>
                </div>
              </div>

              <h1 className="text-[26px] font-bold leading-[1.2] text-[var(--text-primary)] sm:text-[32px]">{post.title}</h1>

              <div className="text-[11px] text-[var(--brand-bright)]">{post.tags || 'Сообщество'}</div>

              <p className="text-[15px] leading-[165%] text-[var(--text-secondary)] whitespace-pre-line">{post.content}</p>

              <div className="h-px w-full bg-[var(--border)]" />

              <div className="flex items-center gap-[18px] text-[12px] text-[var(--text-secondary)]">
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
                  onClick={toggleBookmark}
                  disabled={favBusy}
                  aria-pressed={bookmarked}
                  aria-label={bookmarked ? 'Убрать из избранного' : 'В избранное'}
                  className={`flex items-center gap-[6px] transition-colors disabled:opacity-60 ${bookmarked ? 'text-[var(--brand-bright)]' : 'hover:text-[var(--brand-bright)]'}`}
                  title={bookmarked ? 'Убрать из избранного' : 'В избранное'}
                >
                  <Bookmark aria-hidden="true" className={`h-[15px] w-[15px] ${bookmarked ? 'fill-current' : ''}`} />
                  <span>В избранное</span>
                </button>
              </div>
            </div>
          </article>

          <div className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] p-6">
            <CommentsSection
              articleId={post.id}
              initialCount={commentsCount}
              onCountChange={setCommentsCount}
              currentUser={user}
              canDeleteAny={canDeleteAny}
            />
          </div>
        </>
      )}
    </div>
  )
}