<template>
  <div class="detection-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>语义分割</h2>
        <p class="header-subtitle">基于DeepLabV3+的农业地物语义分割与不确定性量化</p>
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

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-section">
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" color="#409eff"><View /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ detections.length }}</div>
              <div class="stat-label">异常区域</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" color="#67c23a"><SuccessFilled /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ avgAreaRatio }}%</div>
              <div class="stat-label">平均面积占比</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" color="#e6a23c"><Warning /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ classCount }}</div>
              <div class="stat-label">异常类别</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover" class="stat-card">
          <div class="stat-content">
            <el-icon class="stat-icon" color="#f56c6c"><InfoFilled /></el-icon>
            <div class="stat-info">
              <div class="stat-value">{{ healthScore }}%</div>
              <div class="stat-label">健康度评分</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 分割异常列表 -->
    <el-card shadow="hover" class="results-card">
      <template #header>
        <div class="card-header">
          <span>分割异常列表</span>
          <el-button type="primary" size="small" :icon="Download">导出结果</el-button>
        </div>
      </template>
      <transition name="fade" mode="out-in">
        <el-table v-if="detections.length > 0" :data="detections" style="width: 100%" stripe>
          <el-table-column type="index" label="序号" width="60" />
          <el-table-column prop="class_name" label="类别" width="150">
            <template #default="{ row }">
              <el-tag>{{ translateClassName(row.class_name) }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="area_ratio" label="面积占比" width="150">
            <template #default="{ row }">
              <el-progress :percentage="Math.round(row.area_ratio * 100)" :color="getAreaRatioColor(row.area_ratio)" />
            </template>
          </el-table-column>
          <el-table-column prop="severity" label="严重程度" width="120">
            <template #default="{ row }">
              <el-tag :type="getSeverityType(row.severity)">
                {{ row.severity === 'high' ? '高' : row.severity === 'medium' ? '中' : '低' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="location" label="位置" width="200">
            <template #default="{ row }">
              <span v-if="row.location">({{ row.location[0].toFixed(4) }}, {{ row.location[1].toFixed(4) }})</span>
              <span v-else>-</span>
            </template>
          </el-table-column>
        </el-table>
        <EmptyState v-else type="no-data" description="暂无分割异常结果" />
      </transition>
    </el-card>

    <!-- MC Dropout 不确定性量化 -->
    <el-card shadow="hover" class="results-card uncertainty-card">
      <template #header>
        <div class="card-header">
          <span>MC Dropout 不确定性量化</span>
          <el-button
            type="warning"
            size="small"
            :loading="uncertaintyLoading"
            :disabled="!currentMissionId"
            @click="runUncertaintyAnalysis"
          >
            {{ uncertaintyData ? '重新分析' : '启动分析' }}
          </el-button>
        </div>
      </template>

      <!-- 分析进度 -->
      <div v-if="uncertaintyLoading" class="uncertainty-loading">
        <el-progress :percentage="uncertaintyProgress" :stroke-width="20" striped striped-flow />
        <p class="loading-text">正在执行MC Dropout采样 (T=10)，预计需要10-30秒...</p>
      </div>

      <!-- 分析结果 -->
      <div v-else-if="uncertaintyData" class="uncertainty-results">
        <!-- 统计概览 -->
        <el-row :gutter="16" class="uncertainty-stats">
          <el-col :span="6">
            <div class="u-stat-item">
              <div class="u-stat-value">{{ uncertaintyData.n_samples }}</div>
              <div class="u-stat-label">采样次数 T</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="u-stat-item">
              <div class="u-stat-value">{{ uncertaintyData.roi_count }}</div>
              <div class="u-stat-label">ROI区域数</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="u-stat-item">
              <div class="u-stat-value">{{ formatPercent(uncertaintyData.summary?.mean_std) }}</div>
              <div class="u-stat-label">平均不确定性</div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="u-stat-item">
              <div class="u-stat-value">{{ formatPercent(uncertaintyData.summary?.mean_entropy) }}</div>
              <div class="u-stat-label">平均预测熵</div>
            </div>
          </el-col>
        </el-row>

        <!-- 可视化图像 -->
        <div v-if="uncertaintyData.per_image?.length" class="uncertainty-visuals">
          <el-tabs v-model="activeImageTab" type="card">
            <el-tab-pane
              v-for="(img, idx) in uncertaintyData.per_image"
              :key="idx"
              :label="img.image_name || `图像 ${idx + 1}`"
              :name="String(idx)"
            >
              <div class="visual-grid">
                <div class="visual-item" v-if="img.visualizations?.std_heatmap">
                  <p class="visual-title">不确定性热力图</p>
                  <el-image :src="img.visualizations.std_heatmap" fit="contain" :preview-src-list="[img.visualizations.std_heatmap]" />
                </div>
                <div class="visual-item" v-if="img.visualizations?.std_overlay">
                  <p class="visual-title">不确定性叠加图</p>
                  <el-image :src="img.visualizations.std_overlay" fit="contain" :preview-src-list="[img.visualizations.std_overlay]" />
                </div>
                <div class="visual-item" v-if="img.visualizations?.roi_overlay">
                  <p class="visual-title">ROI提取结果</p>
                  <el-image :src="img.visualizations.roi_overlay" fit="contain" :preview-src-list="[img.visualizations.roi_overlay]" />
                </div>
              </div>
              <el-descriptions :column="4" border size="small" class="image-stats">
                <el-descriptions-item label="平均不确定性">{{ formatPercent(img.uncertainty_stats?.mean_std) }}</el-descriptions-item>
                <el-descriptions-item label="最大不确定性">{{ formatPercent(img.uncertainty_stats?.max_std) }}</el-descriptions-item>
                <el-descriptions-item label="平均预测熵">{{ formatPercent(img.uncertainty_stats?.mean_entropy) }}</el-descriptions-item>
                <el-descriptions-item label="ROI数量">{{ img.roi_count }}</el-descriptions-item>
              </el-descriptions>
            </el-tab-pane>
          </el-tabs>
        </div>

        <!-- ROI列表 -->
        <div v-if="uncertaintyData.top_rois?.length" class="roi-section">
          <h4>高不确定性ROI区域 (按优先级排序)</h4>
          <el-table :data="uncertaintyData.top_rois.slice(0, 10)" stripe size="small">
            <el-table-column prop="priority" label="优先级" width="80" />
            <el-table-column label="区域范围" width="200">
              <template #default="{ row }">
                [{{ row.bbox[0] }}, {{ row.bbox[1] }}] - [{{ row.bbox[2] }}, {{ row.bbox[3] }}]
              </template>
            </el-table-column>
            <el-table-column label="面积占比" width="120">
              <template #default="{ row }">{{ (row.area_ratio * 100).toFixed(2) }}%</template>
            </el-table-column>
            <el-table-column label="平均不确定性" width="140">
              <template #default="{ row }">
                <el-progress :percentage="Math.round(row.mean_uncertainty * 100)" :color="getUncertaintyColor(row.mean_uncertainty)" :stroke-width="14" />
              </template>
            </el-table-column>
            <el-table-column label="最大不确定性" width="120">
              <template #default="{ row }">{{ (row.max_uncertainty * 100).toFixed(1) }}%</template>
            </el-table-column>
          </el-table>
        </div>
      </div>

      <!-- 未分析状态 -->
      <EmptyState v-else type="no-data" description="点击上方按钮启动MC Dropout不确定性分析" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useMissionStore } from '@/stores/mission'
import { ElMessage } from 'element-plus'
import { Refresh, View, Warning, Download, SuccessFilled, InfoFilled } from '@element-plus/icons-vue'
import type { Mission } from '@/types/mission'
import { getSegmentationResults, executeSegmentation } from '@/api/segmentation'
import { translateClassName, getSeverityType } from '@/utils/format'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const missionStore = useMissionStore()

const loading = ref(false)
const missions = ref<Mission[]>([])
const currentMissionId = ref<string>('')
const detections = ref<any[]>([])

// 不确定性分析状态
const uncertaintyLoading = ref(false)
const uncertaintyProgress = ref(0)
const uncertaintyData = ref<any>(null)
const activeImageTab = ref('0')

// 计算统计数据
const totalAnomalyRatio = computed(() =>
  detections.value.reduce((acc, det) => acc + (det.area_ratio || 0), 0)
)
const avgAreaRatio = computed(() => {
  if (detections.value.length === 0) return 0
  return Math.round((totalAnomalyRatio.value / detections.value.length) * 100)
})
const classCount = computed(() => {
  const classes = new Set(detections.value.map(det => det.class_name))
  return classes.size
})
const healthScore = computed(() =>
  Math.max(0, Math.round((1 - totalAnomalyRatio.value) * 100))
)

function formatPercent(val: number | undefined): string {
  if (val === undefined || val === null) return '-'
  return (val * 100).toFixed(1) + '%'
}

onMounted(async () => {
  await loadMissions()
  const missionId = route.query.mission as string
  if (missionId) {
    currentMissionId.value = missionId
    await loadDetectionData(missionId)
  }
})

async function loadMissions() {
  try {
    const response = await missionStore.fetchMissions({ page: 1, page_size: 100 })
    missions.value = response.items
  } catch (error: any) {
    ElMessage.error(error.message || '加载任务列表失败')
  }
}

async function loadDetectionData(missionId: string) {
  loading.value = true
  try {
    const response = await getSegmentationResults(missionId)
    if (response.code === 200) {
      const segData = response.data
      detections.value = segData.anomalies?.map((anomaly: any) => ({
        class_name: anomaly.class_name,
        area_ratio: anomaly.area_ratio,
        severity: anomaly.severity,
        location: anomaly.location
      })) || []
      // 如果已有不确定性结果则加载
      if (segData.uncertainty?.enabled) {
        uncertaintyData.value = segData.uncertainty
      }
    } else if (response.code === 202) {
      detections.value = []
      ElMessage.info(response.message || '分析处理中，请稍后刷新')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载分割数据失败')
  } finally {
    loading.value = false
  }
}

async function runUncertaintyAnalysis() {
  if (!currentMissionId.value) return
  uncertaintyLoading.value = true
  uncertaintyProgress.value = 10
  uncertaintyData.value = null

  // 模拟进度（实际是同步等待后端完成）
  const progressTimer = setInterval(() => {
    if (uncertaintyProgress.value < 90) {
      uncertaintyProgress.value += Math.random() * 8
    }
  }, 1000)

  try {
    const response = await executeSegmentation({
      mission_id: currentMissionId.value,
      enable_uncertainty: true
    })
    uncertaintyProgress.value = 100
    if (response.code === 200 && response.data?.uncertainty) {
      uncertaintyData.value = response.data.uncertainty
      ElMessage.success('不确定性分析完成')
    } else {
      ElMessage.warning(response.message || '不确定性分析未返回结果')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '不确定性分析失败')
  } finally {
    clearInterval(progressTimer)
    uncertaintyLoading.value = false
    uncertaintyProgress.value = 0
  }
}

async function handleMissionChange(missionId: string) {
  uncertaintyData.value = null
  await loadDetectionData(missionId)
}

async function refreshData() {
  if (currentMissionId.value) {
    await loadDetectionData(currentMissionId.value)
  } else {
    ElMessage.warning('请先选择任务')
  }
}

function getAreaRatioColor(ratio: number) {
  if (ratio > 0.2) return '#f56c6c'
  if (ratio > 0.1) return '#e6a23c'
  if (ratio > 0.05) return '#409eff'
  return '#67c23a'
}

function getUncertaintyColor(val: number) {
  if (val > 0.7) return '#f56c6c'
  if (val > 0.4) return '#e6a23c'
  return '#67c23a'
}
</script>

<style scoped>
.detection-container { padding: 24px; }
.page-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 24px; padding: 20px; background: white; border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}
.header-content h2 { margin: 0 0 8px 0; font-size: 28px; font-weight: 600; color: #303133; }
.header-subtitle { margin: 0; font-size: 14px; color: #909399; }
.header-actions { display: flex; gap: 12px; align-items: center; }
.stats-section { margin-bottom: 24px; }
.stat-card { border-radius: 12px; transition: all 0.3s; }
.stat-card:hover { transform: translateY(-4px); box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12); }
.stat-content { display: flex; align-items: center; gap: 16px; }
.stat-icon { font-size: 40px; }
.stat-info { flex: 1; }
.stat-value { font-size: 28px; font-weight: bold; color: #303133; line-height: 1; margin-bottom: 8px; }
.stat-label { font-size: 14px; color: #909399; }
.results-card { border-radius: 12px; margin-bottom: 24px; }
.card-header { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* 不确定性分析样式 */
.uncertainty-card { border-top: 3px solid #e6a23c; }
.uncertainty-loading { text-align: center; padding: 40px 20px; }
.loading-text { margin-top: 16px; color: #909399; font-size: 14px; }
.uncertainty-stats { margin-bottom: 24px; }
.u-stat-item { text-align: center; padding: 16px; background: #f5f7fa; border-radius: 8px; }
.u-stat-value { font-size: 24px; font-weight: bold; color: #303133; margin-bottom: 4px; }
.u-stat-label { font-size: 12px; color: #909399; }
.uncertainty-visuals { margin-bottom: 24px; }
.visual-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }
.visual-item { text-align: center; }
.visual-title { margin: 0 0 8px 0; font-size: 13px; color: #606266; font-weight: 500; }
.visual-item :deep(.el-image) { width: 100%; height: 200px; border-radius: 8px; border: 1px solid #ebeef5; }
.image-stats { margin-top: 12px; }
.roi-section { margin-top: 24px; }
.roi-section h4 { margin: 0 0 12px 0; font-size: 15px; color: #303133; }
</style>

