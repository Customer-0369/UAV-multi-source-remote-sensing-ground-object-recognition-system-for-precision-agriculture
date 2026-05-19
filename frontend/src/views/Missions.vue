<template>
  <div class="missions-container">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-content">
        <h2>任务管理</h2>
        <p class="header-subtitle">管理所有无人机遥感任务</p>
      </div>
      <div class="header-actions">
        <el-button type="primary" :icon="Plus" @click="showCreateDialog">
          新建任务
        </el-button>
        <el-button :icon="Refresh" @click="loadMissions">刷新</el-button>
      </div>
    </div>

    <!-- 搜索和筛选 -->
    <el-card class="filter-card" shadow="hover">
      <el-form :inline="true" :model="filters">
        <el-form-item label="任务名称">
          <el-input
            v-model="filters.keyword"
            placeholder="搜索任务名称"
            clearable
            @clear="loadMissions"
          />
        </el-form-item>
        <el-form-item label="作物类型">
          <el-select v-model="filters.cropType" placeholder="全部" clearable>
            <el-option label="小麦" value="小麦" />
            <el-option label="玉米" value="玉米" />
            <el-option label="水稻" value="水稻" />
            <el-option label="大豆" value="大豆" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="filters.status" placeholder="全部" clearable>
            <el-option label="已创建" value="created" />
            <el-option label="处理中" value="processing" />
            <el-option label="已完成" value="completed" />
            <el-option label="失败" value="failed" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="loadMissions">搜索</el-button>
          <el-button @click="resetFilters">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 任务列表 -->
    <el-card class="table-card" shadow="hover">
      <el-table
        :data="missions"
        v-loading="loading"
        :header-cell-style="{ background: '#f5f7fa', color: '#606266' }"
        stripe
        @row-click="handleRowClick"
        style="cursor: pointer"
      >
        <el-table-column prop="mission_name" label="任务名称" min-width="180">
          <template #default="{ row }">
            <div class="mission-name-cell">
              <el-icon color="#409eff"><Folder /></el-icon>
              <span>{{ row.mission_name }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="location" label="位置" min-width="150">
          <template #default="{ row }">
            <div class="location-cell">
              <el-icon color="#67c23a"><Location /></el-icon>
              <span>{{ row.location || '未填写' }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column prop="crop_type" label="作物类型" width="120">
          <template #default="{ row }">
            <el-tag type="success" size="small">{{ row.crop_type || '未填写' }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column label="定位来源" width="140">
          <template #default="{ row }">
            <el-tag size="small" type="info">{{ getLocationSourceLabel(row.mission_metadata?.location_source) }}</el-tag>
          </template>
        </el-table-column>

        <el-table-column prop="area_hectares" label="面积(公顷)" width="120">
          <template #default="{ row }">
            <span class="area-value">{{ Number(row.area_hectares || 0).toFixed(2) }}</span>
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

        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="dark">
              {{ formatMissionStatus(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" text @click.stop="viewMission(row)">
              <el-icon><View /></el-icon> 查看
            </el-button>
            <el-button type="warning" text @click.stop="editMission(row)">
              <el-icon><Edit /></el-icon> 编辑
            </el-button>
            <el-button type="danger" text @click.stop="deleteMission(row)">
              <el-icon><Delete /></el-icon> 删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="pagination.total"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadMissions"
          @current-change="loadMissions"
        />
      </div>
    </el-card>

    <!-- 创建/编辑任务对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="600px"
      @close="resetForm"
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="100px"
      >
        <el-form-item label="任务名称" prop="mission_name">
          <el-input v-model="form.mission_name" placeholder="请输入任务名称" />
        </el-form-item>

        <el-form-item label="位置" prop="location">
          <el-input v-model="form.location" placeholder="请输入位置" />
        </el-form-item>

        <el-form-item label="作物类型" prop="crop_type">
          <el-select v-model="form.crop_type" placeholder="请选择作物类型" style="width: 100%">
            <el-option label="小麦" value="小麦" />
            <el-option label="玉米" value="玉米" />
            <el-option label="水稻" value="水稻" />
            <el-option label="大豆" value="大豆" />
          </el-select>
        </el-form-item>

        <el-form-item label="面积(公顷)" prop="area_hectares">
          <el-input-number
            v-model="form.area_hectares"
            :min="0.1"
            :max="10000"
            :precision="2"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="飞行日期" prop="flight_date">
          <el-date-picker
            v-model="form.flight_date"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            placeholder="选择日期时间"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item label="定位来源" prop="location_source">
          <el-select v-model="form.location_source" placeholder="请选择定位来源" style="width: 100%" @change="syncLocationSourceMetadata">
            <el-option
              v-for="option in locationSourceOptions"
              :key="option.value"
              :label="option.label"
              :value="option.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item>
          <el-alert
            :title="currentLocationSourceConfig.title"
            :description="currentLocationSourceConfig.description"
            type="info"
            :closable="false"
            show-icon
          />
        </el-form-item>

        <el-form-item label="备注">
          <el-input
            v-model="form.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入备注信息"
          />
        </el-form-item>

        <el-form-item label="上传文件">
          <div class="upload-panel">
            <el-alert
              v-if="!form.mission_id"
              title="请先保存任务信息，然后再上传定位元数据或图像文件"
              type="info"
              :closable="false"
              style="margin-bottom: 12px"
            />

            <template v-else>
              <el-alert
                :title="currentLocationSourceConfig.uploadTitle"
                :description="currentLocationSourceConfig.uploadDescription"
                type="success"
                :closable="false"
                show-icon
                style="margin-bottom: 12px"
              />

              <div class="upload-grid">
                <div class="upload-section upload-section-neutral upload-guide-card">
                  <div class="upload-section-title">当前上传说明</div>
                  <div class="upload-section-description">
                    先确认定位来源，再分别上传定位元数据与 RGB/NIR 图像。CSV 仅用于坐标或航点信息，不替代影像本身。
                  </div>
                </div>

                <div v-if="isCsvLocationSource" class="upload-section csv-upload-section upload-meta-card">
                  <div class="upload-section-header">
                    <div>
                      <div class="upload-section-title">CSV 元数据</div>
                      <div class="upload-section-description">
                        上传 1 个 CSV 文件，为当前任务的图像提供坐标或航点信息。
                      </div>
                    </div>
                    <el-tag v-if="currentCsvFilename" type="success" size="small">
                      已关联：{{ currentCsvFilename }}
                    </el-tag>
                  </div>

                  <el-upload
                    ref="csvUploadRef"
                    v-model:file-list="csvFileList"
                    :action="`${apiBaseUrl}/detection/upload`"
                    :headers="uploadHeaders"
                    :data="csvUploadData"
                    name="files"
                    :disabled="!form.mission_id"
                    :on-success="(res: any, file: any) => handleUploadSuccess(res, file, 'csv')"
                    :on-error="(err: any, file: any) => handleUploadError(err, file, 'csv')"
                    :on-remove="(file: any) => handleRemove(file, 'csv')"
                    :before-upload="(file: File) => beforeUpload(file, 'csv')"
                    :limit="1"
                    :on-exceed="handleCsvExceed"
                    accept=".csv,text/csv"
                  >
                    <el-button type="primary" plain>上传 CSV 元数据</el-button>
                    <template #tip>
                      <div class="el-upload__tip">
                        仅支持 1 个 .csv 文件；再次上传会替换当前任务关联的 CSV 文件名。
                      </div>
                    </template>
                  </el-upload>
                </div>

                <div v-else class="upload-section upload-section-neutral upload-meta-card">
                  <div class="upload-section-title">定位元数据</div>
                  <div class="upload-section-description">
                    当前定位来源为“{{ currentLocationSourceConfig.label }}”，无需单独上传 CSV 文件。
                  </div>
                </div>

                <div class="upload-section rgb-upload-section upload-image-card">
                  <div class="upload-section-header">
                    <div>
                      <div class="upload-section-title">RGB 图像（可见光）</div>
                      <div class="upload-section-description">
                        用于分割、诊断与后续分析，支持 JPG / PNG / TIFF，最多 200 张。
                      </div>
                    </div>
                    <el-tag size="small" type="info">{{ rgbFileList.length }} 张</el-tag>
                  </div>

                  <div v-if="rgbFileList.length > 0" class="upload-summary">
                    <div class="upload-summary-header">
                      <span>已上传摘要</span>
                      <el-button
                        v-if="hasMoreRgbFiles"
                        type="primary"
                        link
                        @click="openFileListDialog('rgb')"
                      >
                        更多 {{ rgbFileList.length - uploadPreviewLimit }} 项
                      </el-button>
                    </div>
                    <div class="upload-summary-list">
                      <div
                        v-for="file in rgbPreviewFiles"
                        :key="file.uid || file.name"
                        class="upload-summary-item"
                      >
                        <span class="upload-summary-name">{{ file.name }}</span>
                        <el-tag size="small" type="info">RGB</el-tag>
                      </div>
                    </div>
                  </div>

                  <el-upload
                    ref="rgbUploadRef"
                    v-model:file-list="rgbFileList"
                    :action="`${apiBaseUrl}/detection/upload`"
                    :headers="uploadHeaders"
                    :data="rgbUploadData"
                    name="files"
                    :disabled="!form.mission_id"
                    :show-file-list="false"
                    :on-success="(res: any, file: any) => handleUploadSuccess(res, file, 'rgb')"
                    :on-error="(err: any, file: any) => handleUploadError(err, file, 'rgb')"
                    :on-preview="handlePreview"
                    :on-remove="(file: any) => handleRemove(file, 'rgb')"
                    :before-upload="(file: File) => beforeUpload(file, 'rgb')"
                    :limit="200"
                    :on-exceed="handleExceed"
                    accept="image/*"
                    list-type="picture-card"
                    multiple
                  >
                    <el-icon><Plus /></el-icon>
                  </el-upload>
                </div>

                <div class="upload-section nir-upload-section upload-image-card">
                  <div class="upload-section-header">
                    <div>
                      <div class="upload-section-title">NIR 图像（近红外）</div>
                      <div class="upload-section-description">
                        与 RGB 图像按上传顺序一一对应，用于 4 通道分析，支持 JPG / PNG / TIFF，最多 200 张。
                      </div>
                    </div>
                    <el-tag size="small" type="warning">{{ nirFileList.length }} 张</el-tag>
                  </div>

                  <div v-if="nirFileList.length > 0" class="upload-summary">
                    <div class="upload-summary-header">
                      <span>已上传摘要</span>
                      <el-button
                        v-if="hasMoreNirFiles"
                        type="primary"
                        link
                        @click="openFileListDialog('nir')"
                      >
                        更多 {{ nirFileList.length - uploadPreviewLimit }} 项
                      </el-button>
                    </div>
                    <div class="upload-summary-list">
                      <div
                        v-for="file in nirPreviewFiles"
                        :key="file.uid || file.name"
                        class="upload-summary-item"
                      >
                        <span class="upload-summary-name">{{ file.name }}</span>
                        <el-tag size="small" type="warning">NIR</el-tag>
                      </div>
                    </div>
                  </div>

                  <el-upload
                    ref="nirUploadRef"
                    v-model:file-list="nirFileList"
                    :action="`${apiBaseUrl}/detection/upload`"
                    :headers="uploadHeaders"
                    :data="nirUploadData"
                    name="files"
                    :disabled="!form.mission_id"
                    :show-file-list="false"
                    :on-success="(res: any, file: any) => handleUploadSuccess(res, file, 'nir')"
                    :on-error="(err: any, file: any) => handleUploadError(err, file, 'nir')"
                    :on-preview="handlePreview"
                    :on-remove="(file: any) => handleRemove(file, 'nir')"
                    :before-upload="(file: File) => beforeUpload(file, 'nir')"
                    :limit="200"
                    :on-exceed="handleExceed"
                    accept="image/*"
                    list-type="picture-card"
                    multiple
                  >
                    <el-icon><Plus /></el-icon>
                  </el-upload>
                </div>
              </div>
            </template>

            <el-alert
              v-if="rgbFileList.length > 0 && nirFileList.length > 0 && rgbFileList.length !== nirFileList.length"
              :title="`RGB图像(${rgbFileList.length}张)与NIR图像(${nirFileList.length}张)数量不一致，请确保一一对应`"
              type="warning"
              :closable="false"
              style="margin-top: 12px"
            />

            <div v-if="rgbFileList.length > 0 && nirFileList.length > 0" class="pairing-preview">
              <div class="pairing-header">
                <div class="pairing-title">配对预览（按上传顺序一一对应）</div>
                <el-button
                  v-if="hasMorePairingRows"
                  type="primary"
                  link
                  @click="pairingDialogVisible = true"
                >
                  查看全部 {{ pairingPreview.length }} 组
                </el-button>
              </div>
              <el-table :data="pairingPreviewRows" size="small" border max-height="200">
                <el-table-column label="序号" width="60" align="center">
                  <template #default="{ row }">{{ row.index }}</template>
                </el-table-column>
                <el-table-column label="RGB文件" min-width="150">
                  <template #default="{ row }">
                    <span :class="{ 'file-missing': !row.rgb }">{{ row.rgb || '(缺失)' }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="NIR文件" min-width="150">
                  <template #default="{ row }">
                    <span :class="{ 'file-missing': !row.nir }">{{ row.nir || '(缺失)' }}</span>
                  </template>
                </el-table-column>
                <el-table-column label="状态" width="80" align="center">
                  <template #default="{ row }">
                    <el-tag :type="row.matched ? 'success' : 'danger'" size="small">
                      {{ row.matched ? '已配对' : '缺失' }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <div v-if="uploadProgress.show" class="upload-progress">
              <div class="progress-header">
                <span>正在上传: {{ uploadProgress.current }}/{{ uploadProgress.total }}</span>
                <span>{{ uploadProgress.percent }}%</span>
              </div>
              <el-progress
                :percentage="uploadProgress.percent"
                :status="uploadProgress.status"
                :stroke-width="20"
              />
              <div class="progress-info">
                <span>已上传: {{ uploadProgress.uploaded }}张</span>
                <span>失败: {{ uploadProgress.failed }}张</span>
              </div>
            </div>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitForm" :loading="submitting">
          确定
        </el-button>
      </template>
    </el-dialog>

    <el-dialog
      v-model="fileListDialogVisible"
      :title="fileListDialogTitle"
      width="680px"
    >
      <div class="full-file-list">
        <div class="full-file-list-meta">
          共 {{ activeFileList.length }} 个文件
        </div>
        <el-table :data="activeFileList" size="small" border max-height="420">
          <el-table-column type="index" label="序号" width="70" align="center" />
          <el-table-column label="文件名" min-width="340">
            <template #default="{ row }">
              <span>{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="100" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="row.status === 'success' ? 'success' : 'info'">
                {{ row.status === 'success' ? '已上传' : '待上传' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="操作" width="150" align="center">
            <template #default="{ row }">
              <el-button type="primary" link @click="handlePreview(row)">预览</el-button>
              <el-button type="danger" link @click="handleRemove(row, activeFileListType)">移除</el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-dialog>

    <el-dialog
      v-model="pairingDialogVisible"
      title="完整配对预览"
      width="760px"
    >
      <el-table :data="pairingPreview" size="small" border max-height="460">
        <el-table-column label="序号" width="70" align="center">
          <template #default="{ row }">{{ row.index }}</template>
        </el-table-column>
        <el-table-column label="RGB文件" min-width="220">
          <template #default="{ row }">
            <span :class="{ 'file-missing': !row.rgb }">{{ row.rgb || '(缺失)' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="NIR文件" min-width="220">
          <template #default="{ row }">
            <span :class="{ 'file-missing': !row.nir }">{{ row.nir || '(缺失)' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <el-tag :type="row.matched ? 'success' : 'danger'" size="small">
              {{ row.matched ? '已配对' : '缺失' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useMissionStore } from '@/stores/mission'
import { formatDate, formatMissionStatus, getStatusType } from '@/utils/format'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, UploadUserFile } from 'element-plus'
import type { Mission, LocationSource, CreateMissionRequest, UpdateMissionRequest, MissionMetadata } from '@/types/mission'
import {
  Plus, Refresh, Folder, Location, Calendar, View, Edit, Delete
} from '@element-plus/icons-vue'

const router = useRouter()
const missionStore = useMissionStore()

const loading = ref(false)
const submitting = ref(false)
const dialogVisible = ref(false)
const dialogTitle = ref('新建任务')
const formRef = ref<FormInstance>()
const rgbUploadRef = ref()
const nirUploadRef = ref()
const csvUploadRef = ref()

const missions = ref<Mission[]>([])
const rgbFileList = ref<any[]>([])
const nirFileList = ref<any[]>([])
const csvFileList = ref<UploadUserFile[]>([])
const uploadedFiles = ref<string[]>([])
const fileListDialogVisible = ref(false)
const pairingDialogVisible = ref(false)
const activeFileListType = ref<'rgb' | 'nir'>('rgb')
const uploadPreviewLimit = 4
const pairingPreviewLimit = 4

const locationSourceOptions: Array<{ label: string; value: LocationSource }> = [
  { label: '文件名坐标', value: 'filename_coords' },
  { label: 'CSV 元数据', value: 'csv_metadata' },
  { label: '图片 EXIF-GPS', value: 'exif_gps' },
  { label: '无定位信息', value: 'none' }
]

const locationSourceConfigMap: Record<LocationSource, {
  label: string
  title: string
  description: string
  uploadTitle: string
  uploadDescription: string
}> = {
  filename_coords: {
    label: '文件名坐标',
    title: '将按文件名中的坐标信息为后续拼接分析做准备',
    description: '适用于文件名已包含切片位置或网格坐标的数据，后续任务级拼接会优先解析文件名。',
    uploadTitle: '当前任务已选择“文件名坐标”',
    uploadDescription: '请尽量保持文件名中的坐标片段不被改写，后续会从文件名解析切片位置。'
  },
  csv_metadata: {
    label: 'CSV 元数据',
    title: '将按外部 CSV 元数据驱动后续拼接分析',
    description: '适用于图像坐标信息保存在独立 CSV 文件中的场景。请先保存任务，再上传 1 个 CSV 元数据文件与 RGB/NIR 图像关联。',
    uploadTitle: '当前任务已选择“CSV 元数据”',
    uploadDescription: '请先上传 1 个 CSV 元数据文件，再继续上传 RGB/NIR 图像；CSV 用于提供图像坐标或航点信息。'
  },
  exif_gps: {
    label: '图片 EXIF-GPS',
    title: '将尝试使用图像 EXIF-GPS 作为辅助定位信息',
    description: '适用于拍摄设备已写入 GPS 的图片。地图展示可作为辅助定位，但精度依赖原始 EXIF 信息。',
    uploadTitle: '当前任务已选择“图片 EXIF-GPS”',
    uploadDescription: '请保留原始图像 EXIF 信息；只有图像自带 GPS 时，后续才能用于辅助地图展示。'
  },
  none: {
    label: '无定位信息',
    title: '该任务暂不使用空间定位信息',
    description: '适用于仅关注常规分割、诊断和结果展示的场景，后续将禁用依赖空间定位的能力。',
    uploadTitle: '当前任务已选择“无定位信息”',
    uploadDescription: '可继续上传 RGB/NIR 图像并执行现有分析流程，但后续不会启用空间拼接与地图定位能力。'
  }
}

// 上传进度状态
const uploadProgress = reactive({
  show: false,
  current: 0,
  total: 0,
  percent: 0,
  uploaded: 0,
  failed: 0,
  status: 'success' as 'success' | 'exception' | 'warning',
  startTime: 0
})

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1'
const uploadHeaders = {
  'Authorization': `Bearer ${localStorage.getItem('access_token')}`
}

// RGB和NIR独立上传参数（消除竞态条件）
const rgbUploadData = reactive({
  mission_id: '',
  file_type: 'rgb'
})
const nirUploadData = reactive({
  mission_id: '',
  file_type: 'nir'
})
const csvUploadData = reactive({
  mission_id: '',
  file_type: 'csv'
})

// 配对预览计算属性
const pairingPreview = computed(() => {
  const maxLen = Math.max(rgbFileList.value.length, nirFileList.value.length)
  const pairs = []
  for (let i = 0; i < maxLen; i++) {
    pairs.push({
      index: i + 1,
      rgb: rgbFileList.value[i]?.name || '',
      nir: nirFileList.value[i]?.name || '',
      matched: i < rgbFileList.value.length && i < nirFileList.value.length
    })
  }
  return pairs
})

const rgbPreviewFiles = computed(() => rgbFileList.value.slice(0, uploadPreviewLimit))
const nirPreviewFiles = computed(() => nirFileList.value.slice(0, uploadPreviewLimit))
const hasMoreRgbFiles = computed(() => rgbFileList.value.length > uploadPreviewLimit)
const hasMoreNirFiles = computed(() => nirFileList.value.length > uploadPreviewLimit)
const pairingPreviewRows = computed(() => pairingPreview.value.slice(0, pairingPreviewLimit))
const hasMorePairingRows = computed(() => pairingPreview.value.length > pairingPreviewLimit)
const activeFileList = computed(() => {
  return activeFileListType.value === 'rgb' ? rgbFileList.value : nirFileList.value
})
const fileListDialogTitle = computed(() => {
  return activeFileListType.value === 'rgb' ? 'RGB 文件列表' : 'NIR 文件列表'
})

const currentLocationSourceConfig = computed(() => {
  return locationSourceConfigMap[form.mission_metadata.location_source]
})

const isCsvLocationSource = computed(() => form.mission_metadata.location_source === 'csv_metadata')

const currentCsvFilename = computed(() => form.mission_metadata.csv_filename || '')


const filters = reactive({
  keyword: '',
  cropType: '',
  status: ''
})

const pagination = reactive({
  page: 1,
  pageSize: 10,
  total: 0
})

const form = reactive({
  mission_id: '',
  mission_name: '',
  location: '',
  crop_type: '',
  area_hectares: 0,
  flight_date: '',
  location_source: 'none' as LocationSource,
  mission_metadata: {
    location_source: 'none' as LocationSource,
    csv_filename: null,
    has_geo_files: null
  } as MissionMetadata,
  notes: ''
})

const rules = {
  mission_name: [
    { required: true, message: '请输入任务名称', trigger: 'blur' }
  ],
  location: [
    { required: true, message: '请输入位置', trigger: 'blur' }
  ],
  crop_type: [
    { required: true, message: '请选择作物类型', trigger: 'change' }
  ],
  area_hectares: [
    { required: true, message: '请输入面积', trigger: 'blur' }
  ],
  flight_date: [
    { required: true, message: '请选择飞行日期', trigger: 'change' }
  ],
  location_source: [
    { required: true, message: '请选择定位来源', trigger: 'change' }
  ]
}

onMounted(() => {
  loadMissions()
})

function getLocationSourceLabel(source?: LocationSource | null) {
  return locationSourceConfigMap[source || 'none'].label
}

function openFileListDialog(fileType: 'rgb' | 'nir') {
  activeFileListType.value = fileType
  fileListDialogVisible.value = true
}

function syncLocationSourceMetadata(source: LocationSource) {
  form.location_source = source
  form.mission_metadata.location_source = source

  if (source !== 'csv_metadata') {
    form.mission_metadata.csv_filename = null
    form.mission_metadata.has_geo_files = null
    csvFileList.value = []
  }
}

function buildMissionPayload(): CreateMissionRequest {
  return {
    mission_name: form.mission_name,
    location: form.location || undefined,
    crop_type: form.crop_type || undefined,
    area_hectares: form.area_hectares || undefined,
    flight_date: form.flight_date,
    mission_metadata: {
      location_source: form.mission_metadata.location_source,
      csv_filename: form.mission_metadata.csv_filename || undefined,
      has_geo_files: form.mission_metadata.has_geo_files ?? undefined
    }
  }
}

// 加载任务列表
async function loadMissions() {
  loading.value = true
  try {
    const response = await missionStore.fetchMissions({
      page: pagination.page,
      page_size: pagination.pageSize,
      keyword: filters.keyword,
      crop_type: filters.cropType,
      status: filters.status
    })
    missions.value = response.items
    pagination.total = response.total
  } catch (error: any) {
    ElMessage.error(error.message || '加载任务列表失败')
  } finally {
    loading.value = false
  }
}

// 重置筛选条件
function resetFilters() {
  filters.keyword = ''
  filters.cropType = ''
  filters.status = ''
  pagination.page = 1
  loadMissions()
}

// 显示创建对话框
function showCreateDialog() {
  dialogTitle.value = '新建任务'
  resetForm()
  dialogVisible.value = true
}

// 查看任务详情
function viewMission(mission: Mission) {
  router.push(`/visualization?mission=${mission.mission_id}`)
}

// 编辑任务
function editMission(mission: Mission) {
  dialogTitle.value = '编辑任务'
  const metadata: MissionMetadata = {
    location_source: mission.mission_metadata?.location_source || 'none',
    csv_filename: mission.mission_metadata?.csv_filename || null,
    has_geo_files: mission.mission_metadata?.has_geo_files ?? null
  }

  form.mission_id = mission.mission_id
  form.mission_name = mission.mission_name
  form.location = mission.location || ''
  form.crop_type = mission.crop_type || ''
  form.area_hectares = mission.area_hectares || 0
  form.flight_date = mission.flight_date || ''
  form.location_source = metadata.location_source
  form.mission_metadata = metadata
  form.notes = ''
  rgbUploadData.mission_id = mission.mission_id
  nirUploadData.mission_id = mission.mission_id
  csvUploadData.mission_id = mission.mission_id
  csvFileList.value = metadata.csv_filename
    ? [{ name: metadata.csv_filename, status: 'success' }]
    : []
  dialogVisible.value = true
}

// 删除任务
async function deleteMission(mission: Mission) {
  try {
    await ElMessageBox.confirm(
      `确定要删除任务"${mission.mission_name}"吗？`,
      '警告',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    await missionStore.deleteMission(mission.mission_id)
    ElMessage.success('删除成功')
    loadMissions()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 提交表单
async function submitForm() {
  if (!formRef.value) return

  try {
    await formRef.value.validate()
    submitting.value = true

    if (form.mission_id) {
      const payload: UpdateMissionRequest = buildMissionPayload()

      await missionStore.updateMission(form.mission_id, payload)
      ElMessage.success('更新成功')
      dialogVisible.value = false
      loadMissions()
    } else {
      const result = await missionStore.createMission(buildMissionPayload())
      if (result && result.mission_id) {
        form.mission_id = result.mission_id
        rgbUploadData.mission_id = result.mission_id
        nirUploadData.mission_id = result.mission_id
        csvUploadData.mission_id = result.mission_id
        ElMessage.success('任务创建成功，现在可以上传定位元数据和图像文件了')
        loadMissions()
      } else {
        ElMessage.error('任务创建失败，无法获取任务ID')
        dialogVisible.value = false
      }
    }
  } catch (error: any) {
    if (error !== false) {
      ElMessage.error(error.message || '操作失败')
    }
  } finally {
    submitting.value = false
  }
}

// 重置表单
function resetForm() {
  form.mission_id = ''
  form.mission_name = ''
  form.location = ''
  form.crop_type = ''
  form.area_hectares = 0
  form.flight_date = ''
  form.location_source = 'none'
  form.mission_metadata = {
    location_source: 'none',
    csv_filename: null,
    has_geo_files: null
  }
  form.notes = ''
  rgbUploadData.mission_id = ''
  nirUploadData.mission_id = ''
  csvUploadData.mission_id = ''
  rgbFileList.value = []
  nirFileList.value = []
  csvFileList.value = []
  uploadedFiles.value = []
  fileListDialogVisible.value = false
  pairingDialogVisible.value = false
  activeFileListType.value = 'rgb'
  formRef.value?.clearValidate()
}

// 上传前检查
function beforeUpload(file: File, fileType: 'rgb' | 'nir' | 'csv') {
  if (fileType === 'csv') {
    const isCsv = file.name.toLowerCase().endsWith('.csv') || file.type === 'text/csv'
    const isLt10M = file.size / 1024 / 1024 < 10

    if (!isCsv) {
      ElMessage.error('只能上传 CSV 文件!')
      return false
    }
    if (!isLt10M) {
      ElMessage.error('CSV 文件大小不能超过 10MB!')
      return false
    }
    return true
  }

  const isImage = file.type.startsWith('image/')
  const isLt10M = file.size / 1024 / 1024 < 10

  if (!isImage) {
    ElMessage.error('只能上传图片文件!')
    return false
  }
  if (!isLt10M) {
    ElMessage.error('图片大小不能超过 10MB!')
    return false
  }

  if (!uploadProgress.show) {
    uploadProgress.show = true
    uploadProgress.current = 0
    uploadProgress.total = rgbFileList.value.length + nirFileList.value.length
    uploadProgress.percent = 0
    uploadProgress.uploaded = 0
    uploadProgress.failed = 0
    uploadProgress.status = 'success'
    uploadProgress.startTime = Date.now()
  }

  return true
}

// 检查上传是否全部完成
function checkUploadComplete() {
  const total = rgbFileList.value.length + nirFileList.value.length
  const finished = uploadProgress.uploaded + uploadProgress.failed
  uploadProgress.current = finished
  uploadProgress.percent = total > 0 ? Math.min(100, Math.round((finished / total) * 100)) : 0

  if (finished >= total) {
    uploadProgress.status = uploadProgress.failed > 0 ? 'warning' : 'success'
    setTimeout(() => {
      uploadProgress.show = false
    }, 3000)
  }
}

// 上传成功
function handleUploadSuccess(response: any, _file: any, fileType: string) {
  if (fileType === 'csv') {
    if (response.data?.csv_filename) {
      form.mission_metadata.csv_filename = response.data.csv_filename
      form.mission_metadata.has_geo_files = true
      csvFileList.value = [{ name: response.data.csv_filename, status: 'success' }]
      ElMessage.success('CSV 元数据上传成功')
    }
    return
  }

  if (response.data?.file_paths) {
    uploadedFiles.value.push(...response.data.file_paths)
  }
  uploadProgress.uploaded++
  checkUploadComplete()
}

// 上传失败
function handleUploadError(_error: any, file: any, fileType: string) {
  if (fileType === 'csv') {
    ElMessage.error(`${file.name} 上传失败`)
    return
  }

  uploadProgress.failed++
  uploadProgress.status = 'exception'
  ElMessage.error(`${file.name} 上传失败`)
  checkUploadComplete()
}

// 预览图片
function handlePreview(file: any) {
  const previewUrl = file.url || file.response?.data?.file_paths?.[0]
  if (previewUrl) {
    window.open(previewUrl, '_blank')
  }
}

// 移除图片
function handleRemove(file: any, fileType: string) {
  if (fileType === 'csv') {
    if (form.mission_metadata.csv_filename === file.name) {
      form.mission_metadata.csv_filename = null
      form.mission_metadata.has_geo_files = null
    }
    return
  }

  const targetList = fileType === 'rgb' ? rgbFileList.value : nirFileList.value
  const targetIndex = targetList.findIndex(item => item.uid === file.uid || item.name === file.name)
  if (targetIndex > -1) {
    targetList.splice(targetIndex, 1)
  }

  const filePaths = file.response?.data?.file_paths || []
  filePaths.forEach((filePath: string) => {
    const index = uploadedFiles.value.indexOf(filePath)
    if (index > -1) {
      uploadedFiles.value.splice(index, 1)
    }
  })
}

// 超出限制
function handleExceed() {
  ElMessage.warning('最多只能上传200张图片')
}

function handleCsvExceed() {
  ElMessage.warning('CSV 元数据最多只能上传 1 个文件')
}

// 处理行点击
function handleRowClick(row: Mission) {
  viewMission(row)
}
</script>

<style scoped>
.missions-container {
  padding: 24px;
}

/* 上传分区样式 */
.upload-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.upload-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
  align-items: start;
}

.upload-section {
  padding: 12px;
  border-radius: 8px;
  margin-bottom: 0;
}

.upload-guide-card,
.upload-meta-card {
  min-height: 120px;
}

.upload-image-card {
  min-height: 280px;
}

.upload-section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 10px;
}

.upload-section-description {
  font-size: 13px;
  line-height: 1.6;
  color: #606266;
}

.upload-section-neutral {
  border: 1px solid #ebeef5;
  background: #fafafa;
}

.csv-upload-section {
  border-left: 3px solid #67c23a;
  background: #f0f9eb;
}

.rgb-upload-section {
  border-left: 3px solid #409eff;
  background: #f0f7ff;
}

.nir-upload-section {
  border-left: 3px solid #e6a23c;
  background: #fdf6ec;
}

.upload-section-title {
  font-size: 14px;
  font-weight: 600;
  margin-bottom: 8px;
  color: #303133;
}

.upload-summary {
  margin-bottom: 12px;
  padding: 10px;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(220, 223, 230, 0.9);
}

.upload-summary-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  font-size: 13px;
  font-weight: 500;
  color: #606266;
}

.upload-summary-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.upload-summary-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 8px 10px;
  border-radius: 6px;
  background: #fff;
  border: 1px solid #ebeef5;
}

.upload-summary-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 13px;
  color: #303133;
}

.full-file-list-meta {
  margin-bottom: 12px;
  font-size: 13px;
  color: #606266;
}

/* 配对预览表 */
.pairing-preview {
  margin-top: 12px;
}

.pairing-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}

.pairing-title {
  font-size: 13px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 0;
}

.file-missing {
  color: #f56c6c;
  font-style: italic;
}

/* 上传进度样式 */
.upload-progress {
  margin-top: 4px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  border: 1px solid #e4e7ed;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.progress-info {
  display: flex;
  justify-content: space-between;
  margin-top: 12px;
  font-size: 13px;
  color: #606266;
}

.progress-info span {
  padding: 4px 12px;
  background: white;
  border-radius: 4px;
  border: 1px solid #dcdfe6;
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

@media (max-width: 900px) {
  .upload-grid {
    grid-template-columns: 1fr;
  }

  .upload-section-header,
  .upload-summary-header,
  .pairing-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .upload-summary-item {
    flex-direction: column;
    align-items: flex-start;
  }
}

/* 筛选卡片 */
.filter-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

/* 表格卡片 */
.table-card {
  border-radius: 12px;
}

.mission-name-cell,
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

/* 分页 */
.pagination {
  margin-top: 20px;
  display: flex;
  justify-content: flex-end;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .missions-container {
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
}
</style>
