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
    <div className="flex h-full flex-col w-72 shrink-0 bg-[var(--bg-sidebar)]">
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
    </div>
  )
}
