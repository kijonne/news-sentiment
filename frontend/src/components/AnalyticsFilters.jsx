import { useEffect, useRef, useState } from 'react'
import { ChevronDown } from 'lucide-react'
import { clsx } from 'clsx'
import { formatNumber } from '../utils/format'

function FilterChip({ label, value, options, onChange, emptyLabel }) {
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
    <div ref={ref} className="relative">
      <button
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-haspopup="listbox"
        className="inline-flex h-7 max-w-[220px] items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--mood-surface-3)] px-3 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]"
      >
        <span className="truncate">{value || emptyLabel}</span>
        <ChevronDown className="h-3.5 w-3.5 shrink-0 text-[var(--text-muted)]" strokeWidth={2.2} />
      </button>

      {open && (
        <div
          role="listbox"
          aria-label={label}
          className="absolute right-0 top-full z-40 mt-2 max-h-72 w-60 overflow-y-auto rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-1 shadow-2xl"
        >
          <button
            type="button"
            role="option"
            aria-selected={!value}
            onClick={() => {
              onChange('')
              setOpen(false)
            }}
            className={clsx(
              'w-full truncate rounded-lg px-3 py-2 text-left text-xs font-semibold transition-colors',
              !value
                ? 'bg-[var(--mood-accent-soft)] text-[var(--text-primary)]'
                : 'text-[var(--text-secondary)] hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]',
            )}
          >
            {emptyLabel}
          </button>
          {options.map((option) => (
            <button
              key={option.value}
              type="button"
              role="option"
              aria-selected={option.value === value}
              onClick={() => {
                onChange(option.value)
                setOpen(false)
              }}
              className={clsx(
                'w-full truncate rounded-lg px-3 py-2 text-left text-xs font-semibold transition-colors',
                option.value === value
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
  )
}

/**
 * Фильтры страницы аналитики: источник, тема и счётчик публикаций
 * (Figma: «Все источники», «Все темы», «N публикаций»).
 */
export default function AnalyticsFilters({
  sources,
  topics,
  sourceFilter,
  topicFilter,
  onSourceFilterChange,
  onTopicFilterChange,
  totalArticles,
  loading,
}) {
  const sourceOptions = sources.map((source) => ({
    value: String(source.id),
    label: source.name,
  }))

  const topicOptions = topics.map((topic) => ({
    value: topic.topic,
    label: topic.topic,
  }))

  return (
    <div className="flex flex-wrap items-center gap-3">
      <FilterChip
        label="Источник"
        value={sourceFilter}
        options={sourceOptions}
        onChange={onSourceFilterChange}
        emptyLabel="Все источники"
      />
      <FilterChip
        label="Тема"
        value={topicFilter}
        options={topicOptions}
        onChange={onTopicFilterChange}
        emptyLabel="Все темы"
      />
      <span className="text-xs font-medium text-[var(--text-muted)]">
        {loading ? '…' : `${formatNumber(totalArticles)} публикаций`}
      </span>
    </div>
  )
}
