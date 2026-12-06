import { Suspense, useEffect, useState } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import DashboardSidebar from './DashboardSidebar'
import DashboardHeader from './DashboardHeader'
import Footer from './Footer'
import { useAuth } from '../hooks/useAuth'
import { useSourceSummary } from '../hooks/useAnalytics'

const BREADCRUMBS = {
  '/': ['Главная'],
  '/analytics': ['Аналитика'],
  '/sources': ['Источники'],
  '/community': ['Новости сообщества'],
  '/settings': ['Настройки'],
}

function resolveBreadcrumb(pathname) {
  if (BREADCRUMBS[pathname]) return BREADCRUMBS[pathname]
  if (pathname.startsWith('/news/')) return ['Главная', 'Новость']
  if (pathname.startsWith('/community/posts/')) return ['Главная', 'Новости сообщества', 'Публикация']
  return ['Главная']
}

function RouteFallback() {
  return (
    <div className="flex min-h-[300px] items-center justify-center">
      <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-bright)]" aria-hidden="true" />
      <span className="sr-only">Загрузка…</span>
    </div>
  )
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const { data: sourcesSummary } = useSourceSummary()
  const [mobileOpen, setMobileOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')

  useEffect(() => {
    setMobileOpen(false)
  }, [location.pathname])

  const handleSearch = () => {
    const query = searchQuery.trim()
    navigate(query ? `/?q=${encodeURIComponent(query)}` : '/')
  }

  const handleSearchClear = () => {
    setSearchQuery('')
    if (location.pathname === '/' && location.search) navigate('/')
  }

  const handleLogout = () => {
    setMobileOpen(false)
    logout()
  }

  return (
    <div className="flex h-screen bg-[var(--bg-primary)]">
      <div className="hidden lg:block">
        <DashboardSidebar
          user={user}
          sourcesSummary={sourcesSummary}
          onNavigate={() => setMobileOpen(false)}
        />
      </div>

      {mobileOpen ? (
        <div className="fixed inset-0 z-[80] lg:hidden" role="dialog" aria-modal="true" aria-label="Меню навигации">
          <div
            className="absolute inset-0 bg-black/60 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <div className="relative h-full w-72 max-w-[80%] shadow-2xl">
            <DashboardSidebar
              user={user}
              sourcesSummary={sourcesSummary}
              onClose={() => setMobileOpen(false)}
              onNavigate={() => setMobileOpen(false)}
            />
          </div>
        </div>
      ) : null}

      <div className="flex min-h-0 flex-1 flex-col">
        <DashboardHeader
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onSearch={handleSearch}
          onSearchClear={handleSearchClear}
          user={user}
          onNavigate={navigate}
          onLogout={handleLogout}
          onOpenMenu={() => setMobileOpen(true)}
          breadcrumb={resolveBreadcrumb(location.pathname)}
        />

        <div className="min-h-0 flex-1 overflow-y-auto">
          <main className="mx-auto w-full max-w-[1600px] flex-1 px-4 py-4 sm:px-6 lg:px-8 lg:py-5">
            <Suspense fallback={<RouteFallback />}>
              <Outlet />
            </Suspense>
          </main>

          <Footer />
        </div>
      </div>
    </div>
  )
}