import { createRouter, createWebHistory } from 'vue-router'
import Login from '@/views/Login.vue'
import Register from '@/views/Register.vue'
import AddressQuery from '@/views/AddressQuery.vue'
import FileUpload from '@/views/FileUpload.vue'
import AdminDashboard from '@/views/AdminDashboard.vue'
import TaskDetail from '@/views/TaskDetail.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: Login },
    { path: '/register', name: 'Register', component: Register },
    { path: '/', name: 'AddressQuery', component: AddressQuery },
    { path: '/upload', name: 'FileUpload', component: FileUpload, meta: { requiresAuth: true } },
    { path: '/upload/:taskId', name: 'TaskDetail', component: TaskDetail, meta: { requiresAuth: true } },
    { path: '/admin', name: 'AdminDashboard', component: AdminDashboard, meta: { requiresAuth: true } },
  ],
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/')
  } else {
    next()
  }
})

export default router
