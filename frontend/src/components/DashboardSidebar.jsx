import { clsx } from 'clsx'
import {
  BarChart2,
  ChevronRight,
  Coins,
  Cpu,
  LayoutDashboard,
  MessageSquare,
  Newspaper,
  Radio,
  Settings,
  Sparkles,
  X,
} from 'lucide-react'
import { formatNumber } from '../utils/format'

const WORKSPACE_ITEMS = [
  { label: 'Дашборд', icon: LayoutDashboard },
  { label: 'Аналитика', icon: BarChart2 },
  { label: 'Источники', icon: Radio },
  { label: 'Новости сообщества', icon: MessageSquare },
  { label: 'Настройки', icon: Settings },
]

const MONITORING_ITEMS = [
  { label: 'Все новости', icon: Newspaper },
  { label: 'Технологии и ИИ', icon: Cpu },
  { label: 'Экономика', icon: Coins },
]

function BrandLogo() {
  return (
    <div className="flex items-center gap-2.5">
      <svg width="44" height="44" viewBox="0 0 600 268" aria-hidden="true" className="shrink-0">
        <defs>
          <linearGradient id="sidebarBrand" gradientUnits="userSpaceOnUse" x1="35" y1="0" x2="460" y2="0">
            <stop offset="0" stopColor="#5BE7FF" />
            <stop offset=".48" stopColor="#4F72FF" />
            <stop offset="1" stopColor="#A855F7" />
          </linearGradient>
        </defs>
        <g transform="translate(28, 18)">
          <path d="M48 18h92l25 25v108H48z" fill="#0B1220" stroke="url(#sidebarBrand)" strokeWidth="6" strokeLinejoin="round" />
          <path d="M140 18v27h25" fill="none" stroke="url(#sidebarBrand)" strokeWidth="6" />
          <rect x="67" y="52" width="34" height="18" rx="4" fill="#718AC7" />
          <rect x="109" y="52" width="38" height="7" rx="3.5" fill="#718AC7" />
          <rect x="109" y="65" width="31" height="7" rx="3.5" fill="#52699F" />
          <rect x="67" y="86" width="80" height="7" rx="3.5" fill="#52699F" />
          <rect x="67" y="99" width="64" height="7" rx="3.5" fill="#52699F" />
          <path d="M35 108 L105 161 L175 108 L175 185 L145 164 L105 193 L65 164 L35 185 Z" fill="url(#sidebarBrand)" />
        </g>
      </svg>
      <span
        className="text-[24px] font-bold leading-none tracking-tight"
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
    </div>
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
    />
    <span className="truncate">{label}</span>
  </button>
)

export default function DashboardSidebar({
  activeItem,
  onNavigate,
  activeMonitoring,
  onMonitoringChange,
  user,
  sourcesSummary,
  onOpenProfile,
  onClose,
}) {
  const initials = (user?.name || 'А').trim().charAt(0).toUpperCase()
  const totalSources = sourcesSummary?.total_sources ?? 0
  const activeSources = sourcesSummary?.active_sources ?? 0

  return (
    <div className="flex h-full flex-col bg-[var(--bg-sidebar)]">
      <div className="flex items-center justify-between px-5 pb-6 pt-6">
        <BrandLogo />
        {onClose ? (
          <button
            type="button"
            onClick={onClose}
            aria-label="Закрыть меню"
            className="rounded-lg p-1.5 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)] lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        ) : null}
      </div>

      <nav className="flex-1 overflow-y-auto px-3 pb-4" aria-label="Основная навигация">
        <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">
          Рабочее пространство
        </p>
        <div className="space-y-1">
          {WORKSPACE_ITEMS.map(({ label, icon }) => (
            <NavButton
              key={label}
              label={label}
              icon={icon}
              active={activeItem === label}
              onClick={() => onNavigate(label)}
            />
          ))}
        </div>

        <p className="px-3 pb-2 pt-7 text-[10px] font-semibold uppercase tracking-[0.14em] text-[var(--text-muted)]">
          Мой мониторинг
        </p>
        <div className="space-y-1">
          {MONITORING_ITEMS.map(({ label, icon }) => (
            <NavButton
              key={label}
              label={label}
              icon={icon}
              active={activeMonitoring === label}
              onClick={() => onMonitoringChange(label)}
            />
          ))}
        </div>
      </nav>

      <div className="px-3 pb-3">
        <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-4">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--text-primary)]">
              <Sparkles className="h-3.5 w-3.5 text-[var(--brand-bright)]" strokeWidth={2.4} />
              Источники подключены
            </span>
            <span className="rounded-full border border-[var(--primary-border)] px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.1em] text-[var(--brand-bright)]">
              Beta
            </span>
          </div>
          <p className="mt-2 text-xs text-[var(--text-muted)]">
            {formatNumber(activeSources)} из {formatNumber(totalSources)} источников активны
          </p>
          <button
            type="button"
            onClick={() => onNavigate('Источники')}
            className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[var(--brand-bright)] transition-colors hover:text-[var(--text-primary)]"
          >
            Расширить возможности
            <ChevronRight className="h-3.5 w-3.5" strokeWidth={2.4} />
          </button>
        </div>
      </div>

      <button
        type="button"
        onClick={onOpenProfile}
        className="flex items-center gap-3 border-t border-[var(--border)] px-4 py-4 text-left transition-colors hover:bg-[var(--bg-card-active)]"
      >
        <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-[var(--brand)] text-xs font-bold text-white">
          {initials}
        </span>
        <span className="min-w-0 flex-1">
          <span className="block truncate text-sm font-semibold text-[var(--text-primary)]">
            {user?.name || 'Алексей Ким'}
          </span>
          <span className="block truncate text-xs text-[var(--text-muted)]">Личный кабинет</span>
        </span>
        <ChevronRight className="h-4 w-4 shrink-0 text-[var(--text-muted)]" strokeWidth={2.2} />
      </button>
    </div>
  )
}
