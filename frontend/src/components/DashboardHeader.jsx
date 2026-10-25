import { useCallback, useEffect, useRef, useState } from 'react'
import { clsx } from 'clsx'
import { Bell, ChevronDown, Clock3, LogOut, Menu, Search, Settings, Send } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'

const ROLE_LABELS = {
  admin: 'Администратор',
  analyst: 'Аналитик',
  user: 'Наблюдатель',
}

export default function DashboardHeader({
  searchQuery,
  onSearchChange,
  onSearch,
  onSearchClear,
  user,
  onNavigate,
  onLogout,
  onOpenMenu,
  breadcrumb = [],
}) {
  const { getConsentStatus } = useAuth()
  const [profileOpen, setProfileOpen] = useState(false)
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [consent, setConsent] = useState(null)
  const [consentLoading, setConsentLoading] = useState(false)
  const profileRef = useRef(null)
  const notificationsRef = useRef(null)

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (profileRef.current && !profileRef.current.contains(event.target)) {
        setProfileOpen(false)
      }
      if (notificationsRef.current && !notificationsRef.current.contains(event.target)) {
        setNotificationsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const loadConsent = useCallback(async () => {
    setConsentLoading(true)
    try {
      const data = await getConsentStatus()
      setConsent(data)
    } catch {
      setConsent(null)
    } finally {
      setConsentLoading(false)
    }
  }, [getConsentStatus])

  const handleNotificationsToggle = () => {
    const next = !notificationsOpen
    setNotificationsOpen(next)
    if (next && !consent) loadConsent()
  }

  const registrationDate = (() => {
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
  })()

  const initials = (user?.name || 'А').trim().charAt(0).toUpperCase()
  const roleLabel = ROLE_LABELS[user?.role] || user?.role || 'Аналитик'
  const telegramEnabled = Boolean(consent?.telegram_notifications)

  return (
    <header className="sticky top-0 z-30 h-[76px] bg-[#0D0D12] border-b border-[#292933] px-8">
      <div className="mx-auto flex h-full max-w-[1600px] items-center justify-between gap-4">
        {onOpenMenu ? (
          <button
            type="button"
            onClick={onOpenMenu}
            aria-label="Открыть меню"
            className="-ml-1 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-active)] lg:hidden"
          >
            <Menu className="h-5 w-5" />
          </button>
        ) : null}

        <nav aria-label="Хлебные крошки" className="hidden shrink-0 items-center gap-2 text-sm md:flex">
          {breadcrumb.map((crumb, index) => (
            <span key={crumb} className="flex items-center gap-2">
              {index > 0 && <span className="text-[var(--text-muted)]">/</span>}
              <span
                className={clsx(
                  index === breadcrumb.length - 1
                    ? 'font-semibold text-[var(--text-primary)]'
                    : 'text-[var(--text-muted)]',
                )}
              >
                {crumb}
              </span>
            </span>
          ))}
        </nav>

        <div className="relative min-w-0 flex-1 md:max-w-md lg:max-w-xl">
          <Search
            className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]"
            strokeWidth={2.2}
          />
          <label htmlFor="news-search" className="sr-only">
            Поиск новостей, тем, источников
          </label>
          <input
            id="news-search"
            type="search"
            value={searchQuery}
            onChange={(event) => onSearchChange(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === 'Enter') onSearch()
            }}
            placeholder="Поиск новостей, тем, источников"
            className="h-10 w-full rounded-xl border border-transparent bg-[var(--input-bg)] pl-10 pr-10 text-sm text-[var(--text-primary)] outline-none transition placeholder:text-[var(--text-placeholder)] focus:border-[var(--primary-border)] focus:ring-2 focus:ring-[var(--brand-bright)]/20"
          />
          {searchQuery ? (
            <button
              type="button"
              onClick={() => {
                onSearchClear?.()
                onSearch()
              }}
              aria-label="Очистить поиск"
              className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)]"
            >
              <Search className="h-4 w-4" strokeWidth={2.2} />
            </button>
          ) : (
            <button
              type="button"
              onClick={onSearch}
              aria-label="Искать"
              className="absolute right-3 top-1/2 -translate-y-1/2 text-[var(--text-muted)] transition-colors hover:text-[var(--text-primary)]"
            >
              <Search className="h-4 w-4" strokeWidth={2.2} />
            </button>
          )}
        </div>

        <div className="ml-auto flex items-center gap-2">
          <div ref={notificationsRef} className="relative">
            <button
              type="button"
              onClick={handleNotificationsToggle}
              aria-label="Уведомления"
              aria-expanded={notificationsOpen}
              className="relative flex h-10 w-10 items-center justify-center rounded-xl text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]"
            >
              <Bell className="h-5 w-5" strokeWidth={2} />
              {telegramEnabled && (
                <span className="absolute right-2.5 top-2.5 h-2 w-2 rounded-full bg-[var(--brand-bright)] ring-2 ring-[var(--bg-header)]" />
              )}
            </button>

            {notificationsOpen && (
              <div className="absolute right-0 top-full z-50 mt-2 w-80 overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] shadow-2xl">
                <div className="border-b border-[var(--border)] px-4 py-3">
                  <p className="text-sm font-semibold text-[var(--text-primary)]">Уведомления</p>
                </div>
                <div className="space-y-3 px-4 py-4">
                  <div className="flex gap-3">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[var(--brand-bright)]/15 text-[var(--brand-bright)]">
                      <Send className="h-4 w-4" strokeWidth={2.2} />
                    </span>
                    <div>
                      <p className="text-sm font-medium text-[var(--text-primary)]">
                        Telegram-оповещения
                      </p>
                      <p className="mt-0.5 text-xs leading-5 text-[var(--text-muted)]">
                        {consentLoading
                          ? 'Проверяем статус...'
                          : telegramEnabled
                            ? 'Включены: важные сюжеты приходят в Telegram.'
                            : 'Выключены: включите их в настройках, чтобы следить за темами.'}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => {
                      setNotificationsOpen(false)
                      onNavigate('Настройки')
                    }}
                    className="w-full rounded-xl border border-[var(--border)] py-2 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]"
                  >
                    Настроить уведомления
                  </button>
                </div>
              </div>
            )}
          </div>

          <div ref={profileRef} className="relative">
            <button
              type="button"
              onClick={() => setProfileOpen((prev) => !prev)}
              aria-expanded={profileOpen}
              className="flex items-center gap-2.5 rounded-xl p-1 pr-2 transition-colors hover:bg-[var(--bg-card-active)]"
            >
              {user?.avatarUrl ? (
                <img
                  src={user.avatarUrl}
                  alt={user?.name || 'Профиль'}
                  className="h-9 w-9 rounded-full object-cover"
                />
              ) : (
                <span className="flex h-9 w-9 items-center justify-center rounded-full bg-[var(--brand)] text-xs font-bold text-white">
                  {initials}
                </span>
              )}
              <span className="hidden text-left leading-4 sm:block">
                <span className="block max-w-[140px] truncate text-xs font-semibold text-[var(--text-primary)]">
                  {user?.name || 'Алексей Ким'}
                </span>
                <span className="block text-[11px] text-[var(--text-muted)]">{roleLabel}</span>
              </span>
              <ChevronDown className="hidden h-4 w-4 text-[var(--text-muted)] sm:block" strokeWidth={2.2} />            </button>

            {profileOpen && (
              <div className="absolute right-0 top-full z-50 mt-2 w-64 overflow-hidden rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] shadow-2xl">
                <div className="flex flex-col items-center gap-3 border-b border-[var(--border)] p-5">
                  {user?.avatarUrl ? (
                    <img
                      src={user.avatarUrl}
                      alt={user?.name || 'Профиль'}
                      className="h-16 w-16 rounded-full object-cover"
                    />
                  ) : (
                    <span className="flex h-16 w-16 items-center justify-center rounded-full bg-[var(--brand)] text-xl font-bold text-white">
                      {initials}
                    </span>
                  )}
                  <div className="text-center">
                    <p className="text-sm font-semibold text-[var(--text-primary)]">
                      {user?.name || 'Алексей Ким'}
                    </p>
                    <p className="mt-0.5 text-xs text-[var(--text-muted)]">{user?.email}</p>
                    <span className="mt-2 inline-flex items-center gap-1.5 rounded-full border border-[var(--primary-border)] bg-[var(--bg-secondary)] px-2.5 py-0.5 text-[11px] font-medium text-[var(--brand-bright)]">
                      <span className="h-1.5 w-1.5 rounded-full bg-[var(--brand-bright)]" />
                      {roleLabel}
                    </span>
                  </div>
                </div>

                {registrationDate && (
                  <div className="flex items-center gap-2 border-b border-[var(--border)] px-5 py-3">
                    <Clock3 className="h-4 w-4 text-[var(--text-muted)]" />
                    <span className="text-xs text-[var(--text-muted)]">
                      Зарегистрирован:{' '}
                      <span className="font-medium text-[var(--text-secondary)]">
                        {registrationDate}
                      </span>
                    </span>
                  </div>
                )}

                <div className="p-2">
                  <button
                    type="button"
                    onClick={() => {
                      setProfileOpen(false)
                      onNavigate('Настройки')
                    }}
                    className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]"
                  >
                    <Settings className="h-4 w-4 text-[var(--text-muted)]" />
                    Настройки
                  </button>
                  <button
                    type="button"
                    onClick={onLogout}
                    className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-[var(--negative)] transition-colors hover:bg-[var(--negative)]/10"
                  >
                    <LogOut className="h-4 w-4" />
                    Выйти из аккаунта
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </header>
  )
}
