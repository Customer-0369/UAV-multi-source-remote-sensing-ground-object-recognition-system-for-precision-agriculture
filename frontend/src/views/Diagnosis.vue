<template>
  <div class="diagnosis-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>智能诊断</h2>
        <p class="header-subtitle">识别-反演联动的异常诊断与建议</p>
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

    <!-- 健康评分 -->
    <el-card shadow="hover" class="health-card" v-if="healthScore">
      <template #header>
        <div class="card-header">
          <el-icon><TrendCharts /></el-icon>
          <span>整体健康评分</span>
        </div>
      </template>
      <div class="health-content">
        <div class="health-score">
          <el-progress
            type="dashboard"
            :percentage="Math.round(healthScore.health_score * 100)"
            :color="getHealthColor(healthScore.health_score)"
            :width="200"
          >
            <template #default="{ percentage }">
              <span class="percentage-value">{{ percentage }}%</span>
              <span class="percentage-label">{{ formatHealthStatus(healthScore.overall_health) }}</span>
            </template>
          </el-progress>
        </div>
        <div class="health-info">
          <div class="info-item">
            <el-icon color="#409eff"><Location /></el-icon>
            <span>异常区域: {{ diagnoses.length }} 处</span>
          </div>
          <div class="info-item">
            <el-icon color="#67c23a"><SuccessFilled /></el-icon>
            <span>健康区域: {{ healthyCount }} 处</span>
          </div>
          <div class="info-item">
            <el-icon color="#e6a23c"><WarningFilled /></el-icon>
            <span>中度异常: {{ mediumCount }} 处</span>
          </div>
          <div class="info-item">
            <el-icon color="#f56c6c"><CircleCloseFilled /></el-icon>
            <span>严重异常: {{ severeCount }} 处</span>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 异常列表 -->
    <el-card shadow="hover" class="anomalies-card">
      <template #header>
        <div class="card-header">
          <span>异常诊断列表</span>
          <el-radio-group v-model="severityFilter" size="small">
            <el-radio-button label="all">全部</el-radio-button>
            <el-radio-button label="high">严重</el-radio-button>
            <el-radio-button label="medium">中度</el-radio-button>
            <el-radio-button label="low">轻度</el-radio-button>
          </el-radio-group>
        </div>
      </template>

      <transition name="fade" mode="out-in">
        <div v-if="filteredDiagnoses.length > 0" class="diagnosis-list">
          <transition-group name="list">
            <el-card
              v-for="diag in filteredDiagnoses"
              :key="diag.anomaly_id"
              class="diagnosis-item"
              shadow="hover"
            >
              <div class="diagnosis-header">
                <div class="header-left">
                  <el-tag :type="getSeverityType(diag.severity)" size="large">
                    {{ formatSeverity(diag.severity) }}
                  </el-tag>
                  <h3>{{ translateClassName(diag.problem_type) }}</h3>
                </div>
                <div class="header-right">
                  <span class="confidence">置信度: {{ (diag.confidence * 100).toFixed(1) }}%</span>
                </div>
              </div>

              <el-divider />

              <div class="diagnosis-body">
                <div class="body-section">
                  <h4><el-icon><Location /></el-icon> 位置信息</h4>
                  <p>经纬度: ({{ diag.location[0].toFixed(4) }}, {{ diag.location[1].toFixed(4) }})</p>
                </div>

                <div class="body-section" v-if="diag.possible_causes && diag.possible_causes.length > 0">
                  <h4><el-icon><QuestionFilled /></el-icon> 可能原因</h4>
                  <el-space wrap>
                    <el-tag
                      v-for="(cause, idx) in diag.possible_causes"
                      :key="idx"
                      type="info"
                    >
                      {{ cause.cause }} ({{ (getCauseConfidence(cause) * 100).toFixed(0) }}%)
                    </el-tag>
                  </el-space>
                </div>

                <div class="body-section" v-if="diag.recommendations && diag.recommendations.length > 0">
                  <h4><el-icon><Memo /></el-icon> 处理建议</h4>
                  <ul class="recommendations-list">
                    <li v-for="(rec, idx) in diag.recommendations" :key="idx">{{ rec }}</li>
                  </ul>
                </div>
              </div>
            </el-card>
          </transition-group>
        </div>
        <EmptyState v-else type="no-data" description="暂无诊断结果" />
      </transition>
    </el-card>

    <!-- 建议措施 -->
    <el-card shadow="hover" class="recommendations-card" v-if="healthScore?.recommendations">
      <template #header>
        <div class="card-header">
          <el-icon><Memo /></el-icon>
          <span>综合建议措施</span>
        </div>
      </template>
      <el-timeline>
        <el-timeline-item
          v-for="(rec, idx) in healthScore.recommendations"
          :key="idx"
          :icon="Check"
          color="#409eff"
        >
          {{ rec }}
        </el-timeline-item>
      </el-timeline>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useMissionStore } from '@/stores/mission'
