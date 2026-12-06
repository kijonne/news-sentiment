import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import api, { setAccessToken, getAccessToken, refreshAccess } from './api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()
  const location = useLocation()

  const fetchUser = useCallback(async () => {
    try {
      // Восстановление сессии после перезагрузки: если access-токена нет в
      // памяти, пытаемся получить его через refresh (HttpOnly cookie).
      if (!getAccessToken()) {
        await refreshAccess()
      }
      const response = await api.get('/profile', { timeout: 8000 })
      setUser(response.data)
    } catch {
      // 401/неудачный refresh обрабатываются перехватчиком api.js.
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    const timeout = setTimeout(() => {
      if (!cancelled) setLoading(false)
    }, 12000)
    fetchUser().finally(() => {
      cancelled = true
      clearTimeout(timeout)
    })
    return () => {
      cancelled = true
      clearTimeout(timeout)
    }
  }, [fetchUser])

  // Реакция на 401 из перехватчика: сбрасываем пользователя и уводим на login.
  useEffect(() => {
    const handler = () => {
      setUser(null)
      setAccessToken(null)
      if (location.pathname !== '/login' && location.pathname !== '/register') {
        navigate('/login', { replace: true })
      }
    }
    window.addEventListener('auth:unauthorized', handler)
    return () => window.removeEventListener('auth:unauthorized', handler)
  }, [location.pathname, navigate])

  const login = async (email, password) => {
    const formData = new URLSearchParams()
    formData.append('username', email)
    formData.append('password', password)
    const response = await api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    setAccessToken(response.data.access_token)
    await fetchUser()
    return response.data
  }

  const register = async (email, password, full_name, privacyPolicyAccepted, privacyPolicyVersion, termsAccepted, termsVersion) => {
    await api.post('/auth/register', {
      email,
      password,
      full_name,
      privacy_policy_accepted: privacyPolicyAccepted,
      privacy_policy_version: privacyPolicyVersion,
      terms_accepted: termsAccepted,
      terms_version: termsVersion,
    })
    const formData = new URLSearchParams()
    formData.append('username', email)
    formData.append('password', password)
    const response = await api.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })
    setAccessToken(response.data.access_token)
    await fetchUser()
    return response.data
  }

  const logout = async () => {
    try {
      // Отзыв текущей серверной сессии (CSRF-заголовок добавит интерцептор).
      await api.post('/auth/logout')
    } catch {
      /* ignore — локальная очистка выполняется в любом случае */
    }
    setAccessToken(null)
    setUser(null)
    sessionStorage.setItem('logout_shown', '1')
    navigate('/login', { replace: true })
  }

  const updateProfile = async (data) => {
    const response = await api.put('/profile', data)
    setUser(response.data)
    return response.data
  }

  const updateAvatar = async (formData) => {
    const response = await api.post('/profile/avatar', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    setUser(response.data)
    return response.data
  }

  const changePassword = async (oldPassword, newPassword) => {
    const response = await api.post('/auth/change-password', {
      old_password: oldPassword,
      new_password: newPassword,
    })
    return response.data
  }

  const getConsentStatus = async () => {
    const response = await api.get('/consent/status')
    return response.data
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, updateProfile, updateAvatar, changePassword, refetch: fetchUser, getConsentStatus }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}