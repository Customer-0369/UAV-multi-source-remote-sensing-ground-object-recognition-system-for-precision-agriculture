// 通用类型定义

export interface ApiResponse<T = any> {
  code: number
  message: string
  data: T
  timestamp: string
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface PaginationParams {
  page?: number
  page_size?: number
}

export interface User {
  id: string
  username: string
  email: string
  role: string
  avatar?: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface UploadResponse {
  image_id: string
  file_path: string
  size_mb: number
  upload_status: string
}

export interface ColorMapItem {
  value: number
  color: string
}

export interface LayerConfig {
  id: string
  name: string
  visible: boolean
  opacity: number
}
