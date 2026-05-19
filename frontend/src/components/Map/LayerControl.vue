<template>
  <div class="layer-control">
    <div v-for="layer in layers" :key="layer.id" class="layer-item">
      <div class="layer-header">
        <el-checkbox
          :model-value="layer.visible"
          @change="handleToggle(layer.id)"
        >
          {{ layer.name }}
        </el-checkbox>
      </div>
      <div v-if="layer.visible && layer.id !== 'base'" class="layer-opacity">
        <span class="opacity-label">透明度</span>
        <el-slider
          :model-value="layer.opacity * 100"
          @update:model-value="handleOpacityChange(layer.id, $event)"
          :show-tooltip="false"
          size="small"
        />
        <span class="opacity-value">{{ Math.round(layer.opacity * 100) }}%</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { LayerConfig } from '@/types/common'

defineProps<{
  layers: LayerConfig[]
}>()

const emit = defineEmits<{
  (e: 'toggle', layerId: string): void
  (e: 'opacity-change', layerId: string, opacity: number): void
}>()

function handleToggle(layerId: string) {
  emit('toggle', layerId)
}

function handleOpacityChange(layerId: string, value: number) {
  emit('opacity-change', layerId, value / 100)
}
</script>

<style scoped>
.layer-control {
  padding: 8px 0;
}

.layer-item {
  margin-bottom: 16px;
}

.layer-header {
  margin-bottom: 8px;
}

.layer-opacity {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-left: 24px;
}

.opacity-label {
  font-size: 12px;
  color: #606266;
  flex-shrink: 0;
}

.opacity-value {
  font-size: 12px;
  color: #909399;
  width: 36px;
  text-align: right;
  flex-shrink: 0;
}

.el-slider {
  flex: 1;
}
</style>
