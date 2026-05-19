// Mock服务 - 拦截API请求返回模拟数据

import MockAdapter from 'axios-mock-adapter'
import {
  mockMissions,
  mockDetectionResults,
  mockInversionResults,
  mockDiagnosisResults,
  mockStats
} from './data'

// 创建Mock适配器
let mock: MockAdapter | null = null

export function setupMock(axiosInstance: any) {
  // 只在开发环境启用Mock
  if (import.meta.env.DEV) {
    mock = new MockAdapter(axiosInstance, { delayResponse: 500 })

    // 任务列表
    mock.onGet(/\/api\/v1\/missions/).reply((config) => {
      const params = config.params || {}
      const page = params.page || 1
      const pageSize = params.page_size || 10

      const start = (page - 1) * pageSize
      const end = start + pageSize
      const items = mockMissions.slice(start, end)

      return [200, {
        code: 200,
        message: 'success',
        data: {
          items,
          total: mockMissions.length,
          page,
          page_size: pageSize,
          total_pages: Math.ceil(mockMissions.length / pageSize)
        }
      }]
    })

    // 任务详情
    mock.onGet(/\/api\/v1\/missions\/\w+/).reply((config) => {
      const missionId = config.url?.split('/').pop()
      const mission = mockMissions.find(m => m.mission_id === missionId)

      if (mission) {
        return [200, {
          code: 200,
          message: 'success',
          data: {
            ...mission,
            images: [
              { type: 'rgb', url: '/images/rgb_sample.jpg', timestamp: mission.flight_date },
              { type: 'multispectral', url: '/images/ms_sample.tif', timestamp: mission.flight_date }
            ],
            metadata: {
              altitude: 120,
              overlap: 80,
              camera: 'DJI P4 Multispectral'
            }
          }
        }]
      }
      return [404, { code: 404, message: 'Mission not found', data: null }]
    })

    // 检测结果
    mock.onGet(/\/api\/v1\/detection\/results\/\w+/).reply((config) => {
      const missionId = config.url?.split('/').pop()
      const result = mockDetectionResults[missionId as string]

      if (result) {
        return [200, { code: 200, message: 'success', data: result }]
      }
      return [404, { code: 404, message: 'Detection results not found', data: null }]
    })

    // 执行检测
    mock.onPost('/api/v1/detection/detect').reply(() => {
      return [200, { code: 200, message: 'success', data: { task_id: 'task_' + Date.now() } }]
    })

    // 反演结果
    mock.onGet(/\/api\/v1\/inversion\/results\/\w+/).reply((config) => {
      const missionId = config.url?.split('/').pop()
      const result = mockInversionResults[missionId as keyof typeof mockInversionResults]

      if (result) {
        return [200, { code: 200, message: 'success', data: result }]
      }
      return [404, { code: 404, message: 'Inversion results not found', data: null }]
    })

    // 诊断结果
    mock.onGet(/\/api\/v1\/diagnosis\/results\/\w+/).reply((config) => {
      const missionId = config.url?.split('/').pop()
      const result = mockDiagnosisResults[missionId as keyof typeof mockDiagnosisResults]

      if (result) {
        return [200, { code: 200, message: 'success', data: result }]
      }
      return [404, { code: 404, message: 'Diagnosis results not found', data: null }]
    })

    // 登录
    mock.onPost('/api/v1/auth/login').reply((config) => {
      const data = JSON.parse(config.data)
      if (data.username && data.password) {
        return [200, {
          code: 200,
          message: 'success',
          data: {
            access_token: 'mock_token_' + Date.now(),
            token_type: 'bearer',
            user: {
              user_id: 'user_001',
              username: data.username,
              email: data.username + '@example.com',
              role: 'admin'
            }
          }
        }]
      }
      return [401, { code: 401, message: 'Invalid credentials', data: null }]
    })

    // 统计数据
    mock.onGet('/api/v1/stats').reply(() => {
      return [200, { code: 200, message: 'success', data: mockStats }]
    })

    console.log('✅ Mock服务已启动 - 所有API请求将返回模拟数据')
  }
}

export function disableMock() {
  if (mock) {
    mock.restore()
    mock = null
    console.log('❌ Mock服务已关闭')
  }
}
