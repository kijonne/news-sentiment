import { useState, useEffect, useCallback } from 'react'
import { Loader2, PenLine, Search, Heart, MessageCircle, Bookmark, ChevronLeft, ChevronRight, Plus, ChevronDown } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'
import api from '../hooks/api'
import { formatDistanceToNow, parseISO } from 'date-fns'
import { ru } from 'date-fns/locale'

const TABS = [
  { id: 'all', label: 'Все публикации' },
  { id: 'published', label: 'Опубликовано' },
  { id: 'pending', label: 'На модерации' },
  { id: 'my', label: 'Мои посты' },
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
  if (status === 'published') {
    return (
      <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[#112C23] text-[#45D694]">
        Опубликовано
      </span>
    )
  }
  if (status === 'pending') {
    return (
      <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[#202632] text-[#96A3BA]">
        На модерации
      </span>
    )
  }
  if (status === 'rejected') {
    return (
      <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[#311C24] text-[#F07A88]">
        Отклонено
      </span>
    )
  }
  return (
    <span className="inline-flex items-center rounded px-2 py-0.5 text-[11px] font-mono bg-[#1F1F28] text-[#A0A0B1]">
      Черновик
    </span>
  )
}

function PostCard({ post }) {
  const authorName = post.author?.name || 'Пользователь'
  const initials = getInitials(authorName)
  const excerpt = post.excerpt || post.content?.slice(0, 200)

  return (
    <article className="rounded-[10px] border border-[#292933] bg-[#111117] overflow-hidden">
      {post.image_url ? (
        <div className="h-[170px] w-full bg-cover bg-center" style={{ backgroundImage: `url(${post.image_url})` }} />
      ) : null}
      <div className="flex flex-col gap-[17px] p-6">
        <div className="flex items-center gap-[11px]">
          <div className="flex h-[34px] w-[34px] items-center justify-center rounded-full bg-[#241B43] text-[10px] text-[#B4A0FF]">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <div className="text-[12px] font-medium text-[#F2F0F5] truncate">{authorName}</div>
            <div className="text-[10px] text-[#727285]">
              {post.published_at ? formatDate(post.published_at) : formatDate(post.created_at)}
            </div>
          </div>
          <button type="button" className="text-[#A0A0B1] hover:text-[#F2F0F5]">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5">
              <circle cx="12" cy="12" r="1" />
              <circle cx="19" cy="12" r="1" />
              <circle cx="5" cy="12" r="1" />
            </svg>
          </button>
        </div>
        <h3 className="text-[25px] leading-[125%] text-[#F2F0F5]">{post.title}</h3>
        {excerpt ? <p className="text-[13px] leading-[150%] text-[#A0A0B1] line-clamp-3">{excerpt}</p> : null}
        <div className="flex items-center justify-between">
          <div className="text-[11px] text-[#B4A0FF]">{post.tags || 'Сообщество'}</div>
          <StatusBadge status={post.status} />
        </div>
        <div className="h-px w-full bg-[#292933]" />
        <div className="flex items-center justify-between text-[11px] text-[#A0A0B1]">
          <div className="flex items-center gap-[22px]">
            <div className="flex items-center gap-[6px]">
              <Heart className="h-[15px] w-[15px]" />
              <span>{post.likes_count || 0}</span>
            </div>
            <div className="flex items-center gap-[6px]">
              <MessageCircle className="h-[15px] w-[15px]" />
              <span>{post.comments_count || 0}</span>
            </div>
          </div>
          <div className="flex items-center gap-[12px]">
            <button type="button" className="text-[#B4A0FF] hover:underline">Читать полностью</button>
            <Bookmark className="h-[15px] w-[15px]" />
          </div>
        </div>
      </div>
    </article>
  )
}

export default function CommunityNewsPage() {
  const { user } = useAuth()
  const [activeTab, setActiveTab] = useState('all')
  const [posts, setPosts] = useState([])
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
  const [createError, setCreateError] = useState(null)

  const fetchPosts = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams({ page: String(page), page_size: '10' })
      if (appliedSearch) params.set('search', appliedSearch)
      let url = `/community/posts?${params.toString()}`
      if (activeTab === 'my') {
        url = `/community/me/posts?${params.toString()}`
      }
      const res = await api.get(url)
      setPosts(res.data.items || [])
      setTotal(res.data.total || 0)
      setTotalPages(res.data.total_pages || 1)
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
    setCreating(true)
    setCreateError(null)
    try {
      await api.post('/community/posts', {
        title: form.title,
        excerpt: form.excerpt || undefined,
        content: form.content,
        image_url: form.image_url || undefined,
        tags: form.tags || undefined,
        status: 'pending',
      })
      setForm({ title: '', excerpt: '', content: '', image_url: '', tags: '' })
      setShowComposer(false)
      setActiveTab('my')
      setPage(1)
      fetchPosts()
    } catch (err) {
      setCreateError(err?.response?.data?.detail || 'Не удалось создать публикацию')
    } finally {
      setCreating(false)
    }
  }

  return (
    <div className="space-y-6 text-[#F2F0F5]">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="space-y-1">
          <h1 className="text-[30px] font-bold leading-[1.15] tracking-tight text-[var(--text-primary)] sm:text-[36px]">Новости сообщества</h1>
          <p className="text-[13px] text-[#A0A0B1]">
            Обсуждения, аналитические заметки и пользовательские материалы от сообщества MoodNews.
          </p>
        </div>
        <button
          type="button"
          onClick={() => setShowComposer((v) => !v)}
          className="inline-flex items-center gap-2 rounded-md bg-[#7956FF] px-[18px] py-[12px] text-[13px] text-white border border-[#7956FF]"
        >
          <PenLine className="h-[15px] w-[15px]" />
          Написать публикацию
        </button>
      </div>

      {/* Publication guide */}
      <div className="rounded-[10px] border border-[#292933] bg-[#111117]">
        <button
          type="button"
          onClick={() => setGuideOpen((v) => !v)}
          aria-expanded={guideOpen}
          className="flex w-full items-center justify-between gap-3 px-6 py-4 text-left"
        >
          <div className="flex items-center gap-3">
            <span className="rounded-full bg-[#241B43] px-2.5 py-1 text-[10px] font-medium uppercase tracking-wide text-[#B4A0FF]">
              Гайд
            </span>
            <span className="text-[16px] font-semibold text-[#F2F0F5]">Как начать публикацию</span>
          </div>
          <ChevronDown className={`h-5 w-5 text-[#A0A0B1] transition-transform ${guideOpen ? 'rotate-180' : ''}`} />
        </button>
        <p className="px-6 pb-2 text-[13px] leading-[150%] text-[#A0A0B1]">
          Делитесь наблюдениями, факт-чеками, подборками источников и выводами по медийной повестке. Краткий контекст помогает сообществу лучше понять материал.
        </p>
        {guideOpen ? (
          <div className="border-t border-[#292933] px-6 py-4">
            <h3 className="mb-3 text-[13px] font-semibold text-[#F2F0F5]">Рекомендации по публикациям</h3>
            <ol className="space-y-2 text-[13px] leading-[150%] text-[#A0A0B1]">
              <li><span className="font-medium text-[#F2F0F5]">Начинайте с главного.</span> Сформулируйте основную мысль в заголовке и кратко объясните, о чём публикация.</li>
              <li><span className="font-medium text-[#F2F0F5]">Добавляйте контекст.</span> Укажите, что произошло, когда это случилось и почему событие важно.</li>
              <li><span className="font-medium text-[#F2F0F5]">Проверяйте факты.</span> Отделяйте подтверждённую информацию от предположений и личных оценок.</li>
              <li><span className="font-medium text-[#F2F0F5]">Прикладывайте источники.</span> Добавляйте ссылки на первоисточники и другие материалы, которые помогают проверить информацию.</li>
              <li><span className="font-medium text-[#F2F0F5]">Соблюдайте нейтральность.</span> Избегайте оскорблений, необоснованных обвинений и манипулятивных формулировок.</li>
              <li><span className="font-medium text-[#F2F0F5]">Обозначайте личное мнение.</span> Если публикация содержит вашу интерпретацию события, явно отделяйте её от фактов.</li>
            </ol>
          </div>
        ) : null}
      </div>

      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-2">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => {
                setActiveTab(tab.id)
                setPage(1)
              }}
              className={`rounded-md px-3 py-[8px] text-[12px] border ${
                activeTab === tab.id
                  ? 'bg-[#241B43] text-[#B4A0FF] border-[#292933]'
                  : 'bg-[#181820] text-[#F2F0F5] border-[#292933]'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <form onSubmit={handleSearch} className="flex items-center gap-1.5 rounded-md border border-[#292933] bg-[#181820] px-2.5 py-[6px]">
          <Search className="h-[14px] w-[14px] text-[#A0A0B1]" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Поиск по сообществу"
            className="w-full bg-transparent text-[13px] text-[#F2F0F5] placeholder:text-[#727285] outline-none lg:w-[260px]"
          />
        </form>
      </div>

      {showComposer && user ? (
        <form onSubmit={handleCreate} className="rounded-[10px] border border-[#292933] bg-[#111117] p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="text-[15px]">Новая публикация</div>
              <div className="text-[12px] text-[#A0A0B1]">Материалы проходят модерацию перед публикацией.</div>
            </div>
            <div className="text-[11px] text-[#727285]">Черновик/на модерации</div>
          </div>
          {createError ? <div className="text-[12px] text-[#F07A88]">{createError}</div> : null}
          <div className="space-y-2">
            <label className="text-[12px] text-[#A0A0B1]">Заголовок</label>
            <input
              value={form.title}
              onChange={(e) => setForm((f) => ({ ...f, title: e.target.value }))}
              required
              className="w-full rounded-md border border-[#292933] bg-[#09090C] px-3 py-[12px] text-[13px] outline-none focus:border-[#7956FF]"
            />
          </div>
          <div className="space-y-2">
            <label className="text-[12px] text-[#A0A0B1]">Краткое описание</label>
            <input
              value={form.excerpt}
              onChange={(e) => setForm((f) => ({ ...f, excerpt: e.target.value }))}
              className="w-full rounded-md border border-[#292933] bg-[#09090C] px-3 py-[12px] text-[13px] outline-none"
            />
          </div>
          <div className="space-y-2">
            <label className="text-[12px] text-[#A0A0B1]">Текст публикации</label>
            <textarea
              value={form.content}
              onChange={(e) => setForm((f) => ({ ...f, content: e.target.value }))}
              required
              rows={8}
              className="w-full rounded-md border border-[#292933] bg-[#09090C] px-3 py-[12px] text-[13px] outline-none"
            />
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="space-y-2">
              <label className="text-[12px] text-[#A0A0B1]">Теги/рубрика</label>
              <input
                value={form.tags}
                onChange={(e) => setForm((f) => ({ ...f, tags: e.target.value }))}
                className="w-full rounded-md border border-[#292933] bg-[#09090C] px-3 py-[12px] text-[13px] outline-none"
              />
            </div>
            <div className="space-y-2">
              <label className="text-[12px] text-[#A0A0B1]">Обложка (URL)</label>
              <input
                value={form.image_url}
                onChange={(e) => setForm((f) => ({ ...f, image_url: e.target.value }))}
                className="w-full rounded-md border border-[#292933] bg-[#09090C] px-3 py-[12px] text-[13px] outline-none"
              />
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" onClick={() => setShowComposer(false)} className="rounded-md border border-[#292933] bg-[#181820] px-4 py-[8px] text-[12px]">
              Сохранить черновик
            </button>
            <button type="submit" disabled={creating} className="inline-flex items-center gap-2 rounded-md bg-[#7956FF] px-4 py-[8px] text-[12px] disabled:opacity-60">
              {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
              Отправить на модерацию
            </button>
          </div>
        </form>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-[1fr_402px]">
        <div className="space-y-5">
          {loading ? (
            <div className="flex items-center justify-center rounded-[10px] border border-[#292933] bg-[#111117] py-12">
              <Loader2 className="h-6 w-6 animate-spin text-[#B4A0FF]" />
            </div>
          ) : error ? (
            <div className="rounded-[10px] border border-[#292933] bg-[#111117] px-6 py-6 text-center text-[13px] text-[#F07A88]">
              {error}
            </div>
          ) : posts.length === 0 ? (
            <div className="rounded-[10px] border border-[#292933] bg-[#111117] px-6 py-10 text-center text-[13px] text-[#A0A0B1]">
              Пока нет публикаций в этой ленте.
            </div>
          ) : (
            posts.map((post) => <PostCard key={post.id} post={post} />)
          )}
          {totalPages > 1 ? (
            <div className="flex items-center justify-between rounded-[10px] border border-[#292933] bg-[#111117] px-5 py-3">
              <div className="text-[11px] text-[#727285]">
                Показано {posts.length} из {total} публикаций
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={page === 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded-md border border-[#292933] bg-[#181820] p-2 disabled:opacity-40"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
                <div className="text-[12px] text-[#A0A0B1]">
                  {page} / {totalPages}
                </div>
                <button
                  type="button"
                  disabled={page === totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="rounded-md border border-[#292933] bg-[#181820] p-2 disabled:opacity-40"
                >
                  <ChevronRight className="h-4 w-4" />
                </button>
              </div>
            </div>
          ) : null}
        </div>
        <aside className="space-y-4">
          <div className="rounded-[10px] border border-[#292933] bg-[#111117] p-6 space-y-4">
            <div className="flex items-center justify-between">
              <div className="text-[15px]">Как начать публикацию</div>
              <div className="text-[11px] text-[#727285]">Гайд</div>
            </div>
            <p className="text-[12px] leading-[150%] text-[#A0A0B1]">
              Делитесь наблюдениями, факт-чеками, подборками источников и выводами по медийной повестке. Краткий контекст
              помогает сообществу лучше понять материал.
            </p>
            <button type="button" className="text-[11px] text-[#B4A0FF] hover:underline">
              Рекомендации по публикациям
            </button>
          </div>
        </aside>
      </div>
    </div>
  )
}
