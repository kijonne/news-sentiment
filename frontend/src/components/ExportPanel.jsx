import { useState } from 'react'
import { X, Check, Clock } from 'lucide-react'

const PERIOD_OPTIONS = [
  { value: '7d', label: '7 дней' },
  { value: '30d', label: '30 дней' },
  { value: '90d', label: '90 дней' },
  { value: 'custom', label: 'Свой период' },
]

const TONE_OPTIONS = [
  { value: 'all', label: 'Все' },
  { value: 'positive', label: 'Положительные' },
  { value: 'negative', label: 'Отрицательные' },
  { value: 'neutral', label: 'Нейтральные' },
]

export default function ExportPanel({
  open,
  onClose,
  onExport,
  sources = [],
}) {
  const [period, setPeriod] = useState('7d')
  const [customFrom, setCustomFrom] = useState('')
  const [customTo, setCustomTo] = useState('')
  const [sourceMode, setSourceMode] = useState('all') // 'all' | 'selected'
  const [selectedSourceIds, setSelectedSourceIds] = useState(new Set())
  const [tone, setTone] = useState('all')

  const toggleSource = (id) => {
    const next = new Set(selectedSourceIds)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    setSelectedSourceIds(next)
  }

  const isSourceSelected = (id) => selectedSourceIds.has(id)

  const handleSubmit = (event) => {
    event.preventDefault()

    let days = 7
    let customRange = null
    if (period === 'custom') {
      customRange = { from: customFrom, to: customTo }
      if (customFrom && customTo) {
        const from = new Date(customFrom)
        const to = new Date(customTo)
        days = Math.max(Math.ceil((to - from) / (1000 * 60 * 60 * 24)) + 1, 1)
      }
    } else {
      days = Number(period.replace('d', ''))
    }

    const sourceId =
      sourceMode === 'selected' && selectedSourceIds.size > 0
        ? Array.from(selectedSourceIds)[0]
        : null

    onExport({
      period,
      days,
      customRange,
      sourceId,
      tone,
      selectedSourceIds:
        sourceMode === 'selected' ? Array.from(selectedSourceIds) : null,
    })
  }

  if (!open) return null

  return (
    <div className="fixed z-50 top-20 right-4 w-80 rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] shadow-2xl p-4 animate-fade-in-down">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-[var(--text-primary)]">
          Экспорт отчёта
        </h3>
        <button
          type="button"
          onClick={onClose}
          className="rounded-md p-1.5 text-[var(--text-muted)] hover:bg-[var(--border-subtle)] hover:text-[var(--text-primary)] transition-colors"
          aria-label="Закрыть панель экспорта"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4">
        {/* Период */}
        <div>
          <label className="block mb-2 text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
            Период
          </label>
          <div className="grid grid-cols-2 gap-2 mb-3">
            {PERIOD_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setPeriod(opt.value)}
                className={`flex flex-col items-center gap-1 px-2 py-2 rounded-xl border text-xs font-medium transition-colors ${
                  period === opt.value
                    ? 'border-[var(--primary-border)] bg-[var(--primary-soft)] text-[var(--primary)]'
                    : 'border-[var(--border)] bg-[var(--bg-card)] text-[var(--text-secondary)] hover:border-[var(--primary-border)]/50'
                }`}
              >
                <Clock className="h-3 w-3 mb-0.5" strokeWidth={2} />
                {opt.label}
              </button>
            ))}
          </div>

          {period === 'custom' && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block mb-1 text-xs text-[var(--text-secondary)]">
                  С
                </label>
                <input
                  type="date"
                  value={customFrom}
                  onChange={(event) => setCustomFrom(event.target.value)}
                  className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-2.5 py-2 text-sm text-[var(--text-primary)] focus:border-[var(--primary-border)] focus:outline-none transition-colors"
                />
              </div>
              <div>
                <label className="block mb-1 text-xs text-[var(--text-secondary)]">
                  По
                </label>
                <input
                  type="date"
                  value={customTo}
                  onChange={(event) => setCustomTo(event.target.value)}
                  className="w-full rounded-lg border border-[var(--border)] bg-[var(--bg-card)] px-2.5 py-2 text-sm text-[var(--text-primary)] focus:border-[var(--primary-border)] focus:outline-none transition-colors"
                />
              </div>
            </div>
          )}
        </div>

        {/* Источники */}
        <div>
          <label className="block mb-2 text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
            Источники
          </label>
          <div className="flex items-center gap-2 mb-2">
            <button
              type="button"
              onClick={() => setSourceMode('all')}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                sourceMode === 'all'
                  ? 'bg-[var(--primary-soft)] text-[var(--primary)] border border-[var(--primary-border)]'
                  : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border border-[var(--border)] hover:bg-[var(--border-subtle)]'
              }`}
            >
              <Check className={`h-3 w-3 ${sourceMode === 'all' ? 'text-[var(--primary)]' : 'text-[var(--text-muted)]'}`} />
              Все источники
            </button>
            <button
              type="button"
              onClick={() => setSourceMode('selected')}
              className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                sourceMode === 'selected'
                  ? 'bg-[var(--primary-soft)] text-[var(--primary)] border border-[var(--primary-border)]'
                  : 'bg-[var(--bg-card)] text-[var(--text-secondary)] border border-[var(--border)] hover:bg-[var(--border-subtle)]'
              }`}
            >
              <Check className={`h-3 w-3 ${sourceMode === 'selected' ? 'text-[var(--primary)]' : 'text-[var(--text-muted)]'}`} />
              Выбранные
            </button>
          </div>

          {sourceMode === 'selected' && sources.length > 0 && (
            <div className="max-h-48 overflow-y-auto border border-[var(--border)] rounded-xl bg-[var(--border-subtle)]/50 p-2 space-y-1">
              {sources.map((source) => (
                <label
                  key={source.id}
                  className="flex items-center gap-2 px-2 py-1.5 rounded-lg cursor-pointer text-sm transition-colors hover:bg-[var(--border-subtle)]"
                >
                  <input
                    type="checkbox"
                    checked={isSourceSelected(source.id)}
                    onChange={() => toggleSource(source.id)}
                    className="w-4 h-4 rounded border-[var(--border)] text-[var(--primary)] focus:ring-0"
                  />
                  <span
                    className={[
                      'truncate',
                      isSourceSelected(source.id)
                        ? 'text-[var(--text-primary)] font-medium'
                        : 'text-[var(--text-secondary)]',
                    ].join(' ')}
                  >
                    {source.name}
                  </span>
                </label>
              ))}
            </div>
          )}
        </div>

        {/* Тональность */}
        <div>
          <label className="block mb-2 text-xs font-semibold text-[var(--text-secondary)] uppercase tracking-wider">
            Тональность
          </label>
          <div className="grid grid-cols-2 gap-2">
            {TONE_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                type="button"
                onClick={() => setTone(opt.value)}
                className={`flex items-center justify-between px-3 py-2 rounded-xl border text-sm font-medium transition-colors ${
                  tone === opt.value
                    ? 'border-[var(--primary-border)] bg-[var(--primary-soft)] text-[var(--primary)]'
                    : 'border-[var(--border)] bg-[var(--bg-card)] text-[var(--text-secondary)] hover:border-[var(--primary-border)]/50'
                }`}
              >
                <span>{opt.label}</span>
                {tone === opt.value && <Check className="h-3 w-3" />}
              </button>
            ))}
          </div>
        </div>

        <div className="mt-5 flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={onClose}
            className="flex-1 rounded-xl px-4 py-2.5 text-sm font-semibold text-[var(--text-secondary)] border border-[var(--border)] bg-[var(--bg-card)] hover:bg-[var(--border-subtle)] transition-colors"
          >
            Отмена
          </button>
          <button
            type="submit"
            className="flex-1 rounded-xl px-4 py-2.5 text-sm font-semibold text-white bg-[var(--primary)] hover:bg-[var(--primary-hover)] transition-colors"
          >
            Экспортировать
          </button>
        </div>
      </form>
    </div>
  )
}
