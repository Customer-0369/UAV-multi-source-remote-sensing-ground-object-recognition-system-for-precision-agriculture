// 诊断相关类型定义

export interface Diagnosis {
  region_id: string
  geometry: GeoJSON.Polygon
  area_hectares: number
  primary_cause: string
  cause_category: 'environmental' | 'biological' | 'human_activity' | 'unknown'
  confidence: number
  evidence: string[]
  related_detections: RelatedDetection[]
  recommendations: string[]
  severity: 'high' | 'medium' | 'low'
  timestamp: string
}

export interface RelatedDetection {
  class: string
  confidence: number
  distance_meters?: number
  iou?: number
}

export interface DiagnosisSummary {
  cause_distribution: Record<string, number>
  severity_distribution: Record<string, number>
  average_confidence: number
  total_affected_area_hectares: number
}

export interface DiagnosisResult {
  mission_id: string
  diagnoses: Diagnosis[]
  summary: DiagnosisSummary
}

export interface TriggerDiagnosisRequest {
  mission_id: string
  anomaly_threshold?: number
  async_mode?: boolean
}

// 预警相关类型定义

export interface Alert {
  alert_id: string
  mission_id: string
  alert_type: 'crop_stress' | 'pest_disease' | 'water_stress' | 'mechanical_damage'
  severity: number
  title: string
  description: string
  affected_area: GeoJSON.Polygon
  diagnosis?: {
    primary_cause: string
    confidence: number
  }
  status: 'unread' | 'read' | 'resolved'
  created_at: string
  read_at?: string
  resolved_at?: string
}

export interface AlertRule {
  rule_id?: string
  rule_name: string
  condition: AlertCondition
  severity: number
  notification_channels: string[]
  enabled?: boolean
}

export interface AlertCondition {
  parameter: string
  operator: 'increase' | 'decrease' | 'above' | 'below'
  threshold: number
  duration_days?: number
}
