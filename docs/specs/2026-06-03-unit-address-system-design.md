# 单位地址入库查询系统 - 详细设计规格说明书

## 1. 系统概述

本系统提供高效的单位地址管理与查询服务，支持地址数据初始化入库、合规性校验、单条/批量地址查询以及 Excel 文件上传处理。

## 2. 技术选型

| 层级 | 技术 | 说明 |
|:---|:---|:---|
| 后端框架 | Python FastAPI | 异步高性能，原生支持 async/await |
| 数据库 | PostgreSQL | 关系型数据库，支持 JSONB |
| ORM | SQLAlchemy 2.0 (async) | 异步 ORM，类型安全 |
| 数据库迁移 | Alembic | 版本化数据库迁移 |
| 认证 | JWT + python-jose | 无状态 Token 认证 |
| 前端框架 | Vue 3 + Vite + Element Plus | 现代化 SPA 管理界面 |
| Excel 处理 | openpyxl + pandas | 解析和处理 Excel 文件 |
| 缓存 | Redis | 缓存行政区划字典 |
| HTTP 客户端 | Axios | 前端 HTTP 请求封装 |

## 3. 系统架构

### 3.1 分层架构

```
┌─────────────────────────────────────────────────┐
│             接入层 (API Layer)                     │
│    api/v1/address.py  │  api/v1/upload.py        │
│    api/v1/admin.py    │  api/v1/auth.py          │
├─────────────────────────────────────────────────┤
│            业务逻辑层 (Service Layer)              │
│  AddressService  │  UploadService                │
│  DivisionService │  AuthService                  │
├─────────────────────────────────────────────────┤
│           数据模型层 (Model Layer)                 │
│   SQLAlchemy ORM Models  │  Pydantic Schemas     │
│   Database Session  │  Redis Client              │
├─────────────────────────────────────────────────┤
│             工具层 (Utils Layer)                   │
│   ExcelParser  │  Validators  │  Exceptions       │
│   Security (JWT utilities)                      │
└─────────────────────────────────────────────────┘
```

### 3.2 项目结构

```
address_DB/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI 应用入口
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py           # 配置管理
│   │   │   ├── database.py         # 异步数据库引擎
│   │   │   ├── security.py         # JWT 工具函数
│   │   │   ├── redis_client.py     # Redis 客户端（含降级）
│   │   │   └── exceptions.py       # 全局异常处理
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── unit_address.py     # 单位地址表模型
│   │   │   ├── admin_division.py   # 行政区划表模型
│   │   │   ├── upload_task.py      # 上传任务表模型
│   │   │   └── user.py             # 用户表模型
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── address.py          # 地址相关 Pydantic 模型
│   │   │   ├── upload.py           # 上传相关 Pydantic 模型
│   │   │   ├── auth.py             # 认证相关 Pydantic 模型
│   │   │   └── common.py           # 通用响应模型
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       ├── address.py      # 地址查询接口
│   │   │       ├── upload.py       # Excel上传接口
│   │   │       ├── admin.py        # 管理员接口
│   │   │       └── auth.py         # 登录认证接口
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── address_service.py  # 地址查询 & 校验
│   │   │   ├── upload_service.py   # Excel解析 & 入库
│   │   │   ├── division_service.py # 行政区划服务
│   │   │   └── auth_service.py     # 认证服务
│   │   └── utils/
│   │       ├── __init__.py
│   │       ├── excel_parser.py     # Excel 文件解析
│   │       └── validators.py       # 地址校验工具
│   ├── requirements.txt
│   ├── alembic.ini
│   └── migrations/
│       └── versions/
├── frontend/
│   ├── src/
│   │   ├── api/                    # Axios 封装
│   │   ├── views/                  # 页面组件
│   │   ├── router/                 # 路由配置
│   │   └── components/             # 通用组件
│   ├── package.json
│   └── vite.config.ts
└── docs/
    └── specs/
        └── 2026-06-03-unit-address-system-design.md
```

## 4. 数据库设计

### 4.1 用户表 (users)

