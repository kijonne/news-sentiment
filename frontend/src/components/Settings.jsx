import { useState, useRef } from 'react'
import { useAuth } from '../hooks/useAuth'
import { useTheme } from '../hooks/useTheme'
import {
  Check,
  Key,
  Plus,
  X,
  Newspaper,
  Sun,
  Moon,
  Layers,
  Maximize2,
  Minimize2,
  Zap,
  TrendingDown,
  Camera,
  Save,
  XCircle,
  LogOut,
  Lock,
} from 'lucide-react'
import clsx from 'clsx'
import TelegramSettings from './TelegramSettings'

function SectionNumber({ num }) {
  return (
    <span className="flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-lg bg-primary-50 text-sm font-bold text-primary-600">
      {num}
    </span>
  )
}

function Toggle({ checked, onChange, id }) {
  return (
    <button
      type="button"
      role="switch"
      id={id}
      aria-checked={checked}
      onClick={() => onChange(!checked)}
      className={clsx(
        'relative inline-flex h-6 w-11 items-center rounded-full transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-primary-400 focus:ring-offset-2',
        checked ? 'bg-primary-500' : 'bg-slate-200',
      )}
    >
      <span
        className={clsx(
          'inline-block h-4 w-4 transform rounded-full bg-white shadow transition-transform duration-200',
          checked ? 'translate-x-6' : 'translate-x-1',
        )}
      />
    </button>
  )
}

function CheckItem({ label, defaultChecked = false }) {
  const [checked, setChecked] = useState(defaultChecked)
  return (
    <label className="flex cursor-pointer items-center gap-3 rounded-lg p-3 transition-colors hover:bg-slate-50">
      <div
        className={clsx(
          'flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-md border transition-colors',
          checked ? 'border-primary-500 bg-primary-500' : 'border-slate-300 bg-white',
        )}
        onClick={() => setChecked(!checked)}
      >
        {checked && <Check className="h-3.5 w-3.5 text-white" strokeWidth={3} />}
      </div>
      <span className="text-sm text-slate-700">{label}</span>
    </label>
  )
}

function Tag({ label, onRemove }) {
  return (
    <span className="inline-flex items-center gap-1.5 rounded-lg bg-slate-100 px-3 py-1.5 text-sm text-slate-700 transition-colors hover:bg-slate-200">
      {label}
      <button
        type="button"
        onClick={onRemove}
        className="flex h-4 w-4 items-center justify-center rounded-full hover:bg-slate-300 transition-colors"
      >
        <X className="h-3 w-3 text-slate-500" />
      </button>
    </span>
  )
}

