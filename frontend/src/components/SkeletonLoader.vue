<!-- 骨架屏组件 - 数据加载时的占位符 -->
<template>
  <div class="skeleton-container">
    <!-- 卡片骨架屏 -->
    <div v-if="type === 'card'" class="skeleton-card">
      <div class="skeleton-header">
        <div class="skeleton-line skeleton-title"></div>
        <div class="skeleton-circle skeleton-icon"></div>
      </div>
      <div class="skeleton-body">
        <div v-for="i in rows" :key="i" class="skeleton-line" :style="{ width: getRandomWidth() }"></div>
      </div>
    </div>

    <!-- 图表骨架屏 -->
    <div v-else-if="type === 'chart'" class="skeleton-chart">
      <div class="skeleton-chart-header">
        <div class="skeleton-line skeleton-chart-title"></div>
      </div>
      <div class="skeleton-chart-body">
        <div class="skeleton-bars">
          <div v-for="i in 5" :key="i" class="skeleton-bar" :style="{ height: getRandomHeight() }"></div>
        </div>
      </div>
    </div>

    <!-- 列表骨架屏 -->
    <div v-else-if="type === 'list'" class="skeleton-list">
      <div v-for="i in rows" :key="i" class="skeleton-list-item">
        <div class="skeleton-circle skeleton-avatar"></div>
        <div class="skeleton-list-content">
          <div class="skeleton-line skeleton-list-title"></div>
          <div class="skeleton-line skeleton-list-subtitle"></div>
        </div>
      </div>
    </div>

    <!-- 地图骨架屏 -->
    <div v-else-if="type === 'map'" class="skeleton-map">
      <div class="skeleton-map-overlay">
        <div class="skeleton-spinner"></div>
        <div class="skeleton-text">加载地图中...</div>
      </div>
    </div>

    <!-- 表格骨架屏 -->
    <div v-else-if="type === 'table'" class="skeleton-table">
      <div class="skeleton-table-header">
        <div v-for="i in columns" :key="i" class="skeleton-line skeleton-table-cell"></div>
      </div>
      <div v-for="i in rows" :key="i" class="skeleton-table-row">
        <div v-for="j in columns" :key="j" class="skeleton-line skeleton-table-cell"></div>
      </div>
    </div>

    <!-- 默认骨架屏 -->
    <div v-else class="skeleton-default">
      <div v-for="i in rows" :key="i" class="skeleton-line" :style="{ width: getRandomWidth() }"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  type?: 'card' | 'chart' | 'list' | 'map' | 'table' | 'default'
  rows?: number
  columns?: number
  animated?: boolean
}

withDefaults(defineProps<Props>(), {
  type: 'default',
  rows: 3,
  columns: 4,
  animated: true
})

// 生成随机宽度（用于模拟不同长度的文本）
const getRandomWidth = () => {
  const widths = ['60%', '70%', '80%', '90%', '100%']
  return widths[Math.floor(Math.random() * widths.length)]
}

// 生成随机高度（用于模拟柱状图）
const getRandomHeight = () => {
  const heights = ['40%', '60%', '80%', '100%', '70%']
  return heights[Math.floor(Math.random() * heights.length)]
}
</script>

<style scoped>
.skeleton-container {
  width: 100%;
  height: 100%;
}

/* 骨架屏基础样式 */
.skeleton-line,
.skeleton-circle,
.skeleton-bar {
  background: linear-gradient(90deg, #f2f2f2 25%, #e6e6e6 50%, #f2f2f2 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s ease-in-out infinite;
  border-radius: 4px;
}

@keyframes skeleton-loading {
  0% {
    background-position: 200% 0;
  }
  100% {
    background-position: -200% 0;
  }
}

.skeleton-line {
  height: 16px;
  margin-bottom: 12px;
}

.skeleton-circle {
  border-radius: 50%;
}

/* 卡片骨架屏 */
.skeleton-card {
  padding: 20px;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.skeleton-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.skeleton-title {
  width: 150px;
  height: 20px;
}

.skeleton-icon {
  width: 24px;
  height: 24px;
}

.skeleton-body {
  display: flex;
  flex-direction: column;
}

/* 图表骨架屏 */
.skeleton-chart {
  width: 100%;
  height: 100%;
  padding: 20px;
  background: white;
  border-radius: 8px;
}

.skeleton-chart-header {
  margin-bottom: 20px;
}

.skeleton-chart-title {
  width: 120px;
  height: 18px;
}

.skeleton-chart-body {
  height: calc(100% - 60px);
  display: flex;
  align-items: flex-end;
}

.skeleton-bars {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: 20px;
}

.skeleton-bar {
  flex: 1;
  background: linear-gradient(90deg, #f2f2f2 25%, #e6e6e6 50%, #f2f2f2 75%);
  background-size: 200% 100%;
  animation: skeleton-loading 1.5s ease-in-out infinite;
  border-radius: 4px 4px 0 0;
}

/* 列表骨架屏 */
.skeleton-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.skeleton-list-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: white;
  border-radius: 8px;
}

.skeleton-avatar {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
}

.skeleton-list-content {
  flex: 1;
}

.skeleton-list-title {
  width: 60%;
  height: 16px;
  margin-bottom: 8px;
}

.skeleton-list-subtitle {
  width: 40%;
  height: 14px;
}

/* 地图骨架屏 */
.skeleton-map {
  width: 100%;
  height: 100%;
  background: #f5f7fa;
  border-radius: 8px;
  position: relative;
  overflow: hidden;
}

.skeleton-map-overlay {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
}

.skeleton-spinner {
  width: 40px;
  height: 40px;
  margin: 0 auto 12px;
  border: 3px solid #e4e7ed;
  border-top-color: #409eff;
  border-radius: 50%;
  animation: skeleton-spin 1s linear infinite;
}

@keyframes skeleton-spin {
  to {
    transform: rotate(360deg);
  }
}

.skeleton-text {
  font-size: 14px;
  color: #909399;
}

/* 表格骨架屏 */
.skeleton-table {
  width: 100%;
  background: white;
  border-radius: 8px;
  padding: 16px;
}

.skeleton-table-header {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #e4e7ed;
}

.skeleton-table-row {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}

.skeleton-table-cell {
  flex: 1;
  height: 16px;
}

/* 默认骨架屏 */
.skeleton-default {
  padding: 20px;
}

/* 禁用动画（性能优化） */
.skeleton-container.no-animation .skeleton-line,
.skeleton-container.no-animation .skeleton-circle,
.skeleton-container.no-animation .skeleton-bar {
  animation: none;
  background: #f2f2f2;
}
</style>
