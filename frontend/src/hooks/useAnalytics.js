import { useState, useEffect, useCallback } from 'react'
import api from './api'

export function getDaysFromPeriod(period, customRange) {
  switch (period) {
    case 'today': return 1
    case '7d': return 7
    case '30d': return 30
    case '90d': return 90
    case 'custom': {
      if (customRange?.from && customRange?.to) {
        const diffMs = new Date(customRange.to) - new Date(customRange.from)
        return Math.max(1, Math.ceil(diffMs / (1000 * 60 * 60 * 24)))
      }
      return 7
    }
    default: return 7
  }
}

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

  useEffect(() => { fetchStats() }, [fetchStats])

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

  useEffect(() => { fetchTrend() }, [fetchTrend])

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

  useEffect(() => { fetchBySource() }, [fetchBySource])

  return { data, loading, error, refetch: fetchBySource }
}

export function useArticles(params = {}) {
  const {
    page = 1,
    page_size = 20,
    search = undefined,
    source_id = undefined,
    sentiment_label = undefined,
    days = 30,
  } = params
  const [data, setData] = useState({ items: [], total: 0, page: 1, page_size: 20, total_pages: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchArticles = useCallback(async () => {
    try {
      setLoading(true)
      const searchParams = new URLSearchParams({
        page: String(page),
        page_size: String(page_size),
        days: String(days),
      })
      if (search) searchParams.set('search', search)
      if (source_id) searchParams.set('source_id', String(source_id))
      if (sentiment_label) searchParams.set('sentiment_label', sentiment_label)

      const response = await api.get(`/analytics/articles?${searchParams}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [page, page_size, search, source_id, sentiment_label, days])

  useEffect(() => { fetchArticles() }, [fetchArticles])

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

  useEffect(() => { fetchSources() }, [fetchSources])

  return { data, loading, error, refetch: fetchSources }
}

export function useAnalyticsSummary(period = '7d', customRange = null) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchSummary = useCallback(async () => {
    try {
      setLoading(true)
      const days = getDaysFromPeriod(period, customRange)
      const response = await api.get(`/analytics/summary?days=${days}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [period, customRange])

  useEffect(() => { fetchSummary() }, [fetchSummary])

  return { data, loading, error, refetch: fetchSummary }
}

export function useAnalyticsTrend(period = '7d', customRange = null) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchTrend = useCallback(async () => {
    try {
      setLoading(true)
      const days = getDaysFromPeriod(period, customRange)
      const response = await api.get(`/analytics/sentiment-trend?days=${days}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [period, customRange])

  useEffect(() => { fetchTrend() }, [fetchTrend])

  return { data, loading, error, refetch: fetchTrend }
}

export function useAnalyticsTopics(period = '30d', customRange = null) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchTopics = useCallback(async () => {
    try {
      setLoading(true)
      const days = getDaysFromPeriod(period, customRange)
      const response = await api.get(`/analytics/top-topics?days=${days}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [period, customRange])

  useEffect(() => { fetchTopics() }, [fetchTopics])

  return { data, loading, error, refetch: fetchTopics }
}

export function useAnalyticsHeatmap(period = '30d', customRange = null) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchHeatmap = useCallback(async () => {
    try {
      setLoading(true)
      const days = getDaysFromPeriod(period, customRange)
      const response = await api.get(`/analytics/heatmap?days=${days}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [period, customRange])

  useEffect(() => { fetchHeatmap() }, [fetchHeatmap])

  return { data, loading, error, refetch: fetchHeatmap }
}

export function useAnalyticsSources(period = '30d', customRange = null) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchSources = useCallback(async () => {
    try {
      setLoading(true)
      const days = getDaysFromPeriod(period, customRange)
      const response = await api.get(`/analytics/sources-comparison?days=${days}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [period, customRange])

  useEffect(() => { fetchSources() }, [fetchSources])

  return { data, loading, error, refetch: fetchSources }
}

export function useAnalyticsWordCloud(period = '30d', customRange = null) {
  const [data, setData] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchWords = useCallback(async () => {
    try {
      setLoading(true)
      const days = getDaysFromPeriod(period, customRange)
      const response = await api.get(`/analytics/keywords?limit=30&days=${days}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [period, customRange])

  useEffect(() => { fetchWords() }, [fetchWords])

  return { data, loading, error, refetch: fetchWords }
}

/**
 * Загружает статьи за период для агрегатов, которых нет в готовых endpoint-ах
 * (часовой heatmap настроения, тональность слов облака).
 * TODO: вынести агрегацию по часам на сервер, когда бэкенд получит
 * эндпоинт вроде GET /analytics/hourly-mood?days=N.
 */
export function useAnalyticsArticles(days = 7, pageSize = 200, options = {}) {
  const { sourceId = null, search = null } = options
  const [data, setData] = useState({ items: [], total: 0, page: 1, page_size: pageSize, total_pages: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchArticles = useCallback(async () => {
    try {
      setLoading(true)
      const params = new URLSearchParams({
        page: '1',
        page_size: String(pageSize),
        days: String(days),
      })
      if (sourceId) params.set('source_id', String(sourceId))
      if (search) params.set('search', search)
      const response = await api.get(`/analytics/articles?${params}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [days, pageSize, sourceId, search])

  useEffect(() => { fetchArticles() }, [fetchArticles])

  return { data, loading, error, refetch: fetchArticles }
}

/**
 * Считает количество публикаций по каждой теме через поиск по заголовку.
 * TODO: бэкенд отдаёт только {topic, index, trend} — если добавить счётчики
 * в GET /analytics/top-topics, отдельные запросы можно будет убрать.
 */
export function useAnalyticsTopicCounts(topics = [], days = 7, options = {}) {
  const { sourceId = null } = options
  const [counts, setCounts] = useState({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const topicsKey = (Array.isArray(topics) ? topics : []).join('|')

  const fetchCounts = useCallback(async () => {
    const names = topicsKey ? topicsKey.split('|') : []
    if (names.length === 0) {
      setCounts({})
      setLoading(false)
      return
    }
    try {
      setLoading(true)
      const results = await Promise.all(
        names.map(async (topic) => {
          const params = new URLSearchParams({
            page: '1',
            page_size: '1',
            days: String(days),
            search: topic,
          })
          if (sourceId) params.set('source_id', String(sourceId))
          try {
            const response = await api.get(`/analytics/articles?${params}`)
            return [topic, response.data?.total ?? 0]
          } catch {
            return [topic, 0]
          }
        }),
      )
      setCounts(Object.fromEntries(results))
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [topicsKey, days, sourceId])

  useEffect(() => { fetchCounts() }, [fetchCounts])

  return { counts, loading, error, refetch: fetchCounts }
}

/** Сводка по источникам: сколько всего и сколько активно. */
export function useSourceSummary() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchSummary = useCallback(async () => {
    try {
      setLoading(true)
      const response = await api.get('/sources/summary')
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { fetchSummary() }, [fetchSummary])

  return { data, loading, error, refetch: fetchSummary }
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

export function useMarketOverview(period = '30d') {
  const [data, setData] = useState({ items: [], updated_at: null })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchOverview = useCallback(async () => {
    try {
      setLoading(true)
      const response = await api.get('/currency-rates/latest')
      const rates = response.data?.rates || []
      const items = rates.map((r) => ({
        symbol: r.currency_code,
        name: r.currency_code,
        category: 'currency',
        value: r.rate,
        change: 0,
        change_percent: 0,
      }))
      setData({ items, updated_at: response.data?.updated_at || null })
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchOverview()
  }, [fetchOverview])

  return { data, loading, error, refetch: fetchOverview }
}

export function useMarketHistory(symbol, period = '30d') {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchHistory = useCallback(async () => {
    if (!symbol) return
    try {
      setLoading(true)
      const response = await api.get(`/market/history?symbol=${encodeURIComponent(symbol)}&period=${encodeURIComponent(period)}`)
      setData(response.data)
      setError(null)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }, [symbol, period])

  useEffect(() => {
    fetchHistory()
  }, [fetchHistory])

  return { data, loading, error, refetch: fetchHistory }
}
