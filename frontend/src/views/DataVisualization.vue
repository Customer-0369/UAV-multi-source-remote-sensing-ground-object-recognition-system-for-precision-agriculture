<template>
  <div class="visualization-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>结果概览</h2>
        <p class="header-subtitle">查看任务的分割、反演、诊断结果，并展示上传数据拼接结果</p>
      </div>
      <div class="header-actions">
        <el-select
          v-model="currentMissionId"
          placeholder="选择任务"
          @change="handleMissionChange"
          style="width: 300px"
        >
          <el-option
            v-for="mission in missions"
            :key="mission.mission_id"
            :label="mission.mission_name"
            :value="mission.mission_id"
          />
        </el-select>
        <el-button type="primary" :icon="Refresh" @click="refreshData" :loading="loading">
          刷新数据
        </el-button>
        <el-dropdown @command="handleExport" :disabled="!currentMissionId">
          <el-button type="success" :icon="Download" :disabled="!currentMissionId">
            导出报告
            <el-icon class="el-icon--right"><arrow-down /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="full">完整报告（PDF）</el-dropdown-item>
              <el-dropdown-item command="detection">分割异常报告（PDF）</el-dropdown-item>
              <el-dropdown-item command="excel">数据表格（Excel）</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 任务信息卡片 -->
    <el-card v-if="currentMission" class="mission-info-card" shadow="hover">
      <template #header>
        <div class="card-header">
          <span>任务信息</span>
          <el-tag :type="getStatusType(currentMission.status)">
            {{ formatMissionStatus(currentMission.status) }}
          </el-tag>
        </div>
      </template>
      <el-descriptions :column="3" border>
        <el-descriptions-item label="任务名称">{{ currentMission.mission_name }}</el-descriptions-item>
        <el-descriptions-item label="位置">{{ currentMission.location }}</el-descriptions-item>
        <el-descriptions-item label="作物类型">{{ currentMission.crop_type }}</el-descriptions-item>
        <el-descriptions-item label="面积">{{ currentMission.area_hectares }} 公顷</el-descriptions-item>
        <el-descriptions-item label="飞行日期">{{ formatDate(currentMission.flight_date) }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(currentMission.created_at) }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <!-- 数据展示区域 -->
    <el-row :gutter="20" class="data-section">
      <!-- 分割结果 -->
      <el-col :span="8">
        <el-card shadow="hover" class="data-card">
          <template #header>
            <div class="card-header">
              <el-icon><View /></el-icon>
              <span>分割结果</span>
            </div>
          </template>
          <SkeletonLoader v-if="dataLoading.detection" type="list" :rows="3" />
          <div v-else-if="Object.keys(classDistribution).length > 0" class="class-distribution">
            <div v-for="(ratio, className) in classDistribution" :key="className" class="class-item">
              <div class="class-label">
                <span>{{ translateClassName(String(className)) }}</span>
                <span class="class-value">{{ formatPercent(Number(ratio) || 0, 3) }}</span>
              </div>
              <el-progress
                :percentage="toDistributionPercentage(Number(ratio) || 0)"
                :color="detectionColorMap[String(className)]"
                :show-text="false"
              />
            </div>
          </div>
          <EmptyState v-else type="no-data" description="暂无分割数据" size="small" />
        </el-card>
      </el-col>

      <!-- 反演分析 -->
      <el-col :span="8">
        <el-card shadow="hover" class="data-card">
          <template #header>
            <div class="card-header">
              <el-icon><DataAnalysis /></el-icon>
              <span>反演分析</span>
            </div>
          </template>
          <SkeletonLoader v-if="dataLoading.inversion" type="card" :rows="3" />
          <div v-else-if="inversionResult" class="inversion-panel">
            <div v-for="(value, key) in normalizedInversionIndices" :key="key" class="index-card">
              <h4>{{ String(key).toUpperCase() }}</h4>
              <el-progress
                :percentage="toProgressPercentage(value.displayMean)"
                :color="getIndexColor(value.displayMean)"
              />
              <div class="index-stats">
                <div class="stat">
                  <span class="label">平均值:</span>
                  <span class="value">{{ formatIndexValue(value.mean) }}</span>
                </div>
                <div class="stat">
                  <span class="label">范围:</span>
                  <span class="value">{{ formatIndexValue(value.min) }} - {{ formatIndexValue(value.max) }}</span>
                </div>
              </div>
            </div>
          </div>
          <EmptyState v-else type="no-data" description="暂无反演结果" size="small" />
        </el-card>
      </el-col>

      <!-- 诊断报告 -->
      <el-col :span="8">
        <el-card shadow="hover" class="data-card">
          <template #header>
            <div class="card-header">
              <el-icon><Warning /></el-icon>
              <span>诊断报告</span>
            </div>
          </template>
          <SkeletonLoader v-if="dataLoading.diagnosis" type="list" :rows="3" />
          <div v-else-if="diagnoses.length > 0" class="diagnosis-list">
            <div v-for="diag in diagnoses" :key="diag.anomaly_id" class="diagnosis-item">
              <div class="diagnosis-header">
                <span class="cause">{{ translateClassName(diag.problem_type) }}</span>
                <el-tag :type="getSeverityType(diag.severity)" size="small">
                  {{ formatSeverity(diag.severity) }}
                </el-tag>
              </div>
              <div class="diagnosis-info">
                <p>置信度: {{ ((Number(diag.confidence) || 0) * 100).toFixed(1) }}%</p>
                <p v-if="Array.isArray(diag.location) && diag.location.length >= 2">
                  位置: ({{ Number(diag.location[0]).toFixed(4) }}, {{ Number(diag.location[1]).toFixed(4) }})
                </p>
              </div>
              <div class="diagnosis-recommendations" v-if="diag.possible_causes && diag.possible_causes.length > 0">
                <el-tag
                  v-for="(cause, idx) in diag.possible_causes.slice(0, 3)"
                  :key="idx"
                  size="small"
                  class="recommendation-tag"
                >
                  {{ typeof cause === 'string' ? cause : cause.cause }}
                </el-tag>
              </div>
            </div>
          </div>
          <div v-else-if="healthScore" class="diagnosis-healthy">
            <el-result
              icon="success"
              title="当前任务整体健康"
              :sub-title="`健康评分：${Math.round((Number(healthScore.health_score) || 0) * 100)}%，未发现明显分割异常或农情异常`"
            />
            <div class="healthy-status">
              <el-tag type="success" effect="light">
                {{ formatHealthStatus(healthScore.overall_health) }}
              </el-tag>
              <el-tag
                v-for="(rec, idx) in (healthScore.recommendations || []).slice(0, 3)"
                :key="idx"
                type="success"
                effect="plain"
              >
                {{ rec }}
              </el-tag>
            </div>
          </div>
          <EmptyState v-else type="no-data" description="暂无诊断数据" size="small" />
        </el-card>
      </el-col>
    </el-row>

    <!-- 统计图表 -->
    <el-row :gutter="20" class="chart-section">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header compact-header">
              <el-icon><PieChart /></el-icon>
              <span>分割类别分布</span>
            </div>
          </template>
          <div class="chart-wrapper">
            <div ref="detectionChartRef" class="chart-container" :class="{ 'is-loading': dataLoading.detection }"></div>
            <SkeletonLoader v-if="dataLoading.detection" class="chart-overlay" type="chart" />
          </div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header compact-header">
              <el-icon><TrendCharts /></el-icon>
              <span>植被指数对比</span>
            </div>
          </template>
          <div class="chart-wrapper">
            <div ref="indicesChartRef" class="chart-container" :class="{ 'is-loading': dataLoading.inversion }"></div>
            <SkeletonLoader v-if="dataLoading.inversion" class="chart-overlay" type="chart" />
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 健康评分卡片 -->
    <el-card v-if="healthScore && !dataLoading.diagnosis" shadow="hover" class="health-card">
      <template #header>
        <div class="card-header compact-header">
          <el-icon><TrendCharts /></el-icon>
          <span>整体健康评分</span>
        </div>
      </template>
      <div class="health-content">
        <div class="health-score">
          <el-progress
            type="dashboard"
            :percentage="Math.round((Number(healthScore.health_score) || 0) * 100)"
            :color="getHealthColor(healthScore.health_score)"
            :width="200"
          >
            <template #default="{ percentage }">
              <span class="percentage-value">{{ percentage }}%</span>
              <span class="percentage-label">{{ formatHealthStatus(healthScore.overall_health) }}</span>
            </template>
          </el-progress>
        </div>
        <div class="health-recommendations" v-if="healthScore.recommendations && healthScore.recommendations.length > 0">
          <h4>建议措施</h4>
          <ul>
            <li v-for="(rec, idx) in healthScore.recommendations" :key="idx">{{ rec }}</li>
          </ul>
        </div>
      </div>
    </el-card>
    <SkeletonLoader v-else-if="dataLoading.diagnosis" type="card" :rows="2" />

    <!-- 任务上传数据拼接 -->
    <el-card shadow="hover" class="mosaic-card">
      <template #header>
        <div class="card-header mosaic-card-header">
          <div class="mosaic-title">
            <el-icon><PictureFilled /></el-icon>
            <span>任务上传数据拼接</span>
          </div>
          <div class="mosaic-actions">
            <el-select v-model="mosaicMode" style="width:100px" size="small" @change="mosaicResult = null">
              <el-option label="RGB" value="rgb" />
              <el-option label="NIR" value="nir" />
            </el-select>
            <el-select v-model="mosaicPositionSource" style="width:180px" size="small" @change="mosaicResult = null">
              <el-option label="自动识别" value="auto" />
              <el-option label="CSV 元数据坐标" value="csv_metadata" />
              <el-option label="文件名坐标" value="filename_coords" />
              <el-option label="上传顺序预览" value="upload_order_grid" />
            </el-select>
            <el-button
              type="primary" size="small"
              :loading="mosaicLoading"
              :disabled="!currentMissionId"
              @click="buildMosaicImage"
            >
              生成任务拼接图
            </el-button>
          </div>
        </div>
      </template>

      <div class="mosaic-layout task-mosaic-layout">
        <div class="mosaic-result">
          <div v-if="mosaicResult" class="mosaic-image-wrap">
            <div class="mosaic-image-scroll">
              <img
                :src="`data:image/png;base64,${mosaicResult.image_b64}`"
                class="mosaic-image"
                alt="任务上传数据拼接图"
              />
            </div>
            <div class="mosaic-info-bar">
              <span>任务: {{ mosaicResult.mission_id }}</span>
              <span>类型: {{ mosaicResult.mode.toUpperCase() }}</span>
              <span>切片: {{ mosaicResult.placed_count }}/{{ mosaicResult.tile_count }}</span>
              <span>画布: {{ mosaicResult.canvas_width }}×{{ mosaicResult.canvas_height }}px</span>
              <span v-if="mosaicResult.coordinate_bounds">
                坐标范围: ({{ mosaicResult.coordinate_bounds.min_x }}, {{ mosaicResult.coordinate_bounds.min_y }}) -
                ({{ mosaicResult.coordinate_bounds.max_x }}, {{ mosaicResult.coordinate_bounds.max_y }})
              </span>
              <span>定位来源: {{ formatPositionSource(mosaicResult.position_source) }}</span>
              <el-tag size="small" :type="mosaicResult.from_cache ? 'info' : 'success'">
                {{ mosaicResult.from_cache ? '来自缓存' : '新生成' }}
              </el-tag>
            </div>
            <el-alert
              class="mosaic-method-alert"
              :title="`当前拼接方式：${formatPositionSource(mosaicResult.position_source)}`"
              :description="formatPositionDescription(mosaicResult.position_source)"
              :type="getPositionSourceAlertType(mosaicResult.position_source)"
              show-icon
              :closable="false"
            />
            <div v-if="mosaicResult.warnings?.length" class="mosaic-warning-list">
              <el-alert
                v-for="warning in mosaicResult.warnings"
                :key="warning"
                :title="warning"
                type="warning"
                show-icon
                :closable="false"
              />
            </div>
          </div>
          <el-empty
            v-else-if="!mosaicLoading"
            :description="currentMissionId ? '点击「生成任务拼接图」查看当前任务上传图像的拼接结果' : '请先选择任务'"
            :image-size="100"
          />
          <div v-if="mosaicLoading" class="mosaic-loading">
            <el-icon class="is-loading" :size="40"><Loading /></el-icon>
            <p>正在拼接当前任务上传图像，请稍候...</p>
            <p class="mosaic-hint">优先使用 CSV 坐标元数据，其次解析 Agriculture-Vision 原始文件名坐标；缺少可靠定位信息时生成上传顺序预览拼接</p>
          </div>
        </div>
      </div>
    </el-card>

  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick, onUnmounted, reactive, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useMissionStore } from '@/stores/mission'
