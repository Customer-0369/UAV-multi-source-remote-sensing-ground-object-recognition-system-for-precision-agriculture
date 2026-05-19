import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import MainLayout from '@/layouts/MainLayout.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/login',
      name: 'Login',
      component: () => import('@/views/Login.vue'),
      meta: { requiresAuth: false }
    },
    {
      path: '/',
      component: MainLayout,
      redirect: '/dashboard',
      meta: { requiresAuth: true },
      children: [
        {
          path: '/dashboard',
          name: 'Dashboard',
          component: () => import('@/views/Dashboard.vue'),
          meta: { requiresAuth: true, title: '系统概览' }
        },
        {
          path: '/missions',
          name: 'Missions',
          component: () => import('@/views/Missions.vue'),
          meta: { requiresAuth: true, title: '任务管理' }
        },
        {
          path: '/visualization',
          name: 'DataVisualization',
          component: () => import('@/views/DataVisualization.vue'),
          meta: { requiresAuth: true, title: '结果概览' }
        },
        {
          path: '/detection',
          name: 'Detection',
          component: () => import('@/views/Detection.vue'),
          meta: { requiresAuth: true, title: '语义分割' }
        },
        {
          path: '/inversion',
          name: 'Inversion',
          component: () => import('@/views/Inversion.vue'),
          meta: { requiresAuth: true, title: '农情反演' }
        },
        {
          path: '/diagnosis',
          name: 'Diagnosis',
          component: () => import('@/views/Diagnosis.vue'),
          meta: { requiresAuth: true, title: '智能诊断' }
        },
        {
          path: '/reports',
          name: 'Reports',
          component: () => import('@/views/Reports.vue'),
          meta: { requiresAuth: true, title: '报告中心' }
        }
      ]
    }
  ]
})

// 路由守卫
router.beforeEach((to, _from, next) => {
  const authStore = useAuthStore()

  // 设置页面标题
  if (to.meta.title) {
    document.title = `${to.meta.title} - 农业无人机遥感系统`
  }

  // 检查是否需要认证
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    next({ path: '/login', query: { redirect: to.fullPath } })
  } else if (to.path === '/login' && authStore.isAuthenticated) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
