// 诊断和预警接口

import { request } from '@/utils/request'
import type {
  DiagnosisResult,
  DiagnosisSummary,
  TriggerDiagnosisRequest,
  Alert,
  AlertRule
} from '@/types/diagnosis'
import type { PaginatedResponse } from '@/types/common'

/**
 * 触发诊断
 */
export function triggerDiagnosis(data: TriggerDiagnosisRequest) {
  return request.post<{ task_id: string; num_anomalies: number }>('/diagnosis/trigger', data)
}

/**
 * 获取诊断结果
 */
export function getDiagnosisResults(missionId: string) {
  return request.get<DiagnosisResult>(`/diagnosis/results/${missionId}`)
}

/**
 * 获取诊断摘要
 */
export function getDiagnosisSummary(missionId: string) {
  return request.get<DiagnosisSummary>(`/diagnosis/${missionId}/summary`)
}

/**
 * 获取预警列表
 */
export function getAlerts(params?: {
  mission_id?: string
  severity?: string
  unread?: boolean
  page?: number
  page_size?: number
}) {
  return request.get<PaginatedResponse<Alert> & { unread_count: number }>('/alerts', { params })
}

/**
 * 标记预警为已读
 */
export function markAlertAsRead(alertId: string) {
  return request.put(`/alerts/${alertId}/read`)
}

/**
 * 创建预警规则
 */
export function createAlertRule(data: AlertRule) {
  return request.post<{ rule_id: string }>('/alerts/rules', data)
}

/**
 * 获取预警规则列表
 */
export function getAlertRules() {
  return request.get<AlertRule[]>('/alerts/rules')
}

/**
 * 更新预警规则
 */
export function updateAlertRule(ruleId: string, data: Partial<AlertRule>) {
  return request.put(`/alerts/rules/${ruleId}`, data)
}

/**
 * 删除预警规则
 */
export function deleteAlertRule(ruleId: string) {
  return request.delete(`/alerts/rules/${ruleId}`)
}
