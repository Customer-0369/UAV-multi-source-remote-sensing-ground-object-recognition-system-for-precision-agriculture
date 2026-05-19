// 图像拼接 API

import { request } from '@/utils/request'

export interface SiteInfo {
  site_id: string
  split: string
  tile_count: number
  canvas_width: number
  canvas_height: number
  has_mosaic: boolean
}

export interface MosaicResult {
  site_id: string
  split: string
  mode: string
  tile_count: number
  placed_count: number
  canvas_width: number
  canvas_height: number
  original_width: number
  original_height: number
  scale: number
  from_cache: boolean
  image_b64: string
}

export interface TaskMosaicResult {
  mission_id: string
  mode: 'rgb' | 'nir'
  tile_count: number
  placed_count: number
  canvas_width: number
  canvas_height: number
  original_width: number
  original_height: number
  scale: number
  coordinate_bounds?: {
    min_x: number
    min_y: number
    max_x: number
    max_y: number
  }
  position_source: string
  warnings: string[]
  from_cache: boolean
  image_b64: string
}

export interface TaskMosaicBuildParams {
  mode?: 'rgb' | 'nir'
  maxTiles?: number
  positionSource?: 'auto' | 'csv_metadata' | 'filename_coords' | 'upload_order_grid'
  forceRebuild?: boolean
}

/** 构建当前任务上传数据拼接图像 */
export function buildTaskMosaic(
  missionId: string,
  params: TaskMosaicBuildParams = {}
) {
  return request.post<TaskMosaicResult>(
    `/mosaic/task/${missionId}/build`,
    null,
    {
      params: {
        mode: params.mode || 'rgb',
        max_tiles: params.maxTiles || 200,
        position_source: params.positionSource || 'auto',
        force_rebuild: params.forceRebuild ?? true
      }
    }
  )
}

/** 获取场地列表 */
export function listSites(split: string = 'train') {
  return request.get<{ split: string; total: number; sites: SiteInfo[] }>(
    '/mosaic/sites',
    { params: { split } }
  )
}

/** 构建场地拼接图像 */
export function buildMosaic(
  siteId: string,
  split: string = 'train',
  mode: string = 'rgb',
  maxTiles: number = 200
) {
  return request.post<MosaicResult>(
    `/mosaic/build/${siteId}`,
    null,
    { params: { split, mode, max_tiles: maxTiles } }
  )
}

/** 获取拼接图像的直接 URL */
export function getMosaicImageUrl(split: string, siteId: string, mode: string = 'rgb') {
  return `${import.meta.env.VITE_API_BASE_URL || '/api'}/mosaic/image/${split}/${siteId}?mode=${mode}`
}

/** 获取场地切片分布信息 */
export function getTilesInfo(siteId: string, split: string = 'train') {
  return request.get(`/mosaic/tiles/${siteId}`, { params: { split } })
}

/** 清除场地缓存 */
export function clearCache(siteId: string, split: string = 'train') {
  return request.delete(`/mosaic/cache/${siteId}`, { params: { split } })
}
