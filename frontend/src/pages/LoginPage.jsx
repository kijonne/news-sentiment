import { useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { Mail, Lock, AlertCircle, Loader2 } from 'lucide-react'
 
export default function LoginPage({ onSwitchToRegister }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email.trim(), password)
    } catch (err) {
      if (err?.code === 'ECONNREFUSED' || err?.message?.includes('Network Error') || err?.message?.includes('ECONNREFUSED')) {
        setError('Сервер недоступен. Подождите, пока бэкенд полностью запустится, и попробуйте снова.')
      } else {
        setError(err?.response?.data?.detail || 'Неверный email или пароль')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F4F6F9] px-4 dark:bg-slate-950">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <img src="/MoodNewsLogo.svg" alt="MoodNews" className="w-[400px] h-auto mx-auto" style={{ marginLeft: '12px', marginRight: '16px', marginTop: '8px' }} />
          <p className="mt-1 text-sm text-slate-500">Войдите в аккаунт</p>
        </div>
        <div className="card p-8">
          {error && (
            <div className="mb-6 flex items-center gap-2 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">
              <AlertCircle className="h-4 w-4 flex-shrink-0" />
              {error}
            </div>
          )}
          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label htmlFor="email" className="block text-sm font-medium text-slate-700 mb-1">
                Email
              </label>
              <div className="relative">
                <Mail className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  className="input pl-10"
                  placeholder="you@example.com"
                />
              </div>
            </div>
            <div>
              <label htmlFor="password" className="block text-sm font-medium text-slate-700 mb-1">
                Пароль
              </label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-slate-400" />
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="input pl-10"
                  placeholder="••••••••"
                />
              </div>
            </div>
            <button type="submit" disabled={loading} className="btn-primary w-full py-3">
              {loading ? (
                <>
                  <Loader2 className="mr-2 h-5 w-5 animate-spin" />
                  Вход...
                </>
              ) : (
                'Войти'
              )}
            </button>
          </form>
          <p className="mt-6 text-center text-sm text-slate-600 dark:text-slate-400">
            Ещё нет аккаунта?{' '}
            <span
              onClick={onSwitchToRegister}
              className="cursor-pointer text-primary-600 hover:text-primary-500 font-medium"
            >
              Регистрация
            </span>
          </p>
        </div>
      </div>
    </div>
  )
}
