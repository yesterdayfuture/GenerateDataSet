import { defineStore } from 'pinia'
import api from '@/api'
import { ElMessage } from 'element-plus'

export const useUserStore = defineStore('user', {
  state: () => ({
    user: null,
    token: localStorage.getItem('token') || null
  }),

  getters: {
    isLoggedIn: state => !!state.token,
    isAdmin: state => state.user?.role === 'admin'
  },

  actions: {
    async login(username, password) {
      try {
        const formData = new FormData()
        formData.append('username', username)
        formData.append('password', password)

        const response = await api.post('/auth/login', formData, {
          headers: { 'Content-Type': 'multipart/form-data' }
        })

        const token = response.access_token
        this.token = token
        localStorage.setItem('token', token)

        api.defaults.headers.common['Authorization'] = `Bearer ${token}`

        await this.fetchUserInfo()
        ElMessage.success('登录成功')
        return true
      } catch (error) {
        console.error('Login error:', error)
        ElMessage.error('登录失败')
        return false
      }
    },

    async fetchUserInfo() {
      try {
        const response = await api.get('/auth/me')
        this.user = response
        return response
      } catch (error) {
        console.error('Fetch user info error:', error)
        this.token = null
        this.user = null
        localStorage.removeItem('token')
        delete api.defaults.headers.common['Authorization']
        throw error
      }
    },

    async register(username, email, password) {
      try {
        await api.post('/auth/register', { username, email, password })
        ElMessage.success('注册成功')
        return true
      } catch (error) {
        ElMessage.error('注册失败')
        return false
      }
    },

    logout() {
      this.token = null
      this.user = null
      localStorage.removeItem('token')
      delete api.defaults.headers.common['Authorization']
    }
  }
})
