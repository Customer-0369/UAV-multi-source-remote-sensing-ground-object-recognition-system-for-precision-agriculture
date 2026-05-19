<!-- 空状态组件 - 优化的空数据展示 -->
<template>
  <div class="empty-state" :class="{ 'empty-state-small': size === 'small' }">
    <div class="empty-icon">
      <!-- 不同类型的图标 -->
      <svg v-if="type === 'no-data'" class="icon" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="30" fill="#f5f7fa" />
        <path d="M32 20v24M20 32h24" stroke="#c0c4cc" stroke-width="3" stroke-linecap="round" />
      </svg>

      <svg v-else-if="type === 'no-result'" class="icon" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="30" fill="#f5f7fa" />
        <circle cx="28" cy="28" r="12" fill="none" stroke="#c0c4cc" stroke-width="3" />
        <line x1="37" y1="37" x2="46" y2="46" stroke="#c0c4cc" stroke-width="3" stroke-linecap="round" />
      </svg>

      <svg v-else-if="type === 'error'" class="icon" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="30" fill="#fef0f0" />
        <path d="M22 22l20 20M42 22l-20 20" stroke="#f56c6c" stroke-width="3" stroke-linecap="round" />
      </svg>

      <svg v-else-if="type === 'network-error'" class="icon" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="30" fill="#fef0f0" />
        <path d="M20 32c0-6.6 5.4-12 12-12s12 5.4 12 12" fill="none" stroke="#f56c6c" stroke-width="3" />
        <line x1="32" y1="44" x2="32" y2="44" stroke="#f56c6c" stroke-width="4" stroke-linecap="round" />
      </svg>

      <svg v-else class="icon" viewBox="0 0 64 64">
        <circle cx="32" cy="32" r="30" fill="#f5f7fa" />
        <path d="M32 20v16M32 42v2" stroke="#c0c4cc" stroke-width="3" stroke-linecap="round" />
      </svg>
    </div>

    <div class="empty-content">
      <h3 v-if="title" class="empty-title">{{ title }}</h3>
      <p class="empty-description">{{ description }}</p>

      <div v-if="$slots.extra || action" class="empty-actions">
        <slot name="extra">
          <el-button v-if="action" :type="actionType" @click="handleAction">
            {{ actionText }}
          </el-button>
        </slot>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  type?: 'no-data' | 'no-result' | 'error' | 'network-error' | 'default'
  title?: string
  description?: string
  size?: 'default' | 'small'
  action?: () => void
  actionText?: string
  actionType?: 'primary' | 'success' | 'warning' | 'danger' | 'info'
}

const props = withDefaults(defineProps<Props>(), {
  type: 'no-data',
  description: '暂无数据',
  size: 'default',
  actionText: '刷新',
  actionType: 'primary'
})

const emit = defineEmits<{
  action: []
}>()

const handleAction = () => {
  if (props.action) {
    props.action()
  }
  emit('action')
}
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
  min-height: 300px;
}

.empty-state-small {
  padding: 40px 20px;
  min-height: 200px;
}

.empty-icon {
  margin-bottom: 20px;
}

.empty-state-small .empty-icon {
  margin-bottom: 12px;
}

.icon {
  width: 120px;
  height: 120px;
  opacity: 0.8;
  animation: empty-fade-in 0.5s ease-out;
}

.empty-state-small .icon {
  width: 80px;
  height: 80px;
}

@keyframes empty-fade-in {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 0.8;
    transform: translateY(0);
  }
}

.empty-content {
  max-width: 400px;
}

.empty-title {
  margin: 0 0 12px 0;
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  animation: empty-fade-in 0.5s ease-out 0.1s both;
}

.empty-state-small .empty-title {
  font-size: 16px;
  margin-bottom: 8px;
}

.empty-description {
  margin: 0 0 24px 0;
  font-size: 14px;
  color: #909399;
  line-height: 1.6;
  animation: empty-fade-in 0.5s ease-out 0.2s both;
}

.empty-state-small .empty-description {
  font-size: 13px;
  margin-bottom: 16px;
}

.empty-actions {
  animation: empty-fade-in 0.5s ease-out 0.3s both;
}

/* 响应式 */
@media (max-width: 768px) {
  .empty-state {
    padding: 40px 20px;
    min-height: 250px;
  }

  .icon {
    width: 100px;
    height: 100px;
  }

  .empty-title {
    font-size: 16px;
  }

  .empty-description {
    font-size: 13px;
  }
}
</style>
