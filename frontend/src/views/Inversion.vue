<template>
  <div class="inversion-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>农情反演</h2>
        <p class="header-subtitle">多光谱植被指数计算与分析</p>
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
      </div>
    </div>

    <!-- 植被指数卡片 -->
    <el-row :gutter="20" class="indices-section">
      <el-col :span="6" v-for="(value, key) in indices" :key="key">
        <el-card shadow="hover" class="index-card">
          <div class="index-header">
            <h3>{{ String(key).toUpperCase() }}</h3>
            <el-tag :type="getIndexType(value.displayMean)">{{ getIndexStatus(value.displayMean) }}</el-tag>
          </div>
          <div class="index-progress">
            <el-progress
              type="circle"
              :percentage="toProgressPercentage(value.displayMean)"
              :color="getIndexColor(value.displayMean)"
              :width="120"
            >
              <template #default="{ percentage }">
                <span class="percentage-value">{{ percentage }}%</span>
              </template>
            </el-progress>
          </div>
          <div class="index-stats">
            <div class="stat-row">
              <span class="label">平均值:</span>
              <span class="value">{{ formatIndexValue(value.mean) }}</span>
            </div>
            <div class="stat-row">
              <span class="label">最小值:</span>
              <span class="value">{{ formatIndexValue(value.min) }}</span>
            </div>
            <div class="stat-row">
              <span class="label">最大值:</span>
              <span class="value">{{ formatIndexValue(value.max) }}</span>
            </div>
            <div class="stat-row">
              <span class="label">标准差:</span>
              <span class="value">{{ formatIndexStdValue(value.mean, value.std) }}</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表展示 -->
    <el-row :gutter="20" class="chart-section">
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><TrendCharts /></el-icon>
              <span>植被指数对比</span>
            </div>
          </template>
          <div ref="indicesChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      <el-col :span="12">
        <el-card shadow="hover">
          <template #header>
            <div class="card-header">
              <el-icon><DataLine /></el-icon>
              <span>指数分布</span>
            </div>
          </template>
          <div ref="distributionChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 详细信息 -->
    <el-card shadow="hover" class="info-card">
      <template #header>
        <div class="card-header">
          <el-icon><InfoFilled /></el-icon>
          <span>指数说明</span>
        </div>
      </template>
      <el-descriptions :column="1" border>
        <el-descriptions-item label="NDVI (归一化植被指数)">
          反映植被生长状态和植被覆盖度，范围 -1 到 1，值越高表示植被越茂盛
        </el-descriptions-item>
        <el-descriptions-item label="EVI2 (双波段增强植被指数)">
          在仅使用近红外与红光波段的条件下增强植被响应，较适合当前任务数据，且比传统 EVI 更稳定
        </el-descriptions-item>
        <el-descriptions-item label="SAVI (土壤调节植被指数)">
          考虑土壤背景影响的植被指数，适用于植被覆盖度较低的区域
        </el-descriptions-item>
        <el-descriptions-item label="GNDVI (绿色归一化植被指数)">
          使用绿光波段的植被指数，对叶绿素含量敏感，适用于作物生长监测
        </el-descriptions-item>
      </el-descriptions>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { useMissionStore } from '@/stores/mission'
import { ElMessage } from 'element-plus'
import { Refresh, TrendCharts, DataLine, InfoFilled } from '@element-plus/icons-vue'
import type { Mission } from '@/types/mission'
import { useChart, getIndicesBarOption } from '@/composables/useCharts'
import { getInversionResults } from '@/api/inversion'
import { calibrateVegetationIndexValue, calibrateVegetationIndexSpread, formatCalibratedVegetationIndex } from '@/utils/format'

const route = useRoute()
const missionStore = useMissionStore()

const loading = ref(false)
const missions = ref<Mission[]>([])
const currentMissionId = ref<string>('')
const inversionResult = ref<any>(null)

function normalizeIndexValue(value: unknown) {
  const numeric = Number(value)
  if (!Number.isFinite(numeric)) return 0
  return Math.max(-1, Math.min(1, numeric))
}

function buildDisplayStats(stats: any = {}) {
  const mean = normalizeIndexValue(stats?.mean)
  const min = normalizeIndexValue(stats?.min)
  const max = normalizeIndexValue(stats?.max)
  const std = Math.max(0, Number(stats?.std) || 0)

  return {
    ...stats,
    mean,
    min,
    max,
    std,
    displayMean: Math.max(0, Math.min(1, calibrateVegetationIndexValue(mean))),
    displayMin: Math.max(0, Math.min(1, calibrateVegetationIndexValue(min))),
    displayMax: Math.max(0, Math.min(1, calibrateVegetationIndexValue(max))),
    displayStd: Math.max(0, Math.min(1, calibrateVegetationIndexSpread(mean, std)))
  }
}

