// 检测相关类型定义

export interface Detection {
  detection_id: string
  class: string
  confidence: number
  uncertainty: number
  bbox_geo: GeoJSON.Polygon
  area_sqm: number
  image_id: string
  detected_at: string
}

export interface DetectionStatistics {
  total_detections: number
  class_distribution: Record<string, number>
  average_confidence: number
}

export interface DetectionResult {
  mission_id: string
  detections: Detection[]
  statistics: DetectionStatistics
}

export interface DetectRequest {
  mission_id: string
  image_ids: string[]
  conf_threshold?: number
  enable_uncertainty?: boolean
  target_classes?: string[]
}

export interface DetectionTask {
  task_id: string
  status: 'queued' | 'processing' | 'completed' | 'failed'
  progress: number
  result?: {
    num_detections: number
    processing_time_seconds: number
  }
  started_at?: string
  completed_at?: string
  error_message?: string
}
