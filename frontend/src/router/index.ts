import { createRouter, createWebHistory } from 'vue-router'
import Login from '@/views/Login.vue'
import Register from '@/views/Register.vue'
import AddressQuery from '@/views/AddressQuery.vue'
import FileUpload from '@/views/FileUpload.vue'
import AdminDashboard from '@/views/AdminDashboard.vue'
import TaskDetail from '@/views/TaskDetail.vue'
import BatchQuery from '@/views/BatchQuery.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: Login },
    { path: '/register', name: 'Register', component: Register },
    { path: '/', name: 'AddressQuery', component: AddressQuery },
    { path: '/batch-query', name: 'BatchQuery', component: BatchQuery, meta: { requiresAuth: true } },
    { path: '/upload', name: 'FileUpload', component: FileUpload, meta: { requiresAuth: true, requiresAdmin: true } },
    { path: '/upload/:taskId', name: 'TaskDetail', component: TaskDetail, meta: { requiresAuth: true, requiresAdmin: true } },
    { path: '/admin', name: 'AdminDashboard', component: AdminDashboard, meta: { requiresAuth: true, requiresAdmin: true } },
  ],
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  const role = localStorage.getItem('role') || ''

  // 需要登录但未登录 → 跳登录
  if (to.meta.requiresAuth && !token) {
    next('/login')
    return
  }

  // 需要管理员权限但角色不是 admin → 跳首页
  if (to.meta.requiresAdmin && role !== 'admin') {
    next('/')
    return
  }

  // 已登录访问登录页 → 跳首页
  if (to.path === '/login' && token) {
    next('/')
    return
  }

  next()
})

export default router
