import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth.jsx'
import { useTheme } from '../hooks/useTheme.jsx'
import api from '../hooks/api'
import { useToast } from './ToastProvider'
import Modal from './Modal'
import {
  Check,
  ChevronDown,
  Download,
  KeyRound,
  Languages,
  Lock,
  LogOut,
  Moon,
  Palette,
  Plus,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  Sun,
  Trash2,
} from 'lucide-react'

const BRAND = '#7956FF'
const BRAND_SOFT = '#B4A0FF'

const TABS = [
  { id: 'profile', label: 'Профиль' },
  { id: 'sources', label: 'Источники' },
  { id: 'appearance', label: 'Внешний вид' },
  { id: 'security', label: 'Безопасность' },
]

const readPref = (key, fallback) => {
  try {
    const stored = localStorage.getItem(key)
    return stored === null ? fallback : JSON.parse(stored)
  } catch {
    return fallback
  }
}

const writePref = (key, value) => {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    /* ignore */
  }
}

const initialsOf = (name = '') =>
  name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('') || 'AK'

const formatDate = (value) => {
  if (!value) return null
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return null
  return date.toLocaleDateString('ru-RU', { day: 'numeric', month: 'long', year: 'numeric' })
}

/* ------------------------------------------------------------------ */
/* Primitives                                                          */
/* ------------------------------------------------------------------ */

function SectionCard({ number, title, id, children, className = '' }) {
  return (
    <section
      id={id}
      className={`flex flex-col rounded-2xl border border-[var(--border)] bg-[var(--bg-card)] p-6 ${className}`}
    >
      <div className="mb-6 flex items-baseline gap-2.5">
        <span className="text-[15px] font-normal leading-none text-[var(--text-primary)]">{number}</span>
        <h2 className="text-[15px] font-semibold leading-none text-[var(--text-primary)]">{title}</h2>
      </div>
      {children}
    </section>
  )
}

function Toggle({ checked, onChange, label, description, id }) {
  return (
    <div className="flex items-start justify-between gap-4 py-3">
      <div className="min-w-0">
        <label htmlFor={id} className="block cursor-pointer text-[13px] font-medium text-[var(--text-primary)]">
          {label}
        </label>
        {description ? (
          <p className="mt-1 text-xs leading-5 text-[var(--text-muted)]">{description}</p>
        ) : null}
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        aria-label={label}
        onClick={() => onChange(!checked)}
        className={`relative mt-0.5 h-[19px] w-[33px] shrink-0 rounded-full transition-colors ${
          checked ? 'bg-[var(--brand-bright)]' : 'bg-[var(--bg-card-active)]'
        }`}
      >
        <span
          className={`absolute top-[2px] h-[15px] w-[15px] rounded-full transition-all ${
            checked ? 'left-[16px] bg-white' : 'left-[2px] bg-[var(--text-muted)]'
          }`}
        />
      </button>
    </div>
  )
}

function Select({ value, onChange, options, id, className = '' }) {
  return (
    <div className={`relative ${className}`}>
      <select
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="w-full appearance-none rounded-xl border border-[var(--border)] bg-[var(--input-bg)] py-2.5 pl-3.5 pr-9 text-sm text-[var(--text-primary)] outline-none transition-colors focus:border-[var(--primary-border)]"
      >
        {options.map((option) => (
          <option key={option.value ?? option} value={option.value ?? option}>
            {option.label ?? option}
          </option>
        ))}
      </select>
      <ChevronDown aria-hidden="true"
        className="pointer-events-none absolute right-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--text-muted)]"
        strokeWidth={2}
      />
    </div>
  )
}

function LabeledField({ label, children, hint }) {
  return (
    <div className="min-w-0">
      <p className="mb-2 text-[13px] font-medium text-[var(--text-secondary)]">{label}</p>
      {children}
      {hint ? <p className="mt-2 text-xs text-[var(--text-muted)]">{hint}</p> : null}
    </div>
  )
}

