import { useCallback, useMemo, useRef, useState } from 'react'
import {
  Plus,
  EllipsisVertical,
  Edit2,
  Trash2,
  AlertCircle,
  Loader2,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  X,
  Check,
  Gauge,
  Newspaper,
  Server,
} from 'lucide-react'
import { useSourcesPage } from '../hooks/useSourcesPage'
import { useAuth } from '../hooks/useAuth'
import { useToast } from './ToastProvider'
import Modal from './Modal'
import { formatNumber } from '../utils/format'
import { safeHref } from '../utils/url'

const FILTERS = [
  { value: 'all', label: 'Все' },
  { value: 'active', label: 'Активные' },
  { value: 'inactive', label: 'Неактивные' },
]

const initialsOf = (name) => String(name || '?').trim().charAt(0).toUpperCase()

const formatScore = (score) => {
  const numeric = Number(score)
  if (!Number.isFinite(numeric)) return '—'
  const sign = numeric > 0 ? '+' : numeric < 0 ? '-' : ''
  return `${sign}${Math.abs(numeric).toFixed(2).replace('.', ',')}`
}

const formatLastUpdate = (value) => {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return '—'
  const today = new Date()
  const sameDay =
    date.getDate() === today.getDate() &&
    date.getMonth() === today.getMonth() &&
    date.getFullYear() === today.getFullYear()
  if (sameDay) {
    return `Сегодня, ${date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}`
  }
  return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
}

const statusTone = (score) => {
  const numeric = Number(score)
  if (!Number.isFinite(numeric)) return 'text-[var(--text-muted)]'
  if (numeric > 0) return 'text-[#45D694]'
  if (numeric < 0) return 'text-[#F07A88]'
  return 'text-[#96A3BA]'
}

const StatCard = ({ label, value, valueClassName, subtext, icon, iconBg }) => (
  <article className="rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-5 transition-colors hover:border-[var(--primary-border)]">
    <div className="flex items-center justify-between mb-3">
      <div className="flex items-center gap-2">
        <span className={`flex h-8 w-8 items-center justify-center rounded-lg ${iconBg}`}>
          {icon}
        </span>
        <p className="text-[16px] font-bold tracking-tight text-[var(--text-primary)]">
          {label}
        </p>
      </div>
    </div>

    <p className={`mt-1 text-[34px] font-bold leading-none tracking-tight tabular-nums ${valueClassName}`}>
      {value}
    </p>

    {subtext && <p className="mt-3 text-[13px] leading-5 text-[var(--text-secondary)]">{subtext}</p>}
  </article>
)

const StatusBadge = ({ active }) => (
  <span className="inline-flex items-center gap-1.5 rounded-[4px] px-2 py-0.5 text-[11px] font-mono font-medium">
    <span
      className={active
        ? 'bg-[var(--success-bg)] text-[var(--success)] border border-[var(--success-border)]'
        : 'bg-[var(--neutral-bg)] text-[var(--text-muted)] border border-[var(--border)]'}
    >
      {active ? 'Активно' : 'Приостановлен'}
    </span>
  </span>
)

