<template>
  <div class="empty-container">
    <el-empty :description="description" :image-size="imageSize">
      <template #image>
        <el-icon :size="60">
          <Box />
        </el-icon>
      </template>
      <slot></slot>
    </el-empty>
  </div>
</template>

<script setup lang="ts">
import { Box } from '@element-plus/icons-vue'

withDefaults(defineProps<{
  description?: string
  imageSize?: number
}>(), {
  description: '暂无数据',
  imageSize: 200
})
</script>

<style scoped>
.empty-container {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
}
</style>
