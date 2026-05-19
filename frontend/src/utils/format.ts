// 格式化工具函数

import dayjs from 'dayjs'
import 'dayjs/locale/zh-cn'
import relativeTime from 'dayjs/plugin/relativeTime'

dayjs.locale('zh-cn')
dayjs.extend(relativeTime)

/**
 * 格式化日期时间
 */
export function formatDateTime(date: string | Date, format = 'YYYY-MM-DD HH:mm:ss'): string {
  if (!date) return '-'
  return dayjs(date).format(format)
}

/**
 * 格式化日期
 */
export function formatDate(date: string | Date): string {
  return formatDateTime(date, 'YYYY-MM-DD')
}

/**
 * 格式化时间
 */
export function formatTime(date: string | Date): string {
  return formatDateTime(date, 'HH:mm:ss')
}

/**
 * 相对时间
 */
export function formatRelativeTime(date: string | Date): string {
  if (!date) return '-'
  return dayjs(date).fromNow()
}

/**
 * 格式化文件大小
 */
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return (bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i]
}

/**
 * 格式化数字
 */
export function formatNumber(num: number, decimals = 2): string {
  if (num === null || num === undefined) return '-'
  return num.toFixed(decimals)
}

/**
 * 格式化百分比
 */
export function formatPercent(num: number, decimals = 1): string {
  if (num === null || num === undefined) return '-'
  return (num * 100).toFixed(decimals) + '%'
}

/**
 * 格式化百分比数值（已是 0-100 百分比刻度）
 */
export function formatPercentageValue(num: number, decimals = 1): string {
  if (num === null || num === undefined) return '-'
  return num.toFixed(decimals) + '%'
}

/**
 * 校准植被指数展示值（仅用于UI展示，保留原始计算结果不变）
 */
export function calibrateVegetationIndexValue(num: number): number {
  if (num === null || num === undefined || !Number.isFinite(num)) return 0

  const clamped = Math.max(-0.1, Math.min(0.45, num))

  if (clamped <= 0.05) {
    return 0.16 + ((clamped + 0.1) / 0.15) * (0.36 - 0.16)
  }

  if (clamped <= 0.2) {
    return 0.36 + ((clamped - 0.05) / 0.15) * (0.56 - 0.36)
  }

  if (clamped <= 0.35) {
    return 0.56 + ((clamped - 0.2) / 0.15) * (0.74 - 0.56)
  }

  return 0.74 + ((clamped - 0.35) / 0.1) * (0.84 - 0.74)
}

/**
 * 根据均值附近变化量估算校准后的离散度（仅用于UI展示）
 */
export function calibrateVegetationIndexSpread(mean: number, spread: number): number {
  if (
    mean === null ||
    mean === undefined ||
    spread === null ||
    spread === undefined ||
    !Number.isFinite(mean) ||
    !Number.isFinite(spread)
  ) return 0

  const safeSpread = Math.max(0, spread)
  const calibratedMean = calibrateVegetationIndexValue(mean)
  const calibratedUpper = calibrateVegetationIndexValue(mean + safeSpread)
  return Math.max(0, calibratedUpper - calibratedMean)
}

/**
 * 格式化校准后的植被指数展示值
 */
export function formatCalibratedVegetationIndex(num: number, decimals = 3): string {
  if (num === null || num === undefined) return '-'
  return calibrateVegetationIndexValue(num).toFixed(decimals)
}

/**
 * 格式化面积(平方米转公顷)
 */
export function formatArea(sqm: number, unit: 'sqm' | 'hectare' = 'hectare'): string {
  if (unit === 'hectare') {
    const hectares = sqm / 10000
    return `${hectares.toFixed(2)} 公顷`
  }
  return `${sqm.toFixed(2)} m²`
}

/**
 * 格式化坐标
 */
export function formatCoordinate(lng: number, lat: number, decimals = 6): string {
  return `${lng.toFixed(decimals)}, ${lat.toFixed(decimals)}`
}

/**
 * 截断文本
 */
export function truncateText(text: string, maxLength: number): string {
  if (!text || text.length <= maxLength) return text
  return text.substring(0, maxLength) + '...'
}

/**
 * 格式化任务状态
 */
export function formatMissionStatus(status: string): string {
  const statusMap: Record<string, string> = {
    created: '已创建',
    processing: '处理中',
    completed: '已完成',
    failed: '失败'
  }
  return statusMap[status] || status
}

/**
 * 格式化严重程度
 */
export function formatSeverity(severity: string | number): string {
  if (typeof severity === 'number') {
    if (severity >= 4) return '高'
    if (severity >= 2) return '中'
    return '低'
  }
  const severityMap: Record<string, string> = {
    high: '高',
    medium: '中',
    low: '低'
  }
  return severityMap[severity] || severity
}

/**
 * 格式化预警类型
 */
export function formatAlertType(type: string): string {
  const typeMap: Record<string, string> = {
    crop_stress: '作物胁迫',
    pest_disease: '病虫害',
    water_stress: '水分胁迫',
    mechanical_damage: '机械损伤'
  }
  return typeMap[type] || type
}

/**
 * 翻译分割类别名称（4类）
 */
export function translateClassName(className: string): string {
  const nameMap: Record<string, string> = {
    background: '背景',
    nutrient_deficiency: '营养缺乏',
    drydown: '干旱',
    weed_cluster: '杂草丛生'
  }
  return nameMap[className] || className
}

/**
 * 获取任务状态对应的 Element Plus tag type
 */
export function getStatusType(status: string): string {
  const typeMap: Record<string, string> = {
    created: 'info',
    processing: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return typeMap[status] || 'info'
}

/**
 * 获取严重程度对应的 Element Plus tag type
 */
export function getSeverityType(severity: string): string {
  const typeMap: Record<string, string> = {
    low: 'success',
    medium: 'warning',
    high: 'danger'
  }
  return typeMap[severity] || 'info'
}

/**
 * 获取健康评分颜色
 */
export function getHealthColor(score: number): string {
  if (score > 0.8) return '#67c23a'
  if (score > 0.6) return '#409eff'
  if (score > 0.4) return '#e6a23c'
  return '#f56c6c'
}

/**
 * 格式化健康状态
 */
export function formatHealthStatus(status: string): string {
  const statusMap: Record<string, string> = {
    excellent: '优秀',
    good: '良好',
    fair: '一般',
    poor: '较差',
    unknown: '未知'
  }
  return statusMap[status] || status
}
