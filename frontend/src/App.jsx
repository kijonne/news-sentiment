import { useEffect, useState, useRef, useCallback } from 'react'
import { clsx } from 'clsx'
import { Routes, Route } from 'react-router-dom'
import { useAuth } from './hooks/useAuth'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import Settings from './components/Settings'
import AnalyticsPage from './components/AnalyticsPage'
import CopyrightPage from './pages/CopyrightPage'
import PrivacyPage from './pages/PrivacyPage'
import TermsPage from './pages/TermsPage'
import Footer from './components/Footer'
import Sources from './components/Sources'
import {
  BarChart3,
  Search,
  Bell,
  ChevronDown,
  Clock3,
  Loader2,
  AlertCircle,
  BarChart2,
  Settings as SettingsIcon,
  LogOut as LogOutIcon,
} from 'lucide-react'
import api from './hooks/api'
import StatsGrid from './components/StatsGrid'
import ChartsSection from './components/ChartsSection'
import NewsFeed from './components/NewsFeed'
import RightSidebar from './components/RightSidebar'
 
const navigation = [
  { label: 'Главная', icon: BarChart3 },
  { label: 'Аналитика', icon: BarChart2 },
  { label: 'Источники', icon: '📻' },
  { label: 'Настройки', icon: '⚙️' },
]