export default function Settings() {
  const { user, updateProfile, updateAvatar, changePassword, logout } = useAuth()

  const [editing, setEditing] = useState(false)
  const [profileForm, setProfileForm] = useState({ name: '', email: '', role: '' })
  const [avatarPreview, setAvatarPreview] = useState(null)
  const [avatarFile, setAvatarFile] = useState(null)
  const [avatarError, setAvatarError] = useState('')
  const [avatarLoading, setAvatarLoading] = useState(false)
  const [saved, setSaved] = useState(false)
  const fileInputRef = useRef(null)

  const [telegramNotif, setTelegramNotif] = useState(true)
  const [alertIndex, setAlertIndex] = useState(true)
  const [alertNegative, setAlertNegative] = useState(true)

  const [passwordOpen, setPasswordOpen] = useState(false)
  const [passwordForm, setPasswordForm] = useState({ old: '', new: '', confirm: '' })
  const [passwordError, setPasswordError] = useState('')
  const [passwordSaved, setPasswordSaved] = useState(false)
  const [passwordLoading, setPasswordLoading] = useState(false)

  const { theme, setTheme, isDark } = useTheme()
  const [density, setDensity] = useState('comfortable')
  const [showSentiment, setShowSentiment] = useState(true)
  const [showSources, setShowSources] = useState(true)
  const [showTrending, setShowTrending] = useState(false)

  const [sources, setSources] = useState([
    { name: 'РИА Новости', checked: true },
    { name: 'TASS', checked: true },
    { name: 'Interfax', checked: true },
    { name: 'Meduza', checked: false },
    { name: 'BBC Russian', checked: true },
  ])
  const [blacklist, setBlacklist] = useState(['Политика', 'Спам'])
  const [preferred, setPreferred] = useState(['Технологии', 'Финансы', 'ИИ'])

  const displayName = user?.name || 'Алиса'
  const displayEmail = user?.email || 'alisa@example.com'
  const displayRole = user?.role || 'Аналитик'
  const displayAvatar = user?.avatarUrl || null

  const [saving, setSaving] = useState(false)

  const toggleSource = (idx) => {
    setSources((prev) =>
      prev.map((s, i) => (i === idx ? { ...s, checked: !s.checked } : s)),
    )
  }

  const removeBlacklist = (idx) => {
    setBlacklist((prev) => prev.filter((_, i) => i !== idx))
  }

  const removePreferred = (idx) => {
    setPreferred((prev) => prev.filter((_, i) => i !== idx))
  }

  const handleEditClick = () => {
    setProfileForm({ name: displayName, email: displayEmail, role: displayRole })
    setAvatarPreview(null)
    setAvatarFile(null)
    setAvatarError('')
    setEditing(true)
    setSaved(false)
  }

  const handleCancel = () => {
    setEditing(false)
    setAvatarFile(null)
    setAvatarPreview(null)
    setAvatarError('')
    setSaved(false)
  }

  const handleAvatarClick = () => {
    fileInputRef.current?.click()
  }

  const handleAvatarChange = (e) => {
    const file = e.target.files?.[0]
    setAvatarError('')
    if (!file) return

    const allowedTypes = ['image/jpeg', 'image/png', 'image/webp']
    if (!allowedTypes.includes(file.type)) {
      setAvatarError('Неподдерживаемый формат. Используйте JPG, PNG или WebP.')
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      setAvatarError('Размер файла не должен превышать 5 МБ.')
      return
    }

    setAvatarLoading(true)
    const reader = new FileReader()
    reader.onload = (event) => {
      const result = event.target?.result
      if (typeof result === 'string') {
        setAvatarPreview(result)
        setAvatarFile(file)
      }
      setAvatarLoading(false)
    }
    reader.onerror = () => {
      setAvatarError('Ошибка чтения файла. Попробуйте ещё раз.')
      setAvatarLoading(false)
    }
    reader.readAsDataURL(file)
  }

  const handleProfileSave = async () => {
    console.log('[settings] handleProfileSave, user:', user?.name, 'editing:', editing)
    if (!profileForm.name.trim()) {
      setAvatarError('Имя не может быть пустым.')
      return
    }
    if (!profileForm.email.trim()) {
      setAvatarError('Email не может быть пустым.')
      return
    }

    setSaving(true)
    setAvatarError('')

    try {
      if (avatarFile) {
        const formData = new FormData()
        formData.append('file', avatarFile)
        console.log('[settings] uploading avatar...')
        await updateAvatar(formData)
        console.log('[settings] avatar uploaded')
      }
      console.log('[settings] updating profile...')
      await updateProfile({
        name: profileForm.name.trim(),
        email: profileForm.email.trim(),
      })
      console.log('[settings] profile updated')
      setEditing(false)
      setSaved(true)
      setAvatarFile(null)
      setAvatarPreview(null)
      setAvatarError('')
      setTimeout(() => setSaved(false), 3000)
    } catch (e) {
      console.log('[settings] save error:', e)
      const isUnauthorized = e?.response?.status === 401
      setAvatarError(isUnauthorized ? 'Сессия истекла. Пожалуйста, войдите заново.' : 'Ошибка сохранения профиля.')
    } finally {
      setSaving(false)
    }
  }

  const handlePasswordChange = async () => {
    console.log('[settings] handlePasswordChange')
    if (passwordForm.new !== passwordForm.confirm) {
      setPasswordError('Новые пароли не совпадают.')
      return
    }
    if (passwordForm.new.length < 8) {
      setPasswordError('Пароль должен содержать не менее 8 символов.')
      return
    }

    setPasswordLoading(true)
    setPasswordError('')
    setPasswordSaved(false)

    try {
      console.log('[settings] calling changePassword...')
      await changePassword(passwordForm.old, passwordForm.new)
      console.log('[settings] password changed')
      setPasswordOpen(false)
      setPasswordForm({ old: '', new: '', confirm: '' })
      setPasswordSaved(true)
      setTimeout(() => setPasswordSaved(false), 3000)
    } catch (e) {
      console.log('[settings] password change error:', e)
      setPasswordError('Ошибка изменения пароля. Проверьте текущий пароль.')
    } finally {
      setPasswordLoading(false)
    }
  }

  const profileSection = (
    <div className="card p-6 sm:p-7">
      <div className="mb-5 flex items-center gap-3">
        <SectionNumber num={1} />
        <h2 className="text-base font-semibold text-slate-900">Профиль</h2>
      </div>

      {editing ? (
        <div className="flex flex-col gap-6">
          <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-start">
            <div className="relative">
              <div
                className="flex h-20 w-20 cursor-pointer items-center justify-center overflow-hidden rounded-2xl bg-primary-100 text-2xl font-bold text-primary-700 shadow-sm"
                onClick={handleAvatarClick}
              >
                {avatarPreview ? (
                  <img src={avatarPreview} alt="Avatar preview" className="h-full w-full object-cover" />
                ) : (
                  profileForm.name.charAt(0).toUpperCase() || 'А'
                )}
              </div>
              <button
                type="button"
                onClick={handleAvatarClick}
                className="absolute -bottom-1 -right-1 flex h-7 w-7 items-center justify-center rounded-full bg-primary-600 text-white shadow-sm hover:bg-primary-700"
              >
                <Camera className="h-3.5 w-3.5" />
              </button>
            </div>
            <div className="flex flex-col gap-2">
              <button type="button" onClick={handleAvatarClick} className="text-sm font-medium text-primary-600 hover:text-primary-500 text-left">
                Изменить аватар
              </button>
              <input
                ref={fileInputRef}
                type="file"
                accept="image/jpeg,image/png,image/webp"
                className="hidden"
                onChange={handleAvatarChange}
              />
              {avatarLoading && <p className="text-xs text-slate-500">Загрузка...</p>}
              {avatarError && <p className="text-xs text-red-600">{avatarError}</p>}
              {avatarPreview && (
                <div className="flex items-center gap-2">
                  <img src={avatarPreview} alt="Preview" className="h-10 w-10 rounded-lg object-cover" />
                  <span className="text-xs text-slate-500">Предпросмотр</span>
                </div>
              )}
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Имя</label>
              <input
                type="text"
                value={profileForm.name}
                onChange={(e) => setProfileForm((prev) => ({ ...prev, name: e.target.value }))}
                className="input"
                placeholder="Алиса"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
              <input
                type="email"
                value={profileForm.email}
                onChange={(e) => setProfileForm((prev) => ({ ...prev, email: e.target.value }))}
                className="input"
                placeholder="alisa@example.com"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Роль</label>
              <input
                type="text"
                value={profileForm.role}
                onChange={(e) => setProfileForm((prev) => ({ ...prev, role: e.target.value }))}
                className="input"
                placeholder="Аналитик"
              />
            </div>
          </div>

          <div className="flex items-center gap-3 pt-4 border-t border-gray-100">
            {saved && (
              <span className="flex items-center gap-1 text-sm text-green-600">
                <Check className="h-4 w-4" />
                Профиль сохранён
              </span>
            )}
            <button type="button" onClick={handleProfileSave} disabled={saving} className="btn-primary flex items-center gap-2">
              {saving ? (
                <>Сохранение...</>
              ) : (
                <>
                  <Save className="h-4 w-4" />
                  Сохранить изменения
                </>
              )}
            </button>
            <button type="button" onClick={handleCancel} className="btn-secondary flex items-center gap-2">
              <XCircle className="h-4 w-4" />
              Отмена
            </button>
          </div>
        </div>
      ) : (
        <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
          <div className="flex items-center gap-4">
            <div className="flex h-16 w-16 items-center justify-center overflow-hidden rounded-2xl bg-primary-100 text-xl font-bold text-primary-700 shadow-sm">
              {displayAvatar ? (
                <img src={displayAvatar} alt={displayName} className="h-full w-full object-cover" />
              ) : (
                displayName.charAt(0).toUpperCase()
              )}
            </div>
            <div>
              <div className="flex items-center gap-2">
                <p className="font-semibold text-slate-900">{displayName}</p>
                <span className="inline-flex items-center gap-1 rounded-full border border-green-200 bg-green-50 px-2.5 py-0.5 text-xs font-medium text-green-700">
                  <span className="h-1.5 w-1.5 rounded-full bg-green-500" />
                  Подтвержден
                </span>
              </div>
              <p className="mt-0.5 text-sm text-slate-500">{displayEmail}</p>
              <p className="text-xs text-slate-400">{displayRole}</p>
            </div>
          </div>
          <button type="button" onClick={handleEditClick} className="btn-primary w-fit rounded-lg px-5 py-2.5 text-sm font-medium sm:ml-auto">
            Изменить
          </button>
        </div>
      )}
    </div>
  )

  return (
    <div className="mx-auto max-w-[1200px] space-y-5 animate-fade-in-down">
      <div className="mb-2">
        <h1 className="text-2xl font-bold tracking-tight text-slate-900 sm:text-[28px]">
          Настройки
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Настройте под себя работу с платформой
        </p>
      </div>

      <div className="grid gap-5">
        {profileSection}

        <div className="card p-6 sm:p-7">
          <div className="mb-5 flex items-center gap-3">
            <SectionNumber num={2} />
            <h2 className="text-base font-semibold text-slate-900">Уведомления</h2>
          </div>
          <div className="space-y-4">
            <TelegramSettings
              telegramConnected={telegramNotif}
              onConnect={() => setTelegramNotif(true)}
              onDisconnect={() => setTelegramNotif(false)}
              onNotifyToggle={(key, value) => {
                if (key === 'breakingNews') setAlertIndex(value)
                if (key === 'eveningDigest') setAlertNegative(value)
              }}
            />
          </div>
        </div>

        <div className="card p-6 sm:p-7">
          <div className="mb-5 flex items-center gap-3">
            <SectionNumber num={3} />
            <h2 className="text-base font-semibold text-slate-900">Источники и фильтры</h2>
          </div>
          <div className="grid gap-5 md:grid-cols-3">
            <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-5">
              <div className="mb-4 flex items-center gap-2">
                <Newspaper className="h-4 w-4 text-primary-600" />
                <p className="text-sm font-semibold text-slate-800">Источники по умолчанию</p>
              </div>
              <div className="space-y-2">
                {sources.map((s, i) => (
                  <label key={i} className="flex cursor-pointer items-center gap-3 rounded-lg p-2.5 transition-colors hover:bg-white">
                    <div
                      className={clsx(
                        'flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-md border transition-colors',
                        s.checked ? 'border-primary-500 bg-primary-500' : 'border-slate-300 bg-white',
                      )}
                      onClick={() => toggleSource(i)}
                    >
                      {s.checked && <Check className="h-3.5 w-3.5 text-white" strokeWidth={3} />}
                    </div>
                    <span className="text-sm text-slate-700">{s.name}</span>
                  </label>
                ))}
              </div>
              <button type="button" className="mt-4 flex w-full items-center justify-center gap-1.5 rounded-lg border border-dashed border-slate-300 py-2.5 text-sm font-medium text-slate-500 transition-colors hover:border-primary-300 hover:text-primary-600">
                <Plus className="h-4 w-4" />
                Добавить источник
              </button>
            </div>
            <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-5">
              <div className="mb-4 flex items-center gap-2">
                <TrendingDown className="h-4 w-4 text-red-500" />
                <p className="text-sm font-semibold text-slate-800">Чёрный список тем</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {blacklist.map((t, i) => (
                  <Tag key={i} label={t} onRemove={() => removeBlacklist(i)} />
                ))}
                {blacklist.length === 0 && (
                  <p className="text-xs text-slate-400">Темы не добавлены</p>
                )}
              </div>
              <input
                type="text"
                placeholder="Добавить тему..."
                className="mt-4 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 placeholder:text-slate-400 focus:border-primary-300 focus:outline-none focus:ring-2 focus:ring-primary-100"
              />
            </div>
            <div className="rounded-xl border border-slate-100 bg-slate-50/60 p-5">
              <div className="mb-4 flex items-center gap-2">
                <Zap className="h-4 w-4 text-amber-500" />
                <p className="text-sm font-semibold text-slate-800">Предпочтительные темы</p>
              </div>
              <div className="flex flex-wrap gap-2">
                {preferred.map((t, i) => (
                  <Tag key={i} label={t} onRemove={() => removePreferred(i)} />
                ))}
                {preferred.length === 0 && (
                  <p className="text-xs text-slate-400">Темы не добавлены</p>
                )}
              </div>
              <input
                type="text"
                placeholder="Добавить тему..."
                className="mt-4 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-800 placeholder:text-slate-400 focus:border-primary-300 focus:outline-none focus:ring-2 focus:ring-primary-100"
              />
            </div>
          </div>
        </div>

        <div className="card p-6 sm:p-7">
          <div className="mb-5 flex items-center gap-3">
            <SectionNumber num={4} />
            <h2 className="text-base font-semibold text-slate-900">Отображение</h2>
          </div>
          <div className="space-y-6">
            <div>
              <p className="mb-3 text-sm font-medium text-slate-700">Тема интерфейса</p>
              <div className="flex rounded-xl border border-slate-200 bg-slate-50 p-1">
                <button
                  type="button"
                  onClick={() => setTheme('light')}
                  className={clsx(
                    'flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors',
                    theme === 'light'
                      ? 'bg-white text-primary-700 shadow-sm dark:bg-slate-700 dark:text-slate-200'
                      : 'text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                >
                  <Sun className="h-4 w-4" />
                  Светлая
                </button>
                <button
                  type="button"
                  onClick={() => setTheme('dark')}
                  className={clsx(
                    'flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors',
                    theme === 'dark'
                      ? 'bg-white text-primary-700 shadow-sm dark:bg-slate-700 dark:text-slate-200'
                      : 'text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                >
                  <Moon className="h-4 w-4" />
                  Тёмная
                </button>
                <button
                  type="button"
                  onClick={() => setTheme('system')}
                  className={clsx(
                    'flex flex-1 items-center justify-center gap-2 rounded-lg px-4 py-2.5 text-sm font-medium transition-colors',
                    theme === 'system'
                      ? 'bg-white text-primary-700 shadow-sm dark:bg-slate-700 dark:text-slate-200'
                      : 'text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200',
                  )}
                >
                  Системная
                </button>
              </div>
            </div>
            <div>
              <p className="mb-3 text-sm font-medium text-slate-700">Плотность отображения</p>
              <div className="flex flex-wrap gap-2">
                {([
                  { key: 'compact', label: 'Компактная', icon: Minimize2 },
                  { key: 'comfortable', label: 'Обычная', icon: Layers },
                  { key: 'spacious', label: 'Разреженная', icon: Maximize2 },
                ]).map((item) => {
                  const Icon = item.icon
                  return (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => setDensity(item.key)}
                      className={clsx(
                        'flex items-center gap-2 rounded-lg border px-4 py-2.5 text-sm font-medium transition-colors',
                        density === item.key
                          ? 'border-primary-300 bg-primary-50 text-primary-700'
                          : 'border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50',
                      )}
                    >
                      <Icon className="h-4 w-4" />
                      {item.label}
                    </button>
                  )
                })}
              </div>
            </div>
            <div className="border-t border-slate-100 pt-5">
              <p className="mb-3 text-sm font-medium text-slate-700">Что показывать на главной странице</p>
              <div className="space-y-1">
                <CheckItem label="Анализ тональности" defaultChecked={showSentiment} />
                <CheckItem label="Источники новостей" defaultChecked={showSources} />
                <CheckItem label="Тренды дня" defaultChecked={showTrending} />
              </div>
            </div>
          </div>
        </div>

        <div className="card p-6 sm:p-7">
          <div className="mb-5 flex items-center gap-3">
            <SectionNumber num={5} />
            <h2 className="text-base font-semibold text-slate-900">Аккаунт</h2>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => {
                setPasswordOpen(!passwordOpen)
                setPasswordError('')
              }}
              className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-5 py-2.5 text-sm font-medium text-slate-700 shadow-sm transition-colors hover:border-slate-300 hover:bg-slate-50"
            >
              <Lock className="h-4 w-4 text-slate-500" />
              {passwordOpen ? 'Закрыть смену пароля' : 'Изменить пароль'}
            </button>
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-2 rounded-lg border border-red-200 bg-white px-5 py-2.5 text-sm font-medium text-red-600 shadow-sm transition-colors hover:bg-red-50 hover:border-red-300"
            >
              <LogOut className="h-4 w-4" />
              Выйти из аккаунта
            </button>
          </div>

          {passwordOpen && (
            <div className="mt-6 space-y-4 rounded-xl border border-slate-200 bg-slate-50 p-5">
              {passwordSaved && (
                <div className="flex items-center gap-2 text-sm text-green-600">
                  <Check className="h-4 w-4" />
                  Пароль успешно изменён
                </div>
              )}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Текущий пароль</label>
                <input
                  type="password"
                  value={passwordForm.old}
                  onChange={(e) => setPasswordForm((prev) => ({ ...prev, old: e.target.value }))}
                  className="input"
                  placeholder="Введите текущий пароль"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Новый пароль</label>
                <input
                  type="password"
                  value={passwordForm.new}
                  onChange={(e) => setPasswordForm((prev) => ({ ...prev, new: e.target.value }))}
                  className="input"
                  placeholder="Введите новый пароль (мин. 8 символов)"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Подтверждение пароля</label>
                <input
                  type="password"
                  value={passwordForm.confirm}
                  onChange={(e) => setPasswordForm((prev) => ({ ...prev, confirm: e.target.value }))}
                  className="input"
                  placeholder="Подтвердите новый пароль"
                />
              </div>
              {passwordError && <p className="text-xs text-red-600">{passwordError}</p>}
              <button
                type="button"
                onClick={handlePasswordChange}
                disabled={passwordLoading}
                className="btn-primary flex items-center gap-2"
              >
                {passwordLoading ? (
                  <>Сохранение...</>
                ) : (
                  <>
                    <Key className="h-4 w-4" />
                    Сменить пароль
                  </>
                )}
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