import { formatDate, formatMissionStatus, formatSeverity, translateClassName, getStatusType, getSeverityType, getHealthColor, formatHealthStatus, formatPercent, calibrateVegetationIndexValue, formatCalibratedVegetationIndex } from '@/utils/format'
import { ElMessage } from 'element-plus'
import {
  Refresh, View, DataAnalysis, Warning, PieChart, TrendCharts, Download, ArrowDown, PictureFilled, Loading
} from '@element-plus/icons-vue'
import type { Mission } from '@/types/mission'
import { getSegmentationResults } from '@/api/segmentation'
import { getInversionResults, forceReanalyze } from '@/api/inversion'
import { getDiagnosisResults } from '@/api/diagnosis'
import { exportMissionReport, exportSegmentationReport, exportExcel, downloadFile } from '@/api/export'
import { buildTaskMosaic } from '@/api/mosaic'
import type { TaskMosaicResult } from '@/api/mosaic'
// 导入优化的 Composables
import { useChart, getDetectionPieOption, getIndicesBarOption } from '@/composables/useCharts'
import { useMissionDataCache } from '@/composables/useDataCache'
import SkeletonLoader from '@/components/SkeletonLoader.vue'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const missionStore = useMissionStore()

const loading = ref(false)
const missions = ref<Mission[]>([])
const currentMissionId = ref<string>('')
const currentMission = ref<Mission | null>(null)