function AppContent({ initialItem = 'Главная' }) {
  const { user, loading: authLoading, logout } = useAuth()
  const [activeItem, setActiveItem] = useState(initialItem)
  const [searchQuery, setSearchQuery] = useState('')
  const [profileOpen, setProfileOpen] = useState(false)
  const profileRef = useRef(null)

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (profileRef.current && !profileRef.current.contains(event.target)) {
        setProfileOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const handleProfileClick = () => {
    setProfileOpen((prev) => !prev)
  }

  const handleSettingsClick = () => {
    setProfileOpen(false)
    setActiveItem('Настройки')
  }

  const handleLogoutClick = () => {
    setProfileOpen(false)
    logout()
  }

  const formatRegistrationDate = () => {
    const raw = user?.createdAt || user?.created_at
    if (!raw) return null
    try {
      return new Date(raw).toLocaleDateString('ru-RU', {
        day: '2-digit',
        month: 'long',
        year: 'numeric',
      })
    } catch {
      return null
    }
  }

  const registrationDate = formatRegistrationDate()
  const [articles, setArticles] = useState([])
  const [trendData, setTrendData] = useState([])
  const [sourceData, setSourceData] = useState([])
  const [words, setWords] = useState([])
  const [topSources, setTopSources] = useState([])
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState(null)
  const [warning, setWarning] = useState(null)
  const [authView, setAuthView] = useState('login')
  const [searchResults, setSearchResults] = useState([])
  const [searchLoading, setSearchLoading] = useState(false)
  const [searchActive, setSearchActive] = useState(false)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(0)
  const [totalCount, setTotalCount] = useState(0)
  const PAGE_SIZE = 25
  const requestRef = useRef(0)

  const safeArray = (data) => {
    if (Array.isArray(data)) return data
    if (data && Array.isArray(data.articles)) return data.articles
    if (data && Array.isArray(data.items)) return data.items
    return []
  }

  const formatError = (reason) => {
    const detail = reason?.response?.data?.detail
    if (Array.isArray(detail)) return detail.map((item) => item.msg || item).join('; ')
    return detail || reason?.message || 'Не удалось загрузить данные'
  }

  const handleSearch = async () => {
    const query = searchQuery.trim()
    if (!query) {
      setSearchActive(false)
      setSearchResults([])
      return
    }
    setSearchActive(true)
    setSearchLoading(true)
    try {
      const response = await api.get(`/analytics/articles?search=${encodeURIComponent(query)}&page_size=25&page=1`)
      setSearchResults(response.data?.items || response.data || [])
    } catch {
      setSearchResults([])
    } finally {
      setSearchLoading(false)
    }
  }

  const loadData = useCallback(async (pageNum = 1) => {
    const requestId = requestRef.current + 1
    requestRef.current = requestId
    setError(null)
    if (pageNum === 1) {
      setLoading(true)
    } else {
      setLoadingMore(true)
    }

    const requests = [
      { name: 'новости', request: api.get(`/analytics/articles?page_size=25&page=${pageNum}`) },
      { name: 'тренд', request: api.get('/analytics/trend?days=7&interval=day') },
      { name: 'источники', request: api.get('/analytics/by-source?days=7&limit=20') },
      { name: 'ключевые слова', request: api.get('/analytics/keywords?limit=10') },
    ]
    const results = await Promise.allSettled(requests.map(({ request }) => request))

    if (requestRef.current !== requestId) return

    const failed = []
    const [articlesRes, trendRes, sourceRes, wordsRes] = results

    if (articlesRes.status === 'fulfilled') {
      const payload = articlesRes.value.data || {}
      const items = safeArray(payload.items || payload.articles || payload)
      setTotalPages(payload.total_pages ?? 0)
      setTotalCount(payload.total ?? items.length)
      if (pageNum === 1) {
        setArticles(items)
      } else {
        setArticles((prev) => [...prev, ...items])
      }
    } else {
      failed.push('новости')
      if (pageNum === 1) setArticles([])
    }

    if (trendRes.status === 'fulfilled') {
      setTrendData(safeArray(trendRes.value.data))
    } else {
      failed.push('тренд')
      setTrendData([])
    }

    if (sourceRes.status === 'fulfilled') {
      const rawSources = safeArray(sourceRes.value.data)
      setSourceData(
        rawSources
          .map((source) => ({
            name: source?.source_name || source?.sourceName || 'Unknown',
            value: Number(source?.avg_score ?? 0),
          }))
          .filter((source) => source.value !== 0),
      )
      setTopSources(
        rawSources.map((source) => ({
          name: source?.source_name || source?.sourceName || 'Unknown',
          count: Number(source?.total_articles || source?.total || 0),
        })),
      )
    } else {
      failed.push('источники')
      setSourceData([])
      setTopSources([])
    }

    if (wordsRes.status === 'fulfilled') {
      setWords(safeArray(wordsRes.value.data))
    } else {
      failed.push('ключевые слова')
      setWords([])
    }

    const allFailed = failed.length === requests.length
    setError(allFailed ? `Не удалось загрузить: ${failed.join(', ')}` : null)
    setWarning(failed.length && !allFailed ? `Часть данных не загрузилась: ${failed.join(', ')}` : null)
    setLoading(false)
    setLoadingMore(false)
  }, [])

  const loadMore = useCallback(() => {
    const nextPage = page + 1
    setPage(nextPage)
    loadData(nextPage)
  }, [page, loadData])

  useEffect(() => {
    if (!user) return undefined

    setPage(1)
    loadData(1)
    const interval = setInterval(() => {
      setPage(1)
      loadData(1)
    }, 60000)
    return () => {
      requestRef.current += 1
      clearInterval(interval)
    }
  }, [user, loadData])

  const ErrorDisplay = ({ message }) => (
    <div className="flex min-h-[300px] items-center justify-center rounded-2xl border border-red-200 bg-red-50 p-8">
      <div className="text-center">
        <AlertCircle className="mx-auto h-12 w-12 text-red-400" />
        <h3 className="mt-4 text-lg font-semibold text-red-800">Ошибка загрузки данных</h3>
        <p className="mt-2 text-sm text-red-600">{message || 'Не удалось подключиться к API'}</p>
        <button
          onClick={loadData}
          className="mt-4 btn-primary"
        >
          Попробовать снова
        </button>
      </div>
    </div>
  )

  const LoadingDisplay = () => (
    <div className="flex min-h-[300px] items-center justify-center">
      <div className="flex flex-col items-center gap-4">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
        <p className="text-sm text-slate-500">Загрузка аналитики новостей...</p>
      </div>
    </div>
  )

  const renderNavContent = () => {
    switch (activeItem) {
      case 'Аналитика':
        return <AnalyticsPage activeItem={activeItem} onSetActiveItem={setActiveItem} />;
      case 'Настройки':
        return <Settings />;
      case 'Источники':
        return <Sources />;
      default:
        if (searchActive && searchLoading) return <LoadingDisplay />;
        if (searchActive) {
          if (searchResults.length === 0) {
            return (
              <div className="flex min-h-[300px] items-center justify-center">
                <div className="text-center">
                  <Search className="mx-auto h-12 w-12 text-slate-300" />
                  <h3 className="mt-4 text-lg font-semibold text-slate-800">Ничего не найдено</h3>
                  <p className="mt-2 text-sm text-slate-500">По запросу &quot;{searchQuery}&quot; ничего не найдено</p>
                </div>
              </div>
            );
          }
          return (
            <>
              <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
                <div>
                  <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
                    Результаты поиска
                  </h1>
                  <p className="mt-1 text-sm text-slate-500">
                    По запросу &quot;{searchQuery}&quot; — найдено {searchResults.length}
                  </p>
                </div>
              </div>
              <div className="grid grid-cols-12 gap-6">
                <div className="col-span-12 xl:col-span-9 space-y-6">
                  <NewsFeed articles={searchResults} />
                </div>
                <aside className="col-span-12 xl:col-span-3 space-y-6" aria-label="Дополнительная аналитика">
                  <RightSidebar words={words} sources={topSources} />
                </aside>
              </div>
            </>
          );
        }
        if (loading) return <LoadingDisplay />;
        if (error) return <ErrorDisplay message={error} />;
        return (
          <>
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
                {loadingMore && (
                  <div className="flex items-center justify-center gap-2 py-4">
                    <span className="h-5 w-5 animate-spin rounded-full border-2 border-primary-300 border-t-primary-600" />
                    <span className="text-sm text-slate-500">Загрузка новостей...</span>
                  </div>
                )}
                {!loadingMore && page < totalPages && (
                  <button
                    type="button"
                    onClick={loadMore}
                    className="w-full rounded-xl border border-slate-200 bg-white py-3 text-sm font-medium text-slate-700 transition hover:bg-slate-50 hover:border-slate-300"
                  >
                    Показать больше
                  </button>
                )}
              </div>
              <aside className="col-span-12 xl:col-span-3 space-y-6" aria-label="Дополнительная аналитика">
                <RightSidebar words={words} sources={topSources} />
              </aside>
            </div>
          </>
        );
    }
  };

  if (authLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-primary-600" />
      </div>
    );
  }

  if (!user) {
    return authView === 'register'
      ? <RegisterPage onSwitchToLogin={() => setAuthView('login')} />
      : <LoginPage onSwitchToRegister={() => setAuthView('register')} />;
  }

  return (
    <>
      <div className="min-h-screen bg-[#F4F6F9] dark:bg-slate-950">
<aside className="fixed inset-y-0 left-0 z-40 hidden w-64 flex-col bg-[#EAF4FF] dark:bg-slate-900 lg:flex">
          <img src="/MoodNewsLogo.svg" alt="MoodNews" className="h-auto" style={{ width: '170px', marginLeft: '34px', marginRight: '16px', marginTop: '6px' }} />

          <nav className="mt-7 flex-1 space-y-2 px-3" aria-label="Основная навигация">
            {navigation.map(({ label, icon: Icon }) => (
              <button
                key={label}
                type="button"
                onClick={() => setActiveItem(label)}
                className={clsx(
                  'flex w-full items-center gap-3 rounded-xl px-3.5 py-3 text-left text-sm font-medium transition-colors',
                  activeItem === label
                    ? 'bg-primary-50 text-primary-700 shadow-sm dark:bg-[#132A4A]'
                    : 'text-slate-600 hover:bg-sky-100/70 hover:text-slate-900',
                )}
              >
                {typeof Icon === 'string' ? (
                  <span className="h-5 w-5">{Icon}</span>
                ) : (
                  <Icon
                    className={clsx(
                      'h-5 w-5',
                      activeItem === label ? 'text-primary-600' : 'text-slate-400',
                    )}
                    strokeWidth={2.2}
                  />
                )}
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
          <header className="sticky top-0 z-30 border-b border-slate-200/80 dark:border-slate-700/80 bg-white/90 dark:bg-slate-900/90 backdrop-blur">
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
                  onKeyDown={(event) => { if (event.key === 'Enter') handleSearch() }}
                  placeholder="Поиск новостей, тем и источниками..."
                  className="h-11 w-full rounded-xl border border-primary-800 bg-primary-800 pl-11 pr-10 text-sm text-white outline-none transition placeholder:text-primary-200 focus:border-primary-600 focus:bg-primary-700 focus:ring-2 focus:ring-primary-500"
                />
                <button
                  type="button"
                  onClick={handleSearch}
                  aria-label="Искать"
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600 transition"
                >
                  <Search className="h-5 w-5" />
                </button>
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
                <div ref={profileRef} className="relative">
                  <button
                    type="button"
                    onClick={handleProfileClick}
                    className={clsx(
                      'flex items-center gap-3 rounded-xl border p-1.5 pr-3 text-left shadow-sm transition hover:border-slate-300',
                      user
                        ? 'bg-white border-slate-200'
                        : 'bg-slate-100 border-slate-300 dark:bg-slate-800 dark:border-slate-600',
                    )}
                  >
                    {user?.avatarUrl ? (
                      <img
                        src={user.avatarUrl}
                        alt={user?.name || 'Алиса'}
                        className="h-8 w-8 rounded-lg object-cover"
                      />
                    ) : (
                      <span className={clsx(
                        'flex h-8 w-8 items-center justify-center rounded-lg text-sm font-bold',
                        user
                          ? 'bg-primary-100 text-primary-700'
                          : 'bg-slate-300 text-slate-600 dark:bg-slate-600 dark:text-slate-300',
                      )}>
                        {(user?.name || 'А').charAt(0)}
                      </span>
                    )}
                    <span className="hidden text-xs leading-4 sm:block">
                      <span className={clsx('block font-semibold', user ? 'text-slate-800' : 'text-slate-500')}>
                        {user?.name || 'Алиса'}
                      </span>
                      <span className={clsx('block', user ? 'text-slate-400' : 'text-slate-400')}>
                        {user?.role || 'Аналитик'}
                      </span>
                    </span>
                    <ChevronDown className="hidden h-4 w-4 text-slate-400 sm:block" strokeWidth={2.2} />
                  </button>

                  {profileOpen && user && (
                    <div className="absolute right-0 top-full z-50 mt-2 w-64 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-lg dark:border-slate-700 dark:bg-slate-800">
                      <div className="flex flex-col items-center gap-3 border-b border-slate-100 p-5 dark:border-slate-700">
                        {user?.avatarUrl ? (
                          <img
                            src={user.avatarUrl}
                            alt={user?.name || 'Алиса'}
                            className="h-16 w-16 rounded-xl object-cover"
                          />
                        ) : (
                          <span className="flex h-16 w-16 items-center justify-center rounded-xl bg-primary-100 text-2xl font-bold text-primary-700">
                            {(user?.name || 'А').charAt(0)}
                          </span>
                        )}
                        <div className="text-center">
                          <p className="text-sm font-semibold text-slate-800 dark:text-slate-100">
                            {user?.name || 'Алиса'}
                          </p>
                          <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                            {user?.email}
                          </p>
                          <span className="mt-1 inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-400">
                            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                            {user?.role || 'Аналитик'}
                          </span>
                        </div>
                      </div>

                      {registrationDate && (
                        <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-3 dark:border-slate-700">
                          <Clock3 className="h-4 w-4 text-slate-400" />
                          <span className="text-xs text-slate-500 dark:text-slate-400">
                            Зарегистрирован:{' '}
                            <span className="font-medium text-slate-700 dark:text-slate-300">
                              {registrationDate}
                            </span>
                          </span>
                        </div>
                      )}

                      <div className="p-2">
                        <button
                          type="button"
                          onClick={handleSettingsClick}
                          className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-slate-700 transition-colors hover:bg-slate-50 dark:text-slate-300 dark:hover:bg-slate-700"
                        >
                          <SettingsIcon className="h-4 w-4 text-slate-400" />
                          Настройки
                        </button>
                        <button
                          type="button"
                          onClick={handleLogoutClick}
                          className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-red-600 transition-colors hover:bg-red-50 dark:hover:bg-red-900/30"
                        >
                          <LogOutIcon className="h-4 w-4" />
                          Выйти из аккаунта
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </header>

          <main className="mx-auto max-w-[1600px] px-4 py-7 sm:px-6 lg:px-8 lg:py-9">
            {renderNavContent()}
          </main>

          <Footer />
        </div>
      </div>
    </>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/privacy" element={<PrivacyPage />} />
      <Route path="/terms" element={<TermsPage />} />
      <Route path="/copyright" element={<CopyrightPage />} />
      <Route path="/sources" element={<Sources />} />  // Добавлен маршрут для страницы "Источники"
      <Route path="*" element={<AppContent />} />
    </Routes>
  )
}