| 字段 | 类型 | 约束 | 说明 |
|:---|:---|:---|:---|
| id | BIGINT | PK, AUTO_INCREMENT | 主键 |
| username | VARCHAR(50) | NOT NULL, UNIQUE | 用户名 |
| hashed_password | VARCHAR(255) | NOT NULL | 密码哈希 |
| role | VARCHAR(20) | NOT NULL, DEFAULT 'user' | 角色: admin/user |
| is_active | SMALLINT | DEFAULT 1 | 是否启用 |
| created_at | TIMESTAMP | DEFAULT NOW() | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT NOW() | 更新时间 |

预置数据：admin/admin123（role=admin）

### 4.2 单位地址表 (unit_addresses)

| 字段 | 类型 | 约束 | 说明 |
|:---|:---|:---|:---|
| id | BIGINT | PK, AUTO_INCREMENT | 主键 |
| unit_name | VARCHAR(255) | NOT NULL, INDEX | 单位名称 |
| province | VARCHAR(50) | NOT NULL | 省 |
| city | VARCHAR(50) | NOT NULL | 市 |
| district | VARCHAR(50) | NOT NULL | 区/县 |
| detail_address | VARCHAR(500) | NOT NULL | 详细地址 |
| full_address | VARCHAR(1000) | INDEX | 完整地址（冗余字段） |
| status | SMALLINT | DEFAULT 1 | 1:有效, 0:无效 |
| created_at | TIMESTAMP | DEFAULT NOW() | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT NOW() | 更新时间 |

**索引：**
- `idx_unit_name_full_address` 唯一索引 ON (unit_name, full_address) — 去重约束
- `idx_province_city_district` 复合索引 ON (province, city, district)
- `idx_status` ON (status)

### 4.3 行政区划字典表 (admin_divisions)

| 字段 | 类型 | 约束 | 说明 |
|:---|:---|:---|:---|
| code | VARCHAR(20) | PK | 行政编码 |
| name | VARCHAR(200) | NOT NULL, INDEX | 行政区名称 |
| parent_code | VARCHAR(20) | INDEX | 父级编码 |
| level | SMALLINT | NOT NULL | 1:省, 2:市, 3:区 |

**索引：**
- `idx_parent_code` ON (parent_code)
- `idx_level` ON (level)
- `idx_admin_division_name` ON (name)

### 4.4 上传任务表 (upload_tasks)

| 字段 | 类型 | 约束 | 说明 |
|:---|:---|:---|:---|
| id | BIGINT | PK, AUTO_INCREMENT | 主键 |
| filename | VARCHAR(255) | NOT NULL | 原始文件名 |
| stored_filename | VARCHAR(255) | NOT NULL | 服务器存储文件名（UUID） |
| status | VARCHAR(20) | NOT NULL | pending/processing/done/failed |
| total_rows | INT | DEFAULT 0 | 总行数 |
| success_rows | INT | DEFAULT 0 | 成功行数 |
| error_rows | INT | DEFAULT 0 | 失败行数 |
| error_detail | JSONB | NULL | 错误详情 [{row, reason}] |
| result_file | VARCHAR(255) | NULL | 结果文件路径 |
| created_at | TIMESTAMP | DEFAULT NOW() | 创建时间 |
| updated_at | TIMESTAMP | DEFAULT NOW() | 更新时间 |

## 5. 认证设计

### 5.1 JWT 认证流程
- 用户通过 `POST /api/v1/auth/login` 提交用户名/密码
- 服务端验证身份后返回 access_token（JWT，有效期 24 小时）
- 后续请求在 Header 中携带 `Authorization: Bearer <token>`
- 依赖注入 `get_current_user` 提取当前用户身份

### 5.2 接口权限
| 角色 | 可访问接口 |
|:---|:---|
| admin | 所有接口 |
| user | address/query, upload, upload/task 等非管理接口 |

## 6. API 接口设计

### 6.1 接口列表

