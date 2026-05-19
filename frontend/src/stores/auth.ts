// 认证状态管理

import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as authApi from '@/api/auth'
import type { User } from '@/types/common'

export const useAuthStore = defineStore('auth', () => {
  // 初始化时验证token是否有效
  const storedToken = localStorage.getItem('access_token') || ''
  const storedUser = localStorage.getItem('user')

  // 简单验证：检查token是否是mock token或者是否过期
  let isValidToken = false
  if (storedToken) {
    // 如果是mock token，检查是否过期（假设24小时过期）
    if (storedToken.startsWith('mock_token_')) {
      const timestamp = parseInt(storedToken.split('_')[2])
      const now = Date.now()
      isValidToken = (now - timestamp) < 24 * 60 * 60 * 1000 // 24小时
    } else {
      // 真实token，暂时认为有效（后续可以添加JWT解析验证）
      isValidToken = true
    }
  }

  const token = ref<string>(isValidToken ? storedToken : '')
  const user = ref<User | null>(
    isValidToken && storedUser ? JSON.parse(storedUser) : null
  )
  const isAuthenticated = ref<boolean>(isValidToken && !!token.value)

  // 如果token无效，清除localStorage
  if (!isValidToken && storedToken) {
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
  }

  /**
   * 登录
   */
  async function login(username: string, password: string) {
    // Mock登录 - 用于演示（后端未启动时）
    const mockUsers: Record<string, { password: string; user: User }> = {
      admin: {
        password: 'admin123',
        user: {
          id: 'user-001',
          username: 'admin',
          email: 'admin@agri-uav.com',
          role: 'admin'
        }
      },
      demo: {
        password: 'demo123',
        user: {
          id: 'user-002',
          username: 'demo',
          email: 'demo@agri-uav.com',
          role: 'user'
        }
      }
    }

    try {
      // 尝试真实API登录
      const response = await authApi.login({ username, password })

      token.value = response.data.access_token
      user.value = response.data.user
      isAuthenticated.value = true

      // 保存到 localStorage
      localStorage.setItem('access_token', response.data.access_token)
      localStorage.setItem('refresh_token', response.data.refresh_token)
      localStorage.setItem('user', JSON.stringify(response.data.user))

      return response.data
    } catch (error) {
      // API失败，使用Mock登录
      console.warn('后端API未启动，使用Mock登录')

      const mockUser = mockUsers[username]
      if (mockUser && mockUser.password === password) {
        const mockToken = 'mock_token_' + Date.now()

        token.value = mockToken
        user.value = mockUser.user
        isAuthenticated.value = true

        // 保存到 localStorage
        localStorage.setItem('access_token', mockToken)
        localStorage.setItem('refresh_token', 'mock_refresh_token')
        localStorage.setItem('user', JSON.stringify(mockUser.user))

        return {
          access_token: mockToken,
          refresh_token: 'mock_refresh_token',
          token_type: 'Bearer',
          expires_in: 3600,
          user: mockUser.user
        }
      }

      throw new Error('用户名或密码错误')
    }
  }

  /**
   * 登出
   */
  async function logout() {
    try {
      await authApi.logout()
    } finally {
      token.value = ''
      user.value = null
      isAuthenticated.value = false

      localStorage.removeItem('access_token')
      localStorage.removeItem('refresh_token')
      localStorage.removeItem('user')
    }
  }

  /**
   * 刷新Token
   */
  async function refresh() {
    const response = await authApi.refreshToken()

    token.value = response.data.access_token
    localStorage.setItem('access_token', response.data.access_token)

    return response.data
  }

  return {
    token,
    user,
    isAuthenticated,
    login,
    logout,
    refresh
  }
})
