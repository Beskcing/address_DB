<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>数据管理</h2>
      <el-button-group>
        <el-button @click="$router.push('/')">地址查询</el-button>
        <el-button @click="$router.push('/upload')">Excel上传</el-button>
        <el-button @click="logout" type="danger" plain>退出</el-button>
      </el-button-group>
    </el-header>

    <el-card style="margin-bottom: 20px">
      <template #header><span>初始化数据库</span></template>
      <p style="color: #909399; margin-bottom: 16px">
        导入示例行政区划数据（北京、上海、广东、湖北等省市区的三级行政区划）。
        如果已有数据，此操作将被拒绝。
      </p>
      <el-button type="primary" @click="initDatabase" :loading="initLoading">初始化数据库</el-button>
    </el-card>

    <el-card>
      <template #header><span>行政区划数据</span></template>
      <el-input v-model="searchText" placeholder="搜索行政区划名称" clearable style="width: 300px; margin-bottom: 16px" />
      <el-tree
        :data="treeData"
        :props="{ children: 'children', label: 'name' }"
        node-key="code"
        :filter-node-method="(v: string, d: any) => !v || d.name.includes(v)"
        ref="treeRef"
        default-expand-all
        highlight-current
      />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '@/api/request'

const router = useRouter()
const initLoading = ref(false)
const treeData = ref<any[]>([])
const searchText = ref('')
const treeRef = ref()

watch(searchText, (val) => treeRef.value?.filter(val))

async function initDatabase() {
  try {
    await ElMessageBox.confirm('此操作将导入示例行政区划数据，确认继续？', '确认操作',
      { confirmButtonText: '确认', cancelButtonText: '取消', type: 'warning' })
  } catch { return }

  initLoading.value = true
  try {
    await request.post('/admin/init', {})
    ElMessage.success('初始化成功')
    await loadDivisions()
  } finally { initLoading.value = false }
}

async function loadDivisions() {
  const res = await request.get<any[]>('/admin/divisions')
  const all = res.data
  const provinces = all.filter((d: any) => d.level === 1)
  treeData.value = provinces.map((p: any) => ({
    code: p.code, name: p.name,
    children: all.filter((d: any) => d.parent_code === p.code && d.level === 2).map((c: any) => ({
      code: c.code, name: c.name,
      children: all.filter((d: any) => d.parent_code === c.code && d.level === 3).map((d: any) => ({ code: d.code, name: d.name })),
    })),
  }))
}

function logout() { localStorage.clear(); router.push('/login') }
onMounted(loadDivisions)
</script>
<style scoped>
.page-container { padding: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: center; padding: 0 0 20px 0; background: white; height: auto; }
</style>
