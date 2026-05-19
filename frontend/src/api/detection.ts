// 检测接口

import { request } from '@/utils/request'
import type {
  DetectionResult,
  DetectRequest,
  DetectionTask
} from '@/types/detection'

/**
 * 执行检测
 */
export function executeDetection(data: DetectRequest) {
  return request.post<{ task_id: string }>('/detection/detect', data)
}

/**
 * 获取检测结果
 */
export function getDetectionResults(missionId: string, params?: {
  class_filter?: string
  min_confidence?: number
}) {
  return request.get<DetectionResult>(`/detection/results/${missionId}`, { params })
}

/**
 * 获取检测任务状态
 */
export function getDetectionTask(taskId: string) {
  return request.get<DetectionTask>(`/detection/tasks/${taskId}`)
}
