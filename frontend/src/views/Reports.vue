<template>
  <div class="reports-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>报告中心</h2>
        <p class="header-subtitle">生成和管理分析报告</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" :icon="Plus" @click="showGenerateDialog = true">
          生成报告
        </el-button>
      </div>
    </div>

    <!-- 报告列表 -->
    <transition name="fade" mode="out-in">
      <div v-if="reports.length > 0" class="reports-list">
        <transition-group name="list">
          <el-card
            v-for="report in reports"
            :key="report.report_id"
            class="report-item"
            shadow="hover"
          >
            <div class="report-header">
              <div class="header-left">
                <el-icon class="report-icon" :color="getReportColor(report.report_type)">
                  <Document />
                </el-icon>
                <div class="report-info">
                  <h3>{{ report.report_name }}</h3>
                  <p class="report-meta">
                    <span>{{ formatReportType(report.report_type) }}</span>
                    <span class="separator">•</span>
                    <span>{{ formatDate(report.created_at) }}</span>
                  </p>
                </div>
              </div>
              <div class="header-right">
                <el-tag :type="getStatusType(report.status)">
                  {{ formatStatus(report.status) }}
                </el-tag>
              </div>
            </div>

            <el-divider />

            <div class="report-body">
              <div class="report-summary">
                <div class="summary-item">
                  <span class="label">任务名称:</span>
                  <span class="value">{{ report.mission_name }}</span>
                </div>
                <div class="summary-item">
                  <span class="label">报告大小:</span>
                  <span class="value">{{ formatFileSize(report.file_size) }}</span>
                </div>
                <div class="summary-item">
                  <span class="label">生成时间:</span>
                  <span class="value">{{ formatDateTime(report.created_at) }}</span>
                </div>
              </div>

              <div class="report-actions">
                <el-button type="primary" size="small" :icon="View" @click="viewReport(report)">
                  查看
                </el-button>
                <el-button type="success" size="small" :icon="Download" @click="downloadReport(report)">
                  下载
                </el-button>
                <el-button type="danger" size="small" :icon="Delete" @click="deleteReport(report)">
                  删除
                </el-button>
              </div>
            </div>
          </el-card>
        </transition-group>
      </div>
      <EmptyState
        v-else
        type="no-data"
        description="暂无报告，点击右上角生成报告"
        :action="() => showGenerateDialog = true"
        actionText="生成报告"
      />
    </transition>

    <!-- 生成报告对话框 -->
    <el-dialog
      v-model="showGenerateDialog"
      title="生成报告"
      width="600px"
      :close-on-click-modal="false"
    >
      <el-form :model="reportForm" label-width="100px">
        <el-form-item label="报告名称">
          <el-input v-model="reportForm.report_name" placeholder="请输入报告名称" />
        </el-form-item>
        <el-form-item label="选择任务">
          <el-select v-model="reportForm.mission_id" placeholder="请选择任务" style="width: 100%">
            <el-option
              v-for="mission in missions"
              :key="mission.mission_id"
              :label="mission.mission_name"
              :value="mission.mission_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="报告类型">
          <el-select v-model="reportForm.report_type" placeholder="请选择报告类型" style="width: 100%">
            <el-option label="综合报告" value="comprehensive" />
            <el-option label="分割异常报告" value="detection" />
            <el-option label="反演报告" value="inversion" />
            <el-option label="诊断报告" value="diagnosis" />
          </el-select>
        </el-form-item>
        <el-form-item label="报告格式">
          <el-radio-group v-model="reportForm.format">
            <el-radio label="pdf">PDF</el-radio>
            <el-radio label="excel">Excel</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showGenerateDialog = false">取消</el-button>
        <el-button type="primary" :loading="generating" @click="generateReport">
          生成
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, onMounted } from 'vue'
import { useMissionStore } from '@/stores/mission'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Document, View, Download, Delete } from '@element-plus/icons-vue'
import type { Mission } from '@/types/mission'
import EmptyState from '@/components/EmptyState.vue'
import { downloadFile, exportDetectionReport, exportExcel, exportMissionReport } from '@/api/export'

interface ReportItem {
  report_id: string
  report_name: string
  mission_id: string
  mission_name: string
  report_type: 'comprehensive' | 'detection' | 'inversion' | 'diagnosis'
  status: 'completed'
  file_size: number
  created_at: string
  format: 'pdf' | 'excel'
}

const missionStore = useMissionStore()

const showGenerateDialog = ref(false)
const generating = ref(false)
const missions = ref<Mission[]>([])
const reports = ref<ReportItem[]>([])

const reportForm = ref({
  report_name: '',
  mission_id: '',
  report_type: 'comprehensive',
  format: 'pdf'
})

const missionNameMap = computed(() => {
  const map = new Map<string, string>()
  missions.value.forEach((mission) => {
    map.set(mission.mission_id, mission.mission_name)
  })
  return map
})

onMounted(async () => {
  await loadMissions()
  await loadReports()
})

async function loadMissions() {
  try {
    const response = await missionStore.fetchMissions({ page: 1, page_size: 100 })
    missions.value = response.items
  } catch (error: any) {
    ElMessage.error(error.message || '加载任务列表失败')
  }
}

async function loadReports() {
  reports.value = missions.value.map((mission) => ({
    report_id: `report_${mission.mission_id}`,
    report_name: `${mission.mission_name}综合报告`,
    mission_id: mission.mission_id,
    mission_name: mission.mission_name,
    report_type: 'comprehensive',
    status: 'completed',
    file_size: 0,
    created_at: mission.updated_at || mission.created_at,
    format: 'pdf'
  }))
}

