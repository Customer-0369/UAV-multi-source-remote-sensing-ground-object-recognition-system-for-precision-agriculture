<template>
  <div class="login-container">
    <!-- 背景装饰 -->
    <div class="background-decoration">
      <div class="circle circle-1"></div>
      <div class="circle circle-2"></div>
      <div class="circle circle-3"></div>
    </div>

    <!-- 登录/注册卡片 -->
    <el-card class="login-card" shadow="always">
      <template #header>
        <div class="header-content">
          <div class="logo-section">
            <el-icon :size="48" color="#409eff"><Crop /></el-icon>
          </div>
          <h2>农业无人机遥感系统</h2>
          <p class="subtitle">面向精准农业的无人机多源遥感地物识别系统</p>
        </div>
      </template>

      <!-- 登录表单 -->
      <el-form v-if="!isRegister" ref="loginFormRef" :model="loginForm" :rules="loginRules" @submit.prevent="handleLogin">
        <el-form-item prop="username">
          <el-input v-model="loginForm.username" placeholder="请输入用户名" size="large" clearable>
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="loginForm.password" type="password" placeholder="请输入密码" size="large" show-password @keyup.enter="handleLogin">
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-checkbox v-model="rememberMe">记住密码</el-checkbox>
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="handleLogin" class="submit-button" size="large">
          <span v-if="!loading">登 录</span>
          <span v-else>登录中...</span>
        </el-button>
      </el-form>

      <!-- 注册表单 -->
      <el-form v-else ref="registerFormRef" :model="registerForm" :rules="registerRules" @submit.prevent="handleRegister">
        <el-form-item prop="username">
          <el-input v-model="registerForm.username" placeholder="设置用户名" size="large" clearable>
            <template #prefix><el-icon><User /></el-icon></template>
          </el-input>
        </el-form-item>
<!-- LOGIN_CONTINUE -->
        <el-form-item prop="password">
          <el-input v-model="registerForm.password" type="password" placeholder="设置密码（至少6位）" size="large" show-password>
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item prop="confirmPassword">
          <el-input v-model="registerForm.confirmPassword" type="password" placeholder="确认密码" size="large" show-password @keyup.enter="handleRegister">
            <template #prefix><el-icon><Lock /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item prop="full_name">
          <el-input v-model="registerForm.full_name" placeholder="姓名（选填）" size="large" clearable>
            <template #prefix><el-icon><UserFilled /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-button type="primary" :loading="loading" @click="handleRegister" class="submit-button" size="large">
          <span v-if="!loading">注 册</span>
          <span v-else>注册中...</span>
        </el-button>
      </el-form>

      <!-- 切换登录/注册 -->
      <div class="switch-mode">
        <span v-if="!isRegister">
          还没有账号？<el-link type="primary" @click="isRegister = true">立即注册</el-link>
        </span>
        <span v-else>
          已有账号？<el-link type="primary" @click="isRegister = false">返回登录</el-link>
        </span>
      </div>
    </el-card>

    <!-- 页脚 -->
    <div class="footer">
      <p>面向精准农业的无人机多源遥感地物识别系统 | 毕业设计</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { register as registerApi } from '@/api/auth'
import { ElMessage } from 'element-plus'
import { User, Lock, Crop, UserFilled } from '@element-plus/icons-vue'
import type { FormInstance } from 'element-plus'

const router = useRouter()
const authStore = useAuthStore()

const loginFormRef = ref<FormInstance>()
const registerFormRef = ref<FormInstance>()
const loading = ref(false)
const rememberMe = ref(false)
const isRegister = ref(false)

const loginForm = reactive({ username: '', password: '' })
const registerForm = reactive({ username: '', password: '', confirmPassword: '', full_name: '' })

const loginRules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }, { min: 3, message: '用户名至少3个字符', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }, { min: 6, message: '密码至少6个字符', trigger: 'blur' }]
}

