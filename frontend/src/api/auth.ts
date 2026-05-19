// 认证接口

import { request } from '@/utils/request'
import type { LoginRequest, LoginResponse } from '@/types/common'

/**
 * 用户登录
 */
export function login(data: LoginRequest) {
  return request.post<LoginResponse>('/auth/login', data)
}

/**
 * 用户注册
 */
export function register(data: { username: string; password: string; email?: string; full_name?: string }) {
  return request.post('/auth/register', data)
}

/**
 * 刷新Token
 */
export function refreshToken() {
  return request.post<LoginResponse>('/auth/refresh')
}

/**
 * 用户登出
 */
export function logout() {
  return request.post('/auth/logout')
}