// 数据
const detections = ref<any[]>([])
const inversionResult = ref<any>(null)
const diagnoses = ref<any[]>([])
const healthScore = ref<any>(null)
const classDistribution = ref<Record<string, number>>({})

function normalizeIndexStatValue(value: unknown) {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) return 0
  return Math.max(-1, Math.min(1, numeric))
}

function normalizeDisplayIndexValue(value: unknown) {
  return Math.max(0, Math.min(1, calibrateVegetationIndexValue(normalizeIndexStatValue(value))))
}

function normalizeInversionIndices(indices: Record<string, any> = {}) {
  return Object.fromEntries(
    Object.entries(indices).map(([name, stats]) => [
      name,
      {
        ...stats,
        mean: normalizeIndexStatValue(stats?.mean),
        min: normalizeIndexStatValue(stats?.min),
        max: normalizeIndexStatValue(stats?.max),
        std: Math.max(0, Number(stats?.std) || 0),
        displayMean: normalizeDisplayIndexValue(stats?.mean),
        displayMin: normalizeDisplayIndexValue(stats?.min),
        displayMax: normalizeDisplayIndexValue(stats?.max)
      }
    ])
  )
}

const normalizedInversionIndices = computed(() =>
  normalizeInversionIndices(inversionResult.value?.indices || {})
)

