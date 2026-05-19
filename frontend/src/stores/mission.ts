// 任务状态管理

import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as missionApi from '@/api/missions'
import * as detectionApi from '@/api/detection'
import * as inversionApi from '@/api/inversion'
import * as diagnosisApi from '@/api/diagnosis'
import type { Mission, MissionDetail, CreateMissionRequest, UpdateMissionRequest } from '@/types/mission'
import type { Detection } from '@/types/detection'
import type { InversionResult } from '@/types/inversion'
import type { Diagnosis } from '@/types/diagnosis'

export const useMissionStore = defineStore('mission', () => {
  const missions = ref<Mission[]>([])
  const currentMission = ref<MissionDetail | null>(null)
  const detections = ref<Detection[]>([])
  const inversionResult = ref<InversionResult | null>(null)
  const diagnoses = ref<Diagnosis[]>([])
  const loading = ref(false)

  /**
   * 获取任务列表
   */
  async function fetchMissions(params?: any) {
    loading.value = true
    try {
      const response = await missionApi.getMissions(params)
      missions.value = response.data.items
      return response.data
    } catch (error) {
      // 使用Mock数据
      console.warn('使用Mock任务数据')
      const mockMissions: Mission[] = [
        {
          mission_id: 'mission-001',
          mission_name: '农田A区春季监测',
          location: '农田A区',
          crop_type: '小麦',
          flight_date: '2024-03-15T08:00:00Z',
          status: 'completed',
          area_hectares: 50.5,
          mission_metadata: {
            location_source: 'filename_coords'
          },
          created_at: '2024-03-15T07:00:00Z',
          updated_at: '2024-03-15T09:00:00Z'
        },
        {
          mission_id: 'mission-002',
          mission_name: '农田B区夏季监测',
          location: '农田B区',
          crop_type: '玉米',
          flight_date: '2024-06-20T09:00:00Z',
          status: 'completed',
          area_hectares: 38.2,
          mission_metadata: {
            location_source: 'csv_metadata',
            csv_filename: 'field_b_metadata.csv'
          },
          created_at: '2024-06-20T08:00:00Z',
          updated_at: '2024-06-20T10:00:00Z'
        },
        {
          mission_id: 'mission-003',
          mission_name: '农田C区秋季监测',
          location: '农田C区',
          crop_type: '水稻',
          flight_date: '2024-09-10T08:30:00Z',
          status: 'processing',
          area_hectares: 42.8,
          mission_metadata: {
            location_source: 'none'
          },
          created_at: '2024-09-10T07:30:00Z',
          updated_at: '2024-09-10T08:30:00Z'
        }
      ]

      missions.value = mockMissions
      return {
        items: mockMissions,
        total: mockMissions.length,
        page: 1,
        page_size: 20,
        total_pages: 1
      }
    } finally {
      loading.value = false
    }
  }

  /**
   * 获取任务详情
   */
  async function fetchMissionDetail(missionId: string) {
    loading.value = true
    try {
      const response = await missionApi.getMissionDetail(missionId)
      currentMission.value = response.data
      return response.data
    } finally {
      loading.value = false
    }
  }

  /**
   * 创建任务
   */
  async function createMission(data: CreateMissionRequest) {
    const response = await missionApi.createMission(data)
    await fetchMissions()
    return response.data
  }

  /**
   * 更新任务
   */
  async function updateMission(missionId: string, data: UpdateMissionRequest) {
    const response = await missionApi.updateMission(missionId, data)
    await fetchMissions()
    return response.data
  }

  /**
   * 删除任务
   */
  async function deleteMission(missionId: string) {
    await missionApi.deleteMission(missionId)
    await fetchMissions()
  }

  /**
   * 获取检测结果
   */
  async function fetchDetectionResults(missionId: string, params?: any) {
    const response = await detectionApi.getDetectionResults(missionId, params)
    detections.value = response.data.detections
    return response.data
  }

  /**
   * 获取反演结果
   */
  async function fetchInversionResults(missionId: string) {
    const response = await inversionApi.getInversionResults(missionId)
    inversionResult.value = response.data
    return response.data
  }

  /**
   * 获取诊断结果
   */
  async function fetchDiagnosisResults(missionId: string) {
    const response = await diagnosisApi.getDiagnosisResults(missionId)
    diagnoses.value = response.data.diagnoses
    return response.data
  }

  /**
   * 清空当前任务数据
   */
  function clearCurrentMission() {
    currentMission.value = null
    detections.value = []
    inversionResult.value = null
    diagnoses.value = []
  }

  return {
    missions,
    currentMission,
    detections,
    inversionResult,
    diagnoses,
    loading,
    fetchMissions,
    fetchMissionDetail,
    createMission,
    updateMission,
    deleteMission,
    fetchDetectionResults,
    fetchInversionResults,
    fetchDiagnosisResults,
    clearCurrentMission
  }
})
