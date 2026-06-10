# 批量查询与地址管理功能 — 实施计划

## 概述

- **功能名称**: 批量查询与地址管理
- **目标**: 1) 普通用户可上传单位名称 Excel 批量查询地址；2) 管理员可对地址进行增删改
- **架构**: FastAPI + SQLAlchemy Async + PostgreSQL + Vue 3 + Element Plus
- **技术栈**: Python 3.14, FastAPI, Vue 3, Vite 5, Element Plus, openpyxl

---

## 文件变更清单

### 后端新增（5个文件）
| 文件 | 说明 |
|------|------|
| `backend/app/models/batch_query_task.py` | 批量查询任务模型 |
| `backend/app/schemas/batch_query.py` | 批量查询 schemas |
| `backend/app/schemas/admin_address.py` | 地址管理 schemas |
| `backend/app/services/batch_query_service.py` | 批量查询服务 |
| `backend/app/api/v1/batch_query.py` | 批量查询 API 路由 |

### 后端修改（2个文件）
| 文件 | 说明 |
|------|------|
| `backend/app/api/v1/__init__.py` | 注册 batch_query 路由 |
| `backend/app/api/v1/admin.py` | 增加地址 CRUD 接口 |

### 前端新增（3个文件）
| 文件 | 说明 |
|------|------|
| `frontend/src/api/batchQuery.ts` | 批量查询 API 封装 |
| `frontend/src/api/adminAddress.ts` | 地址管理 API 封装 |
| `frontend/src/views/BatchQuery.vue` | 批量查询页面 |

### 前端修改（3个文件）
| 文件 | 说明 |
|------|------|
| `frontend/src/router/index.ts` | 新增 `/batch-query` 路由 |
| `frontend/src/views/AddressQuery.vue` | 导航栏增加"批量查询"按钮 |
| `frontend/src/views/AdminDashboard.vue` | 增加地址管理卡片 |

---

## 实施步骤

### 步骤 1：创建 BatchQueryTask 模型

**文件**: `backend/app/models/batch_query_task.py`

```python
from sqlalchemy import String, Integer, BigInteger, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from datetime import datetime
from sqlalchemy import func


class BatchQueryTask(Base):
    __tablename__ = "batch_query_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    total_keywords: Mapped[int] = mapped_column(Integer, default=0)
    matched_count: Mapped[int] = mapped_column(Integer, default=0)
    unmatched_count: Mapped[int] = mapped_column(Integer, default=0)
    result_file: Mapped[str] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str] = mapped_column(String(500), nullable=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
```

---

### 步骤 2：创建批量查询 Schemas

**文件**: `backend/app/schemas/batch_query.py`

```python
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class BatchQueryResponse(BaseModel):
    task_id: int
    status: str = "pending"


class BatchQueryTaskStatus(BaseModel):
    id: int
    filename: str
    status: str
    total_keywords: int
    matched_count: int
    unmatched_count: int
    result_file: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
```

---

### 步骤 3：创建地址管理 Schemas

**文件**: `backend/app/schemas/admin_address.py`

```python
from pydantic import BaseModel, Field
from typing import Optional


class AddressCreate(BaseModel):
    unit_name: str = Field(..., max_length=255, description="单位名称")
    province: str = Field(..., max_length=50)
    city: str = Field(..., max_length=50)
    district: str = Field(..., max_length=50)
    detail_address: str = Field(..., max_length=500, description="详细地址")


class AddressUpdate(BaseModel):
    unit_name: Optional[str] = Field(None, max_length=255)
    province: Optional[str] = Field(None, max_length=50)
    city: Optional[str] = Field(None, max_length=50)
    district: Optional[str] = Field(None, max_length=50)
    detail_address: Optional[str] = Field(None, max_length=500)
    status: Optional[int] = None


class AddressBatchUpdate(BaseModel):
    ids: list[int]
    unit_name: Optional[str] = Field(None, max_length=255)
    province: Optional[str] = Field(None, max_length=50)
    city: Optional[str] = Field(None, max_length=50)
    district: Optional[str] = Field(None, max_length=50)
    detail_address: Optional[str] = Field(None, max_length=500)
    status: Optional[int] = None


class AddressBatchDelete(BaseModel):
    ids: list[int]
```

---

### 步骤 4：创建批量查询服务

**文件**: `backend/app/services/batch_query_service.py`