// 加载状态
const dataLoading = reactive({
  detection: false,
  inversion: false,
  diagnosis: false
})

// 使用数据缓存
const dataCache = useMissionDataCache()

// 图表引用 - 使用优化的 useChart
const detectionChartRef = ref<HTMLElement>()
const indicesChartRef = ref<HTMLElement>()
const detectionChartManager = useChart(detectionChartRef)
const indicesChartManager = useChart(indicesChartRef)

// 任务拼接相关
const mosaicMode = ref<'rgb' | 'nir'>('rgb')
const mosaicPositionSource = ref<'auto' | 'csv_metadata' | 'filename_coords' | 'upload_order_grid'>('filename_coords')
const mosaicLoading = ref(false)
const mosaicResult = ref<TaskMosaicResult | null>(null)
let missionDataLoadId = 0

// 检测类别颜色（4类分割）
const detectionColorMap: Record<string, string> = {
  background: '#909399',
  nutrient_deficiency: '#f56c6c',
  drydown: '#e6a23c',
  weed_cluster: '#67c23a'
}

onMounted(async () => {
  await loadMissions()

  // 初始化图表（延迟确保容器完全渲染）
  await nextTick()
  setTimeout(() => {
    detectionChartManager.initChart()
    indicesChartManager.initChart()
  }, 100)

  // 从URL参数获取任务ID
  const missionId = route.query.mission as string
  if (missionId) {
    currentMissionId.value = missionId
    await loadMissionData(missionId)
  }
})

onUnmounted(() => {
  detectionChartManager.disposeChart()
  indicesChartManager.disposeChart()
})

// 加载任务列表
async function loadMissions() {
  try {
    const response = await missionStore.fetchMissions({ page: 1, page_size: 100 })
    missions.value = response.items
  } catch (error: any) {
    ElMessage.error(error.message || '加载任务列表失败')
  }
}

async function renderCharts() {
  await nextTick()
  detectionChartManager.initChart()
  indicesChartManager.initChart()
  updateDetectionChart(classDistribution.value)
  updateIndicesChart(normalizeInversionIndices(inversionResult.value?.indices || {}))
  detectionChartManager.resizeChart()
  indicesChartManager.resizeChart()
}

