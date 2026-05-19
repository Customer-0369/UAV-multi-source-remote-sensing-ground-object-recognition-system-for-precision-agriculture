import { request } from '@/utils/request'

/**
 * 获取分割结果
 */
export function getSegmentationResults(missionId: string, enableUncertainty = false) {
  return request.get(`/segmentation/results/${missionId}`, {
    params: { enable_uncertainty: enableUncertainty }
  })
}

/**
 * 执行分割（含可选不确定性分析）
 */
export function executeSegmentation(data: {
  mission_id: string
  return_mask?: boolean
  enable_uncertainty?: boolean
}) {
  const formData = new FormData()
  formData.append('mission_id', data.mission_id)
  formData.append('return_mask', String(data.return_mask ?? false))
  formData.append('enable_uncertainty', String(data.enable_uncertainty ?? false))
  // MC Dropout在CPU上可能需要60秒以上
  return request.upload('/segmentation/segment', formData, {
    timeout: data.enable_uncertainty ? 120000 : 30000
  })
}

/**
 * 批量分割
 */
export function batchSegmentation(data: {
  mission_id: string
  return_masks?: boolean
}) {
  const formData = new FormData()
  formData.append('mission_id', data.mission_id)
  formData.append('return_masks', String(data.return_masks ?? false))
  return request.upload('/segmentation/batch', formData)
}
