import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import api from './api'

const PAGE_SIZE = 10

const getErrorMessage = (error) => {
  const detail = error?.response?.data?.detail
  if (Array.isArray(detail)) return detail.map((item) => item.msg || item).join('; ')
  return detail || error?.message || 'Не удалось выполнить операцию'
}

const normalizeList = (payload) => {
  if (Array.isArray(payload)) {
    return { items: payload, total: payload.length, page: 1, page_size: payload.length, total_pages: payload.length ? 1 : 0 }
  }
  return {
    items: Array.isArray(payload?.items) ? payload.items : [],
    total: Number(payload?.total || 0),
    page: Number(payload?.page || 1),
    page_size: Number(payload?.page_size || PAGE_SIZE),
    total_pages: Number(payload?.total_pages || 0),
  }
}

export function useSourcesPage() {
  const [query, setQuery] = useState({
    page: 1,
    pageSize: PAGE_SIZE,
    search: '',
    activeOnly: true,
    sort: 'name',
    order: 'asc',
    statsDays: 30,
  })
  const [sources, setSources] = useState([])
  const [stats, setStats] = useState([])
  const [listTotal, setListTotal] = useState(0)
  const [summary, setSummary] = useState({
    total_sources: 0,
    active_sources: 0,
    total_articles: 0,
    avg_score: 0,
    last_update: null,
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [warning, setWarning] = useState(null)
  const [actionLoading, setActionLoading] = useState({})
  const [actionError, setActionError] = useState(null)
  const [lastLoadedAt, setLastLoadedAt] = useState(null)
  const requestRef = useRef(0)

  const load = useCallback(async () => {
    const requestId = requestRef.current + 1
    requestRef.current = requestId
    setLoading(true)
    setError(null)
    setWarning(null)
    setActionError(null)

    const params = new URLSearchParams({
      active_only: String(query.activeOnly),
      page: String(query.page),
      page_size: String(query.pageSize),
      sort: query.sort,
      order: query.order,
    })
    if (query.search.trim()) params.set('search', query.search.trim())

    const [listResult, statsResult, summaryResult] = await Promise.allSettled([
      api.get(`/sources?${params.toString()}`),
      api.get(`/sources/stats?days=${query.statsDays}`),
      api.get('/sources/summary'),
    ])

    if (requestRef.current !== requestId) return

    if (listResult.status === 'fulfilled') {
      const payload = normalizeList(listResult.value.data)
      setSources(payload.items)
      setListTotal(payload.total)
    } else {
      setSources([])
      setError(getErrorMessage(listResult.reason))
    }

    if (statsResult.status === 'fulfilled') {
      setStats(Array.isArray(statsResult.value.data) ? statsResult.value.data : [])
    } else {
      setStats([])
      setWarning(getErrorMessage(statsResult.reason))
    }

    if (summaryResult.status === 'fulfilled') {
      setSummary(summaryResult.value.data || {
        total_sources: 0,
        active_sources: 0,
        total_articles: 0,
        avg_score: 0,
        last_update: null,
      })
    }

    setLastLoadedAt(new Date())
    setLoading(false)
  }, [query.activeOnly, query.order, query.page, query.pageSize, query.search, query.sort, query.statsDays])

  useEffect(() => {
    load()
  }, [load])

  const refresh = useCallback(() => load(), [load])

  const updateQuery = useCallback((patch) => {
    setQuery((current) => {
      const resetPage =
        patch.search !== undefined ||
        patch.activeOnly !== undefined ||
        patch.sort !== undefined ||
        patch.order !== undefined ||
        patch.pageSize !== undefined
      return {
        ...current,
        ...patch,
        page: resetPage ? 1 : patch.page ?? current.page,
      }
    })
  }, [])

  const runAction = useCallback(async (key, operation) => {
    setActionLoading((current) => ({ ...current, [key]: true }))
    setActionError(null)
    try {
      const result = await operation()
      await load()
      return result
    } catch (operationError) {
      setActionError(getErrorMessage(operationError))
      throw operationError
    } finally {
      setActionLoading((current) => ({ ...current, [key]: false }))
    }
  }, [load])

  const createSource = useCallback((data) => runAction('create', () => api.post('/sources', data).then((response) => response.data)), [runAction])
  const updateSource = useCallback((id, data) => runAction(`update-${id}`, () => api.patch(`/sources/${id}`, data).then((response) => response.data)), [runAction])
  const toggleSource = useCallback((id) => runAction(`toggle-${id}`, () => api.patch(`/sources/${id}/toggle`).then((response) => response.data)), [runAction])
  const deleteSource = useCallback((id) => runAction(`delete-${id}`, () => api.delete(`/sources/${id}`)), [runAction])

  const setPage = useCallback((page) => updateQuery({ page }), [updateQuery])
  const setPageSize = useCallback((pageSize) => updateQuery({ pageSize }), [updateQuery])
  const setSearch = useCallback((search) => updateQuery({ search }), [updateQuery])
  const setActiveOnly = useCallback((activeOnly) => updateQuery({ activeOnly }), [updateQuery])
  const setSort = useCallback((sort, order) => updateQuery({ sort, order }), [updateQuery])
  const setStatsDays = useCallback((statsDays) => updateQuery({ statsDays }), [updateQuery])

  const statsBySource = useMemo(() => {
    return new Map(stats.map((item) => [item.source_id ?? item.id, item]))
  }, [stats])

  const totalPages = useMemo(() => Math.max(1, Math.ceil(listTotal / query.pageSize)), [listTotal, query.pageSize])

  return {
    sources,
    stats,
    statsBySource,
    summary,
    total: listTotal,
    page: query.page,
    pageSize: query.pageSize,
    search: query.search,
    activeOnly: query.activeOnly,
    sort: query.sort,
    order: query.order,
    statsDays: query.statsDays,
    loading,
    error,
    warning,
    actionLoading,
    actionError,
    lastLoadedAt,
    totalPages,
    refresh,
    setPage,
    setPageSize,
    setSearch,
    setActiveOnly,
    setSort,
    setStatsDays,
    createSource,
    updateSource,
    toggleSource,
    deleteSource,
  }
}
