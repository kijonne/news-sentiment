import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Дедупликация обработки 401: параллельные запросы не должны многократно
// чистить токен и вызывать редирект.
let clearPromise = null
let authCleared = false

function clearAuthAndNotify() {
  if (clearPromise) return clearPromise
  clearPromise = (async () => {
    try {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    } catch {
      /* ignore */
    }
    if (!authCleared) {
      authCleared = true
      window.dispatchEvent(new CustomEvent('auth:unauthorized'))
    }
  })()
  return clearPromise
}

api.interceptors.response.use(
  (response) => {
    // Успешный вход/регистрация сбрасывают состояние «авторизация сброшена».
    const url = response.config?.url || ''
    if (url.includes('/auth/login') || url.includes('/auth/register')) {
      clearPromise = null
      authCleared = false
    }
    return response
  },
  (error) => {
    if (error.response) {
      if (error.response.status === 401) {
        clearAuthAndNotify()
      }
    }
    return Promise.reject(error)
  },
)

export default api