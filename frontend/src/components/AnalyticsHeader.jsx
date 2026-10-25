import { useEffect, useRef, useState } from 'react'
import { CalendarDays, ChevronDown, Download } from 'lucide-react'
import { clsx } from 'clsx'

const PERIOD_OPTIONS = [
  { key: '7d', label: '7 дней' },
  { key: '30d', label: '30 дней' },
  { key: '90d', label: '90 дней' },
  { key: 'custom', label: 'Свой период' },
]

/**
 * Заголовочный блок страницы аналитики: заголовок, подзаголовок,
 * выбранный диапазон дат и кнопка экспорта (Figma: MoodNews - Аналитика).
 */
export default function AnalyticsHeader({ rangeLabel, period, onPeriodChange, onExport, exporting }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const handleClickOutside = (event) => {
      if (ref.current && !ref.current.contains(event.target)) setOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [open])

  return (
    <div className="flex flex-col gap-5 xl:flex-row xl:items-start xl:justify-between">
      <div className="min-w-0">
        <h1 className="text-[30px] font-bold leading-[1.15] tracking-tight text-[var(--text-primary)] sm:text-[36px]">
          За цифрами — настроение
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-5 text-[var(--text-muted)]">
          Динамика тональности, темы и различия между источниками.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <div ref={ref} className="relative">
          <button
            type="button"
            onClick={() => setOpen((prev) => !prev)}
            aria-expanded={open}
            aria-haspopup="listbox"
            className="inline-flex h-7 items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--mood-surface-3)] px-3 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]"
          >
            <CalendarDays className="h-3.5 w-3.5 text-[var(--text-muted)]" strokeWidth={2.2} />
            {rangeLabel}
            <ChevronDown className="h-3.5 w-3.5 text-[var(--text-muted)]" strokeWidth={2.2} />
          </button>

          {open && (
            <div
              role="listbox"
              className="absolute right-0 top-full z-40 mt-2 w-44 overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-1 shadow-2xl"
            >
              {PERIOD_OPTIONS.map((option) => (
                <button
                  key={option.key}
                  type="button"
                  role="option"
                  aria-selected={option.key === period}
                  onClick={() => {
                    onPeriodChange(option.key)
                    setOpen(false)
                  }}
                  className={clsx(
                    'w-full rounded-lg px-3 py-2 text-left text-xs font-semibold transition-colors',
                    option.key === period
                      ? 'bg-[var(--mood-accent-soft)] text-[var(--text-primary)]'
                      : 'text-[var(--text-secondary)] hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]',
                  )}
                >
                  {option.label}
                </button>
              ))}
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={onExport}
          disabled={exporting}
          className="inline-flex h-7 items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--mood-surface-3)] px-3 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)] disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Download className="h-3.5 w-3.5 text-[var(--text-muted)]" strokeWidth={2.2} />
          {exporting ? 'Готовим…' : 'Экспорт'}
        </button>
      </div>
    </div>
  )
}