import { formatSeverity, translateClassName, getSeverityType, getHealthColor, formatHealthStatus } from '@/utils/format'
import { ElMessage } from 'element-plus'
import {
  Refresh, TrendCharts, Location, SuccessFilled, WarningFilled,
  CircleCloseFilled, QuestionFilled, Memo, Check
} from '@element-plus/icons-vue'
import type { Mission } from '@/types/mission'
import { getDiagnosisResults } from '@/api/diagnosis'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const missionStore = useMissionStore()

const loading = ref(false)
const missions = ref<Mission[]>([])
const currentMissionId = ref<string>('')
const diagnoses = ref<any[]>([])
const healthScore = ref<any>(null)
const severityFilter = ref('all')

// 计算统计数据
const healthyCount = computed(() => {
  return diagnoses.value.filter(d => d.severity === 'low').length
})

const mediumCount = computed(() => {
  return diagnoses.value.filter(d => d.severity === 'medium').length
})

const severeCount = computed(() => {
  return diagnoses.value.filter(d => d.severity === 'high').length
})

const filteredDiagnoses = computed(() => {
  if (severityFilter.value === 'all') {
    return diagnoses.value
  }
  return diagnoses.value.filter(d => d.severity === severityFilter.value)
})

onMounted(async () => {
  await loadMissions()

  const missionId = route.query.mission as string
  if (missionId) {
    currentMissionId.value = missionId
    await loadDiagnosisData(missionId)
  }
})

function getCauseConfidence(cause: any) {
  return cause.confidence ?? cause.probability ?? 0
}

async function loadMissions() {
  try {
    const response = await missionStore.fetchMissions({ page: 1, page_size: 100 })
    missions.value = response.items
  } catch (error: any) {
    ElMessage.error(error.message || '加载任务列表失败')
  }
}

async function loadDiagnosisData(missionId: string) {
  loading.value = true
  try {
    const response = await getDiagnosisResults(missionId)
    if (response.code === 200) {
      const data = response.data as any
      diagnoses.value = data.anomalies || []
      healthScore.value = {
        overall_health: data.overall_health,
        health_score: data.health_score,
        recommendations: data.recommendations || []
      }
      ElMessage.success('诊断数据加载成功')
    } else if (response.code === 202) {
      diagnoses.value = []
      healthScore.value = null
      ElMessage.info(response.message || '分析处理中，请稍后刷新')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载诊断数据失败')
  } finally {
    loading.value = false
  }
}

async function handleMissionChange(missionId: string) {
  await loadDiagnosisData(missionId)
}

async function refreshData() {
  if (currentMissionId.value) {
    await loadDiagnosisData(currentMissionId.value)
  } else {
    ElMessage.warning('请先选择任务')
  }
}
</script>

<style scoped>
.diagnosis-container {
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

.health-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.health-content {
  display: flex;
  gap: 40px;
  align-items: center;
}

.health-score {
  flex-shrink: 0;
}

.percentage-value {
  display: block;
  font-size: 32px;
  font-weight: bold;
  color: #303133;
}

.percentage-label {
  display: block;
  font-size: 14px;
  color: #909399;
  margin-top: 8px;
}

.health-info {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.info-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  color: #606266;
}

.anomalies-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.diagnosis-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.diagnosis-item {
  border-radius: 8px;
  transition: all 0.3s;
}

.diagnosis-item:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.diagnosis-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-left h3 {
  margin: 0;
  font-size: 18px;
  color: #303133;
}

.confidence {
  font-size: 14px;
  color: #909399;
}

.diagnosis-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.body-section h4 {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 0 0 8px 0;
  font-size: 14px;
  color: #606266;
}

.body-section p {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

.recommendations-list {
  margin: 0;
  padding-left: 20px;
}

.recommendations-list li {
  margin-bottom: 6px;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

.recommendations-card {
  border-radius: 12px;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.3s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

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
</style>
