/**
 * 数据导出API
 */

import { request } from '@/utils/request'

/**
 * 导出任务完整报告（PDF）
 */
export function exportMissionReport(missionId: string) {
  return request.get(`/export/report/${missionId}`, {
    responseType: 'blob'
  })
}

/**
 * 导出分割异常专项报告（PDF）
 */
export function exportSegmentationReport(missionId: string) {
  return request.get(`/export/detection-report/${missionId}`, {
    responseType: 'blob'
  })
}

export const exportDetectionReport = exportSegmentationReport

/**
 * 导出Excel数据表格
 */
export function exportExcel(missionId: string) {
  return request.get(`/export/excel/${missionId}`, {
    responseType: 'blob'
  })
}

/**
 * 下载文件辅助函数
 */
export function downloadFile(blob: Blob, filename: string) {
  const url = window.URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  window.URL.revokeObjectURL(url)
}
