import { Download } from 'lucide-react'

/**
 * Заголовок страницы аналитики: заголовок, подзаголовок и кнопка экспорта
 * (Figma: MoodNews - Аналитика). Выбор периода вынесен в PeriodSelector.
 */
export default function AnalyticsHeader({ onExport, exporting }) {
  return (
    <div className="flex flex-col gap-5 xl:flex-row xl:items-start xl:justify-between">
      <div className="min-w-0">
        <h1 className="text-[30px] font-bold leading-[1.15] tracking-tight text-[var(--text-primary)] sm:text-[36px]">
          За цифрами — настроение
        </h1>
        <p className="mt-2 max-w-2xl text-sm leading-5 text-[var(--text-muted)]">
          Динамика тональности, темы и различия между источниками.
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={onExport}
          disabled={exporting}
          className="inline-flex h-7 items-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--mood-surface-3)] px-3 text-xs font-semibold text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)] disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Download className="h-3.5 w-3.5 text-[var(--text-muted)]" strokeWidth={2.2} />
          {exporting ? 'Готовим…' : 'Экспорт'}
        </button>
      </div>
    </div>
  )
}