function PrimaryButton({ children, className = '', ...props }) {
  return (
    <button
      type="button"
      {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-5 py-2.5 text-sm font-semibold text-white transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 ${className}`}
      style={{ backgroundColor: BRAND }}
    >
      {children}
    </button>
  )
}

function GhostButton({ children, className = '', ...props }) {
  return (
    <button
      type="button"
      {...props}
      className={`inline-flex items-center justify-center gap-2 rounded-xl border border-[var(--border)] bg-[var(--bg-card)] px-4 py-2.5 text-sm font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--primary-border)] hover:text-[var(--text-primary)] disabled:cursor-not-allowed disabled:opacity-50 ${className}`}
    >
      {children}
    </button>
  )
}

function Badge({ children, tone = 'neutral' }) {
  const tones = {
    neutral: 'border-[var(--border)] text-[var(--text-secondary)]',
    success: 'border-[var(--positive)]/40 text-[var(--positive)]',
    brand: 'border-[var(--primary-border)] text-[var(--brand-bright)]',
  }
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${tones[tone]}`}
    >
      {children}
    </span>
  )
}

/* ------------------------------------------------------------------ */
/* Page                                                                */
/* ------------------------------------------------------------------ */

export default function Settings() {
  const navigate = useNavigate()
  const {
    user,
    logout,
    updateProfile: saveProfileRequest,
    updateAvatar: uploadAvatarRequest,
    changePassword: requestPasswordChange,
  } = useAuth()
  const { theme, setTheme } = useTheme()
  const toast = useToast()

  const [profile, setProfile] = useState({ name: '', email: '', avatarUrl: null })
  const [profileState, setProfileState] = useState('idle')
  const [profileError, setProfileError] = useState('')
  const [dataError, setDataError] = useState('')
  const fileInputRef = useRef(null)

  const [sources, setSources] = useState([])
  const [sourcesSummary, setSourcesSummary] = useState(null)

  const [activeTab, setActiveTab] = useState('profile')
  const [hideDuplicates, setHideDuplicates] = useState(() => readPref('mn.hideDuplicates', false))
  const [reduceMotion, setReduceMotion] = useState(() => readPref('mn.reduceMotion', false))
  const [density, setDensity] = useState(() => readPref('mn.density', 'Комфортная'))
  const [publicationLanguage, setPublicationLanguage] = useState(() => readPref('mn.publicationLanguage', 'Только русский'))
  const [startTopic, setStartTopic] = useState(() => readPref('mn.startTopic', 'Все новости'))
  const [preferredSources, setPreferredSources] = useState(() => readPref('mn.preferredSources', []))
  const [twoFactor, setTwoFactor] = useState(() => readPref('mn.twoFactor', false))
  const [passwordOpen, setPasswordOpen] = useState(false)
  const [exportLoading, setExportLoading] = useState(false)
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false)
  const [previousTheme, setPreviousTheme] = useState(theme)

  /* ----------------------------- data ----------------------------- */

  useEffect(() => {
    let active = true
    api
      .get('/profile')
      .then((response) => {
        if (!active) return
        const data = response.data || {}
        setProfile({
          name: data.name || '',
          email: data.email || '',
          avatarUrl: data.avatarUrl || null,
        })
        setDataError('')
      })
      .catch((error) => {
        if (!active) return
        if (error?.response?.status === 401) return
        setDataError(error?.response?.data?.detail || 'Не удалось загрузить профиль')
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    api
      .get('/sources/summary')
      .then((response) => {
        if (!active) return
        setSourcesSummary(response.data)
      })
      .catch((error) => {
        if (!active) return
        if (error?.response?.status === 401) return
        setDataError((prev) => prev || 'Не удалось загрузить сводку по источникам')
      })
    api
      .get('/sources', { params: { page: 1, page_size: 12 } })
      .then((response) => {
        if (!active) return
        const items = response.data?.items || response.data?.sources || []
        setSources(items)
      })
      .catch((error) => {
        if (!active) return
        if (error?.response?.status === 401) return
        setDataError((prev) => prev || 'Не удалось загрузить источники')
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    if (user) {
      setProfile((prev) => ({
        ...prev,
        name: prev.name || user.name || '',
        email: prev.email || user.email || '',
        avatarUrl: prev.avatarUrl || user.avatarUrl || user.avatar_url || null,
      }))
    }
  }, [user])

  useEffect(() => {
    if (previousTheme !== theme) {
      const themeLabels = { dark: 'тёмную', light: 'светлую', system: 'системную' }
      toast.push(`Тема изменена на ${themeLabels[theme] ?? theme}`, 'info')
    }
    setPreviousTheme(theme)
  }, [theme, previousTheme, toast])

  const handle2FAToggle = async (value) => {
    setTwoFactor(value)
    writePref('mn.twoFactor', value)
    try {
      await api.post('/profile/2fa/toggle', null, { params: { enabled: value } })
    } catch (err) {
      console.error('2FA toggle failed:', err)
    }
  }

  const handleExportData = async () => {
    setExportLoading(true)
    try {
      const response = await api.get('/profile/export')
      const blob = new Blob([JSON.stringify(response.data, null, 2)], { type: 'application/json' })
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = `moodnews_export_${new Date().toISOString().split('T')[0]}.json`
      document.body.appendChild(a)
      a.click()
      document.body.removeChild(a)
      URL.revokeObjectURL(url)
      toast.push('Данные экспортированы', 'success')
    } catch (err) {
      toast.push('Не удалось экспортировать данные', 'error')
    } finally {
      setExportLoading(false)
    }
  }

  const handleDeleteAccount = async () => {
    try {
      await api.delete('/profile/account')
      toast.push('Аккаунт деактивирован', 'info')
      logout()
    } catch (err) {
      toast.push(err?.response?.data?.detail || 'Не удалось удалить аккаунт', 'error')
    }
  }

  const persist = useCallback((key, value, setter) => {
    setter(value)
    writePref(key, value)
  }, [])

  const splitName = useMemo(() => {
    const parts = (profile.name || '').trim().split(/\s+/)
    return { first: parts[0] || '', last: parts.slice(1).join(' ') }
  }, [profile.name])

  const handleProfileChange = (field, value) => {
    setProfile((prev) => ({ ...prev, [field]: value }))
  }

  const saveProfile = async () => {
    setProfileState('saving')
    setProfileError('')
    try {
      const data = await saveProfileRequest({
        name: profile.name.trim(),
        email: profile.email.trim(),
      })
      if (data) {
        setProfile((prev) => ({
          ...prev,
          name: data.name ?? prev.name,
          email: data.email ?? prev.email,
          avatarUrl: data.avatarUrl ?? prev.avatarUrl,
        }))
      }
      setProfileState('saved')
      toast.push('Профиль сохранён', 'success')
      setTimeout(() => setProfileState('idle'), 2000)
    } catch (error) {
      setProfileError(
        error?.response?.data?.detail || 'Не удалось сохранить профиль. Проверьте данные и попробуйте ещё раз.'
      )
      setProfileState('error')
    }
  }

  const uploadAvatar = async (file) => {
    if (!file) return
    const formData = new FormData()
    formData.append('file', file)
    try {
      const data = await uploadAvatarRequest(formData)
      if (data?.avatarUrl) {
        setProfile((prev) => ({ ...prev, avatarUrl: data.avatarUrl }))
        toast.push('Аватар обновлён', 'success')
      }
    } catch (error) {
      const message = error?.response?.data?.detail || 'Не удалось загрузить изображение. Формат: JPG или PNG, до 2 МБ.'
      setProfileError(message)
      toast.push(message, 'error')
    }
  }

  const activeSources = sources.filter((source) => source.is_active)
  const totalSources = sourcesSummary?.total_sources ?? sources.length
  const visibleSources = activeSources.slice(0, 4)

  const scrollToSection = (id) => {
    setActiveTab(id)
    const node = document.getElementById(id)
    if (node) node.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const avatarSrc = profile.avatarUrl
    ? profile.avatarUrl.startsWith('http')
      ? profile.avatarUrl
      : `/uploads/avatars/${profile.avatarUrl.split('/').pop()}`
    : null

  return (
    <div className="space-y-6">
      {/* Title row */}
      <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[30px] font-bold leading-[1.15] tracking-tight text-[var(--text-primary)] sm:text-[36px]">
            Пространство под Вас
          </h1>
          <p className="mt-1.5 text-sm text-[var(--text-muted)]">
            Профиль, предпочтения источников, внешний вид и безопасность.
          </p>
        </div>
        <PrimaryButton onClick={saveProfile} disabled={profileState === 'saving'}>
          {profileState === 'saving' ? (
            <RefreshCw aria-hidden="true" className="h-4 w-4 animate-spin" strokeWidth={2.2} />
          ) : (
            <Check aria-hidden="true" className="h-4 w-4" strokeWidth={2.4} />
          )}
          Сохранить изменения
        </PrimaryButton>
      </div>

      {dataError ? (
        <div className="flex items-start gap-2 rounded-xl border border-[var(--danger-border)] bg-[var(--danger-bg)] px-4 py-3 text-xs text-[var(--danger)]">
          <span className="min-w-0 flex-1">{dataError}</span>
          <button
            type="button"
            onClick={() => window.location.reload()}
            className="shrink-0 font-semibold underline"
          >
            Повторить
          </button>
        </div>
      ) : null}

      {/* Cards */}
      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
        {/* 01 — Профиль */}
        <SectionCard number="01" title="Личный профиль" id="profile">
          <div className="flex flex-wrap items-center gap-6">
            <div className="flex h-[72px] w-[72px] shrink-0 items-center justify-center overflow-hidden rounded-full bg-[var(--bg-card-active)] text-xl font-semibold text-[var(--text-secondary)]">
              {avatarSrc ? (
                <img src={avatarSrc} alt="Аватар" className="h-full w-full object-cover" />
              ) : (
                initialsOf(profile.name)
              )}
            </div>
            <div className="min-w-0">
              <input
                ref={fileInputRef}
                type="file"
                accept="image/png,image/jpeg"
                className="hidden"
                onChange={(event) => uploadAvatar(event.target.files?.[0])}
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-2 rounded-xl border border-[var(--primary-border)] px-4 py-2.5 text-sm font-medium text-[var(--text-primary)] transition-colors hover:bg-[var(--bg-card-hover)]"
              >
                <Plus aria-hidden="true" className="h-4 w-4 text-[var(--brand-bright)]" strokeWidth={2.4} />
                Загрузить фото
              </button>
              <p className="mt-2.5 text-xs text-[var(--text-muted)]">
                JPG, PNG - до 2 МБ - от 200 × 200 px
              </p>
            </div>
          </div>

          <div className="mt-7 grid grid-cols-1 gap-6 sm:grid-cols-2">
            <LabeledField label="Имя">
              <input
                value={splitName.first}
                onChange={(event) =>
                  handleProfileChange('name', `${event.target.value} ${splitName.last}`.trim())
                }
                className="w-full border-b border-[var(--border)] bg-transparent pb-2 text-sm text-[var(--text-primary)] outline-none transition-colors focus:border-[var(--brand-bright)]"
                placeholder="Имя"
              />
            </LabeledField>
            <LabeledField label="Фамилия">
              <input
                value={splitName.last}
                onChange={(event) =>
                  handleProfileChange('name', `${splitName.first} ${event.target.value}`.trim())
                }
                className="w-full border-b border-[var(--border)] bg-transparent pb-2 text-sm text-[var(--text-primary)] outline-none transition-colors focus:border-[var(--brand-bright)]"
                placeholder="Фамилия"
              />
            </LabeledField>
            <LabeledField label="Email">
              <input
                type="email"
                value={profile.email}
                onChange={(event) => handleProfileChange('email', event.target.value)}
                className="w-full border-b border-[var(--border)] bg-transparent pb-2 text-sm text-[var(--text-primary)] outline-none transition-colors focus:border-[var(--brand-bright)]"
                placeholder="name@example.com"
              />
            </LabeledField>
            <div className="flex items-end pb-2">
              {profile.email ? (
                <Badge tone="success">
                  <Check aria-hidden="true" className="h-3 w-3" strokeWidth={3} />
                  Адрес подтверждён
                </Badge>
              ) : null}
            </div>
          </div>

          {profileError ? (
            <p className="mt-4 rounded-xl border border-[var(--negative)]/30 bg-[var(--negative)]/10 px-3.5 py-2.5 text-xs text-[var(--negative)]">
              {profileError}
            </p>
          ) : null}

        </SectionCard>

        {/* 02 — Источники */}
        <SectionCard number="02" title="Предпочтения источников" id="sources">
          <p className="text-[13px] leading-5 text-[var(--text-secondary)]">
            Приоритетные издания будут выше в вашей ленте. На расчёт общей статистики это не влияет.
          </p>

          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
            {visibleSources.length === 0 ? (
              <p className="text-xs text-[var(--text-muted)]">Источники появятся после синхронизации ленты.</p>
            ) : (
              visibleSources.map((source) => {
                const isPreferred = preferredSources.includes(source.id)
                return (
                  <div
                    key={source.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-[var(--border)] bg-[var(--bg-primary)] px-3.5 py-2.5"
                  >
                    <span className="min-w-0 truncate text-[13px] text-[var(--text-primary)]">{source.name}</span>
                    <button
                      type="button"
                      role="switch"
                      aria-checked={isPreferred}
                      aria-label={`Приоритет: ${source.name}`}
                      onClick={() =>
                        persist(
                          'mn.preferredSources',
                          isPreferred
                            ? preferredSources.filter((id) => id !== source.id)
                            : [...preferredSources, source.id],
                          setPreferredSources
                        )
                      }
                      className={`relative h-[19px] w-[33px] shrink-0 rounded-full transition-colors ${
                        isPreferred ? 'bg-[var(--brand-bright)]' : 'bg-[var(--bg-card-active)]'
                      }`}
                    >
                      <span
                        className={`absolute top-[2px] h-[15px] w-[15px] rounded-full transition-all ${
                          isPreferred ? 'left-[16px] bg-white' : 'left-[2px] bg-[var(--text-muted)]'
                        }`}
                      />
                    </button>
                  </div>
                )
              })
            )}
          </div>

          <div className="mt-6 grid grid-cols-1 gap-5 sm:grid-cols-2">
            <LabeledField label="Язык публикаций">
              <Select
                id="select-publication-language"
                value={publicationLanguage}
                onChange={(value) => persist('mn.publicationLanguage', value, setPublicationLanguage)}
                options={['Только русский']}
              />
            </LabeledField>
            <LabeledField label="Стартовая тема">
              <Select
                id="select-start-topic"
                value={startTopic}
                onChange={(value) => persist('mn.startTopic', value, setStartTopic)}
                options={['Все новости', 'Экономика', 'Технологии и ИИ']}
              />
            </LabeledField>
          </div>

          <div className="mt-4 divide-y divide-[var(--border-subtle)]">
            <Toggle
              id="toggle-duplicates"
              label="Скрывать похожие публикации"
              description="Оставлять один материал из группы дубликатов"
              checked={hideDuplicates}
              onChange={(value) => persist('mn.hideDuplicates', value, setHideDuplicates)}
            />
          </div>

          <button
            type="button"
            onClick={() => navigate('/sources')}
            className="mt-4 inline-flex items-center gap-1.5 text-sm font-medium transition-opacity hover:opacity-80"
            style={{ color: BRAND_SOFT }}
          >
            Управление всеми {totalSources} источниками
            <span aria-hidden="true">→</span>
          </button>
        </SectionCard>

        {/* 03 — Внешний вид */}
        <SectionCard number="03" title="Внешний вид" id="appearance">
          <LabeledField label="Тема интерфейса">
            <div className="mt-1 grid grid-cols-3 gap-2">
              {[
                { value: 'dark', label: 'Тёмная', icon: Moon },
                { value: 'light', label: 'Светлая', icon: Sun },
                { value: 'system', label: 'Системная', icon: Palette },
              ].map((option) => {
                const active = theme === option.value
                const Icon = option.icon
                return (
                  <button
                    key={option.value}
                    type="button"
                    onClick={() => setTheme(option.value)}
                    className={`flex flex-col items-center gap-2 rounded-xl border px-3 py-3.5 text-[13px] transition-colors ${
                      active
                        ? 'border-[var(--brand-bright)] text-[var(--text-primary)]'
                        : 'border-[var(--border)] text-[var(--text-secondary)] hover:border-[var(--primary-border)]'
                    }`}
                  >
                    <Icon className="h-4 w-4" strokeWidth={2.2} />
                    {option.label}
                  </button>
                )
              })}
            </div>
          </LabeledField>

          <div className="mt-6">
            <LabeledField label="Плотность интерфейса">
              <Select
                id="select-density"
                value={density}
                onChange={(value) => persist('mn.density', value, setDensity)}
                options={['Компактная', 'Комфортная', 'Просторная']}
              />
            </LabeledField>
          </div>

          <div className="mt-4 divide-y divide-[var(--border-subtle)]">
            <Toggle
              id="toggle-motion"
              label="Уменьшить анимацию"
              description="Меньше движения в графиках и переходах"
              checked={reduceMotion}
              onChange={(value) => persist('mn.reduceMotion', value, setReduceMotion)}
            />
          </div>

          <div className="mt-6 grid grid-cols-1 gap-5 border-t border-[var(--border-subtle)] pt-5 sm:grid-cols-2">
            <div className="flex items-center gap-3">
              <Languages aria-hidden="true" className="h-4 w-4 text-[var(--text-muted)]" strokeWidth={2.2} />
              <div>
                <p className="text-xs text-[var(--text-muted)]">Язык интерфейса</p>
                <p className="text-sm text-[var(--text-primary)]">Русский</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <Sun aria-hidden="true" className="h-4 w-4 text-[var(--text-muted)]" strokeWidth={2.2} />
              <div>
                <p className="text-xs text-[var(--text-muted)]">Формат даты</p>
                <p className="text-sm text-[var(--text-primary)]">ДД.ММ.ГГГГ</p>
              </div>
            </div>
          </div>
        </SectionCard>

        {/* 04 — Безопасность */}
        <SectionCard number="04" title="Безопасность аккаунта" id="security">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[var(--bg-card-active)]">
                <KeyRound aria-hidden="true" className="h-4 w-4 text-[var(--text-secondary)]" strokeWidth={2.2} />
              </span>
              <div>
                <p className="text-sm font-medium text-[var(--text-primary)]">Пароль</p>
                <p className="text-xs text-[var(--text-muted)]">
                  {formatDate(profile.createdAt) ? `Обновлён ${formatDate(profile.createdAt)}` : 'Обновлён недавно'}
                </p>
              </div>
            </div>
            <GhostButton onClick={() => setPasswordOpen(true)}>
              <Lock aria-hidden="true" className="h-4 w-4" strokeWidth={2.2} />
              Изменить пароль
            </GhostButton>
          </div>

          <div className="mt-5 divide-y divide-[var(--border-subtle)]">
            <Toggle
              id="toggle-2fa"
              label="Двухфакторная аутентификация"
              description="Защита входа через приложение-аутентификатор"
              checked={twoFactor}
              onChange={handle2FAToggle}
            />
          </div>

          <div className="mt-6 rounded-xl border border-[var(--border-subtle)] bg-[var(--bg-primary)] p-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <Smartphone aria-hidden="true" className="h-4 w-4 text-[var(--text-muted)]" strokeWidth={2.2} />
                <div>
                  <p className="text-[13px] font-medium text-[var(--text-primary)]">Текущий сеанс</p>
                  <p className="text-xs text-[var(--text-muted)]">
                    {typeof navigator !== 'undefined' ? navigator.userAgent?.includes('Firefox') ? 'Firefox' : 'Chrome' : 'Chrome'} - {typeof navigator !== 'undefined' ? navigator.platform || 'macOS' : 'macOS'}
                  </p>
                </div>
              </div>
              <Badge tone="success">
                <Check aria-hidden="true" className="h-3 w-3" strokeWidth={3} />
                Это устройство
              </Badge>
            </div>
            <p className="mt-3 text-xs text-[var(--text-muted)]">
              {new Date().toLocaleString('ru-RU', { timeZone: 'Europe/Moscow' })} · Москва
            </p>
            <button
              type="button"
              className="mt-3 text-sm font-medium transition-opacity hover:opacity-80"
              style={{ color: BRAND_SOFT }}
            >
              Завершить другие сеансы →
            </button>
          </div>

          <div className="mt-6 flex flex-wrap items-center gap-3 border-t border-[var(--border-subtle)] pt-5">
            <GhostButton onClick={handleExportData} disabled={exportLoading}>
              {exportLoading ? (
                <RefreshCw aria-hidden="true" className="h-4 w-4 animate-spin" strokeWidth={2.2} />
              ) : (
                <Download aria-hidden="true" className="h-4 w-4" strokeWidth={2.2} />
              )}
              Экспорт моих данных
            </GhostButton>
            <GhostButton
              onClick={logout}
              className="border-[var(--negative)]/30 text-[var(--negative)] hover:border-[var(--negative)]/60 hover:text-[var(--negative)]"
            >
              <LogOut aria-hidden="true" className="h-4 w-4" strokeWidth={2.2} />
              Выйти
            </GhostButton>
            <button
              type="button"
              onClick={() => setDeleteConfirmOpen(true)}
              className="inline-flex items-center gap-2 text-sm font-medium text-[var(--negative)] transition-opacity hover:opacity-80"
            >
              <Trash2 aria-hidden="true" className="h-4 w-4" strokeWidth={2.2} />
              Удалить аккаунт
            </button>
          </div>
        </SectionCard>
      </div>

      {passwordOpen ? (
        <PasswordModal
          onClose={() => setPasswordOpen(false)}
          onDone={() => setPasswordOpen(false)}
          onSubmit={requestPasswordChange}
        />
      ) : null}

      {deleteConfirmOpen ? (
        <DeleteAccountModal
          onClose={() => setDeleteConfirmOpen(false)}
          onConfirm={handleDeleteAccount}
        />
      ) : null}
    </div>
  )
}

/* ------------------------------------------------------------------ */
/* Password modal                                                      */
/* ------------------------------------------------------------------ */

function PasswordModal({ onClose, onDone, onSubmit }) {
  const [oldPassword, setOldPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [state, setState] = useState('idle')
  const [error, setError] = useState('')

  const submit = async () => {
    if (newPassword.length < 8) {
      setError('Новый пароль должен содержать минимум 8 символов')
      return
    }
    if (newPassword !== confirm) {
      setError('Пароли не совпадают')
      return
    }
    setState('saving')
    setError('')
    try {
      await onSubmit(oldPassword, newPassword)
      onDone()
    } catch (err) {
      setError(err?.response?.data?.detail || 'Не удалось изменить пароль')
    } finally {
      setState('idle')
    }
  }

  return (
    <Modal
      open
      onClose={onClose}
      title="Изменить пароль"
      footer={
        <>
          <GhostButton onClick={onClose}>Отмена</GhostButton>
          <PrimaryButton onClick={submit} disabled={state === 'saving'}>
            {state === 'saving' ? (
              <RefreshCw aria-hidden="true" className="h-4 w-4 animate-spin" strokeWidth={2.2} />
            ) : (
              <Check aria-hidden="true" className="h-4 w-4" strokeWidth={2.4} />
            )}
            Сохранить пароль
          </PrimaryButton>
        </>
      }
    >
      <div className="space-y-4">
        <LabeledField label="Текущий пароль">
          <input
            type="password"
            value={oldPassword}
            onChange={(event) => setOldPassword(event.target.value)}
            className="w-full rounded-xl border border-[var(--border)] bg-[var(--input-bg)] px-3.5 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--primary-border)]"
          />
        </LabeledField>
        <LabeledField label="Новый пароль">
          <input
            type="password"
            value={newPassword}
            onChange={(event) => setNewPassword(event.target.value)}
            className="w-full rounded-xl border border-[var(--border)] bg-[var(--input-bg)] px-3.5 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--primary-border)]"
          />
        </LabeledField>
        <LabeledField label="Повторите новый пароль">
          <input
            type="password"
            value={confirm}
            onChange={(event) => setConfirm(event.target.value)}
            className="w-full rounded-xl border border-[var(--border)] bg-[var(--input-bg)] px-3.5 py-2.5 text-sm text-[var(--text-primary)] outline-none focus:border-[var(--primary-border)]"
          />
        </LabeledField>
      </div>

      {error ? <p className="mt-4 text-xs text-[var(--negative)]">{error}</p> : null}
    </Modal>
  )
}

function DeleteAccountModal({ onClose, onConfirm }) {
  const [loading, setLoading] = useState(false)

  const handleConfirm = async () => {
    setLoading(true)
    try {
      await onConfirm()
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal
      open
      onClose={onClose}
      title="Удалить аккаунт"
      description="Это действие необратимо. Все ваши данные (профиль, статьи, комментарии) будут удалены. Вы будете выведены из системы."
      footer={
        <>
          <GhostButton onClick={onClose} disabled={loading}>Отмена</GhostButton>
          <button
            type="button"
            onClick={handleConfirm}
            disabled={loading}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[var(--negative)] px-5 py-2.5 text-sm font-semibold text-white transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <RefreshCw aria-hidden="true" className="h-4 w-4 animate-spin" strokeWidth={2.2} />
            ) : (
              <Trash2 aria-hidden="true" className="h-4 w-4" strokeWidth={2.2} />
            )}
            Удалить навсегда
          </button>
        </>
      }
    />
  )
}
