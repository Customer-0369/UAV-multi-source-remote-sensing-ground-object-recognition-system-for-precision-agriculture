// 反演接口

import { request } from '@/utils/request'
import type {
  InversionResult,
  CalculateIndicesRequest
} from '@/types/inversion'

/**
 * 计算光谱指数
 */
export function calculateIndices(data: CalculateIndicesRequest) {
  return request.post<{ task_id: string }>('/inversion/calculate-indices', data)
}

/**
 * 获取反演结果
 */
export function getInversionResults(missionId: string) {
  return request.get<InversionResult>(`/inversion/results/${missionId}`)
}

/**
 * 强制重新执行反演分析（清除数据库缓存，重新计算）
 */
export function forceReanalyze(missionId: string) {
  const formData = new FormData()
  formData.append('mission_id', missionId)
  return request.upload<InversionResult>('/inversion/analyze', formData, { timeout: 120000 })
}
