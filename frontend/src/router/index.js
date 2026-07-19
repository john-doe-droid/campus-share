import { createRouter, createWebHistory } from 'vue-router'

import Login from '../views/Login.vue'
import Main from '../views/Main.vue'
import Register from '../views/Register.vue'
import { parseTokenPayload } from '../utils/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', component: Login },
    { path: '/register', component: Register },
    { path: '/', component: Main },
  ],
})

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  const isPublicPage = to.path === '/login' || to.path === '/register'

  if (!token && !isPublicPage) {
    return '/login'
  }

  if (token && !isPublicPage) {
    const payload = parseTokenPayload(token)
    if (!payload || (payload.exp && payload.exp * 1000 < Date.now())) {
      localStorage.removeItem('token')
      return '/login'
    }
  }

  return true
})

export default router