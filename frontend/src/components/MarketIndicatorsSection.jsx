import { useState } from 'react'
import MarketIndicatorsCard from './MarketIndicatorsCard'
import { useMarketOverview } from '../hooks/useAnalytics'

const PERIODS = [
  { value: '7d', label: '7 дней' },
  { value: '30d', label: '30 дней' },
  { value: '90d', label: '90 дней' },
]

const CATEGORIES = [
  { key: 'currency', title: 'Валюты' },
  { key: 'commodity', title: 'Энергоресурсы и сырьё' },
  { key: 'index', title: 'Фондовые индексы' },
]

export default function MarketIndicatorsSection() {
  const [period, setPeriod] = useState('30d')
  const { data, loading, error, refetch } = useMarketOverview(period)

  const items = Array.isArray(data?.items) ? data.items : []

  return (
    <section className="mt-8 space-y-6">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)]">Рыночные индикаторы</h2>
          <p className="mt-1 text-sm text-[var(--text-muted)]">
            Официальные и рыночные показатели. Обращаем внимание: дневные курсы ЦБ РФ — справочные, не биржевые котировки в реальном времени.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-1">
          {PERIODS.map((p) => (
            <button
              key={p.value}
              type="button"
              onClick={() => setPeriod(p.value)}
              className={`rounded-lg px-3 py-1.5 text-sm transition ${
                period === p.value
                  ? 'bg-[var(--brand)] text-white'
                  : 'text-[var(--text-secondary)] hover:bg-[var(--bg-card-hover)]'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-[var(--bg-card)] p-4 text-sm text-[var(--text-secondary)]">
          Не удалось загрузить рыночные данные.{' '}
          <button type="button" onClick={refetch} className="ml-1 text-[var(--brand)] underline">
            Повторить
          </button>
        </div>
      )}

      {loading && items.length === 0 ? (
        <div className="flex min-h-[200px] items-center justify-center">
          <div className="h-7 w-7 animate-spin rounded-full border-2 border-[var(--brand-bright)] border-t-transparent" />
        </div>
      ) : (
        CATEGORIES.map((cat) => {
          const catItems = items.filter((it) => it.category === cat.key)
          if (catItems.length === 0) return null
          return (
            <div key={cat.key} className="space-y-4">
              <h3 className="text-lg font-semibold text-[var(--text-primary)]">{cat.title}</h3>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                {catItems.map((item) => (
                  <MarketIndicatorsCard key={item.symbol} item={item} period={period} />
                ))}
              </div>
            </div>
          )
        })
      )}

      {items.length === 0 && !loading && !error && (
        <div className="rounded-xl border border-[var(--border)] bg-[var(--bg-card)] p-6 text-center text-sm text-[var(--text-muted)]">
          Рыночные индикаторы пока недоступны.
        </div>
      )}
    </section>
  )
}
