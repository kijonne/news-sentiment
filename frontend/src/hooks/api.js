import axios from 'axios'

// Access token хранится ТОЛЬКО в памяти (не в localStorage/sessionStorage).
let accessToken = null
// Единый «в полёте» refresh: параллельные 401 ждут один общий запрос.
let refreshPromise = null
// Защита от бесконечных циклов: сколько раз уже обновляли токен.
let clearNotified = false

const REFRESH_URL = '/api/auth/refresh'
const CSRF_COOKIE = 'moodnews_csrf'

export function setAccessToken(token) {
  accessToken = token || null
}

export function getAccessToken() {
  return accessToken
}

function readCookie(name) {
  const match = document.cookie.match(new RegExp('(?:^|; )' + name + '=([^;]*)'))
  return match ? decodeURIComponent(match[1]) : null
}

const api = axios.create({
  baseURL: '/api',
  // Cookie refresh-токена отправляется вместе с запросами (same-origin в dev,
  // same-site в prod). Требуется для /auth/refresh и /auth/logout.
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})

api.interceptors.request.use((config) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`
  }
  // Для cookie-аутентифицируемых операций добавляем CSRF-токен (double-submit).
  if ((config.url || '').includes('/auth/')) {
    const csrf = readCookie(CSRF_COOKIE)
    if (csrf) config.headers['X-CSRF-Token'] = csrf
  }
  return config
})

function clearAuthAndNotify() {
  accessToken = null
  if (clearNotified) return
  clearNotified = true
  try {
    window.dispatchEvent(new CustomEvent('auth:unauthorized'))
  } catch {
    /* ignore */
  }
}

// Выполняет refresh через «голый» axios (без интерцепторов, чтобы не зациклиться).
async function doRefresh() {
  const csrf = readCookie(CSRF_COOKIE)
  const response = await axios.post(
    REFRESH_URL,
    null,
    {
      withCredentials: true,
      headers: csrf ? { 'X-CSRF-Token': csrf } : {},
      timeout: 10000,
    },
  )
  accessToken = response.data.access_token
  clearNotified = false
  return accessToken
}

// Публичный refresh с дедупликацией параллельных вызовов.
export function refreshAccess() {
  if (!refreshPromise) {
    refreshPromise = doRefresh().finally(() => {
      refreshPromise = null
    })
  }
  return refreshPromise
}

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config
    const url = original?.url || ''
    const status = error.response?.status

    // Эндпоинты аутентификации не должны запускать цепочку обновления.
    const isAuthEndpoint =
      url.includes('/auth/login') ||
      url.includes('/auth/register') ||
      url.includes('/auth/refresh')

    if (status === 401 && !isAuthEndpoint && !original?._retry) {
      original._retry = true
      try {
        await refreshAccess()
        // Повторяем исходный запрос — интерцептор подставит новый access token.
        return api(original)
      } catch {
        clearAuthAndNotify()
        return Promise.reject(error)
      }
    }

    if (status === 401) {
      clearAuthAndNotify()
    }
    return Promise.reject(error)
  },
)

export default api