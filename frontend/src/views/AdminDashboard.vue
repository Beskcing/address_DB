<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>数据管理</h2>
      <el-button-group>
        <el-button @click="$router.push('/')">地址查询</el-button>
        <el-button @click="logout" type="danger" plain>退出</el-button>
      </el-button-group>
    </el-header>

    <!-- Excel 上传 -->
    <el-card style="margin-bottom: 20px">
      <template #header><span>上传单位地址 Excel</span></template>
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
            仅支持 .xlsx/.xls 格式，文件大小不超过 10MB<br/>
            表头列名支持：单位名称、所属省份/省、所属城市/市、所属区县/区、企业地址/详细地址<br/>
            已存在的单位+地址会自动跳过，不会重复入库
          </div>
        </template>
      </el-upload>

      <div v-if="uploading" style="margin-bottom: 16px">
        <el-progress :percentage="100" :stroke-width="20" striped striped-flow />
        <p style="color: #909399; font-size: 13px">文件上传中，请稍候...</p>
      </div>

      <el-table :data="tasks" stripe border style="width: 100%">
        <el-table-column prop="id" label="任务ID" width="80" />
        <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="total_rows" label="总行数" width="70" />
        <el-table-column prop="success_rows" label="成功" width="70" />
        <el-table-column prop="error_rows" label="失败" width="70" />
        <el-table-column label="操作" width="140">
          <template #default="{ row }">
            <el-button text size="small" @click="$router.push(`/upload/${row.id}`)">详情</el-button>
            <el-button text size="small" @click="downloadResult(row)" :disabled="row.status !== 'done' || !row.result_file">
              下载
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 初始化数据库 -->
    <el-card style="margin-bottom: 20px">
      <template #header><span>初始化行政区划数据</span></template>
      <p style="color: #909399; margin-bottom: 16px">
        导入示例行政区划数据（北京、上海、广东、湖北等省市区的三级行政区划），
        上传地址时需要行政区划字典来校验省市区有效性。
      </p>
      <el-button type="primary" @click="initDatabase" :loading="initLoading">初始化行政区划</el-button>
      <el-tag v-if="divisionCount > 0" type="success" style="margin-left: 12px">
        当前已有 {{ divisionCount }} 条行政区划数据
      </el-tag>
    </el-card>

    <!-- 行政区划数据 -->
    <el-card v-if="treeData.length > 0" style="margin-bottom: 20px">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span>行政区划数据</span>
          <div>
            <el-button size="small" type="primary" @click="openDivisionCreateDialog">新增</el-button>
          </div>
        </div>
      </template>
      <div style="display: flex; gap: 12px; margin-bottom: 16px; align-items: center;">
        <el-input v-model="searchText" placeholder="搜索行政区划名称" clearable style="width: 300px" />
      </div>
      <el-tree
        :data="treeData"
        :props="{ children: 'children', label: 'name' }"
        node-key="code"
        :filter-node-method="(v: string, d: any) => !v || d.name.includes(v)"
        ref="treeRef"
        default-expand-all
        highlight-current
      >
        <template #default="{ node, data }">
          <span style="display: flex; align-items: center; gap: 8px;">
            <span>{{ data.name }}</span>
            <el-button text size="small" @click.stop="openDivisionEditDialog(data)">编辑</el-button>
            <el-button text size="small" type="danger" @click.stop="handleDivisionDelete(data)">删除</el-button>
          </span>
        </template>
      </el-tree>
    </el-card>

    <!-- 新增/编辑行政区划对话框 -->
    <el-dialog v-model="divisionDialogVisible" :title="isDivisionEdit ? '编辑行政区划' : '新增行政区划'" width="400px">
      <el-form :model="divisionForm" label-width="100px">
        <el-form-item label="上级区划" v-if="!isDivisionEdit">
          <el-tree-select
            v-model="divisionForm.parent_code"
            :data="treeData"
            :props="{ children: 'children', label: 'name', value: 'code' }"
            placeholder="不选则创建省级"
            clearable
            filterable
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="名称" required>
          <el-input v-model="divisionForm.name" maxlength="200" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="divisionDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveDivision" :loading="divisionSaving">保存</el-button>
      </template>
    </el-dialog>

    <!-- 地址数据管理 -->
    <el-card>
      <template #header><span>地址数据管理</span></template>

      <div style="display: flex; gap: 12px; margin-bottom: 16px; align-items: center;">
        <el-button type="primary" @click="openCreateDialog">新增地址</el-button>
        <el-button type="danger" @click="handleBatchDelete" :disabled="selectedIds.length === 0">批量删除</el-button>
        <el-button @click="openBatchUpdateDialog" :disabled="selectedIds.length === 0">批量修改</el-button>
        <el-input
          v-model="addrKeyword"
          placeholder="搜索单位名称或地址"
          clearable
          style="width: 300px; margin-left: auto"
          @keyup.enter="loadAddresses(1)"
        />
      </div>

      <el-table
        :data="addressItems"
        v-loading="addrLoading"
        stripe
        border
        style="width: 100%"
        @selection-change="handleSelectionChange"
      >
        <el-table-column type="selection" width="40" />
        <el-table-column prop="id" label="ID" width="60" />
        <el-table-column prop="unit_name" label="单位名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="province" label="省" width="80" />
        <el-table-column prop="city" label="市" width="80" />
        <el-table-column prop="district" label="区" width="80" />
        <el-table-column prop="detail_address" label="详细地址" min-width="180" show-overflow-tooltip />
        <el-table-column prop="status" label="状态" width="70">
          <template #default="{ row }">
            <el-tag :type="row.status === 1 ? 'success' : 'danger'" size="small">
              {{ row.status === 1 ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" fixed="right">
          <template #default="{ row }">
            <el-button text size="small" @click="openEditDialog(row)">编辑</el-button>
            <el-button text size="small" type="danger" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-wrapper" v-if="addrTotal > 0">
        <el-pagination
          v-model:current-page="addrPage"
          :page-size="addrPageSize"
          :total="addrTotal"
          layout="total, prev, pager, next"
          @current-change="loadAddresses"
        />
      </div>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑地址' : '新增地址'" width="600px">
      <el-form :model="addrForm" label-width="100px">
        <el-form-item label="单位名称" required>
          <el-input v-model="addrForm.unit_name" maxlength="255" />
        </el-form-item>
        <el-form-item label="所属省" required>
          <el-select v-model="addrForm.province" filterable placeholder="请选择省" style="width: 100%">
            <el-option v-for="p in provinces" :key="p.code" :label="p.name" :value="p.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属市" required>
          <el-select v-model="addrForm.city" filterable placeholder="请选择市" style="width: 100%">
            <el-option v-for="c in cities" :key="c.code" :label="c.name" :value="c.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属区" required>
          <el-select v-model="addrForm.district" filterable placeholder="请选择区" style="width: 100%">
            <el-option v-for="d in districts" :key="d.code" :label="d.name" :value="d.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="详细地址" required>
          <el-input v-model="addrForm.detail_address" maxlength="500" type="textarea" :rows="2" />
        </el-form-item>
        <el-form-item label="状态" v-if="isEdit">
          <el-switch v-model="addrForm.statusBool" active-text="启用" inactive-text="禁用" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveAddress" :loading="saving">保存</el-button>
      </template>
    </el-dialog>

    <!-- 批量修改对话框 -->
    <el-dialog v-model="batchDialogVisible" title="批量修改" width="500px">
      <p style="color: #909399; margin-bottom: 12px">已选择 {{ selectedIds.length }} 条记录，将统一设置以下字段：</p>
      <el-form :model="batchForm" label-width="100px">
        <el-form-item label="状态">
          <el-select v-model="batchForm.status" placeholder="不修改" clearable style="width: 100%">
            <el-option :value="1" label="启用" />
            <el-option :value="0" label="禁用" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="batchDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveBatchUpdate" :loading="batchSaving">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import request from '@/api/request'
import { uploadFile, getTaskStatus, type TaskStatus } from '@/api/upload'
import {
  getAddressList, createAddress, updateAddress, deleteAddress,
  batchDeleteAddress, batchUpdateAddress,
  type AddressCreate, type AddressUpdate,
} from '@/api/adminAddress'
import type { AddressItem } from '@/api/address'
import {
  createDivision, updateDivision, deleteDivision,
} from '@/api/adminDivision'

const router = useRouter()
const initLoading = ref(false)
const treeData = ref<any[]>([])
const searchText = ref('')
const treeRef = ref()
const divisionCount = ref(0)
const allDivisions = ref<any[]>([])
const provinces = ref<any[]>([])

// 上传相关
const tasks = ref<TaskStatus[]>([])
const uploading = ref(false)

watch(searchText, (val) => treeRef.value?.filter(val))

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
  allDivisions.value = all
  divisionCount.value = all.length
  provinces.value = all.filter((d: any) => d.level === 1)
  treeData.value = provinces.value.map((p: any) => ({
    code: p.code, name: p.name,
    children: all.filter((d: any) => d.parent_code === p.code && d.level === 2).map((c: any) => ({
      code: c.code, name: c.name,
      children: all.filter((d: any) => d.parent_code === c.code && d.level === 3).map((d: any) => ({ code: d.code, name: d.name })),
    })),
  }))
}

function logout() { localStorage.clear(); router.push('/login') }

// ========== 行政区划管理 ==========

const divisionDialogVisible = ref(false)
const isDivisionEdit = ref(false)
const divisionSaving = ref(false)
const divisionEditCode = ref('')

const divisionForm = reactive({
  name: '',
  parent_code: null as string | null,
})

function openDivisionCreateDialog() {
  isDivisionEdit.value = false
  divisionEditCode.value = ''
  divisionForm.name = ''
  divisionForm.parent_code = null
  divisionDialogVisible.value = true
}

function openDivisionEditDialog(data: any) {
  isDivisionEdit.value = true
  divisionEditCode.value = data.code
  divisionForm.name = data.name
  divisionForm.parent_code = null
  divisionDialogVisible.value = true
}

async function saveDivision() {
  if (!divisionForm.name.trim()) {
    ElMessage.warning('请输入名称')
    return
  }
  divisionSaving.value = true
  try {
    if (isDivisionEdit.value) {
      await updateDivision(divisionEditCode.value, { name: divisionForm.name.trim() })
      ElMessage.success('更新成功')
    } else {
      await createDivision({
        name: divisionForm.name.trim(),
        parent_code: divisionForm.parent_code,
      })
      ElMessage.success('创建成功')
    }
    divisionDialogVisible.value = false
    await loadDivisions()
  } catch {
    // 错误由拦截器处理
  } finally {
    divisionSaving.value = false
  }
}

async function handleDivisionDelete(data: any) {
  try {
    await ElMessageBox.confirm(`确定删除"${data.name}"？`, '确认删除',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    await deleteDivision(data.code)
    ElMessage.success('删除成功')
    await loadDivisions()
  } catch { /* 取消 */ }
}

// ========== 地址管理 ==========

const addrKeyword = ref('')
const addrLoading = ref(false)
const addressItems = ref<AddressItem[]>([])
const addrTotal = ref(0)
const addrPage = ref(1)
const addrPageSize = ref(20)
const selectedIds = ref<number[]>([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const editId = ref<number | null>(null)
const batchDialogVisible = ref(false)
const batchSaving = ref(false)
const cities = ref<any[]>([])
const districts = ref<any[]>([])

const addrForm = reactive({
  unit_name: '',
  province: '',
  city: '',
  district: '',
  detail_address: '',
  statusBool: true,
})

const batchForm = reactive({
  status: null as number | null,
})

async function loadAddresses(page: number = 1) {
  addrPage.value = page
  addrLoading.value = true
  try {
    const res = await getAddressList({
      keyword: addrKeyword.value,
      page: addrPage.value,
      page_size: addrPageSize.value,
    })
    addressItems.value = res.data.items
    addrTotal.value = res.data.total
  } finally {
    addrLoading.value = false
  }
}

function handleSelectionChange(rows: any[]) {
  selectedIds.value = rows.map((r: any) => r.id)
}

function openCreateDialog() {
  isEdit.value = false
  editId.value = null
  addrForm.unit_name = ''
  addrForm.province = ''
  addrForm.city = ''
  addrForm.district = ''
  addrForm.detail_address = ''
  addrForm.statusBool = true
  cities.value = []
  districts.value = []
  dialogVisible.value = true
}

function openEditDialog(row: AddressItem) {
  isEdit.value = true
  editId.value = row.id
  addrForm.unit_name = row.unit_name
  addrForm.province = row.province
  addrForm.city = row.city
  addrForm.district = row.district
  addrForm.detail_address = row.detail_address
  addrForm.statusBool = row.status === 1
  // 加载对应的市和区列表
  const p = provinces.value.find((d: any) => d.name === row.province)
  if (p) {
    cities.value = allDivisions.value.filter((d: any) => d.parent_code === p.code && d.level === 2)
    const c = cities.value.find((d: any) => d.name === row.city)
    if (c) {
      districts.value = allDivisions.value.filter((d: any) => d.parent_code === c.code && d.level === 3)
    }
  }
  dialogVisible.value = true
}

async function saveAddress() {
  if (!addrForm.unit_name || !addrForm.province || !addrForm.city || !addrForm.district || !addrForm.detail_address) {
    ElMessage.warning('请填写完整信息')
    return
  }
  saving.value = true
  try {
    if (isEdit.value && editId.value) {
      const data: AddressUpdate = {
        unit_name: addrForm.unit_name,
        province: addrForm.province,
        city: addrForm.city,
        district: addrForm.district,
        detail_address: addrForm.detail_address,
        status: addrForm.statusBool ? 1 : 0,
      }
      await updateAddress(editId.value, data)
      ElMessage.success('更新成功')
    } else {
      const data: AddressCreate = {
        unit_name: addrForm.unit_name,
        province: addrForm.province,
        city: addrForm.city,
        district: addrForm.district,
        detail_address: addrForm.detail_address,
      }
      await createAddress(data)
      ElMessage.success('创建成功')
    }
    dialogVisible.value = false
    await loadAddresses(addrPage.value)
  } finally {
    saving.value = false
  }
}

async function handleDelete(row: AddressItem) {
  try {
    await ElMessageBox.confirm(`确定删除"${row.unit_name}"？`, '确认删除',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    await deleteAddress(row.id)
    ElMessage.success('删除成功')
    await loadAddresses(addrPage.value)
  } catch { /* 取消 */ }
}

async function handleBatchDelete() {
  if (selectedIds.value.length === 0) return
  try {
    await ElMessageBox.confirm(`确定删除选中的 ${selectedIds.value.length} 条记录？`, '确认批量删除',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    await batchDeleteAddress(selectedIds.value)
    ElMessage.success('批量删除成功')
    await loadAddresses(1)
  } catch { /* 取消 */ }
}

function openBatchUpdateDialog() {
  batchForm.status = null
  batchDialogVisible.value = true
}

async function saveBatchUpdate() {
  const data: AddressUpdate = {}
  if (batchForm.status !== null && batchForm.status !== undefined) {
    data.status = batchForm.status
  }
  if (Object.keys(data).length === 0) {
    ElMessage.warning('请至少选择一个要修改的字段')
    return
  }
  batchSaving.value = true
  try {
    await batchUpdateAddress(selectedIds.value, data)
    ElMessage.success('批量更新成功')
    batchDialogVisible.value = false
    await loadAddresses(1)
  } finally {
    batchSaving.value = false
  }
}

// 行政区划选择联动
watch(() => addrForm.province, (val) => {
  addrForm.city = ''
  addrForm.district = ''
  cities.value = allDivisions.value.filter((d: any) => {
    const p = provinces.value.find((p: any) => p.name === val)
    return p && d.parent_code === p.code && d.level === 2
  })
  districts.value = []
})

watch(() => addrForm.city, (val) => {
  addrForm.district = ''
  districts.value = allDivisions.value.filter((d: any) => {
    const c = cities.value.find((c: any) => c.name === val)
    return c && d.parent_code === c.code && d.level === 3
  })
})

onMounted(() => {
  loadDivisions()
  loadTasks()
  loadAddresses(1)
})
</script>

<style scoped>
.page-container { padding: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: center; padding: 0 0 20px 0; background: white; height: auto; }
</style>
