import { useState, useEffect, useCallback } from 'react'
import api from './api'

export function useSentimentStats(days = 30, sourceId = null) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchStats = useCallback(async () => {
    try {
      setLoading(true)
      const params = new URLSearchParams({ days: days.toString() })
      if (sourceId) params.append('source_id', sourceId.toString())
      const response = await api.get(`/analytics/stats?${params}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [days, sourceId])

  useEffect(() => {
    fetchStats()
  }, [fetchStats])

  return { data, loading, error, refetch: fetchStats }
}

export function useSentimentTrend(days = 30, sourceId = null, interval = 'day') {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchTrend = useCallback(async () => {
    try {
      setLoading(true)
      const params = new URLSearchParams({ days: days.toString(), interval })
      if (sourceId) params.append('source_id', sourceId.toString())
      const response = await api.get(`/analytics/trend?${params}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [days, sourceId, interval])

  useEffect(() => {
    fetchTrend()
  }, [fetchTrend])

  return { data, loading, error, refetch: fetchTrend }
}

export function useSentimentBySource(days = 30, limit = 20) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchBySource = useCallback(async () => {
    try {
      setLoading(true)
      const params = new URLSearchParams({ days: days.toString(), limit: limit.toString() })
      const response = await api.get(`/analytics/by-source?${params}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [days, limit])

  useEffect(() => {
    fetchBySource()
  }, [fetchBySource])

  return { data, loading, error, refetch: fetchBySource }
}

export function useArticles(params = {}) {
  const [data, setData] = useState({ items: [], total: 0, page: 1, page_size: 20, total_pages: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchArticles = useCallback(async () => {
    try {
      setLoading(true)
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null && value !== '') {
          searchParams.append(key, value.toString())
        }
      })
      const response = await api.get(`/analytics/articles?${searchParams}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [params])

  useEffect(() => {
    fetchArticles()
  }, [fetchArticles])

  return { data, loading, error, refetch: fetchArticles }
}

export function useSources(activeOnly = true) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchSources = useCallback(async () => {
    try {
      setLoading(true)
      const params = new URLSearchParams({ active_only: activeOnly.toString() })
      const response = await api.get(`/analytics/sources?${params}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [activeOnly])

  useEffect(() => {
    fetchSources()
  }, [fetchSources])

  return { data, loading, error, refetch: fetchSources }
}

export function useScraperStatus() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  const fetchStatus = useCallback(async () => {
    try {
      const response = await api.get('/scraper/status')
      setData(response.data)
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchStatus()
    const interval = setInterval(fetchStatus, 5000)
    return () => clearInterval(interval)
  }, [fetchStatus])

  const triggerScraper = useCallback(async () => {
    try {
      const response = await api.post('/scraper/run')
      return response.data
    } catch (err) {
      throw err
    }
  }, [])

  return { data, loading, triggerScraper, refetch: fetchStatus }
}