function ActionMenu({ position, source, onClose, onToggle, onEdit, onDelete }) {
  // Ограничиваем позицию, чтобы меню не уезжало за пределы окна.
  const MENU_WIDTH = 200
  const MENU_HEIGHT = 220
  const viewportW = typeof window !== 'undefined' ? window.innerWidth : 1024
  const viewportH = typeof window !== 'undefined' ? window.innerHeight : 768
  const left = Math.max(8, Math.min(position.x, viewportW - MENU_WIDTH - 8))
  const top = Math.max(8, Math.min(position.y, viewportH - MENU_HEIGHT - 8))
  return (
    <div
      className="fixed z-50 rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] shadow-2xl py-2"
      style={{ left, top }}
    >
          <button
            type="button"
            onClick={(event) => { event.preventDefault(); onToggle(source.id) }}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm transition-colors hover:bg-[var(--bg-card-hover)] hover:text-[var(--text-primary)] text-[var(--text-secondary)]"
          >
            {source.is_active ? 'Приостановить' : 'Активировать'}
          </button>
          <button
            type="button"
            onClick={(event) => { event.preventDefault(); onEdit(source) }}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm transition-colors hover:bg-[var(--bg-card-hover)] hover:text-[var(--text-primary)] text-[var(--text-secondary)]"
          >
            <Edit2 aria-hidden="true" className="h-4 w-4 mr-2" strokeWidth={1.5} />
            Редактировать
          </button>
          <button
            type="button"
            onClick={(event) => { event.preventDefault(); onDelete(source.id) }}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-sm transition-colors hover:bg-[var(--bg-card-hover)] hover:text-[#F07A88] text-[var(--text-secondary)]"
          >
            <Trash2 aria-hidden="true" className="h-4 w-4 mr-2" strokeWidth={1.5} />
            Удалить
          </button>
          <button
            type="button"
            onClick={onClose}
            className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-xs transition-colors hover:bg-[var(--bg-card-hover)] text-[var(--text-muted)]"
          >
            <X aria-hidden="true" className="h-3 w-3" /> Отмена
          </button>
        </div>
      )
  }

function EditDialog({ source, open, onClose, onSave, submitting }) {
  const [form, setForm] = useState({ name: source.name, url: source.url })
  const [errors, setErrors] = useState({})
  const [formError, setFormError] = useState(null)

  const handleSubmit = (event) => {
    event.preventDefault()
    const next = {}
    if (!form.name.trim()) next.name = 'Укажите название источника'
    if (!form.url.trim()) next.url = 'Укажите адрес источника'
    else {
      try {
        new URL(form.url)
      } catch {
        next.url = 'Укажите корректный адрес (https://...)'
      }
    }
    setErrors(next)
    setFormError(null)
    if (Object.keys(next).length > 0) return
    onSave(form.name.trim(), form.url.trim()).catch((err) => {
      setFormError(err.message || 'Не удалось обновить источник')
    })
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Редактировать источник"
      description="Измените название и адрес источника."
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-3 py-2 text-[12px] text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-hover)]"
          >
            Отмена
          </button>
          <button
            type="submit"
            form="edit-source-form"
            disabled={submitting}
            className="rounded-[6px] bg-[var(--mood-accent)] border border-[var(--mood-accent)] px-4 py-2 text-[13px] text-white transition-colors disabled:opacity-50 disabled:pointer-events-none"
          >
            Сохранить
          </button>
        </>
      }
    >
      <form id="edit-source-form" onSubmit={handleSubmit} className="space-y-3">
        <div className="flex flex-col gap-2">
          <label className="text-[12px] text-[var(--text-secondary)]">Название</label>
          <input
            type="text"
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
            className="h-[44px] rounded-[6px] border border-[var(--border)] bg-[var(--bg-primary)] px-3 text-[13px] text-[var(--text-secondary)] focus:outline-none focus:ring-2 focus:ring-[var(--mood-accent)]/40"
          />
          {errors.name && <p className="text-[11px] text-[#F07A88]">{errors.name}</p>}
        </div>
        <div className="flex flex-col gap-2">
          <label className="text-[12px] text-[var(--text-secondary)]">Адрес RSS</label>
          <input
            type="text"
            value={form.url}
            onChange={(event) => setForm({ ...form, url: event.target.value })}
            className="h-[44px] rounded-[6px] border border-[var(--border)] bg-[var(--bg-primary)] px-3 text-[13px] text-[var(--text-secondary)] focus:outline-none focus:ring-2 focus:ring-[var(--mood-accent)]/40 placeholder:text-[var(--text-muted)]"
          />
          {errors.url && <p className="text-[11px] text-[#F07A88]">{errors.url}</p>}
        </div>
        {formError && (
          <div className="rounded-lg border border-[#F07A88]/50 bg-[#311C24]/40 px-3 py-2 text-[11px] text-[#F07A88]">
            {formError}
          </div>
        )}
      </form>
    </Modal>
  )
}

