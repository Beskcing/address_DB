<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>批量查询</h2>
      <el-button-group>
        <el-button @click="$router.push('/')">地址查询</el-button>
        <el-button v-if="role === 'admin'" @click="$router.push('/admin')">数据管理</el-button>
        <el-button @click="logout" type="danger" plain>退出登录</el-button>
      </el-button-group>
    </el-header>

    <el-card style="margin-bottom: 20px">
      <template #header><span>上传单位名称 Excel</span></template>
      <p style="color: #909399; margin-bottom: 12px">
        上传一个包含"单位名称"列的 Excel 文件，系统将自动匹配数据库中对应的地址信息。
      </p>
      <el-upload
        drag
        accept=".xlsx,.xls"
        :auto-upload="false"
        :show-file-list="false"
        :on-change="handleFileChange"
        style="margin-bottom: 16px"
      >
        <el-icon class="el-icon--upload" :size="60"><upload-filled /></el-icon>
        <div class="el-upload__text">拖拽文件到此处或 <em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">
            仅支持 .xlsx/.xls 格式<br/>
            Excel 第一列应为"单位名称"，系统将根据单位名称模糊匹配地址
          </div>
        </template>
      </el-upload>

      <div v-if="uploading" style="margin-bottom: 16px">
        <el-progress :percentage="100" :stroke-width="20" striped striped-flow />
        <p style="color: #909399; font-size: 13px">文件上传中，请稍候...</p>
      </div>
    </el-card>

    <el-card>
      <template #header><span>查询记录</span></template>
      <el-table :data="tasks" stripe border style="width: 100%">
        <el-table-column prop="id" label="任务ID" width="80" />
        <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="total_keywords" label="关键词数" width="90" />
        <el-table-column prop="matched_count" label="匹配" width="70" />
        <el-table-column prop="unmatched_count" label="未匹配" width="70" />
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button
              text
              size="small"
              @click="downloadResult(row)"
              :disabled="row.status !== 'done' || !row.result_file"
            >
              下载结果
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { uploadBatchQueryFile, getBatchQueryTaskStatus, type BatchQueryTaskStatus } from '@/api/batchQuery'

const router = useRouter()
const role = localStorage.getItem('role') || ''
const tasks = ref<BatchQueryTaskStatus[]>([])
const uploading = ref(false)

function loadTasks() {
  const stored = localStorage.getItem('batch_query_tasks')
  if (stored) tasks.value = JSON.parse(stored)
}

function saveTasks() {
  localStorage.setItem('batch_query_tasks', JSON.stringify(tasks.value))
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
    const res = await uploadBatchQueryFile(file.raw)
    ElMessage.success('上传成功，任务ID: ' + res.data.task_id)
    tasks.value.unshift({
      id: res.data.task_id,
      filename: file.name,
      status: 'pending',
      total_keywords: 0, matched_count: 0, unmatched_count: 0,
      result_file: null, error_message: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    })
    saveTasks()
    startPolling(res.data.task_id)
  } finally {
    uploading.value = false
  }
}

function startPolling(taskId: number) {
  const interval = setInterval(async () => {
    try {
      const res = await getBatchQueryTaskStatus(taskId)
      const idx = tasks.value.findIndex(t => t.id === taskId)
      if (idx !== -1) {
        tasks.value[idx] = res.data
        saveTasks()
      }
      if (['done', 'failed'].includes(res.data.status)) {
        clearInterval(interval)
        if (res.data.status === 'done') ElMessage.success('查询完成')
        else if (res.data.status === 'failed') ElMessage.error('查询失败')
      }
    } catch { clearInterval(interval) }
  }, 2000)
}

function statusTag(s: string) {
  return { pending: 'info', processing: 'warning', done: 'success', failed: 'danger' }[s] || 'info'
}

function statusText(s: string) {
  return { pending: '等待中', processing: '处理中', done: '已完成', failed: '失败' }[s] || s
}

function downloadResult(task: any) {
  const token = localStorage.getItem('token')
  window.open(`/api/v1/batch-query/${task.id}/download?token=${token}`, '_blank')
}

function logout() {
  localStorage.clear()
  router.push('/login')
}

onMounted(() => {
  loadTasks()
})
</script>

<style scoped>
.page-container { padding: 20px; }
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 0 20px 0;
  background: white;
  height: auto;
}
</style>
