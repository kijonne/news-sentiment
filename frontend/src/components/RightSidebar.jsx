const getWordStyle = (count, maxCount) => {
  if (maxCount === 0) return { size: 'text-xs', weight: 'font-medium' }
  const ratio = count / maxCount
  if (ratio > 0.75) return { size: 'text-2xl', weight: 'font-bold' }
  if (ratio > 0.5) return { size: 'text-lg', weight: 'font-bold' }
  if (ratio > 0.25) return { size: 'text-sm', weight: 'font-medium' }
  return { size: 'text-xs', weight: 'font-medium' }
}

const WordCloud = ({ words }) => {
  const wordList = Array.isArray(words) ? words : []
  if (!wordList.length) {
    return (
      <div className="flex h-40 items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-400">
        Нет ключевых слов
      </div>
    )
  }

  const maxCount = Math.max(...wordList.map((w) => w.count ?? 0))

  return (
    <div className="flex flex-wrap gap-2 p-4">
      {wordList.map((word) => {
        const style = getWordStyle(word.count ?? 0, maxCount)
        return (
          <span
            key={word.word}
            className={`inline-flex items-center rounded-lg bg-slate-100 px-2.5 py-1 text-slate-700 transition-colors hover:bg-slate-200 ${style.size} ${style.weight}`}
            title={`${word.word}: ${word.count} упоминаний`}
          >
            {word.word}
          </span>
        )
      })}
    </div>
  )
}

const TopSources = ({ sources }) => {
  const sourceList = Array.isArray(sources) ? sources : []
  if (!sourceList.length) {
    return (
      <div className="flex h-40 items-center justify-center rounded-xl bg-slate-50 text-sm text-slate-400">
        Нет данных
      </div>
    )
  }

  const total = sourceList.reduce((sum, s) => sum + (s.count ?? 0), 0)
  const sorted = [...sourceList].sort((a, b) => (b.count ?? 0) - (a.count ?? 0))

  return (
    <div className="space-y-3">
      {sorted.map((source) => {
        const name = source.name || 'Неизвестный'
        const count = source.count ?? 0
        const percentage = total > 0 ? ((count / total) * 100).toFixed(1) : '0.0'

        return (
          <div key={name} className="flex items-center gap-3">
            <div className="min-w-0 flex-1">
              <div className="flex items-center justify-between">
                <span className="truncate text-sm font-semibold text-slate-800">
                  {name}
                </span>
                <span className="text-xs font-medium text-slate-500">
                  {percentage}%
                </span>
              </div>
              <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-primary-500 transition-all duration-500"
                  style={{ width: `${percentage}%` }}
                />
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}

export default function RightSidebar({ words, sources }) {
  return (
    <div className="space-y-4">
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-bold text-slate-900">Облако слов</h3>
        <WordCloud words={words} />
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-bold text-slate-900">Топ источников</h3>
        <TopSources sources={sources} />
      </section>
    </div>
  )
}