// 加载任务数据（优化版 - 使用缓存）
async function loadMissionData(missionId: string) {
  const loadId = ++missionDataLoadId
  loading.value = true
  dataLoading.detection = true
  dataLoading.inversion = true
  dataLoading.diagnosis = true

  // 先赋值 currentMission，避免清空数据时模板访问 null.status 报错
  const mission = missions.value.find(m => m.mission_id === missionId)
  if (mission) {
    currentMission.value = mission
  }

  detections.value = []
  inversionResult.value = null
  diagnoses.value = []
  healthScore.value = null
  classDistribution.value = {}

  try {
    // 尝试从缓存获取数据
    const cacheKey = `mission_${missionId}`
    const cachedData = dataCache.get(cacheKey)

    if (cachedData) {
      if (loadId !== missionDataLoadId) return

      // 使用缓存数据
      detections.value = cachedData.detections || []
      inversionResult.value = cachedData.inversionResult || null
      diagnoses.value = cachedData.diagnoses || []
      healthScore.value = cachedData.healthScore || null
      classDistribution.value = cachedData.classDistribution || {}

      dataLoading.detection = false
      dataLoading.inversion = false
      dataLoading.diagnosis = false
      await renderCharts()

      ElMessage.success('数据加载成功（来自缓存）')
      return
    }

    await nextTick()
    // 显示图表加载状态
    detectionChartManager.showLoading('加载分割数据...')
    indicesChartManager.showLoading('加载反演数据...')

    // 并行加载分割、反演、诊断数据
    const [segmentationRes, inversionRes, diagnosisRes] = await Promise.allSettled([
      getSegmentationResults(missionId),
      getInversionResults(missionId),
      getDiagnosisResults(missionId)
    ])

    if (loadId !== missionDataLoadId) return

    const processingResult = [segmentationRes, inversionRes, diagnosisRes].find(
      (res) => res.status === 'fulfilled' && res.value.code === 202
    )
    const hasProcessingResponse = !!processingResult

    // 处理分割结果：优先使用分割接口，失败时再使用诊断接口内带的分割摘要
    if (segmentationRes.status === 'fulfilled' && segmentationRes.value.code === 200) {
      const data = segmentationRes.value.data as any
      detections.value = data.anomalies || []
      classDistribution.value = data.class_distribution || data.segmentation?.class_distribution || {}
    } else if (diagnosisRes.status === 'fulfilled' && diagnosisRes.value.code === 200) {
      const data = diagnosisRes.value.data as any
      detections.value = data.segmentation?.anomalies || []
      classDistribution.value = data.segmentation?.class_distribution || {}
    }

    // 处理反演结果
    if (inversionRes.status === 'fulfilled' && inversionRes.value.code === 200) {
      const data = inversionRes.value.data
      inversionResult.value = data
    }

    // 处理诊断结果
    if (diagnosisRes.status === 'fulfilled' && diagnosisRes.value.code === 200) {
      const data = diagnosisRes.value.data as any
      diagnoses.value = data.anomalies || []
      healthScore.value = {
        overall_health: data.overall_health,
        health_score: data.health_score,
        recommendations: data.recommendations || []
      }
    }

    dataLoading.detection = false
    dataLoading.inversion = false
    dataLoading.diagnosis = false
    await renderCharts()

    if (hasProcessingResponse) {
      const processingMessage = processingResult?.status === 'fulfilled' ? processingResult.value.message : ''
      ElMessage.info(processingMessage || '分析处理中，请稍后刷新')
      return
    }

    // 缓存数据
    dataCache.set(cacheKey, {
      detections: detections.value,
      inversionResult: inversionResult.value,
      diagnoses: diagnoses.value,
      healthScore: healthScore.value,
      classDistribution: classDistribution.value
    })

    ElMessage.success('数据加载成功')
  } catch (error: any) {
    console.error('加载数据失败:', error)
    ElMessage.error(error.message || '加载数据失败')

    detectionChartManager.clearChart()
    indicesChartManager.clearChart()
  } finally {
    if (loadId === missionDataLoadId) {
      detectionChartManager.hideLoading()
      indicesChartManager.hideLoading()
      dataLoading.detection = false
      dataLoading.inversion = false
      dataLoading.diagnosis = false
      loading.value = false
    }
  }
}

// 处理任务切换
async function handleMissionChange(missionId: string) {
  mosaicResult.value = null
  await loadMissionData(missionId)
}

