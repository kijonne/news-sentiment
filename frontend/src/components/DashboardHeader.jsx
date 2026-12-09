import { useCallback, useEffect, useRef, useState } from 'react'
import { clsx } from 'clsx'
import { ChevronDown, Clock3, LogOut, Menu, Search, Settings } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'

const ROLE_LABELS = {
  authorized: 'Авторизованный',
  contributor: 'Контрибьютор',
  moderator: 'Модератор',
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
  const [profileOpen, setProfileOpen] = useState(false)
  const profileRef = useRef(null)

  const [accountMenuOpen, setAccountMenuOpen] = useState(false)
  const [selectedAccount, setSelectedAccount] = useState(null)

  useEffect(() => {
    const handleClickOutside = (event) => {
      if (profileRef.current && !profileRef.current.contains(event.target)) {
        setProfileOpen(false)
      }
      if (accountMenuRef.current && !accountMenuRef.current.contains(event.target)) {
        setAccountMenuOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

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

  const testAccounts = [
    { email: 'user@example.com', password: 'user123', role: 'authorized', label: 'Авторизованный' },
    { email: 'contributor@example.com', password: 'contributor123', role: 'contributor', label: 'Контрибьютор' },
    { email: 'moder@example.com', password: 'moder123', role: 'moderator', label: 'Модератор' },
    { email: 'admin@example.com', password: 'admin123', role: 'admin', label: 'Админ' },
  ]

  const switchAccount = async (account) => {
    setSelectedAccount(account.email)
    onLogout()
    // После логаута attempts to login under the new account
    // В реальном приложении здесь был бы вызов login(email, password)
    // Для демонстрации просто устанавливаем состояние
    setProfileOpen(false)
    setAccountMenuOpen(false)
    setSelectedAccount(null)
  }

  return (
    <header className="sticky top-0 z-30 h-[76px] bg-[#F3F4F6] dark:bg-[#0D0D12] border-b border-[#E2E8F0] dark:border-[#292933] px-8">
      <div className="mx-auto flex h-full max-w-[1600px] items-center justify-between gap-4">
        {onOpenMenu ? (
          <button
            type="button"
            onClick={onOpenMenu}
            aria-label="Открыть меню"
            className="-ml-1 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-active)] lg:hidden"
          >
            <Menu aria-hidden="true" className="h-5 w-5" />
          </button>
        ) : null}

        <div className="flex items-center gap-3">
          {/* Кнопка аккаунта */}
          <div
            ref={accountMenuRef}
            className="relative inline-flex items-center gap-2"
            onClick={e => e.stopPropagation()}
          >
            <button
              type="button"
              onClick={() => setAccountMenuOpen(!accountMenuOpen)}
              className="flex h-10 w-10 items-center justify-center rounded-xl border border-[var(--border)] bg-[var(--bg-card)] hover:bg-[var(--bg-card-hover)] transition-colors focus:outline-none focus:ring-2 focus:ring-[var(--primary-border)]"
              aria-label="Меню аккаунта"
            >
              <span className="text-[11px] font-medium text-[var(--text-primary)]">
                {user?.name || 'Профиль'}
              </span>
            </button>
            <ChevronDown className="h-3.5 w-3.5 text-[var(--text-secondary)] ml-1" />
          </div>

          {/* Выпадающее меню аккаунта */}
          {accountMenuOpen && (
            <div
              ref={profileRef}
              className="absolute right-0 mt-2 w-64 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-4 shadow-lg z-50 animate-fade-in-down"
              style={{ minWidth: 180 }}
            >
              <div className="flex items-center gap-3 pb-3 border-b border-[var(--border)]">
                <img
                  src="/MoodNewsLogo.svg"
                  alt="MoodNews"
                  className="h-8 w-8"
                  style={{ marginLeft: '12px', marginRight: '16px', marginTop: '8px' }}
                />
                <p className="mt-1 text-sm text-[var(--text-primary)]">MoodNews</p>
              </div>

              {/* Пункт "Настройки" */}
              <div>
                <button
                  type="button"
                  onClick={() => setAccountMenuOpen(false)}
                  onClick={() => onNavigate('/settings')}
                  className="flex items-center gap-2 px-3 py-2 text-sm text-[var(--text-primary)] hover:bg-[var(--border-subtle)] transition-colors cursor-pointer"
                >
                  <Settings className="h-4 w-4 me-2" />
                  Настройки
                </button>
              </div>

              {/* Подменю "Смена аккаунта" */}
              {selectedAccount && (
                <div className="mt-3 p-3 rounded-lg bg-[var(--border-subtle)] text-sm">
                  <p className="text-[var(--text-primary)] font-medium mb-2">
                    Смена аккаунта: {selectedAccount}
                  </p>
                  <p className="text-[var(--text-muted)] text-xs">Для смены аккаунта необходимо выполнить повторный вход</p>
                </div>
              )}

              {/* Список тестовых аккаунтов */}
              {(!selectedAccount || selectedAccount === 'user@example.com') && (
                <div className="mt-3 space-y-1">
                  {testAccounts.map((acc) => (
                    <button
                      key={acc.email}
                      type="button"
                      onClick={() => switchAccount(acc)}
                      className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm hover:bg-[var(--border-subtle)] transition-colors cursor-pointer"
                    >
                      <span className="w-3 h-3 rounded-full bg-[var(--primary)] mr-2" />
                      <span>{acc.label}: {acc.email}</span>
                    </button>
                  ))}
                </div>
              )}

              {/* Остальные аккаунты */}
              {selectedAccount && selectedAccount !== 'user@example.com' && (
                <div className="mt-3 space-y-1">
                  <p className="text-[var(--text-muted)] text-xs">Активный аккаунт: {selectedAccount}</p>
                  {testAccounts.map((acc) => {
                    if (acc.email !== selectedAccount) {
                      return (
                        <button
                          key={acc.email}
                          type="button"
                          onClick={() => switchAccount(acc)}
                          className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm hover:bg-[var(--border-subtle)] transition-colors cursor-pointer"
                        >
                          <span className="w-3 h-3 rounded-full bg-[var(--primary)] mr-2" />
                          <span>{acc.label}: {acc.email}</span>
                        </button>
                      )
                    }
                  })}
                </div>
              )}

              {/* Выход */}
              <div className="mt-4 pt-4 border-t border-[var(--border)]">
                <button
                  type="button"
                  onClick={() => {
                    setAccountMenuOpen(false)
                    onLogout()
                  }}
                  className="w-full py-2 rounded-lg text-sm text-[var(--danger)] hover:bg-[var(--danger-bg)] transition-colors cursor-pointer"
                >
                  Выйти
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  )
}