```python
import os
import uuid
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.batch_query_task import BatchQueryTask
from app.models.unit_address import UnitAddress
from app.schemas.batch_query import BatchQueryTaskStatus
from app.core.exceptions import BusinessException

logger = logging.getLogger(__name__)


class BatchQueryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, filename: str, stored_filename: str, user_id: int) -> BatchQueryTask:
        task = BatchQueryTask(
            filename=filename,
            stored_filename=stored_filename,
            status="pending",
            user_id=user_id,
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def get_task(self, task_id: int) -> BatchQueryTask:
        result = await self.db.execute(
            select(BatchQueryTask).where(BatchQueryTask.id == task_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            raise BusinessException("任务不存在")
        return task

    async def get_task_status(self, task_id: int) -> BatchQueryTaskStatus:
        task = await self.get_task(task_id)
        return BatchQueryTaskStatus.model_validate(task)

    async def process_batch_query(self, task_id: int, file_path: str):
        """异步处理批量查询"""
        try:
            task = await self.get_task(task_id)
            task.status = "processing"
            await self.db.flush()

            # 解析 Excel — 读取"单位名称"列
            from openpyxl import load_workbook
            wb = load_workbook(file_path, read_only=True)
            ws = wb.active

            # 读取所有行（第一行是表头）
            keywords = []
            for row in ws.iter_rows(values_only=True):
                if row[0] and str(row[0]).strip():
                    keywords.append(str(row[0]).strip())

            wb.close()

            if not keywords:
                task.status = "done"
                task.total_keywords = 0
                task.matched_count = 0
                task.unmatched_count = 0
                await self.db.flush()
                return

            # 去重
            unique_keywords = list(set(keywords))
            task.total_keywords = len(unique_keywords)

            # 逐条查询
            all_results = []  # [(keyword, province, city, district, detail_address), ...]
            matched_count = 0
            unmatched_count = 0

            for keyword in unique_keywords:
                result = await self.db.execute(
                    select(UnitAddress)
                    .where(UnitAddress.status == 1)
                    .where(UnitAddress.unit_name.ilike(f"%{keyword}%"))
                    .limit(50)  # 每个关键词最多返回50条
                )
                items = result.scalars().all()
                if items:
                    for item in items:
                        all_results.append((
                            keyword,
                            item.province,
                            item.city,
                            item.district,
                            item.detail_address,
                            "已找到",
                        ))
                    matched_count += 1
                else:
                    all_results.append((keyword, "", "", "", "", "未找到"))
                    unmatched_count += 1

            task.matched_count = matched_count
            task.unmatched_count = unmatched_count

            # 生成结果 Excel
            from openpyxl import Workbook
            wb_out = Workbook()
            ws_out = wb_out.active
            ws_out.title = "批量查询结果"
            ws_out.append(["单位名称", "省", "市", "区", "详细地址", "查询结果"])

            for row_data in all_results:
                ws_out.append(list(row_data))

            os.makedirs("uploads/batch_query", exist_ok=True)
            result_filename = f"batch_query_{uuid.uuid4().hex}.xlsx"
            result_path = os.path.join(os.path.abspath("uploads/batch_query"), result_filename)
            wb_out.save(result_path)

            task.result_file = result_path
            task.status = "done"
            logger.info(f"批量查询任务 {task_id} 完成: 关键词 {len(unique_keywords)} 个, 匹配 {matched_count}, 未匹配 {unmatched_count}")

        except Exception as e:
            logger.error(f"批量查询任务 {task_id} 失败: {e}", exc_info=True)
            task = await self.get_task(task_id)
            task.status = "failed"
            task.error_message = str(e)
```

---

### 步骤 5：创建批量查询 API 路由

**文件**: `backend/app/api/v1/batch_query.py`

