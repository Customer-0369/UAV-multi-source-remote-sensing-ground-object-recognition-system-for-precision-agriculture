// 任务相关类型定义

export type LocationSource = 'filename_coords' | 'csv_metadata' | 'exif_gps' | 'none'

export interface MissionMetadata {
  location_source: LocationSource
  csv_filename?: string | null
  has_geo_files?: boolean | null
}

export interface Mission {
  mission_id: string
  mission_name: string
  location?: string
  crop_type?: string
  flight_date: string
  status: 'created' | 'processing' | 'completed' | 'failed'
  area_hectares: number
  mission_metadata?: MissionMetadata | null
  created_at: string
  updated_at?: string
}

export interface MissionStatistics {
  num_images: number
  total_size_mb: number
  num_detections: number
  num_anomalies: number
}

export interface MissionDetail extends Mission {
  statistics?: MissionStatistics
  processing_logs?: ProcessingLog[]
}

export interface ProcessingLog {
  step: string
  status: 'queued' | 'processing' | 'completed' | 'failed'
  duration_seconds?: number
  completed_at?: string
  error_message?: string
}

export interface CreateMissionRequest {
  mission_name: string
  location?: string
  crop_type?: string
  area_hectares?: number
  flight_date: string
  mission_metadata?: MissionMetadata
}

export interface UpdateMissionRequest extends Partial<CreateMissionRequest> {
  status?: Mission['status']
}