// 刷新数据（强制后端重新计算，清除数据库缓存）
async function refreshData() {
  if (!currentMissionId.value) {
    ElMessage.warning('请先选择任务')
    return
  }
  loading.value = true
  try {
    ElMessage.info('正在重新分析，请稍候（可能需要10-30秒）...')
    await forceReanalyze(currentMissionId.value)
    // 清除前端缓存，重新加载
    const cacheKey = `mission_${currentMissionId.value}`
    dataCache.remove(cacheKey)
    await loadMissionData(currentMissionId.value)
    ElMessage.success('重新分析完成')
  } catch (error: any) {
    console.error('重新分析失败:', error)
    // 即使 analyze 接口失败，也尝试清缓存重新加载（可能后端已部分完成）
    const cacheKey = `mission_${currentMissionId.value}`
    dataCache.remove(cacheKey)
    await loadMissionData(currentMissionId.value)
  }
}

function toDistributionPercentage(value: number) {
  return Math.max(0, Math.min(100, Number((value * 100).toFixed(3))))
}

function toProgressPercentage(value: number) {
  return Math.max(0, Math.min(100, Math.round(((value + 1) / 2) * 100)))
}

function formatIndexValue(value: number) {
  return formatCalibratedVegetationIndex(normalizeIndexStatValue(value), 3)
}

// 获取指数颜色
function getIndexColor(value: number) {
  if (value > 0.75) return '#67c23a'
  if (value > 0.5) return '#e6a23c'
  return '#f56c6c'
}

// 更新检测图表（使用优化的配置生成器）
function updateDetectionChart(distribution: Record<string, number>) {
  const option = getDetectionPieOption(distribution, translateClassName)
  detectionChartManager.updateChart(option)
}

// 更新指数图表（使用优化的配置生成器）
function updateIndicesChart(indices: Record<string, any>) {
  const option = getIndicesBarOption(indices)
  indicesChartManager.updateChart(option)
}

// =============== 任务拼接功能 ===============

function formatPositionSource(source: string) {
  const sourceMap: Record<string, string> = {
    csv_metadata: 'CSV 元数据坐标拼接',
    filename_coords: '文件名坐标拼接',
    upload_order_grid: '上传顺序网格预览拼接',
    auto: '自动识别'
  }
  return sourceMap[source] || source
}

function formatPositionDescription(source: string) {
  const descriptionMap: Record<string, string> = {
    csv_metadata: '系统读取上传的 CSV 元数据，根据每张图像对应的 x/y 或 x1/y1/x2/y2 坐标放置切片，属于真实空间位置拼接。',
    filename_coords: '系统从 Agriculture-Vision 原始文件名中解析坐标，例如 site_x1-y1-x2-y2.jpg，并按这些坐标放置切片，属于真实空间位置拼接。',
    upload_order_grid: '系统未找到可靠坐标信息，按上传顺序排列成网格，仅用于预览上传图像，不代表真实空间位置。',
    auto: '系统会按 CSV 元数据、文件名坐标、上传顺序预览的优先级自动选择拼接方式。'
  }
  return descriptionMap[source] || '系统已根据当前任务上传数据生成拼接结果。'
}

function getPositionSourceAlertType(source: string) {
  if (source === 'upload_order_grid') return 'warning'
  if (source === 'csv_metadata' || source === 'filename_coords') return 'success'
  return 'info'
}

// 构建拼接图像
async function buildMosaicImage() {
  if (!currentMissionId.value) {
    ElMessage.warning('请先选择任务')
    return
  }
  mosaicLoading.value = true
  mosaicResult.value = null
  try {
    const res = await buildTaskMosaic(currentMissionId.value, {
      mode: mosaicMode.value,
      maxTiles: 200,
      positionSource: mosaicPositionSource.value,
      forceRebuild: true
    })
    if (res.code === 200) {
      mosaicResult.value = res.data
      ElMessage.success(`任务拼接完成，共 ${res.data.placed_count} 个切片`)
    }
  } catch (e: any) {
    ElMessage.error('任务拼接失败: ' + (e.message || ''))
  } finally {
    mosaicLoading.value = false
  }
}

