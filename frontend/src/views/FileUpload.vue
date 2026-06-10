<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>Excel 上传</h2>
      <el-button-group>
        <el-button @click="$router.push('/')">地址查询</el-button>
        <el-button type="primary">Excel上传</el-button>
        <el-button v-if="role === 'admin'" @click="$router.push('/admin')">数据管理</el-button>
        <el-button @click="logout" type="danger" plain>退出</el-button>
      </el-button-group>
    </el-header>

    <el-upload
      drag
      accept=".xlsx,.xls"
      :auto-upload="false"
      :show-file-list="false"
      :on-change="handleFileChange"
      style="margin-bottom: 20px"
    >
      <el-icon class="el-icon--upload" :size="60"><upload-filled /></el-icon>
      <div class="el-upload__text">拖拽文件到此处或 <em>点击上传</em></div>
      <template #tip>
        <div class="el-upload__tip">仅支持 .xlsx/.xls 格式，文件大小不超过 10MB</div>
      </template>
    </el-upload>

    <div v-if="uploading" style="margin-bottom: 16px">
      <el-progress :percentage="100" :stroke-width="20" striped striped-flow />
      <p style="color: #909399; font-size: 13px">文件上传中，请稍候...</p>
    </div>

    <el-table :data="tasks" stripe border style="width: 100%">
      <el-table-column prop="id" label="任务ID" width="80" />
      <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="total_rows" label="总行数" width="80" />
      <el-table-column prop="success_rows" label="成功" width="80" />
      <el-table-column prop="error_rows" label="失败" width="80" />
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button text size="small" @click="$router.push(`/upload/${row.id}`)">详情</el-button>
          <el-button text size="small" @click="downloadResult(row)" :disabled="row.status !== 'done' || !row.result_file">
            下载
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { uploadFile, getTaskStatus, type TaskStatus } from '@/api/upload'

const router = useRouter()
const role = localStorage.getItem('role') || ''
const tasks = ref<TaskStatus[]>([])
const uploading = ref(false)

function loadTasks() {
  const stored = localStorage.getItem('upload_tasks')
  if (stored) tasks.value = JSON.parse(stored)
}

async function handleFileChange(file: any) {
  const ext = file.name.split('.').pop()?.toLowerCase()
  if (!ext || !['xlsx', 'xls'].includes(ext)) {
    ElMessage.error('仅支持 .xlsx/.xls 格式')
    return
  }
  if (file.size > 10 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 10MB')
    return
  }

  uploading.value = true
  try {
    const res = await uploadFile(file.raw)
    ElMessage.success('上传成功，任务ID: ' + res.data.task_id)
    tasks.value.unshift({
      id: res.data.task_id,
      filename: file.name,
      status: 'pending',
      total_rows: 0, success_rows: 0, error_rows: 0,
      error_detail: null, result_file: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    })
    localStorage.setItem('upload_tasks', JSON.stringify(tasks.value))
    startPolling(res.data.task_id)
  } finally {
    uploading.value = false
  }
}

function startPolling(taskId: number) {
  const interval = setInterval(async () => {
    try {
      const res = await getTaskStatus(taskId)
      const idx = tasks.value.findIndex(t => t.id === taskId)
      if (idx !== -1) {
        tasks.value[idx] = res.data
        localStorage.setItem('upload_tasks', JSON.stringify(tasks.value))
      }
      if (['done', 'failed'].includes(res.data.status)) {
        clearInterval(interval)
        if (res.data.status === 'done') ElMessage.success('任务处理完成')
      }
    } catch { clearInterval(interval) }
  }, 2000)
}

function statusTag(s: string) { return { pending: 'info', processing: 'warning', done: 'success', failed: 'danger' }[s] || 'info' }
function statusText(s: string) { return { pending: '等待中', processing: '处理中', done: '已完成', failed: '失败' }[s] || s }

function downloadResult(task: any) {
  const token = localStorage.getItem('token')
  window.open(`/api/v1/upload/${task.id}/download?token=${token}`, '_blank')
}

function logout() { localStorage.clear(); router.push('/login') }

onMounted(loadTasks)
</script>

<style scoped>
.page-container { padding: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: center; padding: 0 0 20px 0; background: white; height: auto; }
</style>
