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

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      console.log('[api] Response error:', error.response.status, error.config.url)
      if (error.response.status === 401) {
        console.log('[api] 401 detected, clearing token')
        localStorage.removeItem('token')
        localStorage.removeItem('userprofile')
      }
    } else {
      console.log('[api] Network error:', error.message)
    }
    return Promise.reject(error)
  }
)

export default api