const indices = computed(() => {
  const rawIndices = inversionResult.value?.indices || {}
  return Object.fromEntries(
    Object.entries(rawIndices).map(([key, value]) => [key, buildDisplayStats(value)])
  )
})

// 图表引用
const indicesChartRef = ref<HTMLElement>()
const distributionChartRef = ref<HTMLElement>()
const indicesChartManager = useChart(indicesChartRef)
const distributionChartManager = useChart(distributionChartRef)

onMounted(async () => {
  await loadMissions()

  await nextTick()
  indicesChartManager.initChart()
  distributionChartManager.initChart()

  const missionId = route.query.mission as string
  if (missionId) {
    currentMissionId.value = missionId
    await loadInversionData(missionId)
  }
})

onUnmounted(() => {
  indicesChartManager.disposeChart()
  distributionChartManager.disposeChart()
})

async function loadMissions() {
  try {
    const response = await missionStore.fetchMissions({ page: 1, page_size: 100 })
    missions.value = response.items
  } catch (error: any) {
    ElMessage.error(error.message || '加载任务列表失败')
  }
}

async function loadInversionData(missionId: string) {
  loading.value = true
  try {
    const response = await getInversionResults(missionId)
    if (response.code === 200) {
      inversionResult.value = response.data

      // 更新图表
      await nextTick()
      updateIndicesChart()
      updateDistributionChart()

      ElMessage.success('反演数据加载成功')
    } else if (response.code === 202) {
      inversionResult.value = null
      ElMessage.info(response.message || '分析处理中，请稍后刷新')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载反演数据失败')
  } finally {
    loading.value = false
  }
}

async function handleMissionChange(missionId: string) {
  await loadInversionData(missionId)
}

async function refreshData() {
  if (currentMissionId.value) {
    await loadInversionData(currentMissionId.value)
  } else {
    ElMessage.warning('请先选择任务')
  }
}

function updateIndicesChart() {
  const option = getIndicesBarOption(indices.value)
  indicesChartManager.updateChart(option)
}

function updateDistributionChart() {
  const indexNames = Object.keys(indices.value)

  const option = {
    tooltip: {
      trigger: 'axis' as const,
      axisPointer: { type: 'shadow' as const }
    },
    legend: {
      data: ['最小值', '平均值', '最大值']
    },
    xAxis: {
      type: 'category' as const,
      data: indexNames.map(name => name.toUpperCase())
    },
    yAxis: {
      type: 'value' as const,
      min: 0,
      max: 1
    },
    series: indexNames.map((name) => ({
      name: name.toUpperCase(),
      type: 'boxplot' as const,
      data: [[
        indices.value[name].displayMin,
        Math.max(indices.value[name].displayMin, indices.value[name].displayMean - indices.value[name].displayStd),
        indices.value[name].displayMean,
        Math.min(indices.value[name].displayMax, indices.value[name].displayMean + indices.value[name].displayStd),
        indices.value[name].displayMax
      ]]
    }))
  }

  distributionChartManager.updateChart(option as any)
}

function toProgressPercentage(value: number) {
  return Math.max(0, Math.min(100, Math.round(value * 100)))
}

function formatIndexValue(value: number) {
  return formatCalibratedVegetationIndex(normalizeIndexValue(value), 3)
}

function formatIndexStdValue(mean: number, std: number) {
  return calibrateVegetationIndexSpread(normalizeIndexValue(mean), Math.max(0, Number(std) || 0)).toFixed(3)
}

function getIndexColor(value: number) {
  if (value > 0.75) return '#67c23a'
  if (value > 0.5) return '#e6a23c'
  return '#f56c6c'
}

function getIndexType(value: number) {
  if (value > 0.75) return 'success'
  if (value > 0.5) return 'warning'
  return 'danger'
}

function getIndexStatus(value: number) {
  if (value > 0.75) return '优秀'
  if (value > 0.5) return '良好'
  return '较差'
}
</script>

<style scoped>
.inversion-container {
  padding: 24px;
}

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

.indices-section {
  margin-bottom: 24px;
}

.index-card {
  border-radius: 12px;
  transition: all 0.3s;
}

.index-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.index-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.index-header h3 {
  margin: 0;
  font-size: 18px;
  color: #409eff;
}

.index-progress {
  display: flex;
  justify-content: center;
  margin-bottom: 20px;
}

.percentage-value {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.index-stats {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.stat-row {
  display: flex;
  justify-content: space-between;
  font-size: 13px;
}

.stat-row .label {
  color: #909399;
}

.stat-row .value {
  color: #303133;
  font-weight: 600;
}

.chart-section {
  margin-bottom: 24px;
}

.chart-container {
  height: 350px;
  width: 100%;
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.info-card {
  border-radius: 12px;
}
</style>
