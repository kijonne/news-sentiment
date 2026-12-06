import { useMemo } from 'react'
import { clsx } from 'clsx'
import { formatNumber } from '../utils/format'

// Размер шрифта растёт с частотой упоминаний (Figma: 13–33px).
const MIN_FONT = 13
const MAX_FONT = 30

const getToneClass = (tone) => {
  if (tone > 0.1) return 'text-[var(--mood-positive)]'
  if (tone < -0.1) return 'text-[var(--mood-negative)]'
  return 'text-[var(--text-secondary)]'
}

/**
 * Карточка «Слова недели» — облако слов: чем больше упоминаний, тем крупнее
 * шрифт; цвет — средняя тональность упоминаний. Слова переносятся по строкам
 * и помещаются в фиксированную область карточки (≈378×240).
 */
export default function WordCloudCard({ words, tones, loading, limit = 12 }) {
  const entries = useMemo(() => {
    const list = (Array.isArray(words) ? words : []).slice(0, limit)
    const counts = list.map((word) => Number(word.count) || 0)
    const maxCount = counts.length ? Math.max(...counts) : 0
    return list.map((word) => {
      const count = Number(word.count) || 0
      const ratio = maxCount > 0 ? count / maxCount : 0
      const size = Math.round(MIN_FONT + ratio * (MAX_FONT - MIN_FONT))
      return {
        word: word.word,
        count,
        size,
        tone: Number(tones?.[word.word]) || 0,
      }
    })
  }, [words, tones, limit])

  return (
    <section className="flex h-[362px] flex-col gap-[20px] rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-[22px]">
      <div className="flex items-center justify-between gap-3">
        <h2 className="text-[15px] leading-[150%] text-[var(--text-primary)]">Слова недели</h2>
        <span className="shrink-0 font-mono text-[11px] uppercase leading-[150%] tracking-[0.12em] text-[var(--text-muted)]">
          По частоте
        </span>
      </div>

      {loading ? (
        <div className="flex flex-1 flex-wrap content-start items-baseline justify-center gap-x-[14px] gap-y-[12px] overflow-hidden">
          {[0, 1, 2, 3, 4, 5].map((index) => (
            <div
              key={index}
              className="h-5 animate-pulse rounded bg-[var(--border-subtle)]"
              style={{ width: 60 + index * 18 }}
            />
          ))}
        </div>
      ) : entries.length === 0 ? (
        <div className="flex flex-1 items-center justify-center text-sm text-[var(--text-muted)]">
          Недостаточно данных за выбранный период
        </div>
      ) : (
        <div className="flex flex-1 flex-wrap content-start items-baseline justify-center gap-x-[14px] gap-y-[12px] overflow-hidden">
          {entries.map((entry) => (
            <span
              key={entry.word}
              title={`${entry.word}: ${formatNumber(entry.count)} упоминаний`}
              style={{ fontSize: `${entry.size}px`, lineHeight: 1.5 }}
              className={clsx('font-bold', getToneClass(entry.tone))}
            >
              {entry.word}
            </span>
          ))}
        </div>
      )}

      <div className="flex items-center gap-2 text-[10px] leading-[150%] text-[var(--text-muted)]">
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