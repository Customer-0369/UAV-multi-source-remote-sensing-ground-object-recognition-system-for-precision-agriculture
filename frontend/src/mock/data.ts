// Mock数据 - 用于快速演示

import type { Mission } from '@/types/mission'
import type { Detection, DetectionResult } from '@/types/detection'

// 模拟任务数据
export const mockMissions: Mission[] = [
  {
    mission_id: 'mission_001',
    mission_name: '东区小麦田监测',
    flight_date: '2024-03-15T08:30:00Z',
    area_hectares: 25.5,
    status: 'completed',
    location: '山东省济南市',
    crop_type: '小麦',
    created_at: '2024-03-15T08:00:00Z',
    updated_at: '2024-03-15T10:30:00Z'
  },
  {
    mission_id: 'mission_002',
    mission_name: '西区玉米田监测',
    flight_date: '2024-03-16T09:00:00Z',
    area_hectares: 32.8,
    status: 'completed',
    location: '山东省济南市',
    crop_type: '玉米',
    created_at: '2024-03-16T08:30:00Z',
    updated_at: '2024-03-16T11:00:00Z'
  },
  {
    mission_id: 'mission_003',
    mission_name: '南区水稻田监测',
    flight_date: '2024-03-17T07:45:00Z',
    area_hectares: 18.3,
    status: 'processing',
    location: '江苏省南京市',
    crop_type: '水稻',
    created_at: '2024-03-17T07:00:00Z',
    updated_at: '2024-03-17T09:00:00Z'
  },
  {
    mission_id: 'mission_004',
    mission_name: '北区大豆田监测',
    flight_date: '2024-03-18T08:15:00Z',
    area_hectares: 41.2,
    status: 'completed',
    location: '黑龙江省哈尔滨市',
    crop_type: '大豆',
    created_at: '2024-03-18T07:30:00Z',
    updated_at: '2024-03-18T10:45:00Z'
  },
  {
    mission_id: 'mission_005',
    mission_name: '中心试验田监测',
    flight_date: '2024-03-19T09:30:00Z',
    area_hectares: 15.7,
    status: 'created',
    location: '河南省郑州市',
    crop_type: '小麦',
    created_at: '2024-03-19T09:00:00Z',
    updated_at: '2024-03-19T09:30:00Z'
  }
]

// 模拟检测结果
const mockDetections: Detection[] = [
  {
    detection_id: 'det_001',
    class: 'healthy_crop',
    confidence: 0.95,
    uncertainty: 0.05,
    bbox_geo: {
      type: 'Polygon',
      coordinates: [[[120.5, 36.2], [120.51, 36.2], [120.51, 36.21], [120.5, 36.21], [120.5, 36.2]]]
    },
    area_sqm: 120.5,
    image_id: 'img_001',
    detected_at: '2024-03-15T10:00:00Z'
  },
  {
    detection_id: 'det_002',
    class: 'disease_area',
    confidence: 0.88,
    uncertainty: 0.12,
    bbox_geo: {
      type: 'Polygon',
      coordinates: [[[120.52, 36.22], [120.53, 36.22], [120.53, 36.23], [120.52, 36.23], [120.52, 36.22]]]
    },
    area_sqm: 95.2,
    image_id: 'img_002',
    detected_at: '2024-03-15T10:05:00Z'
  },
  {
    detection_id: 'det_003',
    class: 'weed_cluster',
    confidence: 0.92,
    uncertainty: 0.08,
    bbox_geo: {
      type: 'Polygon',
      coordinates: [[[120.54, 36.24], [120.55, 36.24], [120.55, 36.25], [120.54, 36.25], [120.54, 36.24]]]
    },
    area_sqm: 68.7,
    image_id: 'img_003',
    detected_at: '2024-03-15T10:10:00Z'
  }
]

export const mockDetectionResults: Record<string, DetectionResult> = {
  mission_001: {
    mission_id: 'mission_001',
    detections: mockDetections,
    statistics: {
      total_detections: mockDetections.length,
      class_distribution: {
        healthy_crop: 1,
        disease_area: 1,
        weed_cluster: 1
      },
      average_confidence: 0.9167
    }
  }
}

// 模拟反演结果
export const mockInversionResults = {
  mission_001: {
    mission_id: 'mission_001',
    indices: {
      ndvi: {
        mean: 0.72,
        std: 0.15,
        min: 0.35,
        max: 0.89,
        data: Array.from({ length: 30 }, (_, i) => ({
          date: new Date(2024, 2, i + 1).toISOString(),
          value: 0.6 + Math.random() * 0.2
        }))
      },
      evi2: {
        mean: 0.68,
        std: 0.12,
        min: 0.42,
        max: 0.85
      },
      savi: {
        mean: 0.65,
        std: 0.14,
        min: 0.38,
        max: 0.82
      }
    },
    anomalies: [
      {
        anomaly_id: 'anom_001',
        location: [120.52, 36.22],
        severity: 'high',
        index_type: 'ndvi',
        value: 0.35,
        description: 'NDVI值异常偏低，可能存在病害或水分胁迫'
      },
      {
        anomaly_id: 'anom_002',
        location: [120.54, 36.24],
        severity: 'medium',
        index_type: 'ndvi',
        value: 0.48,
        description: 'NDVI值低于正常范围，需要关注'
      }
    ]
  }
}

// 模拟诊断结果
export const mockDiagnosisResults = {
  mission_001: {
    mission_id: 'mission_001',
    diagnosis_id: 'diag_001',
    anomalies: [
      {
        anomaly_id: 'anom_001',
        location: [120.52, 36.22],
        severity: 'high',
        possible_causes: [
          {
            cause: '病虫害',
            confidence: 0.85,
            evidence: ['NDVI骤降', '检测到病害区域', '空间位置重叠'],
            recommendation: '建议立即进行病虫害防治，使用生物农药或化学农药'
          },
          {
            cause: '水分胁迫',
            confidence: 0.65,
            evidence: ['NDWI偏低', 'NDVI缓降'],
            recommendation: '检查灌溉系统，适当增加灌溉频次'
          }
        ]
      }
    ],
    overall_health: 'good',
    health_score: 78,
    recommendations: [
      '20.52, 36.22），存在病害风险',
      '建议在未来3-5天内进行病虫害防治',
      '保持正常灌溉，监测土壤湿度'
    ],
    created_at: '2024-03-15T11:00:00Z'
  }
}

// 统计数据
export const mockStats = {
  totalMissions: 5,
  completedMissions: 3,
  processingMissions: 1,
  totalAlerts: 8,
  totalArea: 133.5,
  avgHealthScore: 75
}
