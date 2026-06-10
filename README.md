# 单位地址入库查询系统

基于 FastAPI + Vue 3 + PostgreSQL 的单位地址数据管理平台，支持 Excel 批量导入、关键词查询、批量查询、地址数据管理等功能。

---

## 快速启动

### 环境要求

- **Python** 3.10+
- **Node.js** 18+
- **PostgreSQL** 14+
- **Redis** 6+（可选，用于缓存加速，不可用时自动降级）

### 后端启动

```bash
cd backend
pip install -r requirements.txt

# 编辑 .env 配置数据库连接（默认连接 localhost:5432）
#   DB_HOST=localhost
#   DB_PORT=5432
#   DB_USER=postgres
#   DB_PASSWORD=123456
#   DB_NAME=address_db

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

访问 **http://localhost:5173**

### 默认管理员账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |

---

## 用户角色与权限

| 功能 | 游客 | 普通用户 | 管理员 |
|------|:----:|:--------:|:------:|
| 关键词搜索 | ✅ 随机100条 | ✅ 分页全部 | ✅ |
| 批量查询（上传 Excel） | - | ✅ | ✅ |
| Excel 批量导入地址 | - | - | ✅ |
| 地址数据管理（增删改） | - | - | ✅ |
| 行政区划管理（增删改） | - | - | ✅ |
| 用户注册 | ✅ | - | - |

---

## 功能说明

### 首页 — 地址查询 `/`

支持关键词模糊搜索单位名称或地址。游客返回随机 100 条，登录用户支持分页浏览全量数据。

### 批量查询 `/batch-query`（需登录）

上传含"单位名称"列的 Excel 文件，系统自动在数据库中模糊匹配，生成结果 Excel 下载：

| 单位名称 | 省 | 市 | 区 | 详细地址 | 查询结果 |
|---------|----|----|----|---------|---------|
| XX公司 | 湖北省 | 武汉市 | 洪山区 | ... | 已找到 |
| YY公司 | | | | | 未找到 |

### 数据管理 `/admin`（仅管理员）

**1. Excel 批量导入**
- 上传含 **单位名称、省、市、区、详细地址** 的 Excel
- 自动去重（同一单位+地址不重复入库）
- 自动校验省市区是否在行政区划字典中
- 不存在的行政区划自动新增到字典
- 后台异步处理，支持查看任务进度

**2. 行政区划管理**
- 浏览省-市-区三级树形结构
- **新增**：选择上级区划，输入名称，自动生成编码
- **编辑**：修改名称
- **删除**：无子级时允许删除

**3. 地址数据管理**
- 搜索、分页查看地址数据
- **新增/编辑**：省市区三级联动选择
- **删除**：单条或批量删除（软删除）
- **批量修改**：选中多条，统一设置状态

---

## API 接口

| 方法 | 路径 | 认证 | 说明 |
|------|------|:----:|------|
| `POST` | `/api/v1/auth/login` | - | 登录 |
| `POST` | `/api/v1/auth/register` | - | 注册 |
| `GET` | `/api/v1/address/public` | - | 公开查询 |
| `POST` | `/api/v1/address/query` | 登录 | 分页查询 |
| `GET` | `/api/v1/address/stats` | 登录 | 数据统计 |
| `POST` | `/api/v1/batch-query/upload` | 登录 | 批量查询上传 |
| `GET` | `/api/v1/batch-query/{id}` | 登录 | 查询任务状态 |
| `GET` | `/api/v1/batch-query/{id}/download` | 登录 | 下载查询结果 |
| `POST` | `/api/v1/upload` | admin | 上传导入 |
| `GET` | `/api/v1/upload/{id}` | admin | 导入任务状态 |
| `GET` | `/api/v1/upload/{id}/download` | admin | 下载导入结果 |
| `POST` | `/api/v1/admin/init` | admin | 初始化区划数据 |
| `GET` | `/api/v1/admin/divisions` | admin | 获取区划列表 |
| `POST` | `/api/v1/admin/division` | admin | 新增区划 |
| `PUT` | `/api/v1/admin/division/{code}` | admin | 编辑区划 |
| `DELETE` | `/api/v1/admin/division/{code}` | admin | 删除区划 |
| `GET` | `/api/v1/admin/address/list` | admin | 地址列表 |
| `POST` | `/api/v1/admin/address` | admin | 新增地址 |
| `PUT` | `/api/v1/admin/address/{id}` | admin | 编辑地址 |
| `DELETE` | `/api/v1/admin/address/{id}` | admin | 删除地址 |
| `POST` | `/api/v1/admin/address/batch-delete` | admin | 批量删除 |
| `POST` | `/api/v1/admin/address/batch-update` | admin | 批量修改 |

> 下载接口通过 `?token=xxx` 查询参数传递认证信息，支持浏览器直接下载。

---

## 数据库配置

`.env` 文件（`backend/` 目录）关键变量：

| 变量 | 默认值 |
|------|--------|
| `DB_HOST` | localhost |
| `DB_PORT` | 5432 |
| `DB_USER` | postgres |
| `DB_PASSWORD` | postgres |
| `DB_NAME` | address_db |
| `JWT_SECRET_KEY` | 需修改为安全密钥 |
| `REDIS_HOST` | localhost（可选） |

---

## 常见问题

**Q: 上传 Excel 列名不匹配？**
A: 支持两种命名风格：`单位名称/所属省份/省、所属城市/市、所属区县/区、企业地址/详细地址`

**Q: 行政区划数据有什么用？**
A: 上传地址时校验省市区有效性，不存在的区划会自动新增到字典。

**Q: Redis 未启动是否影响使用？**
A: 不影响，系统自动降级为直接查询数据库。

**Q: 下载提示"请先登录"？**
A: 检查登录状态，下载接口通过 `?token=` 参数传递认证信息，请确保已登录。
