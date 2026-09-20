import { useState } from 'react'
import {
  CheckCircle2,
  AlertCircle,
  Newspaper,
  Bell,
  ShieldCheck,
  Zap,
  XCircle,
} from 'lucide-react'
import clsx from 'clsx'

function TelegramIcon({ className = 'h-5 w-5' }) {
  return (
    <svg
      className={className}
      viewBox="0 0 24 24"
      fill="currentColor"
      xmlns="http://www.w3.org/2000/svg"
    >
      <path d="M11.944 0A12 12 0 0 0 0 12a12 12 0 0 0 12 12 12 12 0 0 0 12-12A12 12 0 0 0 12 0c-.024 0-.048.002-.07.004l2.295 5.338-3.554 8.262-5.765-3.66L0 18.266l.713-2.747A11.97 11.97 0 0 0 12 24c6.627 0 12-5.373 12-12S18.627 0 12 0zM9.08 16.89c-.34.1-.67-.07-.86-.36l-1.4-2.47.97-.52a.75.75 0 0 0 .39-.76l-.18-1.98 1.94.48a.75.75 0 0 0 .88-.57l.26-1.56a.75.75 0 0 1 1.07-.76l1.63.85a.75.75 0 0 1 .44.92l-.75 3.37a.75.75 0 0 0 .27.88l1.55.92a.75.75 0 0 1 .23 1.05l-.72 1.56a.75.75 0 0 1-1.06.2l-1.24-.95-.73 1.14a.75.75 0 0 1-1.1.27z" />
    </svg>
  )
}

/**
 * TelegramSettings — блок підключення Telegram-бота.
 *
 * Два стани:
 *   1. telegramConnected = false  → кнопка "Подключити MoodNews Бот"
 *   2. telegramConnected = true   → статус + чекбокси налаштувань
 *
 * Властивості:
 *   telegramConnected: чи підключено бота
 *   onConnect: callback для підключення (відкрити deep link)
 *   onDisconnect: callback для відключення
 *   onNotifyToggle: callback при зміні налаштувань
 */
