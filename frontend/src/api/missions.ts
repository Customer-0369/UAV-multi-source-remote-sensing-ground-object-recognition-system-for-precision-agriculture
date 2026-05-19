// 任务管理接口

import { request } from '@/utils/request'
import type {
  Mission,
  MissionDetail,
  CreateMissionRequest,
  UpdateMissionRequest
} from '@/types/mission'
import type { PaginatedResponse, PaginationParams } from '@/types/common'

/**
 * 获取任务列表
 */
export function getMissions(params?: PaginationParams & {
  status?: string
  start_date?: string
  end_date?: string
}) {
  return request.get<PaginatedResponse<Mission>>('/missions', { params })
}

/**
 * 获取任务详情
 */
export function getMissionDetail(missionId: string) {
  return request.get<MissionDetail>(`/missions/${missionId}`)
}

/**
 * 创建任务
 */
export function createMission(data: CreateMissionRequest) {
  return request.post<{ mission_id: string }>('/missions', data)
}

/**
 * 更新任务
 */
export function updateMission(missionId: string, data: UpdateMissionRequest) {
  return request.put(`/missions/${missionId}`, data)
}

/**
 * 删除任务
 */
export function deleteMission(missionId: string) {
  return request.delete(`/missions/${missionId}`)
}