const validateConfirmPassword = (_rule: any, value: string, callback: any) => {
  if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const registerRules = {
  username: [{ required: true, message: '请设置用户名', trigger: 'blur' }, { min: 3, message: '用户名至少3个字符', trigger: 'blur' }],
  password: [{ required: true, message: '请设置密码', trigger: 'blur' }, { min: 6, message: '密码至少6个字符', trigger: 'blur' }],
  confirmPassword: [{ required: true, message: '请确认密码', trigger: 'blur' }, { validator: validateConfirmPassword, trigger: 'blur' }],
  full_name: []
}

const handleLogin = async () => {
  if (!loginFormRef.value) return
  try {
    await loginFormRef.value.validate()
    loading.value = true
    await authStore.login(loginForm.username, loginForm.password)
    ElMessage.success('登录成功')
    setTimeout(() => { router.push('/dashboard') }, 500)
  } catch (error: any) {
    ElMessage.error(error.message || '登录失败，请检查用户名和密码')
  } finally {
    loading.value = false
  }
}

const handleRegister = async () => {
  if (!registerFormRef.value) return
  try {
    await registerFormRef.value.validate()
    loading.value = true
    await registerApi({
      username: registerForm.username,
      password: registerForm.password,
      full_name: registerForm.full_name || undefined
    })
    ElMessage.success('注册成功，请登录')
    isRegister.value = false
    loginForm.username = registerForm.username
    loginForm.password = ''
  } catch (error: any) {
    ElMessage.error(error.message || '注册失败')
  } finally {
    loading.value = false
  }
}
</script>
<!-- STYLE_PLACEHOLDER -->

<style scoped>
.login-container {
  position: relative; display: flex; flex-direction: column;
  align-items: center; justify-content: center; min-height: 100vh;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); overflow: hidden;
}
.background-decoration { position: absolute; width: 100%; height: 100%; overflow: hidden; }
.circle { position: absolute; border-radius: 50%; background: rgba(255, 255, 255, 0.1); animation: float 20s infinite ease-in-out; }
.circle-1 { width: 300px; height: 300px; top: -100px; left: -100px; }
.circle-2 { width: 200px; height: 200px; bottom: -50px; right: -50px; animation-delay: 5s; }
.circle-3 { width: 150px; height: 150px; top: 50%; right: 10%; animation-delay: 10s; }
@keyframes float { 0%, 100% { transform: translateY(0) rotate(0deg); } 50% { transform: translateY(-20px) rotate(180deg); } }

.login-card { position: relative; width: 450px; border-radius: 16px; backdrop-filter: blur(10px); animation: slideIn 0.5s ease-out; z-index: 1; }
@keyframes slideIn { from { opacity: 0; transform: translateY(-30px); } to { opacity: 1; transform: translateY(0); } }
.login-card :deep(.el-card__header) { text-align: center; background: linear-gradient(135deg, #f5f7fa 0%, #e8eef5 100%); border-bottom: 2px solid #e4e7ed; padding: 30px 20px; }
.header-content { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.logo-section { width: 80px; height: 80px; display: flex; align-items: center; justify-content: center; background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%); border-radius: 50%; box-shadow: 0 4px 12px rgba(64, 158, 255, 0.3); }
h2 { margin: 0; font-size: 24px; font-weight: 600; color: #303133; }
.subtitle { margin: 0; font-size: 13px; color: #909399; }
.login-card :deep(.el-card__body) { padding: 36px 40px 30px; }
.login-card :deep(.el-form-item) { margin-bottom: 22px; }
.login-card :deep(.el-input__wrapper) { border-radius: 8px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05); transition: all 0.3s; }
.login-card :deep(.el-input__wrapper:hover) { box-shadow: 0 2px 12px rgba(64, 158, 255, 0.2); }
.submit-button { width: 100%; margin-top: 8px; border-radius: 8px; font-size: 16px; font-weight: 500; letter-spacing: 2px; height: 44px; background: linear-gradient(135deg, #409eff 0%, #66b1ff 100%); border: none; }
.submit-button:hover { transform: translateY(-2px); box-shadow: 0 6px 20px rgba(64, 158, 255, 0.4); }
.switch-mode { margin-top: 20px; text-align: center; font-size: 14px; color: #606266; padding-top: 16px; border-top: 1px solid #ebeef5; }
.footer { position: absolute; bottom: 20px; text-align: center; color: rgba(255, 255, 255, 0.8); font-size: 14px; z-index: 1; }
.footer p { margin: 0; }
@media (max-width: 768px) { .login-card { width: 90%; margin: 20px; } .login-card :deep(.el-card__body) { padding: 30px 20px; } h2 { font-size: 20px; } }
</style>