export default function TelegramSettings({
  telegramConnected = false,
  onConnect,
  onDisconnect,
  onNotifyToggle,
}) {
  // Налаштування видимі лише в стані "Підключено"
  const [breakingNews, setBreakingNews] = useState(true)
  const [eveningDigest, setEveningDigest] = useState(false)
  const [securityAlerts, setSecurityAlerts] = useState(true)

  // Deep link: у продакшені сюди вставляється унікальний токен юзера
  const deepLinkUrl = 'https://t.me/moodnews_alerts_bot'

  // ====== СОСТОЯНИЕ 1: ЕЩЕ НЕ ПОДКЛЮЧИЛ ======
  if (!telegramConnected) {
    return (
      <div className="card overflow-hidden p-6 sm:p-7">
        {/* Заголовок */}
        <div className="mb-5 flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary-50 text-primary-600">
            <Zap className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Уведомления в Telegram ⚡️
            </h2>
            <p className="text-xs text-slate-500">
              Настройка уведомлений через Telegram-бота
            </p>
          </div>
        </div>

        {/* Призыв к действию */}
        <div className="rounded-2xl bg-gradient-to-br from-primary-50 via-sky-50 to-primary-100 p-6 text-center dark:from-primary-900/20 dark:via-sky-900/20 dark:to-primary-800/20">
          {/* Иконка бота */}
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-white shadow-sm">
            <TelegramIcon className="h-7 w-7 text-sky-500" strokeWidth={2} />
          </div>

          <p className="mb-1 text-lg font-semibold text-slate-800">
            MoodNews Bot
          </p>
          <p className="mx-auto mb-5 max-w-md text-sm leading-relaxed text-slate-500">
            Получайте мгновенные анонсы главных новостей и важные оповещения
            прямо в ваш мессенджер. Настройте свой личный фильтр инфоповодов.
          </p>

          <div className="mb-5 rounded-xl border border-sky-200 bg-sky-50 p-3 text-xs leading-relaxed text-slate-600">
            <p className="font-medium text-sky-800 mb-1">При подключении вы соглашаетесь с:</p>
            <ul className="list-disc pl-4 space-y-0.5">
              <li>Передача ID вашего Telegram-аккаунта боту MoodNews</li>
              <li>Получение уведомлений о важных событиях в Telegram</li>
            </ul>
            <p className="mt-1.5">
              Подключая бота, вы также принимаете{' '}
              <a href="/privacy" target="_blank" rel="noopener noreferrer" className="font-medium text-sky-700 underline hover:text-sky-800">Политику конфиденциальности</a>.
            </p>
          </div>

          {/* Кнопка подключения */}
          <button
            type="button"
            onClick={() => {
              if (onConnect) onConnect(deepLinkUrl)
              else window.open(deepLinkUrl, '_blank', 'noopener,noreferrer')
            }}
            className="inline-flex items-center gap-2.5 rounded-xl bg-sky-500 px-6 py-3 text-sm font-semibold text-white shadow-md shadow-sky-200 transition-all hover:bg-sky-600 hover:shadow-lg active:scale-[0.98]"
          >
            <TelegramIcon className="h-4 w-4" strokeWidth={2.5} />
            Подключить MoodNews Бot
          </button>

          {/* Deep link hint для разработчика */}
          <p className="mt-3 text-[11px] text-slate-400">
            {/*
              В продакшене ссылка генерируется динамически:
              https://t.me/moodnews_alerts_bot?start=USER_SECRET_TOKEN
              Где USER_SECRET_TOKEN — уникальный токен пользователя из БД.
              Бот поймает код start и свяжет аккаунт.
            */}
            Ссылка содержит secret token для привязки аккаунта (deep linking)
          </p>
        </div>
      </div>
    )
  }

  // ====== СОСТОЯНИЕ 2: УЖЕ ПОДКЛЮЧИЛ ======
  return (
    <div className="card overflow-hidden p-6 sm:p-7">
      {/* Заголовок */}
      <div className="mb-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-600">
            <TelegramIcon className="h-5 w-5" strokeWidth={2} />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Уведомления в Telegram ⚡
            </h2>
            <p className="text-xs text-slate-500">
              Бот подключен — настройте фильтры
            </p>
          </div>
        </div>

        {/* Статус-индикатор */}
        <div className="flex items-center gap-2">
          {/* Кнопка открытия бота */}
          <a
            href="https://t.me/moodnews_alerts_bot"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg bg-sky-500 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition-colors hover:bg-sky-600"
          >
          <TelegramIcon className="h-3.5 w-3.5" strokeWidth={2.5} />
          Открыть бота
          </a>
          <div className="flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-700">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            Активен
          </div>
        </div>
      </div>

      {/* Чекбоксы налаштувань */}
      <div className="mb-6 space-y-2">
        <p className="mb-3 text-sm font-medium text-slate-700">
          Типы оповещений:
        </p>

        {/* Чекбокс 1: Срочные новости */}
        <div className="flex cursor-pointer items-center gap-3 rounded-xl border border-slate-100 bg-slate-50/60 p-4 transition-colors hover:border-slate-200 hover:bg-slate-50">
          <button
            type="button"
            onClick={() => {
              setBreakingNews((v) => {
                const next = !v
                if (onNotifyToggle) onNotifyToggle('breakingNews', next)
                return next
              })
            }}
            className={clsx(
              'flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-md border transition-colors',
              breakingNews
                ? 'border-primary-500 bg-primary-500'
                : 'border-slate-300 bg-white',
            )}
          >
            {breakingNews && <CheckCircle2 className="h-3 w-3 text-white" strokeWidth={3} />}
          </button>
          <div className="flex flex-col">
            <span className="text-sm font-medium text-slate-800">
              Получать срочные новости
            </span>
            <span className="text-xs text-slate-500">
              Breaking News — моментальные анонсы
            </span>
          </div>
          <Bell className="ml-auto h-4 w-4 text-slate-300" />
        </div>

        {/* Чекбокс 2: Вечерний дайджест */}
        <div className="flex cursor-pointer items-center gap-3 rounded-xl border border-slate-100 bg-slate-50/60 p-4 transition-colors hover:border-slate-200 hover:bg-slate-50">
          <button
            type="button"
            onClick={() => {
              setEveningDigest((v) => {
                const next = !v
                if (onNotifyToggle) onNotifyToggle('eveningDigest', next)
                return next
              })
            }}
            className={clsx(
              'flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-md border transition-colors',
              eveningDigest
                ? 'border-primary-500 bg-primary-500'
                : 'border-slate-300 bg-white',
            )}
          >
            {eveningDigest && <CheckCircle2 className="h-3 w-3 text-white" strokeWidth={3} />}
          </button>
          <div className="flex flex-col">
            <span className="text-sm font-medium text-slate-800">
              Вечерний дайджест
            </span>
            <span className="text-xs text-slate-500">
              Главные события дня — каждый вечер в 19:00
            </span>
          </div>
          <Newspaper className="ml-auto h-4 w-4 text-slate-300" />
        </div>

        {/* Чекбокс 3: Безопасность */}
        <div className="flex cursor-pointer items-center gap-3 rounded-xl border border-slate-100 bg-slate-50/60 p-4 transition-colors hover:border-slate-200 hover:bg-slate-50">
          <button
            type="button"
            onClick={() => {
              setSecurityAlerts((v) => {
                const next = !v
                if (onNotifyToggle) onNotifyToggle('securityAlerts', next)
                return next
              })
            }}
            className={clsx(
              'flex h-5 w-5 flex-shrink-0 items-center justify-center rounded-md border transition-colors',
              securityAlerts
                ? 'border-primary-500 bg-primary-500'
                : 'border-slate-300 bg-white',
            )}
          >
            {securityAlerts && <CheckCircle2 className="h-3 w-3 text-white" strokeWidth={3} />}
          </button>
          <div className="flex flex-col">
            <span className="text-sm font-medium text-slate-800">
              Уведомления о безопасности
            </span>
            <span className="text-xs text-slate-500">
              Подозрительная активность, смена пароля
            </span>
          </div>
          <ShieldCheck className="ml-auto h-4 w-4 text-slate-300" />
        </div>
      </div>

      {/* Анализ аномалий (то что делает бэкенд) */}
      <div className="mb-6 rounded-xl border border-slate-100 bg-slate-50/60 p-4">
        <p className="mb-3 text-sm font-medium text-slate-700">
          Авто-оповещения от MoodNews
        </p>
        <div className="space-y-1">
          <label className="flex cursor-pointer items-center gap-3 rounded-lg p-2.5 transition-colors hover:bg-white">
            <div className="flex h-5 w-5 items-center justify-center rounded-md border border-primary-500 bg-primary-500">
              <Zap className="h-3 w-3 text-white" strokeWidth={3} />
            </div>
            <span className="text-sm text-slate-700">Резкие изменения индекса</span>
          </label>
          <label className="flex cursor-pointer items-center gap-3 rounded-lg p-2.5 transition-colors hover:bg-white">
            <div className="flex h-5 w-5 items-center justify-center rounded-md border border-primary-500 bg-primary-500">
              <AlertCircle className="h-3 w-3 text-white" strokeWidth={3} />
            </div>
            <span className="text-sm text-slate-700">Негативные всплески</span>
          </label>
        </div>
      </div>

      {/* Кнопка отключения */}
      <button
        type="button"
        onClick={() => {
          if (onDisconnect) onDisconnect()
        }}
        className="inline-flex items-center gap-2 text-sm font-medium text-red-500 transition-colors hover:text-red-600 hover:bg-red-50 rounded-lg px-3 py-2"
      >
        <XCircle className="h-4 w-4" />
        Отключить бота
      </button>
    </div>
  )
}
