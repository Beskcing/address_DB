# 单位地址入库查询系统 - 使用说明

## 一、系统概述

本系统用于单位地址数据的批量导入、查询和管理，支持 Excel 文件上传、关键词搜索、批量查询等功能。系统采用 B/S 架构，通过浏览器即可访问使用。

---

## 二、快速启动

### 2.1 环境要求

- **Python** 3.10+
- **Node.js** 18+
- **PostgreSQL** 14+ / SQLite（开发环境）
- **Redis** 6+（可选，用于缓存加速）

### 2.2 后端启动

```bash
cd backend
pip install -r requirements.txt

# 修改 .env 配置数据库连接（默认使用 PostgreSQL）
# .env 配置示例：
#   DB_HOST=localhost
#   DB_PORT=5432
#   DB_USER=postgres
#   DB_PASSWORD=123456
#   DB_NAME=address_db

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2.3 前端启动

```bash
cd frontend
npm install
npm run dev
```

启动后访问 **http://localhost:5173**。

### 2.4 默认管理员账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |

---

## 三、用户角色与权限

| 功能 | 游客（未登录） | 普通用户 | 管理员（admin） |
|------|:------------:|:--------:|:--------------:|
| 单关键词地址查询 | ✅ | ✅ | ✅ |
| 查看随机 100 条数据 | ✅ | ✅ | ✅ |
| 批量查询 | - | ✅ | ✅ |
| 分页查询全部数据 | - | ✅ | ✅ |
| Excel 上传导入 | - | ✅ | ✅ |
| 查看上传任务详情 | - | ✅ | ✅ |
| 下载处理结果 | - | ✅ | ✅ |
| 初始化行政区划数据 | - | - | ✅ |
| 浏览行政区划树 | - | - | ✅ |
| 用户注册 | ✅ | - | - |

---

## 四、功能模块说明

### 4.1 首页（地址查询）

**访问路径：** `/` （首页）

**游客模式特点：**
- 进入页面自动加载随机 100 条地址记录
- 在搜索框输入关键词后点击"查询"或按回车，在 100 条中过滤
- 不提供分页功能
- 顶部显示"登录"按钮，不显示功能导航

**登录用户模式特点：**
- 进入页面自动加载全部数据的第一页（分页显示）
- 支持分页浏览全部数据
- 在搜索框输入关键词可过滤
- 顶部显示功能导航（地址查询 / Excel上传 / 数据管理 / 退出登录）

### 4.2 用户注册

**访问路径：** `/register`

- 用户名：2~50 个字符
- 密码：至少 6 个字符
- 注册成功后自动跳转到登录页
- 注册用户默认角色为 `user`

**入口：** 登录页底部"没有账号？立即注册"

### 4.3 用户登录

**访问路径：** `/login`

- 输入用户名和密码登录
- 登录成功后自动跳转到首页
- 已登录用户再次访问登录页会自动跳转首页

### 4.4 Excel 上传

**访问路径：** `/upload`（需登录）

**支持格式：** `.xlsx` / `.xls`

**文件大小限制：** 最大 10MB

**Excel 列格式要求：**

| 列名 | 说明 | 必填 |
|------|------|:----:|
| 单位名称 | 单位全称，最长 255 字符 | 是 |
| 省 | 省份名称 | 是 |
| 市 | 城市名称 | 是 |
| 区 | 区/县名称 | 是 |
| 详细地址 | 街道门牌号等，最长 500 字符 | 是 |

**处理流程：**
1. 选择文件后自动上传
2. 系统后台异步处理（解析 Excel → 校验数据 → 入库）
3. 处理完成后跳转到任务详情页查看结果
4. 如有错误行可下载结果文件查看错误详情

### 4.5 上传任务详情

**访问路径：** `/upload/:taskId`（需登录）

- 查看任务处理状态（pending / processing / done / failed）
- 显示总行数、成功行数、失败行数
- 显示每行错误原因
- 下载包含错误信息的 Excel 结果文件

### 4.6 数据管理（仅管理员）

**访问路径：** `/admin`（需 admin 角色）

**功能：**
- **初始化数据库：** 导入示例行政区划数据（北京、上海、广东、湖北等省市区的三级行政区划）
- **行政区划树：** 按省-市-区三级结构浏览行政区划，支持搜索

---

## 五、API 接口概览

| 方法 | 路径 | 说明 | 认证 |
|------|------|------|:----:|
| POST | `/api/v1/auth/login` | 用户登录 | - |
| POST | `/api/v1/auth/register` | 用户注册 | - |
| GET | `/api/v1/address/public` | 公开查询（随机 100 条） | - |
| POST | `/api/v1/address/query` | 登录用户查询（分页） | 需要 |
| GET | `/api/v1/address/stats` | 数据统计 | 需要 |
| POST | `/api/v1/upload` | 上传 Excel 文件 | 需要 |
| GET | `/api/v1/upload/:taskId` | 查询任务状态 | 需要 |
| GET | `/api/v1/upload/:taskId/download` | 下载处理结果 | 需要 |
| POST | `/api/v1/admin/init` | 初始化行政区划数据 | 需 admin |
| GET | `/api/v1/admin/divisions` | 获取行政区划 | 需 admin |
| GET | `/health` | 健康检查 | - |

---

## 六、数据库配置

### 6.1 环境变量说明

`.env` 文件（位于 `backend/` 目录下）：

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | 完整数据库连接串（优先） | - |
| `DB_HOST` | 数据库主机 | localhost |
| `DB_PORT` | 数据库端口 | 5432 |
| `DB_USER` | 数据库用户 | postgres |
| `DB_PASSWORD` | 数据库密码 | postgres |
| `DB_NAME` | 数据库名 | address_db |
| `DB_POOL_SIZE` | 连接池大小 | 20 |
| `DB_MAX_OVERFLOW` | 最大溢出连接数 | 10 |
| `DB_POOL_TIMEOUT` | 连接等待超时（秒） | 30 |
| `DB_POOL_RECYCLE` | 连接回收周期（秒） | 3600 |
| `DB_POOL_PRE_PING` | 取连接前验证 | true |
| `REDIS_HOST` | Redis 主机 | localhost |
| `REDIS_PORT` | Redis 端口 | 6379 |
| `JWT_SECRET_KEY` | JWT 签名密钥 | dev-secret-key... |
| `CORS_ORIGINS` | 允许的跨域来源 | `["http://localhost:5173"]` |

### 6.2 切换到 SQLite 开发

将 `.env` 中的 `DATABASE_URL` 设为：

```
DATABASE_URL=sqlite+aiosqlite:///./address_db.sqlite3
```

需安装 `aiosqlite`：

```bash
pip install aiosqlite
```

---

## 七、部署生产环境

### 7.1 后端生产部署

```bash
cd backend
# 使用多进程生产部署
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 7.2 前端生产构建

```bash
cd frontend
npm run build
# 构建产物在 dist/ 目录
# 可用 Nginx 等静态服务器部署
```

---

## 八、常见问题

**Q: 游客搜索不到数据？**
A: 公开接口每次最多返回 100 条，如需查询更多数据请登录后使用分页查询。

**Q: 上传 Excel 后提示没有数据？**
A: 检查 Excel 的列名是否与要求一致（单位名称、省、市、区、详细地址），列名需完全匹配。

**Q: 行政区划数据有什么用？**
A: 上传 Excel 时系统会校验省/市/区名称是否在行政区划字典中，未匹配的行会被标记为错误。

**Q: Redis 未启动是否影响使用？**
A: 不影响核心功能，Redis 仅用于缓存行政区划数据加速。Redis 不可用时后端会自动降级。