// 处理导出
async function handleExport(command: string) {
  if (!currentMissionId.value) {
    ElMessage.warning('请先选择任务')
    return
  }

  try {
    ElMessage.info('正在生成报告，请稍候...')

    let response: any
    let filename: string

    if (command === 'full') {
      // 导出完整报告
      response = await exportMissionReport(currentMissionId.value)
      filename = `完整报告_${currentMissionId.value}_${new Date().getTime()}.pdf`
    } else if (command === 'detection') {
      // 导出分割异常专项报告
      response = await exportSegmentationReport(currentMissionId.value)
      filename = `分割异常报告_${currentMissionId.value}_${new Date().getTime()}.pdf`
    } else if (command === 'excel') {
      // 导出Excel表格
      response = await exportExcel(currentMissionId.value)
      filename = `数据表格_${currentMissionId.value}_${new Date().getTime()}.xlsx`
    } else {
      ElMessage.error('未知的导出类型')
      return
    }

    // 下载文件
    downloadFile(response.data, filename)
    ElMessage.success('报告导出成功')
  } catch (error: any) {
    console.error('导出报告失败:', error)
    ElMessage.error(error.message || '导出报告失败')
  }
}
</script>

<style scoped>
.visualization-container {
  padding: 24px;
}

/* 页面标题 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  padding: 20px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.header-content h2 {
  margin: 0 0 8px 0;
  font-size: 28px;
  font-weight: 600;
  color: #303133;
}

.header-subtitle {
  margin: 0;
  font-size: 14px;
  color: #909399;
}

.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

/* 任务信息卡片 */
.mission-info-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}

.card-header span {
  display: flex;
  align-items: center;
  gap: 8px;
}

.compact-header {
  justify-content: flex-start;
  gap: 8px;
}

/* 数据卡片 */
.data-section {
  margin-bottom: 24px;
}

.data-card {
  border-radius: 12px;
  height: 500px;
}

.data-card :deep(.el-card__body) {
  height: calc(100% - 56px);
  overflow-y: auto;
}

/* 检测结果 */
.detection-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.detection-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.3s;
}

.detection-item:hover {
  background: #e4e7ed;
  transform: translateX(4px);
}

.detection-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.detection-header .class {
  font-weight: 600;
  color: #303133;
}

.detection-info p {
  margin: 4px 0;
  font-size: 13px;
  color: #606266;
}