function DeleteDialog({ source, open, onClose, onConfirm, submitting }) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Удалить источник?"
      description={`Статьи источника ${source.name} не будут удалены, но источник больше не будет доступен.`}
      footer={
        <>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg px-3 py-2 text-[12px] text-[var(--text-secondary)] transition-colors hover:bg-[var(--bg-card-hover)]"
          >
            Отмена
          </button>
          <button
            type="button"
            disabled={submitting}
            onClick={onConfirm}
            className="rounded-lg px-3 py-2 text-[12px] text-[#F07A88] transition-colors hover:bg-[#311C24]/40 disabled:opacity-50 disabled:pointer-events-none"
          >
            Удалить
          </button>
        </>
      }
    />
  )
}

const Sources = () => {
  const { user } = useAuth()
  const toast = useToast()
  const isAdmin = user?.role === 'admin'
  const {
    sources,
    summary,
    total,
    page,
    pageSize,
    totalPages,
    loading,
    error,
    warning,
    actionError,
    search,
    setSearch,
    setActiveOnly,
    setPage,
    refresh,
    createSource,
    toggleSource,
    updateSource,
    deleteSource,
  } = useSourcesPage()

  const [filterMode, setFilterMode] = useState('active')
  const [menu, setMenu] = useState(null) // { x, y, source }
  const [editTarget, setEditTarget] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)
  const [addForm, setAddForm] = useState({ name: '', url: '' })
  const [addErrors, setAddErrors] = useState({})
  const [addFormError, setAddFormError] = useState(null)
  const [addSubmitting, setAddSubmitting] = useState(false)
  const [editSubmitting, setEditSubmitting] = useState(false)
  const [deleteSubmitting, setDeleteSubmitting] = useState(false)
  const nameInputRef = useRef(null)

  const filteredSources = useMemo(() => {
    let list = sources
    if (filterMode === 'active') {
      list = list.filter((source) => source.is_active)
    } else if (filterMode === 'inactive') {
      list = list.filter((source) => !source.is_active)
    }
    return list
  }, [sources, filterMode])

  const from = total > 0 ? (page - 1) * pageSize + 1 : 0
  const to = Math.min(page * pageSize, total)

  const handleFilterChange = useCallback((value) => {
    setFilterMode(value)
    setActiveOnly(value === 'active')
  }, [setActiveOnly])

  const handleToggle = useCallback((id) => {
    setMenu(null)
    const source = sources.find((item) => item.id === id)
    toggleSource(id)
      .then(() => {
        const willActivate = !source?.is_active
        toast.push(willActivate ? 'Источник активирован' : 'Источник приостановлен', 'success')
      })
      .catch(() => {})
  }, [sources, toggleSource, toast])

  const handleEdit = (source) => {
    setMenu(null)
    setEditTarget(source)
  }

  const handleRequestDelete = (id) => {
    setMenu(null)
    setDeleteTarget(sources.find((s) => s.id === id) || null)
  }

  const handleDeleteConfirm = () => {
    if (!deleteTarget) return
    setDeleteSubmitting(true)
    deleteSource(deleteTarget.id)
      .then(() => {
        toast.push('Источник удалён', 'success')
        setDeleteTarget(null)
      })
      .catch((err) => {
        toast.push(err?.message || 'Не удалось удалить источник', 'error')
      })
      .finally(() => setDeleteSubmitting(false))
  }

  const handleAddSubmit = useCallback(
    (event) => {
      event.preventDefault()
      const next = {}
      if (!addForm.name.trim()) next.name = 'Укажите название источника'
      if (!addForm.url.trim()) next.url = 'Укажите адрес источника'
      else {
        try {
          new URL(addForm.url)
        } catch {
          next.url = 'Укажите корректный адрес (https://...)'
        }
      }
      setAddErrors(next)
      setAddFormError(null)
      if (Object.keys(next).length > 0) return
      setAddSubmitting(true)
      createSource({ name: addForm.name.trim(), url: addForm.url.trim() })
        .then(() => {
          setAddForm({ name: '', url: '' })
          setAddErrors({})
          nameInputRef.current?.focus()
          toast.push('Источник добавлен', 'success')
        })
        .catch((err) => {
          setAddFormError(err.message || 'Не удалось добавить источник')
        })
        .finally(() => setAddSubmitting(false))
    },
    [addForm, createSource, toast],
  )

  const handleEditSave = useCallback(
    (name, url) => {
      setEditSubmitting(true)
      updateSource(editTarget.id, { name, url })
        .then(() => {
          setEditTarget(null)
          toast.push('Источник обновлён', 'success')
        })
        .catch((err) => {
          toast.push(err?.message || 'Не удалось обновить источник', 'error')
        })
        .finally(() => setEditSubmitting(false))
    },
    [editTarget, updateSource, toast],
  )

  const isInactiveMode = filterMode === 'inactive'
  const inactiveTotal = filteredSources.length

  const rows = useMemo(() => {
    let list = filteredSources
    if (!isInactiveMode) {
      const start = (page - 1) * pageSize
      list = list.slice(start, start + pageSize)
    }
    return list
  }, [filteredSources, isInactiveMode, page, pageSize])

  const clearMenu = () => setMenu(null)

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page heading */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div className="flex flex-col gap-1.5">
          <h1 className="text-[30px] font-bold leading-[1.15] tracking-tight text-[var(--text-primary)] sm:text-[36px]">
            Источники
          </h1>
          <p className="text-[13px] text-[var(--text-secondary)]">
            Подключайте и настраивайте источники для анализа настроения новостей.
          </p>
        </div>
        {isAdmin ? (
          <button
            type="button"
            onClick={() => {
              document
                .getElementById('add-source-panel')
                ?.scrollIntoView({ behavior: 'smooth', block: 'start' })
              setTimeout(() => nameInputRef.current?.focus(), 300)
            }}
            className="shrink-0 inline-flex h-[44px] items-center justify-center gap-2 rounded-[6px] bg-[var(--mood-accent)] border border-[var(--mood-accent)] px-4 text-[13px] text-white transition-colors hover:bg-[#6a4fd9] focus:outline-none focus:ring-2 focus:ring-[var(--mood-accent)]/40"
          >
            <Plus aria-hidden="true" className="h-[15px] w-[15px]" />
            Добавить источник
          </button>
        ) : null}
      </div>

      {warning && (
        <p className="text-[11px] leading-[16px] text-[var(--text-muted)]">{warning}</p>
      )}

      {/* Source statistics */}
      <div className="grid gap-4 grid-cols-1 md:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Все источники"
          value={formatNumber(summary.total_sources)}
          valueClassName="text-[var(--brand-bright)]"
          icon={<Server className="h-4 w-4 text-[var(--primary)]" strokeWidth={2.2} />}
          iconBg="bg-[var(--primary)]/15"
        />
        <StatCard
          label="Активных"
          value={formatNumber(summary.active_sources)}
          valueClassName="text-[var(--positive)]"
          icon={<Check className="h-4 w-4 text-[var(--mood-positive)]" strokeWidth={2.2} />}
          iconBg="bg-[var(--mood-positive)]/10"
        />
        <StatCard
          label="Статей"
          value={formatNumber(summary.total_articles)}
          valueClassName="text-[var(--negative)]"
          subtext="за выбранный период"
          icon={<Newspaper className="h-4 w-4 text-[var(--primary)]" strokeWidth={2.2} />}
          iconBg="bg-[var(--primary)]/15"
        />
        <StatCard
          label="Средний тон"
          value={formatScore(summary.avg_score)}
          valueClassName="text-[var(--text-primary)]"
          subtext="от −1 до 1"
          icon={<Gauge className="h-4 w-4 text-[var(--primary)]" strokeWidth={2.2} />}
          iconBg="bg-[var(--primary)]/15"
        />
      </div>

      {/* Source management */}
      <section
        id="sources-management"
        className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] p-[22px] relative"
      >
        {actionError && (
          <div className="mb-3 rounded-lg border border-[#F07A88]/50 bg-[#311C24]/40 px-3 py-2 text-[11px] text-[#F07A88]">
            {actionError}
          </div>
        )}

        {/* Toolbar */}
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-3">
          <div className="flex items-center gap-2 flex-wrap">
            {FILTERS.map((filter) => {
              const selected = filterMode === filter.value
              return (
                <button
                  key={filter.value}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => handleFilterChange(filter.value)}
                  className={`inline-flex items-center rounded-[6px] px-3 py-2 text-[12px] transition-colors hover:bg-[var(--bg-card-hover)] ${
                    selected
                      ? 'bg-[#241B43] text-[#B4A0FF] font-medium'
                      : 'bg-[var(--mood-surface-3)] border border-[var(--border)] text-[var(--text-secondary)]'
                  }`}
                >
                  {filter.label}
                </button>
              )
            })}
          </div>
        </div>

        {/* Table (desktop) */}
        <div className="mt-4 hidden overflow-x-auto md:block">
          <table className="w-full min-w-[760px] table-fixed border-collapse text-left">
            <thead>
              <tr className="border-b border-[var(--border)]">
                <th className="h-[38px] px-2 pb-2 font-mono text-[13px] text-[var(--text-muted)]">
                  Источник
                </th>
                <th className="h-[38px] px-2 pb-2 font-mono text-[13px] text-[var(--text-muted)]">
                  Сайт
                </th>
                <th className="h-[38px] px-2 pb-2 font-mono text-[13px] text-[var(--text-muted)]">
                  Статус
                </th>
                <th className="h-[38px] whitespace-nowrap px-2 pb-2 text-center font-mono text-[13px] text-[var(--text-muted)]">
                  Статей
                </th>
                <th className="h-[38px] whitespace-nowrap px-2 pb-2 text-center font-mono text-[13px] text-[var(--text-muted)]">
                  Тон
                </th>
                <th className="h-[38px] whitespace-nowrap px-2 pb-2 text-center font-mono text-[13px] text-[var(--text-muted)]">
                  Обновлён
                </th>
                {isAdmin ? (
                  <th className="h-[38px] whitespace-nowrap px-2 pb-2 text-center font-mono text-[13px] text-[var(--text-muted)]">
                    Действие
                  </th>
                ) : null}
              </tr>
            </thead>
            <tbody>
              {rows.length === 0 ? (
                <tr>
                  <td colSpan={isAdmin ? 7 : 6} className="h-[220px] px-2 text-center">
                    {filterMode !== 'active' ? (
                      <>
                        <p className="text-[var(--text-muted)]">По заданным фильтрам источники не найдены</p>
                        <button
                          type="button"
                          onClick={() => {
                            setFilterMode('all')
                            setActiveOnly(false)
                          }}
                          className="mt-3 inline-flex items-center gap-1 rounded-lg border border-[var(--border)] bg-[var(--mood-surface-3)] px-3 py-1.5 text-xs text-[var(--text-secondary)] transition-colors hover:text-[var(--text-primary)]"
                        >
                          Сбросить фильтры
                        </button>
                      </>
                    ) : (
                      <p className="text-[var(--text-muted)]">Источники не найдены</p>
                    )}
                  </td>
                </tr>
              ) : (
                rows.map((source) => (
                  <tr key={source.id} className="hover:bg-[var(--bg-card-hover)] transition-colors">
                    <td className="h-[61px] px-2">
                      <div className="flex items-center gap-3">
                        <div className="flex h-[32px] w-[32px] shrink-0 items-center justify-center rounded-[6px] border border-[var(--border)] bg-[var(--mood-surface-3)]">
                          <span className="text-[17px] font-bold text-[var(--text-primary)]">
                            {initialsOf(source.name)}
                          </span>
                        </div>
                        <div className="flex flex-col gap-0.5">
                          <p className="text-[15px] font-medium leading-[18px] text-[var(--text-primary)]">
                            {source.name}
                          </p>
                          <p className="text-[12px] text-[var(--text-muted)]">
                            {source.country || source.language.toUpperCase()}
                          </p>
                        </div>
                      </div>
                    </td>
                    <td className="h-[61px] px-2">
                      <p className="max-w-[200px] truncate text-[14px] leading-[16px] text-[var(--text-secondary)]">
                        {source.url}
                      </p>
                      {safeHref(source.rss_url) ? (
                        <a
                          href={safeHref(source.rss_url)}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="mt-1 inline-flex items-center gap-1 text-[13px] text-[#7956FF] hover:underline"
                        >
                          <ExternalLink aria-hidden="true" className="h-3 w-3" strokeWidth={1.5} />
                          RSS
                        </a>
                      ) : null}
                    </td>
                    <td className="h-[61px] px-2">
                      <StatusBadge active={source.is_active} />
                    </td>
                    <td className="h-[61px] whitespace-nowrap px-2 text-center font-mono text-[16px] tabular-nums text-[var(--text-primary)]">
                      {formatNumber(source.articles_count)}
                    </td>
                    <td className="h-[61px] whitespace-nowrap px-2 text-center font-mono text-[15px] tabular-nums">
                      <span className={`font-medium ${statusTone(source.avg_score)}`}>
                        {formatScore(source.avg_score)}
                      </span>
                    </td>
                    <td className="h-[61px] whitespace-nowrap px-2 text-center text-[14px] text-[var(--text-muted)]">
                      {formatLastUpdate(source.last_article_at)}
                    </td>
                    {isAdmin ? (
                      <td className="h-[61px] px-2 text-center">
                        <div className="relative inline-block">
                          <button
                            type="button"
                            aria-label="Действия над источником"
                            onClick={(event) => {
                              event.stopPropagation()
                              const rect = event.currentTarget.getBoundingClientRect()
                              setMenu({ x: rect.left, y: rect.top - 8, source })
                            }}
                            className="h-[17px] w-[17px] shrink-0 rounded p-1 text-[var(--text-muted)] transition-colors hover:bg-[var(--bg-card-hover)] hover:text-[var(--text-primary)]"
                          >
                            <EllipsisVertical aria-hidden="true" className="h-[17px] w-[17px]" strokeWidth={1.5} />
                          </button>
                        </div>
                      </td>
                    ) : null}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Cards (mobile) */}
        <div className="mt-4 space-y-3 md:hidden">
          {rows.length === 0 ? (
            <p className="py-8 text-center text-[var(--text-muted)]">Источники не найдены</p>
          ) : (
            rows.map((source) => (
              <div
                key={source.id}
                className="rounded-xl border border-[var(--border)] bg-[var(--bg-primary)] p-4"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-[32px] w-[32px] shrink-0 items-center justify-center rounded-[6px] border border-[var(--border)] bg-[var(--mood-surface-3)]">
                      <span className="font-bold text-[17px] text-[var(--text-primary)]">
                        {initialsOf(source.name)}
                      </span>
                    </div>
                    <div className="min-w-0">
                      <p className="truncate text-[13px] font-medium text-[var(--text-primary)]">{source.name}</p>
                      <p className="text-[10px] text-[var(--text-muted)]">
                        {source.country || source.language.toUpperCase()}
                      </p>
                    </div>
                  </div>
                  <StatusBadge active={source.is_active} />
                </div>

                <p className="mt-3 truncate text-[11px] text-[var(--text-secondary)]">{source.url}</p>

                <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                  <div>
                    <p className="text-[10px] text-[var(--text-muted)]">Статей</p>
                    <p className="font-mono text-[13px] text-[var(--text-primary)]">
                      {formatNumber(source.articles_count)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[var(--text-muted)]">Тон</p>
                    <p className={`font-mono text-[12px] ${statusTone(source.avg_score)}`}>
                      {formatScore(source.avg_score)}
                    </p>
                  </div>
                  <div>
                    <p className="text-[10px] text-[var(--text-muted)]">Обновлён</p>
                    <p className="text-[10px] text-[var(--text-secondary)]">
                      {formatLastUpdate(source.last_article_at)}
                    </p>
                  </div>
                </div>

                {isAdmin ? (
                  <div className="mt-3 flex items-center justify-end gap-2 border-t border-[var(--border-subtle)] pt-3">
                    <button
                      type="button"
                      onClick={() => handleToggle(source.id)}
                      className="rounded-lg border border-[var(--border)] px-3 py-1.5 text-[11px] text-[var(--text-secondary)]"
                    >
                      {source.is_active ? 'Приостановить' : 'Активировать'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditTarget(source)}
                      className="rounded-lg border border-[var(--border)] px-3 py-1.5 text-[11px] text-[var(--text-secondary)]"
                    >
                      Редактировать
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(source)}
                      className="rounded-lg border border-[#F07A88]/40 px-3 py-1.5 text-[11px] text-[#F07A88]"
                    >
                      Удалить
                    </button>
                  </div>
                ) : null}
              </div>
            ))
          )}
        </div>

        {/* Footer */}
        <div className="mt-4 flex flex-col lg:flex-row lg:items-center lg:justify-between gap-2">
          <div className="text-[10px] text-[var(--text-muted)]">
            {isInactiveMode
              ? `Показано ${inactiveTotal} из ${total} (страница 1)`
              : total > 0
                ? `Показано ${from}–${to} из ${total}`
                : 'Показано 0 из 0'}{' '}
            источников
          </div>
          {!isInactiveMode && totalPages > 1 && (
            <div className="flex items-center gap-1">
              <button
                type="button"
                disabled={page === 1}
                onClick={() => setPage(page - 1)}
                className="rounded-lg px-2.5 py-1.5 text-[10px] font-mono transition-colors disabled:opacity-50 disabled:pointer-events-none ${
                  page === 1
                    ? 'text-[var(--text-muted)] border border-transparent'
                    : 'border border-[var(--border)] bg-[var(--mood-surface-3)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                }"
              >
                <ChevronLeft aria-hidden="true" className="h-3 w-3" strokeWidth={1.5} />
              </button>
              <button
                type="button"
                disabled
                aria-current="page"
                className="rounded-lg px-2.5 py-1.5 text-[10px] font-mono tabular-nums text-[var(--text-secondary)] border border-[var(--border)] bg-[var(--mood-surface-3)]"
              >
                {page}
              </button>
              <button
                type="button"
                disabled={page === totalPages}
                onClick={() => setPage(page + 1)}
                className="rounded-lg px-2.5 py-1.5 text-[10px] font-mono transition-colors disabled:opacity-50 disabled:pointer-events-none ${
                  page === totalPages
                    ? 'text-[var(--text-muted)] border border-transparent'
                    : 'border border-[var(--border)] bg-[var(--mood-surface-3)] text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                }"
              >
                <ChevronRight aria-hidden="true" className="h-3 w-3" strokeWidth={1.5} />
              </button>
            </div>
          )}
        </div>
      </section>

      {/* Add source panel */}
      {isAdmin ? (
        <section id="add-source-panel" className="rounded-[10px] border border-[var(--border)] bg-[var(--bg-card)] p-[22px]">
        <div className="flex items-center gap-3 mb-1">
          <h2 className="text-[15px] font-normal text-[var(--text-primary)]">Добавить источник</h2>
          <p className="text-[11px] font-mono text-[var(--text-muted)]">
            Новый источник появится в списке после сохранения.
          </p>
        </div>
        <form onSubmit={handleAddSubmit} className="flex flex-col sm:flex-row sm:items-end gap-4">
          <div className="flex flex-col gap-2 w-full sm:w-[280px]">
            <label className="text-[12px] text-[var(--text-secondary)]">Название</label>
            <input
              ref={nameInputRef}
              type="text"
              value={addForm.name}
              onChange={(event) => setAddForm({ ...addForm, name: event.target.value })}
              placeholder="Например, РИА Новости"
              className={`h-[44px] rounded-[6px] border border-[var(--border)] bg-[var(--bg-primary)] px-3 text-[13px] text-[var(--text-secondary)] focus:outline-none focus:ring-2 focus:ring-[var(--mood-accent)]/40 transition-colors ${
                addErrors.name ? 'border-[#F07A88]' : ''
              } placeholder:text-[var(--text-muted)]`}
            />
            {addErrors.name && <p className="text-[11px] text-[#F07A88] leading-[16px]">{addErrors.name}</p>}
          </div>
          <div className="flex flex-col gap-2 flex-1 min-w-0">
            <label className="text-[12px] text-[var(--text-secondary)]">Адрес RSS</label>
            <input
              type="text"
              value={addForm.url}
              onChange={(event) => setAddForm({ ...addForm, url: event.target.value })}
              placeholder="https://example.com/feed.rss"
              className={`h-[44px] rounded-[6px] border border-[var(--border)] bg-[var(--bg-primary)] px-3 text-[13px] text-[var(--text-secondary)] focus:outline-none focus:ring-2 focus:ring-[var(--mood-accent)]/40 transition-colors ${
                addErrors.url ? 'border-[#F07A88]' : ''
              } placeholder:text-[var(--text-muted)]`}
            />
            {addErrors.url && <p className="text-[11px] text-[#F07A88] leading-[16px]">{addErrors.url}</p>}
          </div>
          <button
            type="submit"
            disabled={addSubmitting}
            className="inline-flex shrink-0 items-center justify-center gap-1.5 h-[44px] rounded-[6px] bg-[var(--mood-accent)] border border-[var(--mood-accent)] px-4 text-[13px] text-white transition-colors disabled:opacity-50 disabled:pointer-events-none hover:bg-[#6a4fd9] focus:outline-none focus:ring-2 focus:ring-[var(--mood-accent)]/40"
          >
            <Plus aria-hidden="true" className="h-[15px] w-[15px]" />
            Добавить
          </button>
        </form>
        {addFormError && (
          <div className="mt-3 rounded-lg border border-[#F07A88]/50 bg-[#311C24]/40 px-3 py-2 text-[11px] text-[#F07A88]">
            {addFormError}
          </div>
        )}
        <p className="mt-3 text-[11px] text-[var(--text-muted)]">
          Поддерживаются сайты и RSS-каналы. По добавленным источникам собирается статистика тона и объёма публикаций.
        </p>
        </section>
      ) : null}

      {menu && <ActionMenu position={menu} source={menu.source} onClose={clearMenu} onToggle={handleToggle} onEdit={handleEdit} onDelete={handleRequestDelete} />}
      {editTarget && (
        <EditDialog
          source={editTarget}
          open={Boolean(editTarget)}
          onClose={() => setEditTarget(null)}
          onSave={handleEditSave}
          submitting={editSubmitting}
        />
      )}
      {deleteTarget && (
        <DeleteDialog
          source={deleteTarget}
          open={Boolean(deleteTarget)}
          onClose={() => setDeleteTarget(null)}
          onConfirm={handleDeleteConfirm}
          submitting={deleteSubmitting}
        />
      )}
    </div>
  )
}

export default Sources
