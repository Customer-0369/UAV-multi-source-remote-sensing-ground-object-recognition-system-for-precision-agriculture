<template>
  <div class="dashboard-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>系统概览</h2>
        <p class="header-subtitle">实时监控农业无人机遥感数据</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" :icon="Refresh" @click="loadData" :loading="loading">
          刷新数据
        </el-button>
      </div>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card-wrapper">
          <div class="stat-card">
            <div class="stat-icon" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%)">
              <el-icon :size="32"><Document /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalMissions }}</div>
              <div class="stat-label">总任务数</div>
              <div class="stat-trend">
                <el-icon color="#67c23a"><TrendCharts /></el-icon>
                <span class="trend-text">较上月 +12%</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card-wrapper">
          <div class="stat-card">
            <div class="stat-icon" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%)">
              <el-icon :size="32"><Check /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.completedMissions }}</div>
              <div class="stat-label">已完成</div>
              <div class="stat-trend">
                <el-icon color="#67c23a"><TrendCharts /></el-icon>
                <span class="trend-text">完成率 {{ completionRate }}%</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card-wrapper">
          <div class="stat-card">
            <div class="stat-icon" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)">
              <el-icon :size="32"><Warning /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalAlerts }}</div>
              <div class="stat-label">预警数量</div>
              <div class="stat-trend">
                <el-icon color="#e6a23c"><Warning /></el-icon>
                <span class="trend-text">需要关注</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card-wrapper">
          <div class="stat-card">
            <div class="stat-icon" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)">
              <el-icon :size="32"><Location /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.totalArea.toFixed(1) }}</div>
              <div class="stat-label">监测面积(公顷)</div>
              <div class="stat-trend">
                <el-icon color="#67c23a"><TrendCharts /></el-icon>
                <span class="trend-text">覆盖范围广</span>
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 快速操作 -->
    <el-row :gutter="20" class="quick-actions">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="action-card" @click="$router.push('/missions')">
          <div class="action-content">
            <el-icon :size="40" color="#409eff"><Plus /></el-icon>
            <div class="action-text">
              <h3>新建任务</h3>
              <p>创建新的监测任务</p>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="action-card" @click="$router.push('/visualization')">
          <div class="action-content">
            <el-icon :size="40" color="#67c23a"><DataAnalysis /></el-icon>
            <div class="action-text">
              <h3>数据分析</h3>
              <p>查看分析结果</p>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="action-card" @click="$router.push('/missions')">
          <div class="action-content">
            <el-icon :size="40" color="#e6a23c"><View /></el-icon>
            <div class="action-text">
              <h3>任务列表</h3>
              <p>查看所有任务</p>
            </div>
          </div>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="action-card">
          <div class="action-content">
            <el-icon :size="40" color="#f56c6c"><Setting /></el-icon>
            <div class="action-text">
              <h3>系统设置</h3>
              <p>配置系统参数</p>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 最近任务 -->
    <el-card class="recent-missions" shadow="hover">
      <template #header>
        <div class="card-header">
          <div class="header-left">
            <el-icon :size="20"><List /></el-icon>
            <span>最近任务</span>
          </div>
          <el-button type="primary" text @click="$router.push('/missions')">
            查看全部 <el-icon><ArrowRight /></el-icon>
          </el-button>
        </div>
      </template>

      <el-table
        :data="recentMissions"
        v-loading="loading"
        :header-cell-style="{ background: '#f5f7fa', color: '#606266' }"
        stripe
      >
        <el-table-column prop="mission_name" label="任务名称" min-width="180">
          <template #default="{ row }">
            <div class="mission-name">
              <el-icon color="#409eff"><Folder /></el-icon>
              <span>{{ row.mission_name }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="location" label="位置" min-width="150">
          <template #default="{ row }">
            <div class="location-cell">
              <el-icon color="#67c23a"><Location /></el-icon>
              <span>{{ row.location }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="crop_type" label="作物类型" width="120">
          <template #default="{ row }">
            <el-tag type="success" size="small">{{ row.crop_type }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="flight_date" label="飞行日期" width="180">
          <template #default="{ row }">
            <div class="date-cell">
              <el-icon><Calendar /></el-icon>
              <span>{{ formatDate(row.flight_date) }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="area_hectares" label="面积" width="120">
          <template #default="{ row }">
            <span class="area-value">{{ row.area_hectares.toFixed(2) }} 公顷</span>
          </template>
        </el-table-column>

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="dark">
              {{ formatMissionStatus(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text @click="viewMission(row.mission_id)">
              <el-icon><View /></el-icon> 查看
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 空状态 -->
      <el-empty v-if="!loading && recentMissions.length === 0" description="暂无任务数据" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useMissionStore } from '@/stores/mission'
import { getDiagnosisResults } from '@/api/diagnosis'
import { formatDate, formatMissionStatus, getStatusType } from '@/utils/format'
import {
  Document, Check, Warning, Location, Refresh, TrendCharts,
  Plus, DataAnalysis, View, Setting, List, ArrowRight, Folder, Calendar
} from '@element-plus/icons-vue'
import type { Mission } from '@/types/mission'
import { ElMessage } from 'element-plus'

const router = useRouter()
const missionStore = useMissionStore()

const loading = ref(false)
const recentMissions = ref<Mission[]>([])
const stats = ref({
  totalMissions: 0,
  completedMissions: 0,
  totalAlerts: 0,
  totalArea: 0
})

// 计算完成率
const completionRate = computed(() => {
  if (stats.value.totalMissions === 0) return 0
  return Math.round((stats.value.completedMissions / stats.value.totalMissions) * 100)
})

onMounted(async () => {
  await loadData()
})

async function loadData() {
  loading.value = true
  try {
    const response = await missionStore.fetchMissions({ page: 1, page_size: 100 })
    recentMissions.value = response.items.slice(0, 5)
    const allMissions = response.items

    // 计算统计数据
    stats.value.totalMissions = response.total
    stats.value.completedMissions = allMissions.filter((m: Mission) => m.status === 'completed').length
    stats.value.totalArea = allMissions.reduce((sum: number, m: Mission) => sum + (Number(m.area_hectares) || 0), 0)
    stats.value.totalAlerts = await loadAlertCount(allMissions)

    ElMessage.success('数据加载成功')
  } catch (error: any) {
    ElMessage.error(error.message || '数据加载失败')
  } finally {
    loading.value = false
  }
}

async function loadAlertCount(missions: Mission[]) {
  const completedMissions = missions.filter((mission) => mission.status === 'completed')
  const results = await Promise.allSettled(
    completedMissions.map((mission) => getDiagnosisResults(mission.mission_id))
  )

  return results.reduce((count, result) => {
    if (result.status !== 'fulfilled' || result.value.code !== 200) return count

    const data = result.value.data as any
    return count + (Array.isArray(data.anomalies) ? data.anomalies.length : 0)
  }, 0)
}

function viewMission(missionId: string) {
  router.push(`/visualization?mission=${missionId}`)
}
</script>

<style scoped>
.dashboard-container {
  padding: 24px;
  background: #f0f2f5;
  min-height: calc(100vh - 60px);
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
}

/* 统计卡片 */
.stats-row {
  margin-bottom: 24px;
}

.stat-card-wrapper {
  border-radius: 12px;
  transition: all 0.3s;
  cursor: pointer;
  margin-bottom: 20px;
}

.stat-card-wrapper:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 8px;
}

.stat-icon {
  width: 64px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 12px;
  color: white;
  flex-shrink: 0;
}

.stat-info {
  flex: 1;
  min-width: 0;
}

.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: #303133;
  line-height: 1;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  color: #909399;
  margin-bottom: 8px;
}

.stat-trend {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #67c23a;
}

.trend-text {
  font-weight: 500;
}

/* 快速操作 */
.quick-actions {
  margin-bottom: 24px;
}

.action-card {
  border-radius: 12px;
  cursor: pointer;
  transition: all 0.3s;
  margin-bottom: 20px;
}

.action-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  border-color: #409eff;
}

.action-content {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px;
}

.action-text h3 {
  margin: 0 0 4px 0;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.action-text p {
  margin: 0;
  font-size: 13px;
  color: #909399;
}

/* 最近任务 */
.recent-missions {
  border-radius: 12px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.recent-missions :deep(.el-card__header) {
  border-bottom: 2px solid #f0f2f5;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

/* 表格样式 */
.mission-name,
.location-cell,
.date-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.area-value {
  font-weight: 500;
  color: #409eff;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .dashboard-container {
    padding: 16px;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 16px;
  }

  .header-content h2 {
    font-size: 24px;
  }

  .stat-value {
    font-size: 28px;
  }

  .action-text h3 {
    font-size: 14px;
  }
}

/* 动画效果 */
@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.stat-card-wrapper,
.action-card,
.recent-missions {
  animation: fadeIn 0.5s ease-out;
}

.stat-card-wrapper:nth-child(1) { animation-delay: 0.1s; }
.stat-card-wrapper:nth-child(2) { animation-delay: 0.2s; }
.stat-card-wrapper:nth-child(3) { animation-delay: 0.3s; }
.stat-card-wrapper:nth-child(4) { animation-delay: 0.4s; }
</style>