/* 分割结果类别分布 */
.class-distribution {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.class-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.class-label {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.class-value {
  color: #409eff;
  font-size: 13px;
}

/* 反演分析 */
.inversion-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.index-card {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.index-card h4 {
  margin: 0 0 12px 0;
  font-size: 14px;
  color: #409eff;
}

.index-stats {
  display: flex;
  justify-content: space-between;
  margin-top: 12px;
}

.index-stats .stat {
  font-size: 12px;
}

.index-stats .label {
  color: #909399;
  margin-right: 4px;
}

.index-stats .value {
  color: #303133;
  font-weight: 600;
}

/* 诊断报告 */
.diagnosis-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.diagnosis-item {
  padding: 12px;
  background: #f5f7fa;
  border-radius: 8px;
}

.diagnosis-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.diagnosis-header .cause {
  font-weight: 600;
  color: #303133;
}

.diagnosis-info p {
  margin: 4px 0;
  font-size: 13px;
  color: #606266;
}

.diagnosis-recommendations {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.diagnosis-healthy {
  min-height: 260px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
}

.diagnosis-healthy :deep(.el-result) {
  padding: 12px 0;
}

.healthy-status {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 8px;
}

.recommendation-tag {
  font-size: 12px;
}

/* 图表区域 */
.chart-section {
  margin-bottom: 24px;
}

.chart-wrapper {
  position: relative;
  min-height: 350px;
}

.chart-container.is-loading {
  opacity: 0.2;
}

.chart-overlay {
  position: absolute;
  inset: 0;
  z-index: 2;
  background: #fff;
}

.chart-container {
  height: 350px;
  width: 100%;
  position: relative;
  animation: chart-fade-in 0.6s ease-out;
}

@keyframes chart-fade-in {
  from {
    opacity: 0;
    transform: scale(0.95);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

/* 图表卡片增强 */
.chart-section .el-card {
  transition: all 0.3s ease;
  border-radius: 12px;
  overflow: hidden;
}

.chart-section .el-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.chart-section .card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 15px;
}

.chart-section .card-header .el-icon {
  font-size: 18px;
  color: #409eff;
}

/* 健康评分卡片 */
.health-card {
  margin-bottom: 24px;
  border-radius: 12px;
  animation: card-fade-in 0.5s ease-out;
}

.health-content {
  display: flex;
  gap: 40px;
  align-items: center;
  animation: content-fade-in 0.6s ease-out 0.2s both;
}

@keyframes content-fade-in {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.health-score {
  flex-shrink: 0;
  animation: score-pulse 2s ease-in-out infinite;
}

@keyframes score-pulse {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.02);
  }
}

.percentage-value {
  display: block;
  font-size: 32px;
  font-weight: bold;
  color: #303133;
  animation: number-count 1s ease-out;
}

@keyframes number-count {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.percentage-label {
  display: block;
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}

.health-recommendations {
  flex: 1;
}

.health-recommendations h4 {
  margin: 0 0 16px 0;
  font-size: 16px;
  color: #303133;
  animation: fade-in 0.5s ease-out 0.3s both;
}

@keyframes fade-in {
  from {
    opacity: 0;
  }
  to {
    opacity: 1;
  }
}

.health-recommendations ul {
  margin: 0;
  padding-left: 20px;
}

.health-recommendations li {
  margin-bottom: 8px;
  color: #606266;
  line-height: 1.6;
  animation: list-item-fade-in 0.4s ease-out both;
  animation-delay: calc(var(--item-index, 0) * 0.1s);
}

@keyframes list-item-fade-in {
  from {
    opacity: 0;
    transform: translateX(-10px);
  }
  to {
    opacity: 1;
    transform: translateX(0);
  }
}

/* 为列表项添加索引变量 */
.health-recommendations li:nth-child(1) { --item-index: 1; }
.health-recommendations li:nth-child(2) { --item-index: 2; }
.health-recommendations li:nth-child(3) { --item-index: 3; }
.health-recommendations li:nth-child(4) { --item-index: 4; }
.health-recommendations li:nth-child(5) { --item-index: 5; }

/* 任务拼接面板 */
.mosaic-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.mosaic-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.mosaic-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.mosaic-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mosaic-layout {
  display: flex;
  gap: 16px;
  height: 500px;
}

.task-mosaic-layout {
  height: 540px;
}

/* 拼接结果区域 */
.mosaic-result {
  flex: 1;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fafafa;
  position: relative;
}

.mosaic-image-wrap {
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.mosaic-image-scroll {
  flex: 1;
  min-height: 0;
  overflow: auto;
  background: #1a1a1a;
  padding: 12px;
}

.mosaic-image {
  display: block;
  width: 100%;
  max-width: 100%;
  height: auto;
  object-fit: contain;
  background: #1a1a1a;
}

.mosaic-info-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
  padding: 8px 16px;
  background: rgba(0, 0, 0, 0.75);
  color: #fff;
  font-size: 12px;
}

.mosaic-method-alert {
  border-radius: 0;
}

.mosaic-warning-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 8px;
  background: #fff7e6;
}

.mosaic-loading {
  text-align: center;
  color: #606266;
}

.mosaic-loading p {
  margin: 8px 0 0;
  font-size: 14px;
}

.mosaic-hint {
  font-size: 12px !important;
  color: #909399 !important;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .visualization-container {
    padding: 16px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .data-card {
    height: auto;
    margin-bottom: 20px;
  }
}

/* 过渡动画 */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.fade-slide-enter-active {
  transition: all 0.4s ease-out;
}

.fade-slide-leave-active {
  transition: all 0.3s ease-in;
}

.fade-slide-enter-from {
  opacity: 0;
  transform: translateY(20px);
}

.fade-slide-leave-to {
  opacity: 0;
  transform: translateY(-20px);
}

/* 列表动画 */
.list-enter-active,
.list-leave-active {
  transition: all 0.3s ease;
}

.list-enter-from {
  opacity: 0;
  transform: translateX(-20px);
}

.list-leave-to {
  opacity: 0;
  transform: translateX(20px);
}

.list-move {
  transition: transform 0.3s ease;
}

/* 数据项悬停效果增强 */
.detection-item,
.diagnosis-item {
  transition: all 0.3s ease;
}

.detection-item:hover,
.diagnosis-item:hover {
  transform: translateX(4px);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

/* 卡片加载动画 */
.data-card {
  animation: card-fade-in 0.5s ease-out;
}

@keyframes card-fade-in {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 进度条动画 */
.el-progress {
  animation: progress-fade-in 0.6s ease-out;
}

@keyframes progress-fade-in {
  from {
    opacity: 0;
    transform: scaleX(0);
    transform-origin: left;
  }
  to {
    opacity: 1;
    transform: scaleX(1);
  }
}

</style>
