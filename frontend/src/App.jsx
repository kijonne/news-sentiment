import { useEffect, useState } from 'react'

const navigation = [
  { label: 'Главная', icon: '📊' },
  { label: 'Новости', icon: '📰' },
  { label: 'Аналитика', icon: '📈' },
  { label: 'Источники', icon: '📻' },
  { label: 'Настройки', icon: '⚙️' },
]

export default function App() {
  const [activeItem, setActiveItem] = useState('Главная')
  const [searchQuery, setSearchQuery] = useState('')
  const [articles, setArticles] = useState([])
  const [trendData, setTrendData] = useState([])
  const [sourceData, setSourceData] = useState([])
  const [words, setWords] = useState([])
  const [topSources, setTopSources] = useState([])

  const safeArray = (data) => {
    if (Array.isArray(data)) return data
    if (data && Array.isArray(data.articles)) return data.articles
    if (data && Array.isArray(data.items)) return data.items
    return []
  }

  const safeFetch = async (url) => {
      try {
        const res = await fetch(url)
        if (!res.ok) return []
        const data = await res.json()
        return Array.isArray(data) ? data : []
      } catch {
        return []
      }
    }

  useEffect(() => {
    const loadInitial = async () => {
      try {
        const rawArticles = await safeFetch('http://localhost:8000/api/analytics/recent-articles?limit=50')
        const articlesData = Array.isArray(rawArticles) ? rawArticles : []
        setArticles(articlesData)
      } catch (err) {
        console.error('Failed to load articles:', err)
      }
    }
    loadInitial()
  }, [])

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8000/ws')
    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data)
        if (message && message.type === 'NEW_ARTICLE' && message.data) {
          const newArticle = message.data
          setArticles((prev) => {
            const safePrev = Array.isArray(prev) ? prev : []
            if (safePrev.some((a) => a?.id === newArticle.id)) return safePrev
            return [newArticle, ...safePrev]
          })
          api
            .get('/analytics/trend?days=7')
            .then((res) => {
              setTrendData(safeArray(res.data))
            })
            .catch(() => {})
          api
            .get('/analytics/by-source?days=7&limit=20')
            .then((res) => {
              const raw = safeArray(res.data)
              const transformed = raw
                .map((s) => ({
                  name: s?.source_name || s?.sourceName || 'Unknown',
                  value: Number(s?.avg_score ?? 0),
                }))
                .filter((s) => s.value !== 0)
              setSourceData(transformed)
              setTopSources(
                raw.map((s) => ({
                  name: s?.source_name || s?.sourceName || 'Unknown',
                  count: Number(s?.total_articles || s?.total || 0),
                }))
              )
            })
            .catch(() => {})
        }
      } catch {
        // ignore malformed messages
      }
    }
    return () => {
      ws.close()
    }
  }, [])

  return (
    <div className="min-h-screen bg-[#F4F6F9]">
      <aside className="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col bg-[#EAF4FF] lg:flex">
        <div className="flex h-20 items-center gap-3 px-5">
          <div className="flex h-11 w-11 flex-shrink-0 items-center justify-center rounded-2xl bg-primary-600 text-white shadow-sm">
            <BarChart3 className="h-6 w-6" strokeWidth={2.5} />
          </div>
          <div>
            <p className="text-lg font-bold tracking-tight text-slate-900">MoodNews</p>
            <p className="text-xs font-medium text-primary-700">Аналитика новостей</p>
          </div>
        </div>

        <nav className="mt-7 flex-1 space-y-2 px-3" aria-label="Основная навигация">
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              type="button"
              onClick={() => setActiveItem(label)}
              className={clsx(
                'flex w-full items-center gap-3 rounded-xl px-3.5 py-3 text-left text-sm font-medium transition-colors',
                activeItem === label
                  ? 'bg-white text-primary-700 shadow-sm'
                  : 'text-slate-600 hover:bg-sky-100/70 hover:text-slate-900',
              )}
            >
              <Icon
                className={clsx(
                  'h-5 w-5',
                  activeItem === label ? 'text-primary-600' : 'text-slate-400',
                )}
                strokeWidth={2.2}
              />
              {label}
            </button>
          ))}
        </nav>

        <div className="m-3 rounded-2xl bg-white/70 p-4 shadow-sm">
          <div className="flex items-center gap-2 text-xs font-semibold text-primary-800">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            Источники подключены
          </div>
          <p className="mt-2 text-xs leading-5 text-slate-500">
            Данные обновляются автоматически
          </p>
        </div>
      </aside>

      <div className="min-h-screen lg:pl-64">
        <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/90 backdrop-blur">
          <div className="mx-auto flex h-20 max-w-[1600px] items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
            <div className="relative min-w-0 flex-1 sm:max-w-md">
              <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate-400" />
              <label htmlFor="news-search" className="sr-only">
                Поиск новостей
              </label>
              <input
                id="news-search"
                type="search"
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                placeholder="Поиск новостей, тем и источников..."
                className="h-11 w-full rounded-xl border border-slate-200 bg-slate-50 pl-11 pr-4 text-sm text-slate-800 outline-none transition placeholder:text-slate-400 focus:border-primary-300 focus:bg-white focus:ring-4 focus:ring-primary-100"
              />
            </div>

            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Уведомления"
                className="relative flex h-11 w-11 items-center justify-center rounded-xl border border-slate-200 text-slate-500 transition hover:bg-slate-50 hover:text-slate-800"
              >
                <Bell className="h-5 w-5" strokeWidth={2.2} />
                <span className="absolute right-2.5 top-2.5 h-2 w-2 rounded-full bg-red-500 ring-2 ring-white" />
              </button>
              <button
                type="button"
                className="flex items-center gap-3 rounded-xl border border-slate-200 bg-white p-1.5 pr-3 text-left shadow-sm transition hover:border-slate-300"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-100 text-sm font-bold text-primary-700">
                  А
                </span>
                <span className="hidden text-xs leading-4 sm:block">
                  <span className="block font-semibold text-slate-800">Алиса</span>
                  <span className="block text-slate-400">Аналитик</span>
                </span>
                <ChevronDown className="hidden h-4 w-4 text-slate-400 sm:block" strokeWidth={2.2} />
              </button>
            </div>
          </div>
        </header>

        <main className="mx-auto max-w-[1600px] px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
          <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                Главная
              </h1>
              <p className="mt-1 text-sm text-slate-500">
                Обзор тональности новостей и активности источников
              </p>
            </div>
            <div className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2.5 text-xs font-medium text-slate-500">
              <span className="h-2 w-2 rounded-full bg-primary-500" />
              Обновление в реальном времени
            </div>
          </div>

          <div className="grid grid-cols-12 gap-6">
            <div className="col-span-12 xl:col-span-9 space-y-6">
              <StatsGrid articles={articles} />
              <ChartsSection trendData={trendData} sourceData={sourceData} />
              <NewsFeed articles={articles} />
            </div>
            <aside className="col-span-12 xl:col-span-3 space-y-6" aria-label="Дополнительная аналитика">
              <RightSidebar words={words} sources={topSources} />
            </aside>
          </div>
        </main>
      </div>
    </div>
  )
}
