import { createRouter, createWebHistory } from 'vue-router'

import Login from '../views/Login.vue'
import Main from '../views/Main.vue'
import Register from '../views/Register.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/', component: Main },
  ],
})

// 登录状态由后端 Cookie 决定，路由守卫不再检查 localStorage token
router.beforeEach((to) => {
  const isPublicPage = to.path === '/login' || to.path === '/register'

  // 公开页面直接放行；其他页面由 App.vue 调用 /api/users/me 判断，未登录自动跳转
  if (isPublicPage) {
    return true
  }

  return true
})

export default router