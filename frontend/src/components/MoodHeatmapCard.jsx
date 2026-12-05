import { useMemo } from 'react'
import { clsx } from 'clsx'

const HOURS = [0, 4, 8, 12, 16, 20]

const WEEKDAYS = ['Вс', 'Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб']

const formatHour = (hour) => `${String(hour).padStart(2, '0')}:00`

const formatDayLabel = (date) => {
  const parsed = new Date(date)
  if (Number.isNaN(parsed.getTime())) return { weekday: '', day: '' }
  return {
    weekday: WEEKDAYS[parsed.getDay()],
    day: parsed.getDate(),
  }
}

const getCellTheme = (value) => {
  if (value === null || value === undefined) {
    return { background: 'transparent', color: 'var(--text-muted)' }
  }
  if (value < 0) {
    return { background: 'var(--mood-heat-negative)', color: '#D86E7C' }
  }
  if (value < 10) {
    return { background: 'var(--mood-heat-1)', color: '#3BB77F' }
  }
  if (value < 20) {
    return { background: 'var(--mood-heat-2)', color: '#42CC8E' }
  }
  return { background: 'var(--mood-heat-3)', color: '#5FE0A8' }
}

/**
 * Карточка «Когда менялось настроение» — тепловая карта индекса тональности
 * по часам и дням недели.
 */
export default function MoodHeatmapCard({ days, cells, loading }) {
  const dayColumns = useMemo(() => (Array.isArray(days) ? days : []).slice(-7), [days])

  const valueFor = useMemo(() => {
    const map = new Map()
    if (!Array.isArray(cells)) return map
    cells.forEach((cell) => {
      map.set(`${cell.date}|${cell.hour}`, cell.value)
    })
    return map
  }, [cells])

  const hasValues = valueFor.size > 0

  return (
    <section className="flex min-w-0 flex-col rounded-[10px] border border-[var(--border-card)] bg-[var(--bg-card)] p-5">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-[17px] font-bold leading-tight text-[var(--text-primary)]">
          Когда менялось настроение
        </h2>
        <span className="shrink-0 rounded-full border border-[var(--border)] px-2.5 py-1 text-[9px] font-semibold uppercase tracking-[0.12em] text-[var(--text-muted)]">
          Московское время
        </span>
      </div>

      {loading ? (
        <div className="mt-5 space-y-1.5">
          {[0, 1, 2, 3, 4, 5].map((row) => (
            <div key={row} className="flex animate-pulse gap-1.5">
              <div className="h-[26px] w-10 rounded bg-[var(--border-subtle)]" />
              {dayColumns.map((day) => (
                <div key={day} className="h-[26px] flex-1 rounded bg-[var(--border-subtle)]" />
              ))}
            </div>
          ))}
        </div>
      ) : dayColumns.length === 0 || !hasValues ? (
        <div className="flex flex-1 items-center justify-center py-10 text-sm text-[var(--text-muted)]">
          Недостаточно данных за выбранный период
        </div>
      ) : (
        <div className="mt-4 w-full max-w-full overflow-x-auto">
          <div className="min-w-[560px] sm:min-w-[620px]">
            <div className="flex gap-1.5">
              <div className="w-[44px] shrink-0 text-[10px] font-semibold uppercase tracking-[0.1em] text-[var(--text-muted)]">
                Часы
              </div>
              {dayColumns.map((day) => {
                const { weekday, day: dayNumber } = formatDayLabel(day)
                return (
                  <div
                    key={day}
                    className="flex-1 text-center text-[11px] font-medium text-[var(--text-muted)]"
                  >
                    {weekday} {dayNumber}
                  </div>
                )
              })}
            </div>

            {HOURS.map((hour) => (
              <div key={hour} className="mt-1.5 flex gap-1.5">
                <div className="w-[44px] shrink-0 pt-1 text-[11px] tabular-nums text-[var(--text-muted)]">
                  {formatHour(hour)}
                </div>
                {dayColumns.map((day) => {
                  const value = valueFor.get(`${day}|${hour}`)
                  const theme = getCellTheme(value ?? null)
                  return (
                    <div
                      key={`${day}-${hour}`}
                      title={
                        value === undefined || value === null
                          ? `${formatHour(hour)}: нет публикаций`
                          : `${formatHour(hour)}: индекс ${value > 0 ? '+' : ''}${value}`
                      }
                      className={clsx(
                        'flex h-[26px] flex-1 items-center justify-center rounded-[4px] text-[11px] font-semibold tabular-nums',
                        value === undefined || value === null
                          ? 'bg-[var(--border-subtle)] text-[var(--text-muted)]'
                          : '',
                      )}
                      style={
                        value === undefined || value === null
                          ? undefined
                          : { backgroundColor: theme.background, color: theme.color }
                      }
                    >
                      {value === undefined || value === null ? '—' : `${value > 0 ? '+' : ''}${value}`}
                    </div>
                  )
                })}
              </div>
            ))}
          </div>
        </div>
      )}

      <p className="mt-4 text-[11px] leading-4 text-[var(--text-muted)]">
        Индекс = доля позитива − доля негатива — чем насыщеннее, тем сильнее сигнал
      </p>
    </section>
  )
}