```python
import os
import uuid
import logging
from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.batch_query import BatchQueryResponse, BatchQueryTaskStatus
from app.schemas.common import ApiResponse
from app.services.batch_query_service import BatchQueryService
from app.core.exceptions import BusinessException

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/batch-query", tags=["批量查询"])


@router.post("/upload", response_model=ApiResponse[BatchQueryResponse])
async def batch_query_upload(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """上传单位名称 Excel 进行批量查询"""
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".xlsx", ".xls"):
        raise BusinessException("仅支持 .xlsx/.xls 格式文件")

    os.makedirs("uploads/batch_query", exist_ok=True)
    stored_filename = f"batch_{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(os.path.abspath("uploads/batch_query"), stored_filename)

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise BusinessException(f"文件大小不能超过 {settings.MAX_FILE_SIZE_MB}MB")
    with open(file_path, "wb") as f:
        f.write(content)

    service = BatchQueryService(db)
    task = await service.create_task(file.filename or "unknown.xlsx", stored_filename, current_user.id)
    await db.flush()

    if background_tasks:
        background_tasks.add_task(service.process_batch_query, task.id, file_path)

    return ApiResponse(data=BatchQueryResponse(task_id=task.id, status=task.status))


@router.get("/{task_id}", response_model=ApiResponse[BatchQueryTaskStatus])
async def get_batch_query_status(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = BatchQueryService(db)
    task = await service.get_task_status(task_id)
    return ApiResponse(data=task)


@router.get("/{task_id}/download")
async def download_batch_query_result(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = BatchQueryService(db)
    task = await service.get_task(task_id)
    if task.status == "processing":
        raise BusinessException("任务处理中，请稍后下载")
    if task.status == "failed":
        raise BusinessException("任务处理失败，无法下载")
    if not task.result_file or not os.path.exists(task.result_file):
        raise BusinessException("结果文件不存在")
    return FileResponse(
        task.result_file,
        filename=f"batch_query_result_{task.filename}",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
```

---

### 步骤 6：注册批量查询路由

**文件**: `backend/app/api/v1/__init__.py`

修改后内容：
```python
from fastapi import APIRouter
from app.api.v1 import auth, address, upload, admin, batch_query

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(address.router)
router.include_router(upload.router)
router.include_router(admin.router)
router.include_router(batch_query.router)
```

---

### 步骤 7：添加管理员地址 CRUD 接口

**文件**: `backend/app/api/v1/admin.py`

在文件末尾新增以下内容（import 部分只添加 AddressItem）：
```python
from app.schemas.address import AddressItem
from app.schemas.common import PageResult
from app.schemas.admin_address import AddressCreate, AddressUpdate, AddressBatchUpdate, AddressBatchDelete
from app.models.unit_address import UnitAddress
from app.services.division_service import DivisionService
from sqlalchemy import or_, delete as sa_delete


# ========== 地址 CRUD ==========


@router.get("/address/list", response_model=ApiResponse[PageResult[AddressItem]])
async def admin_list_address(
    keyword: str = Query("", description="搜索关键词"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    conditions = []
    if keyword:
        keyword = keyword.strip()
        conditions.append(
            or_(
                UnitAddress.unit_name.ilike(f"%{keyword}%"),
                UnitAddress.full_address.ilike(f"%{keyword}%"),
                UnitAddress.detail_address.ilike(f"%{keyword}%"),
            )
        )

    # 总数
    count_stmt = select(func.count()).select_from(
        select(UnitAddress).where(*conditions).subquery()
    )
    total = (await db.execute(count_stmt)).scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(
        select(UnitAddress)
        .where(*conditions)
        .order_by(UnitAddress.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = result.scalars().all()

    return ApiResponse(data=PageResult(
        total=total,
        items=[AddressItem.model_validate(item) for item in items],
    ))


@router.get("/address/{address_id}", response_model=ApiResponse[AddressItem])
async def admin_get_address(
    address_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(UnitAddress).where(UnitAddress.id == address_id))
    addr = result.scalar_one_or_none()
    if not addr:
        raise BusinessException("地址不存在")
    return ApiResponse(data=AddressItem.model_validate(addr))


@router.post("/address", response_model=ApiResponse[AddressItem])
async def admin_create_address(
    params: AddressCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    # 校验行政区划
    div_service = DivisionService(db)
    divisions = await div_service.get_all_divisions()
    division_names = {d["name"] for d in divisions}
    if params.province not in division_names:
        raise BusinessException(f"省'{params.province}'不存在于行政区划字典")
    if params.city not in division_names:
        raise BusinessException(f"市'{params.city}'不存在于行政区划字典")
    if params.district not in division_names:
        raise BusinessException(f"区'{params.district}'不存在于行政区划字典")

    full_address = f"{params.province}{params.city}{params.district}{params.detail_address}"
    addr = UnitAddress(
        unit_name=params.unit_name,
        province=params.province,
        city=params.city,
        district=params.district,
        detail_address=params.detail_address,
        full_address=full_address,
    )
    db.add(addr)
    await db.flush()
    return ApiResponse(data=AddressItem.model_validate(addr), message="创建成功")


@router.put("/address/{address_id}", response_model=ApiResponse[AddressItem])
async def admin_update_address(
    address_id: int,
    params: AddressUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(UnitAddress).where(UnitAddress.id == address_id))
    addr = result.scalar_one_or_none()
    if not addr:
        raise BusinessException("地址不存在")

    update_data = params.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(addr, field, value)

    # 如果省/市/区/详细地址有变更，重新生成 full_address
    if any(f in update_data for f in ["province", "city", "district", "detail_address"]):
        addr.full_address = f"{addr.province}{addr.city}{addr.district}{addr.detail_address}"

    await db.flush()
    await db.refresh(addr)
    return ApiResponse(data=AddressItem.model_validate(addr), message="更新成功")


@router.delete("/address/{address_id}", response_model=ApiResponse)
async def admin_delete_address(
    address_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(UnitAddress).where(UnitAddress.id == address_id))
    addr = result.scalar_one_or_none()
    if not addr:
        raise BusinessException("地址不存在")
    addr.status = 0  # 软删除
    await db.flush()
    return ApiResponse(message="删除成功")


@router.post("/address/batch-delete", response_model=ApiResponse)
async def admin_batch_delete_address(
    params: AddressBatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if not params.ids:
        raise BusinessException("请选择要删除的地址")

    # 软删除：批量设置 status=0
    from sqlalchemy import update as sa_update
    stmt = (
        sa_update(UnitAddress)
        .where(UnitAddress.id.in_(params.ids))
        .values(status=0)
    )
    await db.execute(stmt)
    await db.flush()
    return ApiResponse(message=f"成功删除 {len(params.ids)} 条记录")


@router.post("/address/batch-update", response_model=ApiResponse)
async def admin_batch_update_address(
    params: AddressBatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if not params.ids:
        raise BusinessException("请选择要修改的地址")

    update_data = params.model_dump(exclude={"ids"}, exclude_unset=True)
    if not update_data:
        raise BusinessException("请提供要修改的字段")

    from sqlalchemy import update as sa_update
    stmt = (
        sa_update(UnitAddress)
        .where(UnitAddress.id.in_(params.ids))
        .values(**update_data)
    )
    await db.execute(stmt)
    await db.flush()
    return ApiResponse(message=f"成功更新 {len(params.ids)} 条记录")
```

