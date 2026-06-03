<template>
  <div class="page-container">
    <el-button @click="$router.push('/upload')" style="margin-bottom: 16px">← 返回上传列表</el-button>
    <el-card v-loading="loading">
      <template #header><span>任务详情 #{{ taskId }}</span></template>
      <el-descriptions :column="2" border>
        <el-descriptions-item label="文件名">{{ task?.filename }}</el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="tag(task?.status)">{{ text(task?.status) }}</el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="总行数">{{ task?.total_rows }}</el-descriptions-item>
        <el-descriptions-item label="成功行数">{{ task?.success_rows }}</el-descriptions-item>
        <el-descriptions-item label="失败行数">{{ task?.error_rows }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ task?.created_at }}</el-descriptions-item>
      </el-descriptions>
      <el-button v-if="task?.result_file" type="primary" @click="download" style="margin-top: 16px">下载结果文件</el-button>
      <div v-if="task?.error_detail?.length" style="margin-top: 20px">
        <h4>错误详情 ({{ task.error_detail.length }} 条)</h4>
        <el-table :data="task.error_detail" stripe border size="small">
          <el-table-column prop="row" label="行号" width="80" />
          <el-table-column prop="reason" label="错误原因" min-width="400" show-overflow-tooltip />
        </el-table>
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getTaskStatus, type TaskStatus } from '@/api/upload'

const route = useRoute()
const taskId = Number(route.params.taskId)
const task = ref<TaskStatus | null>(null)
const loading = ref(true)

function tag(s?: string) { return { pending: 'info', processing: 'warning', done: 'success', failed: 'danger' }[s || ''] || 'info' }
function text(s?: string) { return { pending: '等待中', processing: '处理中', done: '已完成', failed: '失败' }[s || ''] || s || '' }
function download() { window.open(`/api/v1/upload/${taskId}/download`, '_blank') }

onMounted(async () => {
  try { task.value = (await getTaskStatus(taskId)).data }
  finally { loading.value = false }
})
</script>
<style scoped>
.page-container { padding: 20px; }
</style>
