import { lazy } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { Loader2 } from 'lucide-react'
import AppLayout from './components/AppLayout'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import PrivacyPage from './pages/PrivacyPage'
import TermsPage from './pages/TermsPage'
import CopyrightPage from './pages/CopyrightPage'
import { useAuth } from './hooks/useAuth'

const HomePage = lazy(() => import('./pages/HomePage'))
const NewsDetailPage = lazy(() => import('./pages/NewsDetailPage'))
const AnalyticsPage = lazy(() => import('./components/AnalyticsPage'))
const Sources = lazy(() => import('./components/Sources'))
const CommunityNewsPage = lazy(() => import('./pages/CommunityNewsPage'))
const CommunityPostPage = lazy(() => import('./pages/CommunityPostPage'))
const Settings = lazy(() => import('./components/Settings'))

function FullScreenLoader() {
  return (
    <div className="flex min-h-screen items-center justify-center">
      <Loader2 className="h-8 w-8 animate-spin text-[var(--brand-bright)]" aria-hidden="true" />
      <span className="sr-only">Загрузка…</span>
    </div>
  )
}

function RequireAuth({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <FullScreenLoader />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return children
}

function PublicOnly({ children }) {
  const { user, loading } = useAuth()
  const location = useLocation()

  if (loading) return <FullScreenLoader />
  if (user) return <Navigate to={location.state?.from || '/'} replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <PublicOnly>
            <LoginPage />
          </PublicOnly>
        }
      />
      <Route
        path="/register"
        element={
          <PublicOnly>
            <RegisterPage />
          </PublicOnly>
        }
      />

      <Route path="/privacy" element={<PrivacyPage />} />
      <Route path="/terms" element={<TermsPage />} />
      <Route path="/copyright" element={<CopyrightPage />} />

      <Route
        element={
          <RequireAuth>
            <AppLayout />
          </RequireAuth>
        }
      >
        <Route path="/" element={<HomePage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/sources" element={<Sources />} />
        <Route path="/community" element={<CommunityNewsPage />} />
        <Route path="/community/posts/:id" element={<CommunityPostPage />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/news/:id" element={<NewsDetailPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}