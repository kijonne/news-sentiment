import { useCallback, useEffect, useRef, useState } from 'react'
import api from './api'

const PAGE_SIZE = 25

const safeArray = (data) => {
  if (Array.isArray(data)) return data
  if (data && Array.isArray(data.articles)) return data.articles
  if (data && Array.isArray(data.items)) return data.items
  return []
}

/**
 * Загрузка ленты новостей, ключевых слов и источников для главной страницы.
 * Логика вынесена из App.jsx, поведение сохранено.
 */
export function useNewsFeed({ categoryId = '', query = '' } = {}) {
  const [filters, setFilters] = useState({ sentiment: '', sourceId: '', categoryId: categoryId || '' })
  const [sort, setSort] = useState('newest')
  const [articles, setArticles] = useState([])
  const [words, setWords] = useState([])
  const [topSources, setTopSources] = useState([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [error, setError] = useState(null)
  const [warning, setWarning] = useState(null)
  const [page, setPage] = useState(1)
  const [totalPages, setTotalPages] = useState(0)
  const [totalCount, setTotalCount] = useState(0)
  const [searchResults, setSearchResults] = useState([])
  const [searchLoading, setSearchLoading] = useState(false)

  const requestRef = useRef(0)
  const hasLoadedRef = useRef(false)
  const pageRef = useRef(page)
  const filtersRef = useRef(filters)
  const sortRef = useRef(sort)

  useEffect(() => { pageRef.current = page }, [page])
  useEffect(() => { filtersRef.current = filters }, [filters])
  useEffect(() => { sortRef.current = sort }, [sort])

  const loadData = useCallback(
    async (pageNum = 1, currentFilters = filters, currentSort = sort, options = {}) => {
      const { background = false } = options
      const requestId = requestRef.current + 1
      requestRef.current = requestId

      if (!background) {
        setError(null)
        if (!hasLoadedRef.current) setLoading(true)
        setRefreshing(true)
      }

      const timeoutId = setTimeout(() => {
        if (requestRef.current === requestId && !background) {
          setError('Превышено время ожидания загрузки данных')
          setLoading(false)
        }
      }, 15000)

      try {
        const params = new URLSearchParams({
          page_size: String(PAGE_SIZE),
          page: String(pageNum),
          days: '7',
        })
        if (currentFilters.sentiment) params.append('sentiment_label', currentFilters.sentiment)
        if (currentFilters.sourceId) params.append('source_id', currentFilters.sourceId)
        if (currentFilters.categoryId) params.append('category_id', currentFilters.categoryId)
        if (currentSort && currentSort !== 'newest') params.append('sort', currentSort)

        const requests = [
          { name: 'новости', request: api.get(`/analytics/articles?${params.toString()}`, { timeout: 8000 }) },
          { name: 'источники', request: api.get('/sources/stats?days=7', { timeout: 8000 }) },
          { name: 'ключевые слова', request: api.get('/analytics/keywords?limit=10&days=7', { timeout: 8000 }) },
        ]
        const results = await Promise.allSettled(requests.map(({ request }) => request))

        if (requestRef.current !== requestId) return

        const failed = []
        const [articlesRes, sourceRes, wordsRes] = results

        if (articlesRes.status === 'fulfilled') {
          const payload = articlesRes.value.data || {}
          const items = safeArray(payload.items || payload.articles || payload)
          setTotalPages(payload.total_pages ?? 0)
          setTotalCount(payload.total ?? items.length)
          setArticles(items)
        } else {
          failed.push('новости')
          if (pageNum === 1 && !background) setArticles([])
        }

        if (sourceRes.status === 'fulfilled') {
          const rawSources = safeArray(sourceRes.value.data)
          setTopSources(
            rawSources
              .filter((source) => Number(source?.articles) > 0)
              .slice(0, 5)
              .map((source) => ({
                source_id: source?.source_id ?? source?.id,
                name: source?.name || source?.source_name || 'Unknown',
                articles: Number(source?.articles) || 0,
                trend: source?.trend ?? null,
              })),
          )
        } else {
          failed.push('источники')
          setTopSources([])
        }

        if (wordsRes.status === 'fulfilled') {
          setWords(safeArray(wordsRes.value.data))
        } else {
          failed.push('ключевые слова')
          setWords([])
        }

        const allFailed = failed.length === requests.length
        if (!background) {
          setError(allFailed ? `Не удалось загрузить: ${failed.join(', ')}` : null)
          setWarning(failed.length && !allFailed ? `Часть данных не загрузилась: ${failed.join(', ')}` : null)
        }
      } catch (e) {
        if (requestRef.current === requestId && !background) {
          setError('Ошибка загрузки данных')
        }
      } finally {
        clearTimeout(timeoutId)
        if (requestRef.current === requestId && !background) {
          hasLoadedRef.current = true
          setLoading(false)
          setRefreshing(false)
        }
      }
    },
    [],
  )

  // Первичная загрузка и фоновая ревизия раз в минуту.
  useEffect(() => {
    setPage(1)
    loadData(1, filtersRef.current, sortRef.current)
    const interval = setInterval(() => {
      if (pageRef.current === 1) {
        loadData(1, filtersRef.current, sortRef.current, { background: true })
      }
    }, 60000)
    return () => {
      requestRef.current += 1
      clearInterval(interval)
    }
  }, [loadData])

  // Категория приходит из URL (мониторинг).
  const prevCategoryRef = useRef(categoryId)
  useEffect(() => {
    if (prevCategoryRef.current === (categoryId || '')) return
    prevCategoryRef.current = categoryId || ''
    setFilters((current) => ({ ...current, categoryId: categoryId || '' }))
    setPage(1)
    loadData(1, { ...filtersRef.current, categoryId: categoryId || '' }, sortRef.current, { background: true })
  }, [categoryId, loadData])

  // Поиск по заголовку (когда задан ?q=).
  useEffect(() => {
    const trimmed = query.trim()
    if (!trimmed) {
      setSearchResults([])
      setSearchLoading(false)
      return undefined
    }
    let cancelled = false
    setSearchLoading(true)
    api
      .get(`/analytics/articles?search=${encodeURIComponent(trimmed)}&page_size=25&page=1`)
      .then((response) => {
        if (cancelled) return
        setSearchResults(response.data?.items || response.data || [])
      })
      .catch(() => {
        if (!cancelled) setSearchResults([])
      })
      .finally(() => {
        if (!cancelled) setSearchLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [query])

  const handlePageChange = useCallback(
    (newPage) => {
      setPage(newPage)
      loadData(newPage, filters, sort)
    },
    [filters, sort, loadData],
  )

  const handleFiltersChange = useCallback(
    (newFilters) => {
      setFilters(newFilters)
      setPage(1)
      loadData(1, newFilters, sort, { background: true })
    },
    [sort, loadData],
  )

  const handleSortChange = useCallback(
    (newSort) => {
      setSort(newSort)
      setPage(1)
      loadData(1, filters, newSort, { background: true })
    },
    [filters, loadData],
  )

  return {
    filters,
    sort,
    articles,
    words,
    topSources,
    loading,
    refreshing,
    error,
    warning,
    page,
    totalPages,
    totalCount,
    searchResults,
    searchLoading,
    pageSize: PAGE_SIZE,
    reload: () => loadData(page, filters, sort),
    handlePageChange,
    handleFiltersChange,
    handleSortChange,
  }
}