---

### 步骤 8：创建批量查询前端 API

**文件**: `frontend/src/api/batchQuery.ts`

```typescript
import request from './request'

export interface BatchQueryResponse {
  task_id: number
  status: string
}

export interface BatchQueryTaskStatus {
  id: number
  filename: string
  status: string
  total_keywords: number
  matched_count: number
  unmatched_count: number
  result_file: string | null
  error_message: string | null
  created_at: string
  updated_at: string
}

export function uploadBatchQueryFile(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post<BatchQueryResponse>('/batch-query/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getBatchQueryTaskStatus(taskId: number) {
  return request.get<BatchQueryTaskStatus>(`/batch-query/${taskId}`)
}
```

---

### 步骤 9：创建地址管理前端 API

**文件**: `frontend/src/api/adminAddress.ts`

```typescript
import request from './request'
import type { AddressItem } from './address'

export interface AddressCreate {
  unit_name: string
  province: string
  city: string
  district: string
  detail_address: string
}

export interface AddressUpdate {
  unit_name?: string
  province?: string
  city?: string
  district?: string
  detail_address?: string
  status?: number
}

export interface PageResult<T> {
  total: number
  items: T[]
}

export function getAddressList(params: { keyword?: string; page?: number; page_size?: number }) {
  return request.get<PageResult<AddressItem>>('/admin/address/list', { params })
}

export function getAddressDetail(id: number) {
  return request.get<AddressItem>(`/admin/address/${id}`)
}

export function createAddress(data: AddressCreate) {
  return request.post<AddressItem>('/admin/address', data)
}

export function updateAddress(id: number, data: AddressUpdate) {
  return request.put<AddressItem>(`/admin/address/${id}`, data)
}

export function deleteAddress(id: number) {
  return request.delete(`/admin/address/${id}`)
}

export function batchDeleteAddress(ids: number[]) {
  return request.post('/admin/address/batch-delete', { ids })
}

export function batchUpdateAddress(ids: number[], data: AddressUpdate) {
  return request.post('/admin/address/batch-update', { ids, ...data })
}
```

---

### 步骤 10：创建批量查询页面

**文件**: `frontend/src/views/BatchQuery.vue`

```vue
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
  window.open(`/api/v1/batch-query/${task.id}/download`, '_blank')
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
```

---

### 步骤 11：更新路由文件

**文件**: `frontend/src/router/index.ts`

修改点：
1. 导入 `BatchQuery` 组件
2. 新增 `/batch-query` 路由
3. 路由 meta 需登录 `requiresAuth: true`

