import { useEffect, useState, useRef, useCallback, useMemo } from 'react'
import { clsx } from 'clsx'
import { Routes, Route } from 'react-router-dom'
import { useAuth } from './hooks/useAuth'
import { useSentimentStats, useSentimentTrend, useSources } from './hooks/useAnalytics'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import CommunityNewsPage from './pages/CommunityNewsPage'
import Settings from './components/Settings'
import AnalyticsPage from './components/AnalyticsPage'
import CopyrightPage from './pages/CopyrightPage'
import PrivacyPage from './pages/PrivacyPage'
import TermsPage from './pages/TermsPage'
import Footer from './components/Footer'
import Sources from './components/Sources'
import DashboardHeader from './components/DashboardHeader'
import DashboardSidebar from './components/DashboardSidebar'
import {
  Search,
  Bell,
  ChevronDown,
  Clock3,
  Loader2,
  AlertCircle,
  Settings as SettingsIcon,
  LogOut as LogOutIcon,
} from 'lucide-react'
import api from './hooks/api'
import { useSourceSummary } from './hooks/useAnalytics'
import StatsGrid from './components/StatsGrid'
import ChartsSection from './components/ChartsSection'
import NewsFeed from './components/NewsFeed'
import RightSidebar from './components/RightSidebar'

function AppContent({ initialItem = 'Главная' }) {
  const { user, loading: authLoading, logout } = useAuth()
  const [activeItem, setActiveItem] = useState(initialItem)
  const [activeMonitoring, setActiveMonitoring] = useState('Все новости')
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

  // Filters state
  const [filters, setFilters] = useState({ sentiment: '', sourceId: '', categoryId: '' })
  const [sort, setSort] = useState('newest')

  // Map "Мой мониторинг" items to category IDs
  const monitoringCategoryMap = useMemo(() => ({
    'Все новости': '',
    'Технологии и ИИ': '2',  // tech-ai category
    'Экономика': '1',        // economy category
  }), [])

  const requestRef = useRef(0)
  const { data: sourcesSummary, loading: sourcesSummaryLoading } = useSourceSummary()
  const { data: sentimentStats, loading: statsLoading } = useSentimentStats(7)
  const { data: sentimentTrend, loading: trendLoading } = useSentimentTrend(7, null, 'day')
  const { data: sourcesData, loading: sourcesLoading } = useSources(true)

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

  const handleSearchClear = () => {
    setSearchQuery('')
    setSearchActive(false)
    setSearchResults([])
  }

  const loadData = useCallback(async (pageNum = 1, currentFilters = filters, currentSort = sort) => {
    const requestId = requestRef.current + 1
    requestRef.current = requestId
    setError(null)
    if (pageNum === 1) {
      setLoading(true)
    } else {
      setLoadingMore(true)
    }

    const timeoutId = setTimeout(() => {
      if (requestRef.current === requestId) {
        setError('Превышено время ожидания загрузки данных')
        setLoading(false)
        setLoadingMore(false)
      }
    }, 15000)

    try {
      const params = new URLSearchParams({
        page_size: String(PAGE_SIZE),
        page: String(pageNum),
        days: '7',
      })
      if (currentFilters.sentiment) params.append('sentiment_label', currentFilters.sentiment)
      if (currentFilters.sourceId) params.append('source_id', currentFilters.sourceId)
      if (currentFilters.categoryId) params.append('category_id', currentFilters.categoryId)
      if (currentSort && currentSort !== 'newest') params.append('sort', currentSort)

      const requests = [
        { name: 'новости', request: api.get(`/analytics/articles?${params.toString()}`, { timeout: 8000 }) },
        { name: 'источники', request: api.get('/sources/stats?days=7', { timeout: 8000 }) },
        { name: 'ключевые слова', request: api.get('/analytics/keywords?limit=10&days=7', { timeout: 8000 }) },
      ]
      const results = await Promise.allSettled(requests.map(({ request }) => request))

      if (requestRef.current !== requestId) return

      const failed = []
      const [articlesRes, sourceRes, wordsRes] = results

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

      if (sourceRes.status === 'fulfilled') {
        const rawSources = safeArray(sourceRes.value.data)
        setTopSources(
          rawSources
            .filter((source) => Number(source?.articles) > 0)
            .slice(0, 5)
            .map((source) => ({
              source_id: source?.source_id ?? source?.id,
              name: source?.name || source?.source_name || 'Unknown',
              articles: Number(source?.articles) || 0,
              trend: source?.trend ?? null,
            })),
        )
      } else {
        failed.push('источники')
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
    } catch (e) {
      if (requestRef.current === requestId) {
        setError('Ошибка загрузки данных')
      }
    } finally {
      clearTimeout(timeoutId)
      if (requestRef.current === requestId) {
        setLoading(false)
        setLoadingMore(false)
      }
    }
  }, [])

  const loadMore = useCallback(() => {
    const nextPage = page + 1
    setPage(nextPage)
    loadData(nextPage, filters, sort)
  }, [page, filters, sort, loadData])

  useEffect(() => {
    if (!user) return undefined

    setPage(1)
    loadData(1, filters, sort)
    const interval = setInterval(() => {
      setPage(1)
      loadData(1, filters, sort)
    }, 60000)
    return () => {
      requestRef.current += 1
      clearInterval(interval)
    }
  }, [user, loadData, filters, sort])

  const handleFiltersChange = useCallback((newFilters) => {
    setFilters(newFilters)
    setPage(1)
    loadData(1, newFilters, sort)
  }, [sort, loadData])

  const handleSortChange = useCallback((newSort) => {
    setSort(newSort)
    setPage(1)
    loadData(1, filters, newSort)
  }, [filters, loadData])

  // Update category filter when activeMonitoring changes
  const handleMonitoringChange = useCallback((monitoringItem) => {
    setActiveMonitoring(monitoringItem)
    const categoryId = monitoringCategoryMap[monitoringItem] || ''
    setFilters(prev => ({ ...prev, categoryId }))
    setPage(1)
    loadData(1, { ...filters, categoryId }, sort)
  }, [filters, sort, loadData, monitoringCategoryMap])

  const ErrorDisplay = ({ message }) => (
    <div className="flex min-h-[300px] items-center justify-center rounded-2xl border border-red-200 bg-red-50 p-8">
      <div className="text-center">
        <AlertCircle className="mx-auto h-12 w-12 text-red-400" />
        <h3 className="mt-4 text-lg font-semibold text-red-800">Ошибка загрузки данных</h3>
        <p className="mt-2 text-sm text-red-600">{message || 'Не удалось подключиться к API'}</p>
        <button
          onClick={() => loadData(1, filters, sort)}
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
      case 'Новости сообщества':
        return <CommunityNewsPage />;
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
                <StatsGrid
                  stats={sentimentStats}
                  previousStats={null}
                  sourcesSummary={sourcesSummary}
                  days={7}
                  loading={statsLoading || loading}
                />
                <ChartsSection
                  trendData={sentimentTrend}
                  stats={sentimentStats}
                  days={7}
                  loading={trendLoading || loading}
                />
                <NewsFeed
                  articles={articles}
                  total={totalCount}
                  page={page}
                  pageSize={PAGE_SIZE}
                  totalPages={totalPages}
                  loading={loading}
                  sources={sourcesData}
                  filters={filters}
                  onFiltersChange={handleFiltersChange}
                  sort={sort}
                  onSortChange={handleSortChange}
                  onPageChange={setPage}
                />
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
      <div className="flex h-screen bg-[#F4F6F9] dark:bg-slate-950">
        <DashboardSidebar
          activeItem={activeItem}
          onNavigate={setActiveItem}
          activeMonitoring={activeMonitoring}
          onMonitoringChange={handleMonitoringChange}
          user={user}
          sourcesSummary={sourcesSummary}
          onOpenProfile={handleProfileClick}
        />

        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
          <DashboardHeader
            searchQuery={searchQuery}
            onSearchChange={setSearchQuery}
            onSearch={handleSearch}
            onSearchClear={handleSearchClear}
            user={user}
            onNavigate={setActiveItem}
            onLogout={handleLogoutClick}
          />

          <main className="mx-auto w-full max-w-[1600px] flex-1 px-4 py-4 sm:px-6 lg:px-8 lg:py-5">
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
      <Route path="/sources" element={<Sources />} />
      <Route path="*" element={<AppContent />} />
    </Routes>
  )
}
