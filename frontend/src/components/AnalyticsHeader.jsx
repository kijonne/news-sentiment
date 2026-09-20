import { RefreshCw } from 'lucide-react'
import PeriodSelector from './PeriodSelector'

export default function AnalyticsHeader({ period, onPeriodChange, lastUpdated }) {
  return (
    <div className="mb-7 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-[var(--text-primary)] sm:text-3xl">
          Аналитика настроения
        </h1>
        <p className="mt-1 text-sm text-[var(--text-muted)]">
          Отслеживайте эмоциональный фон новостей в реальном времени
        </p>
      </div>
      <PeriodSelector period={period} onPeriodChange={onPeriodChange} />
    </div>
  )
}