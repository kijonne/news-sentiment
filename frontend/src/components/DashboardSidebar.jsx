import { NavLink, useNavigate, useSearchParams } from 'react-router-dom'
import { clsx } from 'clsx'
import {
  BarChart2,
  Coins,
  Cpu,
  LayoutDashboard,
  MessageSquare,
  Newspaper,
  Radio,
  Settings,
  X,
} from 'lucide-react'

const WORKSPACE_ITEMS = [
  { label: 'Дашборд', icon: LayoutDashboard, to: '/', end: true },
  { label: 'Аналитика', icon: BarChart2, to: '/analytics' },
  { label: 'Источники', icon: Radio, to: '/sources' },
  { label: 'Новости сообщества', icon: MessageSquare, to: '/community' },
  { label: 'Настройки', icon: Settings, to: '/settings' },
]

const MONITORING_ITEMS = [
  { label: 'Все новости', icon: Newspaper, category: '' },
  { label: 'Технологии и ИИ', icon: Cpu, category: '2' },
  { label: 'Экономика', icon: Coins, category: '1' },
]

function BrandLogo() {
  return (
    <span
      className="text-[26px] font-bold leading-none tracking-tight"
      style={{
        backgroundImage: 'var(--brand-gradient)',
        WebkitBackgroundClip: 'text',
        backgroundClip: 'text',
        color: 'transparent',
      }}
    >
      Mood
      <span className="text-[var(--text-primary)]">News</span>
    </span>
  )
}

const NavButton = ({ active, icon: Icon, label, onClick }) => (
  <button
    type="button"
    onClick={onClick}
    aria-current={active ? 'page' : undefined}
    className={clsx(
      'flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[15px] font-medium transition-colors',
      active
        ? 'bg-[var(--brand)] text-white shadow-[0_6px_18px_-8px_rgba(109,94,161,0.9)]'
        : 'text-[var(--text-secondary)] hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]',
    )}
  >
    <Icon
      className={clsx('h-[18px] w-[18px] shrink-0', active ? 'text-white' : 'text-[var(--text-muted)]')}
      strokeWidth={2}
      aria-hidden="true"
    />
    <span className="truncate">{label}</span>
  </button>
)

export default function DashboardSidebar({ onNavigate, onClose, user, sourcesSummary }) {
  const navigate = useNavigate()
  const [searchParams] = useSearchParams()
  const activeCategory = searchParams.get('category') || ''

  const go = (to) => {
    onNavigate?.(to)
    navigate(to)
  }

  return (
    <div className="flex h-full w-72 shrink-0 flex-col bg-[var(--bg-sidebar)]">
      <div className="flex items-center justify-between px-5 pb-6 pt-6">
        <div className="flex items-center gap-2.5">
          <svg
            viewBox="0 0 32 32"
            className="h-[30px] w-[30px] shrink-0"
            aria-hidden="true"
          >
            <defs>
              <linearGradient id="sideLogoGrad" x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
                <stop offset="0" stopColor="#5BE7FF" />
                <stop offset=".5" stopColor="#4F72FF" />
                <stop offset="1" stopColor="#A855F7" />
              </linearGradient>
            </defs>
            <path
              d="M8 6h12l4 4v12H8z"
              fill="none"
              stroke="url(#sideLogoGrad)"
              strokeWidth="2"
              strokeLinejoin="round"
            />
            <path d="M8 14 L16 20 L24 14 L24 22 L16 26 L8 22 Z" fill="url(#sideLogoGrad)" />
          </svg>
          <BrandLogo />
        </div>
        {onClose ? (
          <button
            type="button"
            onClick={onClose}
            aria-label="Закрыть меню"
            className="rounded-lg p-1.5 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)] lg:hidden"
          >
            <X className="h-5 w-5" aria-hidden="true" />
          </button>
        ) : null}
      </div>

      <nav className="flex-1 overflow-y-auto px-3 pb-4" aria-label="Основная навигация">
        <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">
          Рабочее пространство
        </p>
        <div className="space-y-1">
          {WORKSPACE_ITEMS.map(({ label, icon, to, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={() => onNavigate?.(to)}
              className={({ isActive }) =>
                clsx(
                  'flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-[15px] font-medium transition-colors',
                  isActive
                    ? 'bg-[var(--brand)] text-white shadow-[0_6px_18px_-8px_rgba(109,94,161,0.9)]'
                    : 'text-[var(--text-secondary)] hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]',
                )
              }
            >
              {({ isActive }) => {
                const Icon = icon
                return (
                  <>
                    <Icon
                      className={clsx('h-[18px] w-[18px] shrink-0', isActive ? 'text-white' : 'text-[var(--text-muted)]')}
                      strokeWidth={2}
                      aria-hidden="true"
                    />
                    <span className="truncate">{label}</span>
                  </>
                )
              }}
            </NavLink>
          ))}
        </div>

        <p className="px-3 pb-2 pt-7 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">
          Мой мониторинг
        </p>
        <div className="space-y-1">
          {MONITORING_ITEMS.map(({ label, icon, category }) => (
            <NavButton
              key={label}
              label={label}
              icon={icon}
              active={activeCategory === category}
              onClick={() => go(category ? `/?category=${category}` : '/')}
            />
          ))}
        </div>
      </nav>
    </div>
  )
}