async function generateReport() {
  if (!reportForm.value.report_name) {
    ElMessage.warning('请输入报告名称')
    return
  }
  if (!reportForm.value.mission_id) {
    ElMessage.warning('请选择任务')
    return
  }
  if (reportForm.value.format === 'word') {
    ElMessage.warning('当前仅支持 PDF 和 Excel 导出')
    return
  }

  generating.value = true
  try {
    const blob = await exportReport(reportForm.value.mission_id, reportForm.value.report_type, reportForm.value.format)
    const filename = buildFilename(reportForm.value)
    downloadFile(blob, filename)

    const missionName = missionNameMap.value.get(reportForm.value.mission_id) || reportForm.value.mission_id
    const now = new Date().toISOString()
    reports.value = [
      {
        report_id: `report_${reportForm.value.mission_id}_${Date.now()}`,
        report_name: reportForm.value.report_name,
        mission_id: reportForm.value.mission_id,
        mission_name: missionName,
        report_type: reportForm.value.report_type as ReportItem['report_type'],
        status: 'completed',
        file_size: blob.size,
        created_at: now,
        format: reportForm.value.format as ReportItem['format']
      },
      ...reports.value.filter(report => !(report.mission_id === reportForm.value.mission_id && report.report_name === reportForm.value.report_name))
    ]

    ElMessage.success('报告生成成功')
    showGenerateDialog.value = false

    reportForm.value = {
      report_name: '',
      mission_id: '',
      report_type: 'comprehensive',
      format: 'pdf'
    }
  } catch (error: any) {
    ElMessage.error(error.message || '生成报告失败')
  } finally {
    generating.value = false
  }
}

function viewReport(report: ReportItem) {
  downloadReport(report)
}

async function downloadReport(report: ReportItem) {
  if (report.status !== 'completed') {
    ElMessage.warning('报告尚未生成完成')
    return
  }

  try {
    const blob = await exportReport(report.mission_id, report.report_type, report.format)
    downloadFile(blob, buildFilename(report))
    ElMessage.success('开始下载报告')
  } catch (error: any) {
    ElMessage.error(error.message || '下载报告失败')
  }
}

async function deleteReport(report: ReportItem) {
  try {
    await ElMessageBox.confirm(
      `确定要删除报告"${report.report_name}"吗？`,
      '删除确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    reports.value = reports.value.filter(item => item.report_id !== report.report_id)
    ElMessage.success('删除成功')
  } catch {
    // 用户取消删除
  }
}

async function exportReport(missionId: string, reportType: string, format: string) {
  let response: any

  if (format === 'excel') {
    response = await exportExcel(missionId)
  } else if (reportType === 'comprehensive' || reportType === 'inversion' || reportType === 'diagnosis') {
    response = await exportMissionReport(missionId)
  } else {
    response = await exportDetectionReport(missionId)
  }

  return response.data
}

function buildFilename(report: { mission_id: string; report_type: string; format: string }) {
  const timestamp = new Date().getTime()
  const extension = report.format === 'excel' ? 'xlsx' : 'pdf'
  const prefixMap: Record<string, string> = {
    comprehensive: '综合报告',
    detection: '分割异常报告',
    inversion: '反演报告',
    diagnosis: '诊断报告'
  }
  const prefix = prefixMap[report.report_type] || '报告'
  return `${prefix}_${report.mission_id}_${timestamp}.${extension}`
}

function formatReportType(type: string): string {
  const typeMap: Record<string, string> = {
    comprehensive: '综合报告',
    detection: '分割异常报告',
    inversion: '反演报告',
    diagnosis: '诊断报告'
  }
  return typeMap[type] || type
}

function formatStatus(status: string): string {
  const statusMap: Record<string, string> = {
    generating: '生成中',
    completed: '已完成',
    failed: '生成失败'
  }
  return statusMap[status] || status
}

function getStatusType(status: string) {
  const typeMap: Record<string, any> = {
    generating: 'warning',
    completed: 'success',
    failed: 'danger'
  }
  return typeMap[status] || 'info'
}

function getReportColor(type: string): string {
  const colorMap: Record<string, string> = {
    comprehensive: '#409eff',
    detection: '#67c23a',
    inversion: '#e6a23c',
    diagnosis: '#f56c6c'
  }
  return colorMap[type] || '#909399'
}

function formatFileSize(bytes: number): string {
  if (bytes === 0) return '未记录'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i]
}

function formatDate(dateString: string): string {
  const date = new Date(dateString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const days = Math.floor(diff / (1000 * 60 * 60 * 24))

  if (days === 0) return '今天'
  if (days === 1) return '昨天'
  if (days < 7) return `${days}天前`

  return date.toLocaleDateString('zh-CN')
}

function formatDateTime(dateString: string): string {
  const date = new Date(dateString)
  return date.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}
</script>

<style scoped>
.reports-container {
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

.reports-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.report-item {
  border-radius: 12px;
  transition: all 0.3s;
}

.report-item:hover {
  transform: translateX(4px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
}

.report-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.report-icon {
  font-size: 40px;
}

.report-info h3 {
  margin: 0 0 8px 0;
  font-size: 18px;
  color: #303133;
}

.report-meta {
  margin: 0;
  font-size: 13px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 8px;
}

.separator {
  color: #dcdfe6;
}

.report-body {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.report-summary {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.summary-item {
  display: flex;
  gap: 8px;
  font-size: 14px;
}

.summary-item .label {
  color: #909399;
  min-width: 80px;
}

.summary-item .value {
  color: #303133;
  font-weight: 500;
}

.report-actions {
  display: flex;
  gap: 8px;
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