| 方法 | 路径 | 权限 | 说明 |
|:---|:---|:---|:---|
| POST | /api/v1/auth/login | 无需认证 | 用户登录获取 Token |
| GET | /api/v1/address/stats | 普通 | 统计数据量 |
| POST | /api/v1/address/query | 普通 | 单条地址查询 |
| POST | /api/v1/address/batch | 普通 | 批量地址查询 |
| POST | /api/v1/upload | 普通 | 上传 Excel 文件 |
| GET | /api/v1/upload/{task_id} | 普通 | 查询上传任务状态 |
| GET | /api/v1/upload/{task_id}/download | 普通 | 下载处理结果 |
| POST | /api/v1/admin/init | 管理员 | 初始化数据库 |
| GET | /api/v1/admin/divisions | 管理员 | 获取行政区划列表 |
| GET | /health | 无需认证 | 健康检查 |

### 6.2 统一响应格式

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

### 6.3 接口约束
- 分页参数：page 默认 1，page_size 默认 20，最大 100
- 查询关键词自动 strip 前后空格，若为空则返回参数错误
- 查询无结果时返回 `{items: [], total: 0}`
- CORS 通过配置白名单控制

## 7. 前端设计

### 7.1 页面清单

| 页面 | 路由 | 说明 |
|:---|:---|:---|
| 登录 | /login | 用户登录页面 |
| 地址查询 | / | 关键词搜索，分页展示 |
| Excel上传 | /upload | 文件上传、任务管理 |
| 数据管理 | /admin | 初始化数据库、查看行政区划 |
| 任务详情 | /upload/:taskId | 任务详细结果 |

### 7.2 UI 状态处理
- 空结果：展示"未找到匹配的地址"提示
- 接口异常：ElMessage 提示错误信息
- 初始化数据库：ElMessageBox.confirm 二次确认弹窗
- 文件上传：前端校验 .xlsx/.xls 后缀，不合规直接拦截

## 8. 数据校验逻辑

### 8.1 初始化入库校验
- 省市区非空校验
- 行政区划名称匹配校验（与 admin_divisions 表对照）
- 基于 (unit_name, full_address) 唯一约束去重

### 8.2 Excel 上传校验
- 文件格式：仅 .xlsx/.xls
- 文件大小：不超过 10MB
- 表头列名匹配（按列名而非列位置）：单位名称、省、市、区、详细地址
- 关键字段非空检查
- 行政区划有效性校验
- 单元格内容自动 strip 前后空格
- 空文件（有表头无数据行）：返回"文件中没有有效数据"
- 文件损坏/密码保护：返回"文件格式错误或已损坏"
- 字段超长：自动截断并在 error_detail 中记录警告
- 文件内重复行：跳过并在 error_detail 中记录

### 8.3 事务策略
部分提交：成功行直接入库，失败行记录错误详情（行号+原因），不阻塞整体流程。

## 9. 缓存设计

| 缓存内容 | 策略 | TTL | 降级 |
|:---|:---|:---|:---|
| 行政区划字典全量 | Redis SET/GET | 1 小时 | Redis 不可用时直接查 DB |

## 10. 错误处理策略

- 全局异常拦截中间件，统一返回 ApiResponse 格式
- 业务异常继承自定义基类，code 区分
- 参数校验异常自动转换为友好提示
- 不静默捕获异常

## 11. 文件存储

- 上传文件存储路径：`uploads/` 目录
- 服务器端文件名使用 UUID 重命名，避免同名覆盖
- 结果文件路径存储在 upload_tasks.result_file 字段
- 下载接口判断任务状态：processing 返回"任务处理中"，failed 返回"任务失败"

## 12. 性能优化

- 数据库连接池（SQLAlchemy 内置）
- Redis 缓存行政区划字典，降低数据库查询频率
- 异步处理 Excel 解析，避免阻塞主线程
- 分页查询限制 page_size 最大 100
- 索引优化查询效率

## 13. 运维

- 健康检查：`GET /health` 返回服务状态和数据库连接状态
- Python 版本要求：>= 3.10
- 日志分级：INFO/DEBUG/ERROR 级别配置
