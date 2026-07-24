<template>
  <div class="app-shell">
    <template v-if="isAuthPage">
      <router-view />
    </template>

    <template v-else>
      <header class="topbar">
        <div class="topbar__title">校园共享平台</div>
        <div class="topbar__user">
          <span class="topbar__name">{{ currentUser?.name || '...' }}</span>
          <el-button class="topbar__logout" type="primary" link @click="handleLogout">
            退出
          </el-button>
        </div>
      </header>

      <main class="page-content">
        <router-view />
      </main>

      <nav class="tabbar">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          class="tabbar__item"
          :class="{ 'is-active': activeTab === tab.key }"
          @click="activeTab = tab.key"
        >
          <component
            :is="tab.icon"
            class="tabbar__icon"
            :style="{ color: activeTab === tab.key ? '#409EFF' : '#999' }"
          />
          <span class="tabbar__text">{{ tab.label }}</span>
        </button>
      </nav>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, provide, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { HomeFilled, ShoppingBag, UserFilled } from '@element-plus/icons-vue'
import request from '@/utils/request'
import { parseTokenPayload } from '@/utils/auth'

const route = useRoute()
const router = useRouter()

const activeTab = ref('rent')
const currentUser = ref(null)
const tokenExpiryTimer = ref(null)

provide('activeTab', activeTab)
provide('currentUser', currentUser)
provide('refreshCurrentUser', loadCurrentUser)

const tabs = [
  { key: 'rent', label: '租赁', icon: HomeFilled },
  { key: 'secondhand', label: '二手', icon: ShoppingBag },
  { key: 'mine', label: '我的', icon: UserFilled },
]

const isAuthPage = computed(() => route.path === '/login' || route.path === '/register')

async function loadCurrentUser() {
  const token = localStorage.getItem('token')
  if (!token || isAuthPage.value) {
    currentUser.value = null
    return
  }

  try {
    const response = await request.get('/api/users/me')
    currentUser.value = response.data
  } catch (error) {
    if (error?.response?.status === 401) {
      localStorage.removeItem('token')
      currentUser.value = null
      router.replace('/login')
    }
  }
}

function clearTokenTimer() {
  if (tokenExpiryTimer.value) {
    clearTimeout(tokenExpiryTimer.value)
    tokenExpiryTimer.value = null
  }
}

function scheduleTokenExpiryCheck() {
  clearTokenTimer()

  const token = localStorage.getItem('token')
  if (!token || isAuthPage.value) {
    return
  }

  const payload = parseTokenPayload(token)
  if (!payload?.exp) {
    return
  }

  const delay = payload.exp * 1000 - Date.now()
  if (delay <= 0) {
    handleLogout()
    return
  }

  tokenExpiryTimer.value = window.setTimeout(() => {
    handleLogout()
  }, delay)
}

function handleLogout() {
  clearTokenTimer()
  localStorage.removeItem('token')
  currentUser.value = null
  router.replace('/login')
}

watch(
  () => route.path,
  () => {
    if (isAuthPage.value) {
      clearTokenTimer()
      currentUser.value = null
      return
    }
    scheduleTokenExpiryCheck()
    loadCurrentUser()
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  clearTokenTimer()
})
</script>

<style>
/* 全局样式 — 非 scoped */
html, body, #app {
  margin: 0;
  width: 100%;
  height: 100%;
  background: #fff;
}
body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
}
</style>

<style scoped>
.app-shell {
  width: 100%;
  min-height: 100vh;
  background: #fff;
}

.topbar {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 10;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  box-sizing: border-box;
  background: #409eff;
  color: #fff;
}

.topbar__title {
  font-size: 18px;
  font-weight: 600;
}

.topbar__user {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.topbar__name {
  max-width: 120px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.topbar__logout {
  color: #fff;
}

.page-content {
  min-height: 100vh;
  box-sizing: border-box;
  padding: 72px 16px 76px;
  background: #fff;
}

.tabbar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 10;
  height: 60px;
  display: flex;
  background: #fff;
  border-top: 1px solid #eee;
}

.tabbar__item {
  flex: 1;
  border: 0;
  background: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  color: #999;
  font-size: 12px;
}

.tabbar__item.is-active {
  color: #409eff;
}

.tabbar__icon {
  font-size: 20px;
}

.tabbar__text {
  line-height: 1;
}
</style>
