<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>地址查询</h2>
      <el-button-group>
        <el-button type="primary">地址查询</el-button>
        <el-button @click="$router.push('/upload')">Excel上传</el-button>
        <el-button v-if="role === 'admin'" @click="$router.push('/admin')">数据管理</el-button>
        <el-button @click="logout" type="danger" plain>退出登录</el-button>
      </el-button-group>
    </el-header>

    <div class="search-bar">
      <el-input
        v-model="keyword"
        placeholder="输入单位名称或地址关键词搜索"
        clearable
        style="width: 400px; margin-right: 12px"
        @keyup.enter="search"
      />
      <el-button type="primary" @click="search" :loading="loading">查询</el-button>
    </div>

    <el-alert
      v-if="searched && result.total === 0"
      title="未找到匹配的地址"
      type="info"
      show-icon
      :closable="false"
      style="margin-bottom: 16px"
    />

    <el-table :data="result.items" v-loading="loading" stripe border style="width: 100%">
      <el-table-column prop="unit_name" label="单位名称" min-width="180" show-overflow-tooltip />
      <el-table-column prop="province" label="省" width="100" />
      <el-table-column prop="city" label="市" width="100" />
      <el-table-column prop="district" label="区/县" width="100" />
      <el-table-column prop="detail_address" label="详细地址" min-width="200" show-overflow-tooltip />
      <el-table-column prop="full_address" label="完整地址" min-width="250" show-overflow-tooltip />
      <el-table-column label="操作" width="80">
        <template #default="{ row }">
          <el-button text size="small" @click="copyAddress(row.full_address)">复制</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrapper" v-if="result.total > 0">
      <el-pagination
        v-model:current-page="page"
        :page-size="pageSize"
        :total="result.total"
        layout="total, prev, pager, next"
        @current-change="handlePageChange"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { queryAddresses, type AddressItem, type PageResult } from '@/api/address'
import { useRouter } from 'vue-router'

const router = useRouter()
const keyword = ref('')
const loading = ref(false)
const searched = ref(false)
const page = ref(1)
const pageSize = ref(20)
const result = reactive<PageResult<AddressItem>>({ total: 0, items: [] })
const role = localStorage.getItem('role') || ''

async function search() {
  if (!keyword.value.trim()) {
    ElMessage.warning('请输入搜索关键词')
    return
  }
  loading.value = true
  searched.value = true
  page.value = 1
  try {
    const res = await queryAddresses({
      keyword: keyword.value,
      page: page.value,
      page_size: pageSize.value,
    })
    result.total = res.data.total
    result.items = res.data.items
  } catch {
    result.total = 0
    result.items = []
  } finally {
    loading.value = false
  }
}

async function handlePageChange(newPage: number) {
  page.value = newPage
  loading.value = true
  try {
    const res = await queryAddresses({
      keyword: keyword.value,
      page: page.value,
      page_size: pageSize.value,
    })
    result.items = res.data.items
  } finally {
    loading.value = false
  }
}

function copyAddress(address: string) {
  navigator.clipboard.writeText(address).then(() => {
    ElMessage.success('已复制')
  })
}

function logout() {
  localStorage.clear()
  router.push('/login')
}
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
.search-bar { margin-bottom: 20px; display: flex; align-items: center; }
.pagination-wrapper { margin-top: 20px; display: flex; justify-content: center; }
</style>
