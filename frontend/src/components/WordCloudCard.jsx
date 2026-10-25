import { useMemo } from 'react'
import { clsx } from 'clsx'
import { formatNumber } from '../utils/format'

const getSizeClass = (ratio) => {
  if (ratio > 0.82) return 'text-[28px] leading-[1.15] font-bold'
  if (ratio > 0.62) return 'text-[22px] leading-[1.2] font-bold'
  if (ratio > 0.42) return 'text-[17px] leading-[1.25] font-semibold'
  if (ratio > 0.24) return 'text-[14px] leading-[1.3] font-semibold'
  return 'text-[12px] leading-[1.4] font-medium'
}

const getToneClass = (tone) => {
  if (tone > 0.1) return 'text-[var(--mood-positive)]'
  if (tone < -0.1) return 'text-[var(--mood-negative)]'
  return 'text-[var(--text-secondary)]'
}

/**
 * Карточка «Слова недели» — облако слов, размер зависит от частоты,
 * цвет — от средней тональности упоминаний.
 */
export default function WordCloudCard({ words, tones, loading, limit = 12 }) {
  const entries = useMemo(() => {
    const list = (Array.isArray(words) ? words : []).slice(0, limit)
    const maxCount = Math.max(...list.map((word) => Number(word.count) || 0), 0)
    return list.map((word) => {
      const count = Number(word.count) || 0
      return {
        word: word.word,
        count,
        ratio: maxCount > 0 ? count / maxCount : 0,
        tone: Number(tones?.[word.word]) || 0,
      }
    })
  }, [words, tones, limit])

  return (
    <section className="flex flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[17px] font-bold leading-tight text-[var(--text-primary)]">
          Слова недели
        </h2>
        <span className="shrink-0 rounded-full border border-[var(--border)] px-2.5 py-1 text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
          По частоте
        </span>
      </div>

      {loading ? (
        <div className="mt-5 flex flex-wrap gap-3">
          {[0, 1, 2, 3, 4, 5].map((index) => (
            <div
              key={index}
              className="h-5 animate-pulse rounded bg-[var(--border-subtle)]"
              style={{ width: 60 + index * 18 }}
            />
          ))}
        </div>
      ) : entries.length === 0 ? (
        <div className="flex flex-1 items-center justify-center py-10 text-sm text-[var(--text-muted)]">
          Недостаточно данных за выбранный период
        </div>
      ) : (
        <div className="mt-4 flex flex-1 flex-wrap content-start items-baseline gap-x-3 gap-y-1.5">
          {entries.map((entry) => (
            <span
              key={entry.word}
              title={`${entry.word}: ${formatNumber(entry.count)} упоминаний`}
              className={clsx(getSizeClass(entry.ratio), getToneClass(entry.tone))}
            >
              {entry.word}
            </span>
          ))}
        </div>
      )}

      <div className="mt-4 flex items-center gap-2 text-[11px] text-[var(--text-muted)]">
        <span className="flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-sm bg-[var(--mood-positive)]" />
          <span className="h-2.5 w-2.5 rounded-sm bg-[var(--mood-negative)]" />
          <span className="h-2.5 w-2.5 rounded-sm bg-[var(--text-secondary)]" />
        </span>
        <span>цвет — средняя тональность</span>
      </div>
    </section>
  )
}
