import { clsx } from 'clsx'
import { ArrowDown, ArrowUp, Hash, Radio, Send } from 'lucide-react'
import { formatNumber, formatSignedPercent } from '../utils/format'

const Keywords = ({ words, loading, onKeywordClick }) => {
  if (loading && (!words || words.length === 0)) {
    return (
      <div className="flex flex-wrap gap-2">
        {[0, 1, 2, 3, 4, 5].map((item) => (
          <div key={item} className="h-7 w-20 animate-pulse rounded-lg bg-[var(--border-subtle)]" />
        ))}
      </div>
    )
  }

  if (!words || words.length === 0) {
    return (
      <div className="flex h-28 flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-[var(--border)] text-xs text-[var(--text-muted)]">
        <Hash className="h-5 w-5 opacity-60" />
        Нет ключевых слов
      </div>
    )
  }

  return (
    <div className="flex flex-wrap gap-2">
      {words.map((word) => (
        <button
          key={word.word}
          type="button"
          onClick={() => onKeywordClick?.(word.word)}
          title={`${word.word}: ${word.count} упоминаний`}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[var(--border)] bg-[var(--bg-secondary)] px-2.5 py-1.5 text-xs font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--brand-bright)] hover:text-[var(--text-primary)]"
        >
          {word.word}
          <span className="text-[10px] font-semibold text-[var(--text-muted)]">{word.count}</span>
        </button>
      ))}
    </div>
  )
}

const TopSources = ({ sources, loading }) => {
  if (loading && (!sources || sources.length === 0)) {
    return (
      <div className="space-y-3">
        {[0, 1, 2, 3].map((item) => (
          <div key={item} className="h-9 animate-pulse rounded-lg bg-[var(--border-subtle)]" />
        ))}
      </div>
    )
  }

  if (!sources || sources.length === 0) {
    return (
      <div className="flex h-28 flex-col items-center justify-center gap-2 rounded-xl border border-dashed border-[var(--border)] text-xs text-[var(--text-muted)]">
        <Radio className="h-5 w-5 opacity-60" />
        Нет данных по источникам
      </div>
    )
  }

  return (
    <ul className="space-y-3">
      {sources.map((source, index) => {
        const delta = source.trend?.articles_delta ?? 0
        const previous = source.trend?.articles_previous ?? 0
        const deltaPercent = previous > 0 ? (delta / previous) * 100 : null
        const isPositive = delta >= 0

        return (
          <li key={source.source_id ?? source.id ?? source.name} className="flex items-center gap-3">
            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[var(--bg-card-active)] text-[10px] font-bold text-[var(--text-muted)]">
              {index + 1}
            </span>
            <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[var(--bg-secondary)] text-[11px] font-bold text-[var(--text-secondary)]">
              {String(source.name ?? '').charAt(0).toUpperCase()}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-semibold text-[var(--text-primary)]">
                {source.name}
              </span>
              <span className="block text-[11px] text-[var(--text-muted)]">
                {formatNumber(source.articles)} публикаций
              </span>
            </span>
            {deltaPercent !== null ? (
              <span
                className={clsx(
                  'inline-flex items-center gap-0.5 text-xs font-semibold',
                  isPositive ? 'text-[var(--positive)]' : 'text-[var(--negative)]',
                )}
              >
                {isPositive ? (
                  <ArrowUp className="h-3 w-3" strokeWidth={2.8} />
                ) : (
                  <ArrowDown className="h-3 w-3" strokeWidth={2.8} />
                )}
                {formatSignedPercent(deltaPercent)}
              </span>
            ) : null}
          </li>
        )
      })}
    </ul>
  )
}

export default function RightSidebar({
  words,
  sources,
  loading,
  onKeywordClick,
  onAllSources,
  onOpenTelegram,
}) {
  return (
    <div className="space-y-4">
      <section className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
        <div className="mb-4 flex items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Ключевые слова</h3>
          <span className="rounded-full border border-[var(--border)] bg-[var(--bg-secondary)] px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.1em] text-[var(--text-muted)]">
            Топ-8
          </span>
        </div>
        <Keywords words={words} loading={loading} onKeywordClick={onKeywordClick} />
        <p className="mt-4 border-t border-[var(--border-subtle)] pt-3 text-[11px] leading-5 text-[var(--text-muted)]">
          Часто упоминания в выбранном периоде. Нажмите на тему для фильтрации ленты.
        </p>
      </section>

      <section className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5">
        <div className="mb-4 flex items-center justify-between gap-3">
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Ведущие источники</h3>
          <span className="text-[9px] font-bold uppercase tracking-[0.1em] text-[var(--text-muted)]">
            по объёму
          </span>
        </div>
        <TopSources sources={sources} loading={loading} onAllSources={onAllSources} />
        <button
          type="button"
          onClick={onAllSources}
          className="mt-4 w-full rounded-xl border border-[var(--border)] py-2 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)]"
        >
          Все источники
        </button>
      </section>

      <section className="rounded-2xl border border-[var(--primary-border)] bg-[var(--brand-bright)]/10 p-5">
        <div className="flex items-center gap-2">
          <Send className="h-4 w-4 text-[var(--brand-bright)]" strokeWidth={2.2} />
          <h3 className="text-sm font-bold text-[var(--text-primary)]">Важно — в Telegram</h3>
          <span className="rounded-full border border-[var(--primary-border)] px-2 py-0.5 text-[9px] font-bold uppercase tracking-[0.1em] text-[var(--brand-bright)]">
            Beta
          </span>
        </div>
        <p className="mt-2.5 text-xs leading-5 text-[var(--text-secondary)]">
          Получайте сводку настроений и уведомления по своим темам.
        </p>
        <button
          type="button"
          onClick={onOpenTelegram}
          className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-[var(--brand-bright)] transition-colors hover:text-[var(--text-primary)]"
        >
          Настроить уведомления
          <span aria-hidden="true">→</span>
        </button>
      </section>

      <p className="px-1 text-[10px] leading-4 text-[var(--text-muted)]">
        MoodNews · AI анализ, не инвестиционная рекомендация
      </p>
    </div>
  )
}
