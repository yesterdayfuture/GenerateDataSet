import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 30000
})

api.interceptors.request.use(
  config => {
    const token = localStorage.getItem('token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    console.error('API Error:', error)

    let errorMessage = '请求失败'
    let errorDetail = ''

    if (error.response) {
      const { status, data } = error.response
      errorDetail = data?.detail || data?.message || ''

      if (status === 401) {
        localStorage.removeItem('token')
        router.push('/login')
        errorMessage = '登录已过期，请重新登录'
      } else if (status === 403) {
        errorMessage = '没有权限访问'
      } else if (status === 404) {
        errorMessage = '资源不存在'
      } else if (status === 422) {
        errorMessage = '数据验证失败'
        if (data?.detail) {
          if (Array.isArray(data.detail)) {
            errorDetail = data.detail.map(d => d.msg || d.message || JSON.stringify(d)).join('; ')
          } else {
            errorDetail = String(data.detail)
          }
        }
      } else if (status === 500) {
        errorMessage = '服务器错误'
      } else {
        errorMessage = '请求失败'
      }
    } else if (error.request) {
      errorMessage = '网络错误，请检查网络连接'
    } else {
      errorMessage = error.message || '请求失败'
    }

    ElMessage({
      message: errorDetail ? `${errorMessage}: ${errorDetail}` : errorMessage,
      type: 'error',
      duration: 5000
    })

    return Promise.reject(error)
  }
)

export default api
