<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="auth-title">注册</div>

      <el-form class="auth-form" @submit.prevent>
        <el-form-item>
          <el-input
            ref="studentIdInput"
            v-model="form.student_id"
            placeholder="13位学号，如2025301000001"
            clearable
            @keyup.enter="handleRegister"
          />
          <p v-if="studentIdError" class="field-error">学号必须为13位数字</p>
        </el-form-item>

        <el-form-item>
          <el-input
            ref="nameInput"
            v-model="form.name"
            placeholder="请输入真实姓名"
            clearable
            @keyup.enter="handleRegister"
          />
        </el-form-item>

        <el-form-item>
          <el-input
            ref="phoneInput"
            v-model="form.phone"
            placeholder="请输入手机号"
            clearable
            maxlength="11"
            @input="handlePhoneInput"
            @keyup.enter="handleRegister"
          />
          <p v-if="phoneError" class="field-error">手机号格式不正确</p>
        </el-form-item>

        <el-form-item>
          <el-input
            ref="passwordInput"
            v-model="form.password"
            type="password"
            show-password
            placeholder="请输入密码"
            clearable
            @keyup.enter="handleRegister"
          />
          <div class="strength">
            <el-progress
              :percentage="strength.percentage"
              :stroke-width="8"
              :show-text="false"
              :color="strength.color"
            />
            <div class="strength__text" :style="{ color: strength.color }">{{ strength.text }}</div>
          </div>

          <ul class="rule-list">
            <li v-for="rule in passwordRules" :key="rule.label" :class="{ 'is-ok': rule.ok }">
              <span class="rule-icon">{{ rule.ok ? '✓' : '☐' }}</span>
              <span>{{ rule.label }}</span>
            </li>
          </ul>
        </el-form-item>

        <el-form-item>
          <el-input
            ref="confirmPasswordInput"
            v-model="form.confirmPassword"
            type="password"
            show-password
            placeholder="请再次输入密码"
            clearable
            @keyup.enter="handleRegister"
          />
          <p v-if="confirmPasswordError" class="field-error">两次输入的密码不一致</p>
        </el-form-item>

        <el-button type="primary" class="auth-button" :loading="loading" @click="handleRegister">
          注册
        </el-button>
      </el-form>

      <div class="auth-footer">
        <span>已有账号？</span>
        <el-link type="primary" @click="$router.push('/login')">去登录</el-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import request from '@/utils/request'
import { ElMessage } from 'element-plus'

const router = useRouter()
const loading = ref(false)

const studentIdInput = ref(null)
const nameInput = ref(null)
const phoneInput = ref(null)
const passwordInput = ref(null)
const confirmPasswordInput = ref(null)

const form = reactive({
  student_id: '',
  name: '',
  phone: '',
  password: '',
  confirmPassword: '',
})

const studentIdError = computed(() => form.student_id !== '' && !/^\d{13}$/.test(form.student_id))
const phoneError = computed(() => form.phone !== '' && !/^1[3-9]\d{9}$/.test(form.phone))

function handlePhoneInput(value) {
  form.phone = value.replace(/\D/g, '').slice(0, 11)
}
const confirmPasswordError = computed(
  () => form.confirmPassword !== '' && form.confirmPassword !== form.password,
)

const passwordRules = computed(() => {
  const value = form.password
  return [
    { label: '至少 8 位', ok: value.length >= 8 },
    { label: '包含大写字母', ok: /[A-Z]/.test(value) },
    { label: '包含小写字母', ok: /[a-z]/.test(value) },
    { label: '包含数字', ok: /\d/.test(value) },
    { label: '包含特殊符号（!@#$%^&*）', ok: /[!@#$%^&*]/.test(value) },
  ]
})

const passwordStrength = computed(() => {
  const value = form.password
  const rules = passwordRules.value
  const okCount = rules.filter((rule) => rule.ok).length

  if (value.length === 0) {
    return { text: '太短', color: '#F56C6C', percentage: 0 }
  }

  if (value.length < 8) {
    return { text: '太短', color: '#F56C6C', percentage: 30 }
  }

  if (okCount < 5) {
    return { text: '一般', color: '#E6A23C', percentage: 65 }
  }

  return { text: '安全', color: '#67C23A', percentage: 100 }
})

const strength = passwordStrength

function focusFirstInvalidField() {
  if (!/^\d{13}$/.test(form.student_id)) {
    studentIdInput.value?.focus()
    return false
  }

  if (!form.name.trim()) {
    nameInput.value?.focus()
    ElMessage.error('请输入真实姓名')
    return false
  }

  if (!/^1[3-9]\d{9}$/.test(form.phone)) {
    phoneInput.value?.focus()
    return false
  }

  const rulesOk = passwordRules.value.every((rule) => rule.ok)
  if (!rulesOk) {
    passwordInput.value?.focus()
    return false
  }

  if (form.confirmPassword !== form.password) {
    confirmPasswordInput.value?.focus()
    return false
  }

  return true
}

async function handleRegister() {
  if (!focusFirstInvalidField()) {
    return
  }

  loading.value = true
  try {
    await request.post('/api/users/register', {
      student_id: form.student_id,
      name: form.name,
      phone: form.phone,
      password: form.password,
    })
    ElMessage.success('注册成功，请登录')
    router.replace('/login')
  } catch (error) {
    ElMessage.error(error?.response?.data?.detail || '注册失败')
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
  margin-bottom: 24px;
}

.auth-form :deep(.el-form-item) {
  margin-bottom: 16px;
}

.field-error {
  margin: 6px 0 0;
  font-size: 12px;
  color: #f56c6c;
}

.strength {
  margin-top: 10px;
}

.strength__text {
  margin-top: 6px;
  font-size: 12px;
}

.rule-list {
  margin: 10px 0 0;
  padding: 0;
  list-style: none;
  display: grid;
  gap: 6px;
}

.rule-list li {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #909399;
}

.rule-list li.is-ok {
  color: #67c23a;
}

.rule-icon {
  width: 14px;
  display: inline-flex;
  justify-content: center;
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