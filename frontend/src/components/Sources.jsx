import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '../hooks/useAuth'
import { LayoutDashboard, Newspaper, Settings, LogOut, BarChart2, Loader2, AlertCircle } from 'lucide-react'
import api from '../hooks/api'

const formatDate = (dateStr) => {
  const d = new Date(dateStr)
  return d.toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })
}

const Sources = () => {
  const { user, logout } = useAuth()
  const [sources, setSources] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = useCallback(async () => {
    try {
      setLoading(true)
      setError(null)
      const response = await api.get('/analytics/sources?active_only=true')
      setSources(response.data)
    } catch (err) {
      setError(err.message || 'Ошибка загрузки данных')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center py-32">
        <Loader2 className="h-10 w-10 animate-spin text-primary-500" />
        <p className="mt-4 text-gray-500 font-medium">Загрузка данных...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-32">
        <div className="bg-red-50 p-4 rounded-full mb-4">
          <AlertCircle className="h-8 w-8 text-red-500" />
        </div>
        <p className="text-gray-700 font-medium">Не удалось загрузить данные</p>
        <p className="text-gray-400 text-sm mt-1">{error}</p>
        <button
          onClick={fetchData}
          className="btn-primary mt-4"
        >
          Повторить
        </button>
      </div>
    )
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center gap-4 mb-2">
        <div className="p-3 bg-primary-50 rounded-2xl">
          <Newspaper className="h-7 w-7 text-primary-600" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Источники новостей</h1>
          <p className="text-gray-500 text-sm">Список доступных источников новостей</p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {sources.map((source) => (
          <div key={source.id} className="card p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-gray-500">{source.name}</p>
                <p className="mt-2 text-3xl font-bold text-gray-900">{source.url}</p>
              </div>
              <div className="p-3 bg-blue-50 rounded-xl">
                <Settings className="h-6 w-6 text-blue-600" />
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}

export default Sources
