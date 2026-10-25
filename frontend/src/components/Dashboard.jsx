import { useMemo, useState } from 'react'
import { clsx } from 'clsx'
import { CalendarDays, ChevronDown } from 'lucide-react'
import StatsGrid from './StatsGrid'
import ChartsSection from './ChartsSection'
import NewsFeed from './NewsFeed'
import RightSidebar from './RightSidebar'

const PERIOD_OPTIONS = [
  { days: 7, label: '7 дней' },
  { days: 30, label: '30 дней' },
  { days: 90, label: '90 дней' },
]

const formatPeriodRange = (days) => {
  const end = new Date()
  const start = new Date()
  start.setDate(end.getDate() - days)
  const startLabel = start.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
  const endLabel = end.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short', year: 'numeric' })
  return `${startLabel} — ${endLabel}`
}

export default function Dashboard({
  articles,
  total,
  page,
  pageSize,
  totalPages,
  loading,
  trendData,
  stats,
  previousStats,
  words,
  sourceStats,
  sourcesSummary,
  days,
  onDaysChange,
  filters,
  onFiltersChange,
  sort,
  onSortChange,
  onPageChange,
  onKeywordClick,
  onAllSources,
  onOpenTelegram,
  onRetry,
  error,
}) {
  const [periodOpen, setPeriodOpen] = useState(false)
  const periodRange = useMemo(() => formatPeriodRange(days), [days])

  return (
    <div className="animate-fade-in space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <h1 className="text-[28px] font-bold leading-tight tracking-tight text-[var(--text-primary)] sm:text-[34px]">
            Пульс новостного дня
          </h1>
          <p className="mt-1.5 max-w-2xl text-sm text-[var(--text-muted)]">
            Вся повестка в одном месте. Понимайте не только события, но и их настроение.
          </p>
        </div>

        <div className="relative shrink-0">
          <button
            type="button"
            onClick={() => setPeriodOpen((prev) => !prev)}
            aria-expanded={periodOpen}
            className="inline-flex items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] px-3.5 py-2 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]"
          >
            <CalendarDays className="h-3.5 w-3.5 text-[var(--text-muted)]" strokeWidth={2.2} />
            {periodRange}
            <ChevronDown className="h-3.5 w-3.5 text-[var(--text-muted)]" strokeWidth={2.2} />
          </button>

          {periodOpen && (
            <div className="absolute right-0 top-full z-40 mt-2 w-40 overflow-hidden rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-1 shadow-2xl">
              {PERIOD_OPTIONS.map((option) => (
                <button
                  key={option.days}
                  type="button"
                  onClick={() => {
                    onDaysChange(option.days)
                    setPeriodOpen(false)
                  }}
                  className={clsx(
                    'w-full rounded-lg px-3 py-2 text-left text-xs font-semibold transition-colors',
                    option.days === days
                      ? 'bg-[var(--brand)] text-white'
                      : 'text-[var(--text-secondary)] hover:bg-[var(--bg-card-active)] hover:text-[var(--text-primary)]',
                  )}
                >
                  {option.label}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {error ? (
        <div className="flex min-h-[320px] flex-col items-center justify-center rounded-2xl border border-red-500/30 bg-[var(--bg-card)] p-8 text-center">
          <h2 className="text-lg font-semibold text-[var(--text-primary)]">
            Не удалось загрузить данные
          </h2>
          <p className="mt-2 max-w-md text-sm text-[var(--text-muted)]">{error}</p>
          <button type="button" onClick={onRetry} className="mt-5 rounded-xl bg-[var(--brand)] px-4 py-2 text-sm font-semibold text-white">
            Попробовать снова
          </button>
        </div>
      ) : (
        <>
          <StatsGrid
            stats={stats}
            previousStats={previousStats}
            sourcesSummary={sourcesSummary}
            days={days}
            loading={loading && !stats}
          />

          <ChartsSection trendData={trendData} stats={stats} days={days} loading={loading && !trendData} />

          <div className="grid grid-cols-1 gap-6 xl:grid-cols-[minmax(0,2.48fr)_minmax(0,1fr)]">
            <div className="min-w-0">
              <NewsFeed
                articles={articles}
                total={total}
                page={page}
                pageSize={pageSize}
                totalPages={totalPages}
                loading={loading && articles.length === 0}
                sources={sourceStats}
                filters={filters}
                onFiltersChange={onFiltersChange}
                sort={sort}
                onSortChange={onSortChange}
                onPageChange={onPageChange}
              />
            </div>
            <aside className="xl:col-span-1" aria-label="Дополнительная аналитика">
              <RightSidebar
                words={words}
                sources={sourceStats}
                loading={loading && sourceStats.length === 0}
                onKeywordClick={onKeywordClick}
                onAllSources={onAllSources}
                onOpenTelegram={onOpenTelegram}
              />
            </aside>
          </div>
        </>
      )}
    </div>
  )
}
