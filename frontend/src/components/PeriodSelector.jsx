import { clsx } from 'clsx'

const PERIODS = [
  { key: '7d', label: '7 дней' },
  { key: '30d', label: '30 дней' },
  { key: '90d', label: '90 дней' },
  { key: 'custom', label: 'Свой период' },
]

/**
 * Переключатель периода аналитики (Figma: сегмент 7/30/90 дней + «Свой период»).
 * Значение периода хранится на странице, компонент только отображает и меняет его.
 */
export default function PeriodSelector({ period, onChange, customRange, onCustomRangeChange }) {
  const today = new Date().toISOString().split('T')[0]

  return (
    <div className="flex flex-col gap-3">
      <div
        role="tablist"
        aria-label="Период анализа"
        className="inline-flex max-w-full items-center gap-1 overflow-x-auto rounded-2xl bg-[var(--mood-surface-2)] p-1"
      >
        {PERIODS.map(({ key, label }) => (
          <button
            key={key}
            type="button"
            role="tab"
            aria-selected={period === key}
            onClick={() => onChange(key)}
            className={clsx(
              'rounded-xl px-3.5 py-1.5 text-[13px] font-medium transition-colors',
              period === key
                ? 'bg-[var(--mood-accent-soft)] font-semibold text-[var(--text-primary)]'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]',
            )}
          >
            {label}
          </button>
        ))}
      </div>

      {period === 'custom' && (
        <div className="flex flex-col gap-2 animate-fade-in sm:flex-row sm:items-center">
          <input
            type="date"
            aria-label="Начало периода"
            value={customRange?.from ?? ''}
            max={customRange?.to ?? today}
            onChange={(event) => onCustomRangeChange({ ...customRange, from: event.target.value })}
            className="h-8 w-full min-w-0 flex-1 rounded-lg border border-[var(--border)] bg-[var(--mood-surface-3)] px-2.5 text-xs text-[var(--text-primary)] outline-none transition-colors focus:border-[var(--primary-border)] sm:w-auto"
          />
          <span className="hidden text-xs text-[var(--text-muted)] sm:inline">—</span>
          <input
            type="date"
            aria-label="Конец периода"
            value={customRange?.to ?? ''}
            min={customRange?.from ?? undefined}
            max={today}
            onChange={(event) => onCustomRangeChange({ ...customRange, to: event.target.value })}
            className="h-8 w-full min-w-0 flex-1 rounded-lg border border-[var(--border)] bg-[var(--mood-surface-3)] px-2.5 text-xs text-[var(--text-primary)] outline-none transition-colors focus:border-[var(--primary-border)] sm:w-auto"
          />
        </div>
      )}
    </div>
  )
}
