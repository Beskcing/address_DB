# 批量查询与地址管理功能设计

## 概述

为系统增加两个核心功能：
1. **普通用户批量查询地址** — 上传含单位名称的 Excel，返回匹配的详细地址
2. **管理员地址增删改** — 在管理后台对地址数据进行 CRUD 操作

---

## 功能一：普通用户批量查询地址

### 用户流程

1. 普通用户登录后，导航栏显示"批量查询"按钮
2. 进入批量查询页面，上传 Excel 文件（仅含"单位名称"列）
3. 系统解析文件，逐条模糊匹配数据库中的单位地址
4. 一个单位名称可能匹配 0~N 条记录
5. 生成结果 Excel 供下载，列结构：`单位名称、省、市、区、详细地址`
6. 未匹配到的单位名称，地址字段留空，额外增加"查询结果"列标注"未找到"

### 接口设计

| 方法 | 路径 | 权限 | 说明 |
|------|------|------|------|
| `POST` | `/api/v1/batch-query/upload` | 登录用户 | 上传 Excel，创建查询任务，返回 task_id |
| `GET` | `/api/v1/batch-query/{task_id}` | 登录用户 | 查询任务状态（进度、成功数、完成状态） |
| `GET` | `/api/v1/batch-query/{task_id}/download` | 登录用户 | 下载结果 Excel |

### 后端实现

- **BatchQueryService** — 处理批量查询逻辑
  - 解析上传的 Excel（openpyxl）
  - 对每个单位名称执行 `SELECT * FROM unit_addresses WHERE unit_name ILIKE '%keyword%'`
  - 生成结果 Excel（单位名称、省、市、区、详细地址、查询结果）
  - 未匹配的行，"查询结果" = "未找到"，地址字段留空
  - 结果文件保存到 `uploads/batch_query/` 目录
- **BatchQueryTask** 模型 — 记录任务状态（pending/processing/done/failed）
- 复用现有 `UploadTask` 类似结构，或新建 `BatchQueryTask` 表

### 前端实现

- 新建 `BatchQuery.vue` 页面
- 路由 `/batch-query`，`requiresAuth: true`（登录用户可访问，无需 admin）
- 已有 `AddressQuery.vue` 导航栏增加"批量查询"按钮
- 页面布局：上传区域 + 任务列表表格 + 下载按钮

---

## 功能二：管理员地址增删改

### 用户流程

1. 管理员登录 → 进入"数据管理"页面
2. 页面下方新增"地址数据管理"卡片
3. 可搜索、分页查看所有地址
4. 支持操作：
   - **单条编辑**：点击行"编辑"按钮 → 弹出对话框 → 修改字段 → 保存
   - **单条删除**：点击行"删除"按钮 → 确认对话框 → 软删除
   - **批量删除**：勾选多行 → 点击"批量删除" → 确认 → 全部软删除
   - **批量修改**：勾选多行 → 点击"批量修改" → 弹出对话框 → 统一设置字段（如状态）→ 保存

### 接口设计

| 方法 | 路径 | 权限 | 说明 |
|------|------|------|------|
| `GET` | `/api/v1/admin/address/list` | admin | 分页查询地址，支持 keyword 搜索 |
| `GET` | `/api/v1/admin/address/{id}` | admin | 获取单条地址详情 |
| `POST` | `/api/v1/admin/address` | admin | 新增单条地址 |
| `PUT` | `/api/v1/admin/address/{id}` | admin | 修改单条地址 |
| `DELETE` | `/api/v1/admin/address/{id}` | admin | 删除单条地址（软删除 `status=0`） |
| `POST` | `/api/v1/admin/address/batch-delete` | admin | 批量删除（接收 id 列表，全部软删除） |
| `POST` | `/api/v1/admin/address/batch-update` | admin | 批量修改（接收 id 列表 + 统一字段值） |

### 后端实现

- **AdminAddressService** — 地址 CRUD 服务
  - 数据校验规则：
    - `unit_name` 必填，最长 255
    - `province/city/district` 必填，需在行政区划字典中存在
    - `detail_address` 必填，最长 500
    - `full_address` 自动拼接
  - 删除为软删除（设置 `status=0`），而非物理删除
  - 修改时 `updated_at` 自动更新

### 前端实现

- 在 `AdminDashboard.vue` 中新增"地址数据管理"卡片
- 组件内嵌：
  - 搜索框 + 分页
  - 地址表格（带多选框）
  - 新增/编辑对话框（省市区选择器 + 单位名称/详细地址输入框）
  - 批量删除按钮 + 批量修改按钮
  - 删除确认弹窗

---

## 数据库变更

### 新增表：batch_query_tasks

```sql
CREATE TABLE batch_query_tasks (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL,
    stored_filename VARCHAR(255) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    total_keywords INTEGER DEFAULT 0,
    matched_count INTEGER DEFAULT 0,
    unmatched_count INTEGER DEFAULT 0,
    result_file VARCHAR(500),
    error_message TEXT,
    user_id INTEGER REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 文件变更清单

### 后端新增
- `backend/app/api/v1/batch_query.py` — 批量查询路由
- `backend/app/services/batch_query_service.py` — 批量查询服务
- `backend/app/schemas/batch_query.py` — 批量查询 schemas
- `backend/app/schemas/admin_address.py` — 地址管理 schemas
- `backend/app/models/batch_query_task.py` — 批量查询任务模型

### 后端修改
- `backend/app/api/v1/__init__.py` — 注册新路由
- `backend/app/api/v1/admin.py` — 增加地址管理接口

### 前端新增
- `frontend/src/views/BatchQuery.vue` — 批量查询页面

### 前端修改
- `frontend/src/router/index.ts` — 新增路由 `/batch-query`
- `frontend/src/views/AddressQuery.vue` — 导航栏增加"批量查询"按钮
- `frontend/src/views/AdminDashboard.vue` — 增加地址管理卡片
- `frontend/src/api/` — 增加新的 API 调用封装