```typescript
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
// ... 后面代码不变
```

---

### 步骤 12：更新 AddressQuery 导航栏

**文件**: `frontend/src/views/AddressQuery.vue`

修改导航栏按钮组，在"地址查询"和"数据管理"之间增加"批量查询"按钮：

```html
<el-button-group v-if="isLoggedIn">
  <el-button type="primary">地址查询</el-button>
  <el-button @click="$router.push('/batch-query')">批量查询</el-button>
  <el-button v-if="role === 'admin'" type="primary" @click="$router.push('/admin')">数据管理</el-button>
  <el-button @click="logout" type="danger" plain>退出登录</el-button>
</el-button-group>
```

---

### 步骤 13：更新 AdminDashboard 增加地址管理卡片

**文件**: `frontend/src/views/AdminDashboard.vue`

在行政区划树卡片之后，新增"地址数据管理"卡片，包含：
- 搜索框 + 分页
- 地址表格（带多选框）
- 新增/编辑对话框
- 批量删除/批量修改按钮

需要导入新的 API：`adminAddress.ts`

```vue
<!-- 在现有代码的行政区划树卡片之后，</div> 之前加入 -->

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
```

Script 部分在现有 `<script setup>` 中追加：
```typescript
import {
  getAddressList, createAddress, updateAddress, deleteAddress,
  batchDeleteAddress, batchUpdateAddress,
  type AddressCreate, type AddressUpdate,
} from '@/api/adminAddress'
import type { AddressItem } from '@/api/address'
import { ElMessageBox } from 'element-plus'

// 地址管理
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
const provinces = ref<any[]>([])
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
  dialogVisible.value = true
}

async function openEditDialog(row: AddressItem) {
  isEdit.value = true
  editId.value = row.id
  addrForm.unit_name = row.unit_name
  addrForm.province = row.province
  addrForm.city = row.city
  addrForm.district = row.district
  addrForm.detail_address = row.detail_address
  addrForm.statusBool = row.status === 1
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
  } catch {}
}

async function handleBatchDelete() {
  if (selectedIds.value.length === 0) return
  try {
    await ElMessageBox.confirm(`确定删除选中的 ${selectedIds.value.length} 条记录？`, '确认批量删除',
      { confirmButtonText: '确定', cancelButtonText: '取消', type: 'warning' })
    await batchDeleteAddress(selectedIds.value)
    ElMessage.success('批量删除成功')
    await loadAddresses(1)
  } catch {}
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
```

同时需要在 `loadDivisions` 函数中保存全量数据 + provinces：
```typescript
const allDivisions = ref<any[]>([])

async function loadDivisions() {
  const res = await request.get<any[]>('/admin/divisions')
  const all = res.data
  allDivisions.value = all
  divisionCount.value = all.length
  provinces.value = all.filter((d: any) => d.level === 1)
  // ... 原有 tree 代码保持不变
}
```

初始化时加载地址列表：
```typescript
onMounted(() => {
  loadDivisions()
  loadTasks()
  loadAddresses(1)
})
```

---

## 数据库迁移

由于新增了 `batch_query_tasks` 表，需要创建该表。

**方式**: 直接在数据库中执行 CREATE TABLE

```sql
CREATE TABLE IF NOT EXISTS batch_query_tasks (
    id BIGSERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    total_keywords INTEGER DEFAULT 0,
    matched_count INTEGER DEFAULT 0,
    unmatched_count INTEGER DEFAULT 0,
    result_file VARCHAR(500),
    error_message VARCHAR(500),
    user_id BIGINT REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

或将模型添加到 SQLAlchemy 后，使用 `Base.metadata.create_all` 自动创建（当前项目使用这种方式，重启即可自动建表）。

---

## 验证清单

| 验证项 | 预期结果 |
|--------|---------|
| 批量查询上传 Excel | 返回 task_id，任务状态 pending |
| 批量查询处理完成 | 状态变为 done，matched/unmatched 正确 |
| 批量查询下载结果 | 下载的 Excel 包含单位名称/省/市/区/详细地址/查询结果列 |
| 未匹配的单位名称 | 查询结果列标注"未找到"，地址列为空 |
| 管理员新增地址 | 创建成功，数据出现在列表中 |
| 管理员编辑地址 | 更新成功，省市区联动正常 |
| 管理员删除地址 | 软删除，status=0，不再显示在普通查询中 |
| 管理员批量删除 | 选中多条确认后全部删除 |
| 管理员批量修改 | 选中多条统一设置状态 |
