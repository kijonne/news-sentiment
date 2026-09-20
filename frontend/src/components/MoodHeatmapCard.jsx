import { useMemo, useState } from 'react'
import { useTheme } from '../hooks/useTheme'

const MONTHS = ['Январь', 'Февраль', 'Март', 'Апрель', 'Май', 'Июнь', 'Июль', 'Август', 'Сентябрь', 'Октябрь', 'Ноябрь', 'Декабрь']

function getSentimentColor(score, isDark) {
  if (score > 0.3) return isDark ? '#166534' : '#15803d'
  if (score > 0) return isDark ? '#22C55E' : '#22c55e'
  if (score === 0) return isDark ? '#334155' : '#cbd5e1'
  if (score > -0.3) return isDark ? '#EF4444' : '#ef4444'
  return isDark ? '#991B1B' : '#b91c1c'
}

export default function MoodHeatmapCard({ data, loading }) {
  const { isDark } = useTheme()

  const { grouped } = useMemo(() => {
    const items = Array.isArray(data) ? data : []
    const grouped = {}
    items.forEach((item) => {
      const d = new Date(item.date)
      if (isNaN(d.getTime())) return
      const monthKey = `${MONTHS[d.getMonth()]} ${d.getFullYear()}`
      if (!grouped[monthKey]) grouped[monthKey] = []
      grouped[monthKey].push(item)
    })
    return { grouped }
  }, [data])

  if (loading) {
    return (
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
        <div className="h-5 w-44 bg-[var(--border-subtle)] rounded mb-4 animate-pulse" />
        <div className="space-y-2">
          {[0, 1, 2].map((i) => (
            <div key={i} className="flex gap-1">
              <div className="h-4 w-20 bg-[var(--border-subtle)] rounded" />
              {[0, 1, 2, 3, 4].map((j) => (
                <div key={j} className="h-5 w-5 bg-[var(--border-subtle)] rounded" />
              ))}
            </div>
          ))}
        </div>
      </div>
    )
  }

  const months = Object.entries(grouped).reverse()
  const maxDays = Math.max(31, ...months.map(([_, items]) => {
    if (!items.length) return 31
    return Math.max(...items.map((i) => {
      const d = new Date(i.date)
      return isNaN(d.getTime()) ? 0 : d.getDate()
    }))
  }))

  if (months.length === 0) {
    return (
      <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
        <h3 className="text-lg font-bold text-[var(--text-primary)] mb-4">Карта настроения по дням</h3>
        <div className="flex items-center justify-center h-40 text-sm text-[var(--text-muted)]">
          Недостаточно данных
        </div>
      </div>
    )
  }

  const [hovered, setHovered] = useState(null)

  return (
    <div className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 sm:p-6">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-lg font-bold text-[var(--text-primary)]">Карта настроения по дням</h3>
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: getSentimentColor(0.5, isDark) }} />
            Позитивный
          </span>
          <span className="flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: getSentimentColor(0, isDark) }} />
            Нейтральный
          </span>
          <span className="flex items-center gap-1.5 text-xs text-[var(--text-muted)]">
            <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: getSentimentColor(-0.5, isDark) }} />
            Негативный
          </span>
        </div>
      </div>

      <div className="overflow-x-auto">
        <div className="min-w-[600px]">
          {months.map(([monthLabel, items]) => {
            const itemMap = {}
            items.forEach((item) => {
              const d = new Date(item.date)
              if (!isNaN(d.getTime())) {
                itemMap[String(d.getDate())] = item
              }
            })

            return (
              <div key={monthLabel} className="flex items-center gap-1 mb-1.5">
                <div className="w-24 min-w-[96px] text-xs font-medium text-[var(--text-muted)] truncate">
                  {monthLabel}
                </div>
                <div className="flex gap-1">
                  {Array.from({ length: Math.min(maxDays, 31) }, (_, i) => {
                    const day = String(i + 1)
                    const item = itemMap[day]
                    const color = item ? getSentimentColor(item.avgScore, isDark) : 'transparent'
                    return (
                      <div
                        key={day}
                        className="h-5 w-5 rounded-sm cursor-pointer transition-opacity hover:opacity-80 border border-[var(--border-subtle)]"
                        style={{ backgroundColor: color }}
                        onMouseEnter={(e) => {
                          const rect = e.currentTarget.getBoundingClientRect()
                          setHovered({ x: rect.left, y: rect.top, item: item || undefined })
                        }}
                        onMouseLeave={() => setHovered(null)}
                        aria-label={item ? `${day} ${monthLabel}: ${item.count} новостей, индекс ${item.avgScore}` : `${day} ${monthLabel}: нет данных`}
                      />
                    )
                  })}
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {hovered?.item && (
        <div
          className="fixed z-50 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-3 shadow-lg pointer-events-none"
          style={{ left: hovered.x + 10, top: hovered.y - 50 }}
        >
          <p className="text-xs font-semibold text-[var(--text-primary)]">
            {new Date(hovered.item.date).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })}
          </p>
          <p className="text-xs text-[var(--text-muted)]">Новости: {hovered.item.count}</p>
          <p className={`text-xs font-semibold ${hovered.item.avgScore > 0 ? 'text-emerald-500' : hovered.item.avgScore < 0 ? 'text-red-500' : 'text-slate-400'}`}>
            Индекс: {hovered.item.avgScore > 0 ? '+' : ''}{hovered.item.avgScore}
          </p>
        </div>
      )}
    </div>
  )
}