<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-title">校园共享平台</div>
      <div class="auth-subtitle">登录</div>

      <el-form class="auth-form" @submit.prevent>
        <el-form-item>
          <el-input
            ref="studentIdInput"
            v-model="form.student_id"
            placeholder="请输入13位学号"
            clearable
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-form-item>
          <el-input
            ref="passwordInput"
            v-model="form.password"
            type="password"
            show-password
            placeholder="请输入密码"
            clearable
            @keyup.enter="handleLogin"
          />
        </el-form-item>

        <el-button type="primary" class="auth-button" :loading="loading" @click="handleLogin">
          登录
        </el-button>
      </el-form>

      <div class="auth-footer">
        <span>还没有账号？</span>
        <el-link type="primary" @click="$router.push('/register')">去注册</el-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/utils/request'
import { ElMessage } from 'element-plus'

const router = useRouter()
const loading = ref(false)
const studentIdInput = ref(null)
const passwordInput = ref(null)

const form = reactive({
  student_id: '',
  password: '',
})

async function handleLogin() {
  if (!form.student_id) {
    studentIdInput.value?.focus()
    ElMessage.error('请输入学号')
    return
  }

  if (!form.password) {
    passwordInput.value?.focus()
    ElMessage.error('请输入密码')
    return
  }

  loading.value = true
  try {
    const response = await request.post('/api/users/login', form)
    localStorage.setItem('token', response.data.access_token)
    ElMessage.success('登录成功')
    router.replace('/')
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  box-sizing: border-box;
  background: #fff;
}

.auth-card {
  width: 100%;
  max-width: 400px;
}

.auth-title {
  font-size: 30px;
  font-weight: 700;
  text-align: center;
  color: #303133;
}

.auth-subtitle {
  margin-top: 8px;
  margin-bottom: 24px;
  text-align: center;
  color: #909399;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.auth-button {
  width: 100%;
}

.auth-footer {
  margin-top: 16px;
  display: flex;
  justify-content: center;
  gap: 4px;
  color: #909399;
  font-size: 14px;
}
</style>