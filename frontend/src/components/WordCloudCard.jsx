import { useMemo } from 'react'

const WORD_COLORS = [
  'text-primary',
  'text-teal-500',
  'text-emerald-500',
  'text-red-500',
  'text-slate-400',
]

export default function WordCloudCard({ words, loading }) {
  if (loading) {
    return (
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
        <div className="h-5 w-36 bg-[var(--border-subtle)] rounded mb-4 animate-pulse" />
        <div className="flex flex-wrap gap-2">
          {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11].map((i) => (
            <div key={i} className="h-7 w-16 bg-[var(--border-subtle)] rounded animate-pulse" />
          ))}
        </div>
      </div>
    )
  }

  const displayWords = (Array.isArray(words) ? words : []).slice(0, 12)
  const maxCount = Math.max(1, ...(Array.isArray(words) ? words : []).map((w) => w.count ?? 0))

  const getWordSize = (count) => {
    if (maxCount === 0) return { size: 'text-xs', weight: 'font-medium' }
    const ratio = count / maxCount
    if (ratio > 0.75) return { size: 'text-xl', weight: 'font-bold' }
    if (ratio > 0.5) return { size: 'text-lg', weight: 'font-bold' }
    if (ratio > 0.25) return { size: 'text-sm', weight: 'font-medium' }
    return { size: 'text-xs', weight: 'font-medium' }
  }

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-bold text-[var(--text-primary)]">Облако ключевых слов</h3>
        <button type="button" className="text-xs font-medium text-primary hover:text-primary-hover transition-colors">
          Все слова →
        </button>
      </div>

      {displayWords.length === 0 ? (
        <div className="flex items-center justify-center h-40 text-sm text-[var(--text-muted)]">
          Недостаточно данных
        </div>
      ) : (
        <div className="flex flex-wrap gap-2.5">
          {displayWords.map(({ word, count }, index) => {
            const sizeStyle = getWordSize(count)
            const color = WORD_COLORS[index % WORD_COLORS.length]
            return (
              <span
                key={word || index}
                className={`inline-flex items-center rounded-lg px-2.5 py-1.5 transition-colors hover:opacity-80 ${sizeStyle.size} ${sizeStyle.weight} ${color}`}
                title={`${word}: ${count} упоминаний`}
              >
                {word}
              </span>
            )
          })}
        </div>
      )}
    </div>
  )
}