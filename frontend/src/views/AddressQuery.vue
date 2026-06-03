<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>地址查询</h2>
      <el-button-group v-if="isLoggedIn">
        <el-button type="primary">地址查询</el-button>
        <el-button @click="$router.push('/upload')">Excel上传</el-button>
        <el-button v-if="role === 'admin'" @click="$router.push('/admin')">数据管理</el-button>
        <el-button @click="logout" type="danger" plain>退出登录</el-button>
      </el-button-group>
      <el-button v-else type="primary" @click="$router.push('/login')">登录</el-button>
    </el-header>

    <!-- 查询模式切换（仅登录用户） -->
    <div v-if="isLoggedIn" style="margin-bottom: 16px">
      <el-radio-group v-model="queryMode" size="small">
        <el-radio-button value="single">单条查询</el-radio-button>
        <el-radio-button value="batch">批量查询</el-radio-button>
      </el-radio-group>
    </div>

    <!-- 单条查询 -->
    <template v-if="queryMode === 'single'">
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

      <div v-if="isLoggedIn" style="margin-bottom: 12px; color: #909399; font-size: 13px">
        登录用户：支持分页查看全部数据 | 游客：随机显示最多100条
      </div>

      <el-alert
        v-if="searched && items.length === 0"
        title="未找到匹配的地址"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px"
      />

      <el-table :data="items" v-loading="loading" stripe border style="width: 100%">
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

      <div class="pagination-wrapper" v-if="isLoggedIn && resultTotal > 0">
        <el-pagination
          v-model:current-page="page"
          :page-size="pageSize"
          :total="resultTotal"
          layout="total, prev, pager, next"
          @current-change="handlePageChange"
        />
      </div>
    </template>

    <!-- 批量查询（仅登录用户） -->
    <template v-if="queryMode === 'batch'">
      <div class="batch-search-bar">
        <el-input
          v-model="batchKeywords"
          type="textarea"
          :rows="6"
          placeholder="每行输入一个关键词&#10;例如：&#10;华强&#10;科技&#10;北京"
          style="width: 400px; margin-right: 12px"
        />
        <div style="display: flex; flex-direction: column; gap: 8px">
          <el-button type="primary" @click="batchSearch" :loading="batchLoading">批量查询</el-button>
          <el-button @click="batchKeywords = ''; batchResults = []">清空</el-button>
        </div>
      </div>

      <div v-if="batchError" style="margin-bottom: 16px">
        <el-alert :title="batchError" type="error" show-icon :closable="false" />
      </div>

      <!-- 批量查询结果 -->
      <div v-if="batchResults.length > 0" style="margin-top: 16px">
        <div
          v-for="(result, idx) in batchResults"
          :key="idx"
          style="margin-bottom: 16px; border: 1px solid #ebeef5; border-radius: 8px; overflow: hidden"
        >
          <div
            style="
              display: flex; justify-content: space-between; align-items: center;
              padding: 12px 16px; background: #f5f7fa; cursor: pointer;
              border-bottom: result.expanded ? '1px solid #ebeef5' : 'none'
            "
            @click="result.expanded = !result.expanded"
          >
            <span style="font-weight: 600; font-size: 15px">
              关键词：<el-tag type="primary">{{ result.keyword }}</el-tag>
              <el-tag size="small" style="margin-left: 8px" type="info">共 {{ result.total }} 条</el-tag>
            </span>
            <el-icon :class="{ 'is-reverse': result.expanded }" style="transition: transform 0.3s">
              <ArrowDown />
            </el-icon>
          </div>
          <div v-show="result.expanded" style="padding: 12px 16px; background: #fff">
            <el-table :data="result.items" stripe border style="width: 100%" size="small">
              <el-table-column prop="unit_name" label="单位名称" min-width="160" show-overflow-tooltip />
              <el-table-column prop="province" label="省" width="80" />
              <el-table-column prop="city" label="市" width="80" />
              <el-table-column prop="district" label="区/县" width="80" />
              <el-table-column prop="detail_address" label="详细地址" min-width="180" show-overflow-tooltip />
              <el-table-column prop="full_address" label="完整地址" min-width="200" show-overflow-tooltip />
              <el-table-column label="操作" width="70">
                <template #default="{ row }">
                  <el-button text size="small" @click="copyAddress(row.full_address)">复制</el-button>
                </template>
              </el-table-column>
            </el-table>
            <div v-if="result.items.length === 0" style="text-align: center; padding: 24px; color: #909399">
              无匹配结果
            </div>
            <div v-if="result.total > result.items.length" style="text-align: center; padding: 8px; color: #909399; font-size: 13px">
              仅显示前 {{ result.items.length }} 条，共 {{ result.total }} 条匹配
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import {
  queryAddresses,
  queryAddressesPublic,
  batchQueryAddresses,
  type AddressItem,
  type BatchQueryResult,
} from '@/api/address'
import { useRouter } from 'vue-router'

const router = useRouter()
const keyword = ref('')
const loading = ref(false)
const searched = ref(false)
const page = ref(1)
const pageSize = ref(20)
const items = ref<AddressItem[]>([])
const resultTotal = ref(0)
const role = localStorage.getItem('role') || ''
const isLoggedIn = !!localStorage.getItem('token')
const queryMode = ref<string>('single')

// 批量查询
const batchKeywords = ref('')
const batchLoading = ref(false)
const batchError = ref('')
const batchResults = ref<(BatchQueryResult & { expanded: boolean })[]>([])

async function search() {
  loading.value = true
  searched.value = true
  page.value = 1
  try {
    if (isLoggedIn) {
      const res = await queryAddresses({
        keyword: keyword.value,
        page: page.value,
        page_size: pageSize.value,
      })
      resultTotal.value = res.data.total
      items.value = res.data.items
    } else {
      const res = await queryAddressesPublic(keyword.value)
      items.value = res.data
      resultTotal.value = res.data.length
    }
  } catch {
    items.value = []
    resultTotal.value = 0
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  search()
})

async function handlePageChange(newPage: number) {
  page.value = newPage
  loading.value = true
  try {
    const res = await queryAddresses({
      keyword: keyword.value,
      page: page.value,
      page_size: pageSize.value,
    })
    items.value = res.data.items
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

async function batchSearch() {
  const keywords = batchKeywords.value
    .split('\n')
    .map((s) => s.trim())
    .filter(Boolean)

  if (keywords.length === 0) {
    batchError.value = '请至少输入一个关键词'
    return
  }
  if (keywords.length > 50) {
    batchError.value = '一次最多查询 50 个关键词'
    return
  }

  batchLoading.value = true
  batchError.value = ''
  try {
    const res = await batchQueryAddresses(keywords)
    batchResults.value = res.data.map((r) => ({ ...r, expanded: true }))
    if (res.data.length === 0) {
      ElMessage.info('未找到任何匹配结果')
    }
  } catch (e: any) {
    batchError.value = e.message || '批量查询失败'
  } finally {
    batchLoading.value = false
  }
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
.batch-search-bar {
  margin-bottom: 20px;
  display: flex;
  align-items: flex-start;
}
.pagination-wrapper { margin-top: 20px; display: flex; justify-content: center; }
.is-reverse { transform: rotate(180deg); }
</style>
