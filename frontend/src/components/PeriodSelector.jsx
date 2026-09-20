import { useState } from 'react'
import { RefreshCw } from 'lucide-react'

const periods = [
  { key: 'today', label: 'Сегодня' },
  { key: '7d', label: '7 дней' },
  { key: '30d', label: '30 дней' },
  { key: 'custom', label: 'Свой период' },
]

export default function PeriodSelector({ period, onChange }) {
  const [showCustom, setShowCustom] = useState(false)

  const handleSelect = (key) => {
    if (key === 'custom') {
      setShowCustom(true)
      onChange(key)
    } else {
      setShowCustom(false)
      onChange(key)
    }
  }

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-center gap-1.5">
        {periods.map(({ key, label }) => (
          <button
            key={key}
            type="button"
            onClick={() => handleSelect(key)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors border ${
              period === key
                ? 'bg-primary text-white border-primary'
                : 'bg-white dark:bg-[#111C2E] text-slate-600 dark:text-slate-400 border-slate-200 dark:border-[#24344D] hover:border-slate-300 dark:hover:border-slate-600'
            }`}
          >
            {label}
          </button>
        ))}
      </div>
      {showCustom && (
        <div className="flex items-center gap-2 animate-fade-in">
          <input
            type="date"
            className="input h-9 px-3 text-xs"
            onChange={(e) => {
              const from = e.target.value
              const to = new Date().toISOString().split('T')[0]
              onChange('custom', { from, to: to })
            }}
            aria-label="Начальная дата"
          />
          <span className="text-xs text-slate-400">—</span>
          <input
            type="date"
            className="input h-9 px-3 text-xs"
            defaultValue={new Date().toISOString().split('T')[0]}
            onChange={(e) => {
              const to = e.target.value
              onChange('custom', { from: '', to })
            }}
            aria-label="Конечная дата"
          />
        </div>
      )}
      <div className="flex items-center gap-2 text-xs text-slate-400">
        <span className="relative flex h-2 w-2">
          <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-70" />
          <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
        </span>
        Данные обновлены {new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}
        <button type="button" className="hover:text-slate-600 dark:hover:text-slate-300 transition-colors" aria-label="Обновить">
          <RefreshCw className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  )
}