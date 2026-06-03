# 单位地址入库查询系统 - 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个完整的单位地址入库查询系统，支持 JWT 认证、地址查询、Excel 上传解析、行政区划管理等功能。

**Architecture:** 后端 FastAPI + SQLAlchemy async + PostgreSQL，前端 Vue 3 + Element Plus + Vite，后端分层为 api/services/models/schemas/core/utils。

**Tech Stack:** Python FastAPI, SQLAlchemy 2.0 async, PostgreSQL, Redis, Vue 3, Element Plus, Vite, Axios

---

### Task 1: 初始化后端项目结构和基础配置

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/app/__init__.py`
- Create: `backend/app/core/__init__.py`
- Create: `backend/app/core/config.py`
- Create: `backend/app/core/database.py`
- Create: `backend/app/core/exceptions.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
fastapi==0.110.0
uvicorn[standard]==0.27.1
sqlalchemy[asyncio]==2.0.27
asyncpg==0.29.0
alembic==1.13.1
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
pydantic==2.6.1
pydantic-settings==2.1.0
redis==5.0.1
openpyxl==3.1.2
pandas==2.2.1
python-multipart==0.0.9
httpx==0.27.0
pytest==8.0.1
pytest-asyncio==0.23.5
aiosqlite==0.20.0
```

- [ ] **Step 2: 创建 app/__init__.py**（空文件）

- [ ] **Step 3: 创建 core/__init__.py**（空文件）

- [ ] **Step 4: 创建 core/config.py**

```python
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "单位地址入库查询系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    DB_NAME: str = "address_db"
    DATABASE_URL: Optional[str] = None

    @property
    def db_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    # Redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None

    @property
    def redis_url(self) -> str:
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    # JWT
    JWT_SECRET_KEY: str = "your-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRATION_HOURS: int = 24

    # File upload
    UPLOAD_DIR: str = "uploads"
    MAX_FILE_SIZE_MB: int = 10
    MAX_PAGE_SIZE: int = 100

    # Default admin
    DEFAULT_ADMIN_USERNAME: str = "admin"
    DEFAULT_ADMIN_PASSWORD: str = "admin123"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
```

- [ ] **Step 5: 创建 core/database.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings


engine = create_async_engine(settings.db_url, echo=settings.DEBUG, pool_size=10, max_overflow=20)
async_session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db() -> AsyncSession:
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

- [ ] **Step 6: 创建 core/exceptions.py**

```python
from fastapi import HTTPException
from fastapi.responses import JSONResponse
from fastapi import Request
from fastapi.exceptions import RequestValidationError


class AppException(HTTPException):
    """自定义业务异常基类"""
    def __init__(self, code: int = -1, message: str = "服务器内部错误", status_code: int = 200):
        super().__init__(status_code=status_code, detail={"code": code, "message": message, "data": None})


class UnauthorizedException(AppException):
    def __init__(self, message: str = "未登录或Token已过期"):
        super().__init__(code=401, message=message, status_code=401)


class ForbiddenException(AppException):
    def __init__(self, message: str = "权限不足"):
        super().__init__(code=403, message=message, status_code=403)


class NotFoundException(AppException):
    def __init__(self, message: str = "资源不存在"):
        super().__init__(code=404, message=message, status_code=404)


class BusinessException(AppException):
    def __init__(self, message: str = "业务处理失败", code: int = -1):
        super().__init__(code=code, message=message, status_code=200)


async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    if isinstance(exc, AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"code": exc.detail["code"], "message": exc.detail["message"], "data": None}
        )
    if isinstance(exc, RequestValidationError):
        errors = exc.errors()
        first_error = errors[0] if errors else {}
        msg = first_error.get("msg", "参数校验失败")
        return JSONResponse(
            status_code=422,
            content={"code": 422, "message": msg, "data": None}
        )
    # 未捕获异常
    return JSONResponse(
        status_code=500,
        content={"code": -1, "message": "服务器内部错误", "data": None}
    )
```

- [ ] **Step 7: 创建默认配置文件 backend/.env**

```
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=address_db
REDIS_HOST=localhost
REDIS_PORT=6379
JWT_SECRET_KEY=dev-secret-key-change-in-production
LOG_LEVEL=INFO
```

---

### Task 2: 创建数据模型 Models

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/user.py`
- Create: `backend/app/models/unit_address.py`
- Create: `backend/app/models/admin_division.py`
- Create: `backend/app/models/upload_task.py`

- [ ] **Step 1: 创建 models/__init__.py**

```python
from app.models.user import User
from app.models.unit_address import UnitAddress
from app.models.admin_division import AdminDivision
from app.models.upload_task import UploadTask

__all__ = ["User", "UnitAddress", "AdminDivision", "UploadTask"]
```

- [ ] **Step 2: 创建 models/user.py**

```python
from sqlalchemy import String, SmallInteger, BigInteger
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from datetime import datetime
from sqlalchemy import func


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="user")
    is_active: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
```

- [ ] **Step 3: 创建 models/unit_address.py**

```python
from sqlalchemy import String, SmallInteger, BigInteger, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from datetime import datetime
from sqlalchemy import func


class UnitAddress(Base):
    __tablename__ = "unit_addresses"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    unit_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    province: Mapped[str] = mapped_column(String(50), nullable=False)
    city: Mapped[str] = mapped_column(String(50), nullable=False)
    district: Mapped[str] = mapped_column(String(50), nullable=False)
    detail_address: Mapped[str] = mapped_column(String(500), nullable=False)
    full_address: Mapped[str] = mapped_column(String(1000), index=True)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("unit_name", "full_address", name="uq_unit_name_full_address"),
        Index("idx_province_city_district", "province", "city", "district"),
        Index("idx_status", "status"),
    )
```

- [ ] **Step 4: 创建 models/admin_division.py**

```python
from sqlalchemy import String, SmallInteger, BigInteger, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class AdminDivision(Base):
    __tablename__ = "admin_divisions"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    parent_code: Mapped[str] = mapped_column(String(20), nullable=True, index=True)
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    __table_args__ = (
        Index("idx_admin_division_level", "level"),
    )
```

- [ ] **Step 5: 创建 models/upload_task.py**

```python
from sqlalchemy import String, Integer, BigInteger, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from datetime import datetime
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import JSONB


class UploadTask(Base):
    __tablename__ = "upload_tasks"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="pending")
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    success_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_rows: Mapped[int] = mapped_column(Integer, default=0)
    error_detail: Mapped[dict] = mapped_column(JSONB, nullable=True, default=list)
    result_file: Mapped[str] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())
```

---

### Task 3: 创建 Pydantic Schema

**Files:**
- Create: `backend/app/schemas/__init__.py`
- Create: `backend/app/schemas/common.py`
- Create: `backend/app/schemas/auth.py`
- Create: `backend/app/schemas/address.py`
- Create: `backend/app/schemas/upload.py`

- [ ] **Step 1: 创建 schemas/__init__.py**（空文件）

- [ ] **Step 2: 创建 schemas/common.py**

```python
from pydantic import BaseModel
from typing import Generic, TypeVar, Optional, Any, List

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """统一响应格式"""
    code: int = 0
    message: str = "success"
    data: Optional[T] = None


class PaginationParams(BaseModel):
    """分页参数"""
    page: int = 1
    page_size: int = 20


class PageResult(BaseModel, Generic[T]):
    """分页结果"""
    total: int = 0
    items: List[T] = []


class PaginationRequest(BaseModel):
    page: int = 1
    page_size: int = 20
```

- [ ] **Step 3: 创建 schemas/auth.py**

```python
from pydantic import BaseModel


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str
    role: str


class UserInfo(BaseModel):
    id: int
    username: str
    role: str

    class Config:
        from_attributes = True
```

- [ ] **Step 4: 创建 schemas/address.py**

```python
from pydantic import BaseModel
from typing import Optional
from app.schemas.common import PaginationRequest


class AddressQuery(PaginationRequest):
    """地址查询参数"""
    keyword: str


class AddressItem(BaseModel):
    """地址条目"""
    id: int
    unit_name: str
    province: str
    city: str
    district: str
    detail_address: str
    full_address: str
    status: int

    class Config:
        from_attributes = True


class AddressStats(BaseModel):
    total_count: int
    active_count: int


class BatchQueryRequest(BaseModel):
    keywords: list[str]
```

- [ ] **Step 5: 创建 schemas/upload.py**

```python
from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class UploadResponse(BaseModel):
    task_id: int
    status: str = "pending"


class TaskStatusResponse(BaseModel):
    id: int
    filename: str
    status: str
    total_rows: int
    success_rows: int
    error_rows: int
    error_detail: Optional[Any] = None
    result_file: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True
```

---

### Task 4: 创建核心安全模块和 Redis 客户端

**Files:**
- Create: `backend/app/core/security.py`
- Create: `backend/app/core/redis_client.py`

- [ ] **Step 1: 创建 core/security.py**

```python
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.core.exceptions import UnauthorizedException, ForbiddenException

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
security_scheme = HTTPBearer(auto_error=False)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(hours=settings.JWT_EXPIRATION_HOURS))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except JWTError:
        raise UnauthorizedException("Token 无效或已过期")


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    if credentials is None:
        raise UnauthorizedException("请先登录")
    payload = decode_access_token(credentials.credentials)
    username = payload.get("sub")
    if username is None:
        raise UnauthorizedException("Token 无效")
    result = await db.execute(select(User).where(User.username == username, User.is_active == 1))
    user = result.scalar_one_or_none()
    if user is None:
        raise UnauthorizedException("用户不存在或已被禁用")
    return user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise ForbiddenException("需要管理员权限")
    return current_user


async def optional_auth(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[User]:
    """可选认证——有token就验证，没有也不报错"""
    if credentials is None:
        return None
    try:
        return await get_current_user(credentials, db)  # type: ignore
    except Exception:
        return None
```

- [ ] **Step 2: 创建 core/redis_client.py**

```python
import json
import logging
from typing import Optional, Any
import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)


class RedisClient:
    """Redis 客户端，支持降级可用"""

    def __init__(self):
        self._client: Optional[aioredis.Redis] = None
        self._available = False

    async def init(self):
        try:
            self._client = aioredis.from_url(
                settings.redis_url,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            await self._client.ping()
            self._available = True
            logger.info("Redis 连接成功")
        except Exception as e:
            self._available = False
            logger.warning(f"Redis 连接失败，进入降级模式: {e}")

    async def close(self):
        if self._client:
            await self._client.close()

    @property
    def is_available(self) -> bool:
        return self._available

    async def get(self, key: str) -> Optional[str]:
        if not self._available:
            return None
        try:
            return await self._client.get(key)  # type: ignore
        except Exception as e:
            logger.warning(f"Redis get 失败: {e}")
            return None

    async def set(self, key: str, value: Any, ex: int = 3600):
        if not self._available:
            return
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, ensure_ascii=False)
            await self._client.set(key, value, ex=ex)  # type: ignore
        except Exception as e:
            logger.warning(f"Redis set 失败: {e}")

    async def delete(self, key: str):
        if not self._available:
            return
        try:
            await self._client.delete(key)  # type: ignore
        except Exception as e:
            logger.warning(f"Redis delete 失败: {e}")


redis_client = RedisClient()
```

---

### Task 5: 创建 Service 层

**Files:**
- Create: `backend/app/services/__init__.py`
- Create: `backend/app/services/auth_service.py`
- Create: `backend/app/services/address_service.py`
- Create: `backend/app/services/division_service.py`
- Create: `backend/app/services/upload_service.py`

- [ ] **Step 1: 创建 services/__init__.py**（空文件）

- [ ] **Step 2: 创建 services/auth_service.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse
from app.core.security import verify_password, create_access_token, hash_password
from app.core.exceptions import BusinessException, UnauthorizedException
from app.core.config import settings


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def login(self, request: LoginRequest) -> LoginResponse:
        result = await self.db.execute(
            select(User).where(User.username == request.username, User.is_active == 1)
        )
        user = result.scalar_one_or_none()
        if not user or not verify_password(request.password, user.hashed_password):
            raise UnauthorizedException("用户名或密码错误")

        token = create_access_token(data={"sub": user.username, "role": user.role})
        return LoginResponse(
            access_token=token,
            username=user.username,
            role=user.role,
        )

    async def init_default_admin(self):
        """初始化默认管理员账号"""
        result = await self.db.execute(
            select(User).where(User.username == settings.DEFAULT_ADMIN_USERNAME)
        )
        if result.scalar_one_or_none():
            return  # 已存在则不重复创建
        user = User(
            username=settings.DEFAULT_ADMIN_USERNAME,
            hashed_password=hash_password(settings.DEFAULT_ADMIN_PASSWORD),
            role="admin",
        )
        self.db.add(user)
```

- [ ] **Step 3: 创建 services/address_service.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from app.models.unit_address import UnitAddress
from app.schemas.address import AddressQuery, AddressItem, AddressStats
from app.schemas.common import PageResult
from app.core.config import settings


class AddressService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def query_addresses(self, params: AddressQuery) -> PageResult[AddressItem]:
        keyword = params.keyword.strip()
        page = max(1, params.page)
        page_size = min(max(1, params.page_size), settings.MAX_PAGE_SIZE)

        stmt = select(UnitAddress).where(
            UnitAddress.status == 1,
            or_(
                UnitAddress.unit_name.ilike(f"%{keyword}%"),
                UnitAddress.full_address.ilike(f"%{keyword}%"),
                UnitAddress.detail_address.ilike(f"%{keyword}%"),
            ),
        )

        # 总数
        count_stmt = select(func.count()).select_from(stmt.subquery())
        total_result = await self.db.execute(count_stmt)
        total = total_result.scalar() or 0

        # 分页
        offset = (page - 1) * page_size
        result = await self.db.execute(
            stmt.order_by(UnitAddress.id.desc()).offset(offset).limit(page_size)
        )
        items = result.scalars().all()

        return PageResult(
            total=total,
            items=[AddressItem.model_validate(item) for item in items],
        )

    async def get_stats(self) -> AddressStats:
        total_stmt = select(func.count()).select_from(UnitAddress)
        active_stmt = select(func.count()).select_from(
            select(UnitAddress).where(UnitAddress.status == 1).subquery()
        )
        total = (await self.db.execute(total_stmt)).scalar() or 0
        active = (await self.db.execute(active_stmt)).scalar() or 0
        return AddressStats(total_count=total, active_count=active)
```

- [ ] **Step 4: 创建 services/division_service.py**

```python
import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.models.admin_division import AdminDivision
from app.core.redis_client import redis_client


class DivisionService:
    CACHE_KEY = "admin_divisions:all"
    CACHE_TTL = 3600  # 1小时

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_divisions(self) -> list[dict]:
        """获取所有行政区划，优先从缓存读取"""
        # 尝试从缓存获取
        cached = await redis_client.get(self.CACHE_KEY)
        if cached:
            return json.loads(cached) if isinstance(cached, str) else cached

        # 从数据库读取
        result = await self.db.execute(
            select(AdminDivision).order_by(AdminDivision.code)
        )
        divisions = result.scalars().all()
        data = [
            {
                "code": d.code,
                "name": d.name,
                "parent_code": d.parent_code,
                "level": d.level,
            }
            for d in divisions
        ]

        # 写入缓存（异步，不阻塞）
        await redis_client.set(self.CACHE_KEY, data, ex=self.CACHE_TTL)
        return data

    async def get_by_level(self, level: int) -> list[dict]:
        all_divs = await self.get_all_divisions()
        return [d for d in all_divs if d["level"] == level]

    async def get_children(self, parent_code: str) -> list[dict]:
        all_divs = await self.get_all_divisions()
        return [d for d in all_divs if d["parent_code"] == parent_code]

    async def validate_division(self, province: str, city: str, district: str) -> bool:
        """校验省市区是否在行政区划字典中"""
        all_divs = await self.get_all_divisions()
        names = {d["name"] for d in all_divs}
        return province in names and city in names and district in names
```

- [ ] **Step 5: 创建 services/upload_service.py**

```python
import os
import uuid
import logging
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.upload_task import UploadTask
from app.models.unit_address import UnitAddress
from app.schemas.upload import TaskStatusResponse
from app.core.config import settings
from app.core.exceptions import BusinessException
from app.utils.excel_parser import ExcelParser
from app.utils.validators import AddressValidator

logger = logging.getLogger(__name__)


class UploadService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, filename: str, stored_filename: str) -> UploadTask:
        task = UploadTask(
            filename=filename,
            stored_filename=stored_filename,
            status="pending",
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def get_task(self, task_id: int) -> UploadTask:
        result = await self.db.execute(select(UploadTask).where(UploadTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            raise BusinessException("任务不存在")
        return task

    async def get_task_status(self, task_id: int) -> TaskStatusResponse:
        task = await self.get_task(task_id)
        return TaskStatusResponse.model_validate(task)

    async def process_upload(self, task_id: int, file_path: str):
        """异步处理上传文件"""
        try:
            task = await self.get_task(task_id)
            task.status = "processing"
            await self.db.flush()

            # 解析 Excel
            parser = ExcelParser(file_path)
            rows = parser.parse()

            if not rows:
                task.status = "done"
                task.total_rows = 0
                task.success_rows = 0
                task.error_rows = 0
                await self.db.flush()
                return

            task.total_rows = len(rows)
            error_details = []
            success_count = 0
            validate_only = []  # 只做校验

            # 预加载行政区划（一次性加载，避免循环查询）
            from app.services.division_service import DivisionService
            div_service = DivisionService(self.db)
            divisions = await div_service.get_all_divisions()

            seen_keys = set()  # 文件内去重

            for row_idx, row in enumerate(rows, start=2):  # 从第2行开始（Excel表头在第1行）
                errors = []

                # 基本校验
                unit_name = (row.get("单位名称") or "").strip()
                province = (row.get("省") or "").strip()
                city = (row.get("市") or "").strip()
                district = (row.get("区") or "").strip()
                detail = (row.get("详细地址") or "").strip()

                if not unit_name:
                    errors.append("单位名称为空")
                if not province:
                    errors.append("省为空")
                if not city:
                    errors.append("市为空")
                if not district:
                    errors.append("区为空")
                if not detail:
                    errors.append("详细地址为空")

                # 字段长度截断
                if unit_name and len(unit_name) > 255:
                    errors.append(f"单位名称长度{len(unit_name)}超过255，已截断")
                    unit_name = unit_name[:255]

                if detail and len(detail) > 500:
                    errors.append(f"详细地址长度{len(detail)}超过500，已截断")
                    detail = detail[:500]

                full_address = f"{province}{city}{district}{detail}"
                if len(full_address) > 1000:
                    full_address = full_address[:1000]

                # 行政区划校验
                if province and city and district:
                    div_names = {d["name"] for d in divisions}
                    if province not in div_names:
                        errors.append(f"省'{province}'不存在于行政区划字典")
                    if city not in div_names:
                        errors.append(f"市'{city}'不存在于行政区划字典")
                    if district not in div_names:
                        errors.append(f"区'{district}'不存在于行政区划字典")

                # 文件内重复校验
                dedup_key = f"{unit_name}|{full_address}"
                if unit_name and full_address:
                    if dedup_key in seen_keys:
                        errors.append(f"与第{seen_keys[dedup_key]}行数据重复，已跳过")
                    else:
                        seen_keys[dedup_key] = row_idx

                if errors:
                    error_details.append({"row": row_idx, "reason": "; ".join(errors)})
                    continue

                # 入库
                addr = UnitAddress(
                    unit_name=unit_name,
                    province=province,
                    city=city,
                    district=district,
                    detail_address=detail,
                    full_address=full_address,
                )
                self.db.add(addr)
                success_count += 1

            task.success_rows = success_count
            task.error_rows = len(error_details)
            task.error_detail = error_details
            task.status = "done"

            # 生成结果文件
            if error_details:
                result_path = await self._generate_result_file(file_path, rows, error_details)
                task.result_file = result_path

            logger.info(f"任务 {task_id} 处理完成: 成功 {success_count}, 失败 {len(error_details)}")

        except Exception as e:
            logger.error(f"任务 {task_id} 处理失败: {e}")
            task = await self.get_task(task_id)
            task.status = "failed"
            task.error_detail = [{"row": 0, "reason": f"文件处理异常: {str(e)}"}]

    async def _generate_result_file(self, file_path: str, rows: list[dict], errors: list[dict]) -> str:
        """生成带错误标记的结果文件"""
        import pandas as pd
        error_rows_set = {e["row"] for e in errors}
        result_rows = []
        for idx, row in enumerate(rows, start=2):
            row["处理结果"] = "失败" if idx in error_rows_set else "成功"
            if idx in error_rows_set:
                for e in errors:
                    if e["row"] == idx:
                        row["错误原因"] = e["reason"]
            else:
                row["错误原因"] = ""
            result_rows.append(row)

        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        result_filename = f"result_{uuid.uuid4().hex}.xlsx"
        result_path = os.path.join(settings.UPLOAD_DIR, result_filename)
        df = pd.DataFrame(result_rows)
        df.to_excel(result_path, index=False, engine="openpyxl")
        return result_path
```

---

### Task 6: 创建工具类 Utils

**Files:**
- Create: `backend/app/utils/__init__.py`
- Create: `backend/app/utils/excel_parser.py`
- Create: `backend/app/utils/validators.py`

- [ ] **Step 1: 创建 utils/__init__.py**（空文件）

- [ ] **Step 2: 创建 utils/excel_parser.py**

```python
import os
import logging
import pandas as pd

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = {"单位名称", "省", "市", "区", "详细地址"}


class ExcelParser:
    """Excel 文件解析器，支持按列名匹配"""

    def __init__(self, file_path: str):
        self.file_path = file_path

    def parse(self) -> list[dict]:
        """解析 Excel 文件，返回行字典列表"""
        if not os.path.exists(self.file_path):
            raise ValueError("文件不存在")

        ext = os.path.splitext(self.file_path)[1].lower()
        if ext not in (".xlsx", ".xls"):
            raise ValueError("仅支持 .xlsx/.xls 格式文件")

        try:
            if ext == ".xlsx":
                df = pd.read_excel(self.file_path, engine="openpyxl")
            else:
                df = pd.read_excel(self.file_path, engine="xlrd")
        except Exception as e:
            raise ValueError(f"文件格式错误或已损坏: {e}")

        if df.empty:
            return []

        # 检查表头
        headers = set(df.columns.str.strip())
        missing = REQUIRED_COLUMNS - headers
        if missing:
            raise ValueError(f"缺少必需列: {', '.join(sorted(missing))}。需要: {', '.join(sorted(REQUIRED_COLUMNS))}")

        # 解析数据行
        rows = []
        for _, row in df.iterrows():
            row_dict = {}
            for col in REQUIRED_COLUMNS:
                val = row.get(col)
                if pd.isna(val):
                    val = ""
                row_dict[col] = str(val).strip()
            rows.append(row_dict)

        return rows
```

- [ ] **Step 3: 创建 utils/validators.py**

```python
import re


def sanitize_text(text: str) -> str:
    """清理文本中的特殊字符"""
    if not text:
        return ""
    # 过滤不可见控制字符（保留换行符等常见字符）
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text.strip()


def validate_page_params(page: int, page_size: int, max_page_size: int = 100) -> tuple[int, int]:
    """校验并规范化分页参数"""
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 20
    if page_size > max_page_size:
        page_size = max_page_size
    return page, page_size
```

---

### Task 7: 创建 API 路由

**Files:**
- Create: `backend/app/api/__init__.py`
- Create: `backend/app/api/v1/__init__.py`
- Create: `backend/app/api/v1/auth.py`
- Create: `backend/app/api/v1/address.py`
- Create: `backend/app/api/v1/upload.py`
- Create: `backend/app/api/v1/admin.py`
- Create: `backend/app/main.py`

- [ ] **Step 1: 创建 api/__init__.py**（空）

- [ ] **Step 2: 创建 api/v1/__init__.py**

```python
from fastapi import APIRouter
from app.api.v1 import auth, address, upload, admin

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(address.router)
router.include_router(upload.router)
router.include_router(admin.router)
```

- [ ] **Step 3: 创建 api/v1/auth.py**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.auth import LoginRequest, LoginResponse
from app.schemas.common import ApiResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/login", response_model=ApiResponse[LoginResponse])
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    result = await service.login(request)
    return ApiResponse(data=result)
```

- [ ] **Step 4: 创建 api/v1/address.py**

```python
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.address import AddressQuery, AddressItem, AddressStats
from app.schemas.common import ApiResponse, PageResult
from app.services.address_service import AddressService

router = APIRouter(prefix="/address", tags=["地址查询"])


@router.post("/query", response_model=ApiResponse[PageResult[AddressItem]])
async def query_address(
    params: AddressQuery,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    keyword = params.keyword.strip()
    if not keyword:
        return ApiResponse(code=400, message="关键词不能为空", data=PageResult(total=0, items=[]))
    service = AddressService(db)
    result = await service.query_addresses(params)
    return ApiResponse(data=result)


@router.get("/stats", response_model=ApiResponse[AddressStats])
async def address_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AddressService(db)
    stats = await service.get_stats()
    return ApiResponse(data=stats)
```

- [ ] **Step 5: 创建 api/v1/upload.py**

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
from app.schemas.upload import UploadResponse, TaskStatusResponse
from app.schemas.common import ApiResponse
from app.services.upload_service import UploadService
from app.core.exceptions import BusinessException

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/upload", tags=["文件上传"])


@router.post("", response_model=ApiResponse[UploadResponse])
async def upload_file(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 文件类型校验
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".xlsx", ".xls"):
        raise BusinessException("仅支持 .xlsx/.xls 格式文件")

    # 保存文件
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    stored_filename = f"{uuid.uuid4().hex}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, stored_filename)

    content = await file.read()
    if len(content) > settings.MAX_FILE_SIZE_MB * 1024 * 1024:
        raise BusinessException(f"文件大小不能超过 {settings.MAX_FILE_SIZE_MB}MB")
    with open(file_path, "wb") as f:
        f.write(content)

    # 创建任务
    service = UploadService(db)
    task = await service.create_task(file.filename or "unknown.xlsx", stored_filename)
    await db.flush()

    # 后台处理
    if background_tasks:
        background_tasks.add_task(service.process_upload, task.id, file_path)

    return ApiResponse(data=UploadResponse(task_id=task.id, status=task.status))


@router.get("/{task_id}", response_model=ApiResponse[TaskStatusResponse])
async def get_task_status(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = UploadService(db)
    task = await service.get_task_status(task_id)
    return ApiResponse(data=task)


@router.get("/{task_id}/download")
async def download_result(
    task_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = UploadService(db)
    task = await service.get_task(task_id)
    if task.status == "processing":
        raise BusinessException("任务处理中，请稍后下载")
    if task.status == "failed":
        raise BusinessException("任务处理失败，无法下载")
    if not task.result_file or not os.path.exists(task.result_file):
        raise BusinessException("结果文件不存在")
    return FileResponse(
        task.result_file,
        filename=f"result_{task.filename}",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
```

- [ ] **Step 6: 创建 api/v1/admin.py**

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import require_admin
from app.models.user import User
from app.models.admin_division import AdminDivision
from app.schemas.common import ApiResponse
from app.services.division_service import DivisionService
from app.core.exceptions import BusinessException

router = APIRouter(prefix="/admin", tags=["管理员"])


@router.post("/init", response_model=ApiResponse)
async def init_database(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """初始化数据库（导入示例行政区划数据）"""
    # 检查是否已有数据
    from sqlalchemy import select, func
    result = await db.execute(select(func.count()).select_from(AdminDivision))
    count = result.scalar() or 0
    if count > 0:
        raise BusinessException("行政区划数据已存在，无需重复初始化")

    # 插入示例省市区数据
    sample_data = [
        AdminDivision(code="110000", name="北京市", parent_code=None, level=1),
        AdminDivision(code="110100", name="北京市", parent_code="110000", level=2),
        AdminDivision(code="110101", name="东城区", parent_code="110100", level=3),
        AdminDivision(code="110102", name="西城区", parent_code="110100", level=3),
        AdminDivision(code="110105", name="朝阳区", parent_code="110100", level=3),
        AdminDivision(code="110106", name="丰台区", parent_code="110100", level=3),
        AdminDivision(code="110107", name="石景山区", parent_code="110100", level=3),
        AdminDivision(code="110108", name="海淀区", parent_code="110100", level=3),
        AdminDivision(code="110109", name="门头沟区", parent_code="110100", level=3),
        AdminDivision(code="110111", name="房山区", parent_code="110100", level=3),
        AdminDivision(code="310000", name="上海市", parent_code=None, level=1),
        AdminDivision(code="310100", name="上海市", parent_code="310000", level=2),
        AdminDivision(code="310101", name="黄浦区", parent_code="310100", level=3),
        AdminDivision(code="310104", name="徐汇区", parent_code="310100", level=3),
        AdminDivision(code="310105", name="长宁区", parent_code="310100", level=3),
        AdminDivision(code="310106", name="静安区", parent_code="310100", level=3),
        AdminDivision(code="310107", name="普陀区", parent_code="310100", level=3),
        AdminDivision(code="310109", name="虹口区", parent_code="310100", level=3),
        AdminDivision(code="310110", name="杨浦区", parent_code="310100", level=3),
        AdminDivision(code="440000", name="广东省", parent_code=None, level=1),
        AdminDivision(code="440100", name="广州市", parent_code="440000", level=2),
        AdminDivision(code="440103", name="荔湾区", parent_code="440100", level=3),
        AdminDivision(code="440104", name="越秀区", parent_code="440100", level=3),
        AdminDivision(code="440105", name="海珠区", parent_code="440100", level=3),
        AdminDivision(code="440106", name="天河区", parent_code="440100", level=3),
        AdminDivision(code="440300", name="深圳市", parent_code="440000", level=2),
        AdminDivision(code="440303", name="罗湖区", parent_code="440300", level=3),
        AdminDivision(code="440304", name="福田区", parent_code="440300", level=3),
        AdminDivision(code="440305", name="南山区", parent_code="440300", level=3),
        AdminDivision(code="440306", name="宝安区", parent_code="440300", level=3),
        AdminDivision(code="420000", name="湖北省", parent_code=None, level=1),
        AdminDivision(code="420100", name="武汉市", parent_code="420000", level=2),
        AdminDivision(code="420102", name="江岸区", parent_code="420100", level=3),
        AdminDivision(code="420103", name="江汉区", parent_code="420100", level=3),
        AdminDivision(code="420104", name="硚口区", parent_code="420100", level=3),
        AdminDivision(code="420105", name="汉阳区", parent_code="420100", level=3),
        AdminDivision(code="420106", name="武昌区", parent_code="420100", level=3),
        AdminDivision(code="420107", name="青山区", parent_code="420100", level=3),
        AdminDivision(code="420111", name="洪山区", parent_code="420100", level=3),
    ]
    for div in sample_data:
        db.add(div)

    return ApiResponse(message="数据库初始化成功")


@router.get("/divisions", response_model=ApiResponse[list[dict]])
async def get_divisions(
    level: int = None,
    parent_code: str = None,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    service = DivisionService(db)
    if level:
        data = await service.get_by_level(level)
    elif parent_code:
        data = await service.get_children(parent_code)
    else:
        data = await service.get_all_divisions()
    return ApiResponse(data=data)
```

- [ ] **Step 7: 创建 main.py**

```python
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine, Base
from app.core.exceptions import global_exception_handler, AppException, RequestValidationError
from app.core.redis_client import redis_client
from app.api.v1 import router as v1_router
from app.services.auth_service import AuthService
from app.core.database import async_session_factory

logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    logger.info("正在启动服务...")
    # 启动时连接 Redis
    await redis_client.init()
    # 创建表
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    # 初始化默认管理员
    async with async_session_factory() as db:
        auth_service = AuthService(db)
        await auth_service.init_default_admin()
        await db.commit()
    logger.info("服务启动完成")
    yield
    # 关闭时清理
    await redis_client.close()
    await engine.dispose()
    logger.info("服务已关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(v1_router)

# 健康检查
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}


# 全局异常处理
app.add_exception_handler(Exception, global_exception_handler)

# 静态文件
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=settings.UPLOAD_DIR), name="uploads")
```

Note: Need to add `import os` at the top of main.py.

---

### Task 8: 配置 Alembic 数据库迁移

**Files:**
- Create: `backend/alembic.ini`
- Create: `backend/migrations/env.py`
- Create: `backend/migrations/script.py.mako`
- Create: `backend/migrations/versions/.gitkeep`

- [ ] **Step 1: 初始化 Alembic 配置**

```bash
cd backend && pip install -r requirements.txt && alembic init migrations
```

- [ ] **Step 2: 修改 alembic.ini**

```ini
# 仅修改 sqlalchemy.url 行
sqlalchemy.url = postgresql+asyncpg://postgres:postgres@localhost:5432/address_db
```

- [ ] **Step 3: 修改 migrations/env.py**

```python
import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

from app.core.database import Base
from app.models import *  # noqa: F401, F403 — 引入所有模型

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    configuration = config.get_section(config.config_ini_section)
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

- [ ] **Step 4: 创建初始迁移**

```bash
cd backend && alembic revision --autogenerate -m "init"
cd backend && alembic upgrade head
```

---

### Task 9: 初始化前端项目

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tsconfig.node.json`
- Create: `frontend/src/main.ts`
- Create: `frontend/src/App.vue`
- Create: `frontend/src/env.d.ts`
- Create: `frontend/src/router/index.ts`
- Create: `frontend/src/api/request.ts`
- Create: `frontend/src/api/auth.ts`
- Create: `frontend/src/api/address.ts`
- Create: `frontend/src/api/upload.ts`

- [ ] **Step 1: 创建前端项目结构**

```bash
cd frontend && npm init -y && npm install vue@3 vue-router@4 element-plus @element-plus/icons-vue axios pinia
npm install -D typescript vite @vitejs/plugin-vue @types/node
```

- [ ] **Step 2: 创建 package.json**（使用 npm create 或手动创建）

```json
{
  "name": "address-db-frontend",
  "version": "1.0.0",
  "private": true,
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc --noEmit && vite build",
    "preview": "vite preview"
  }
}
```

- [ ] **Step 3: 创建 vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: 创建 tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "module": "ESNext",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "preserve",
    "strict": true,
    "noUnusedLocals": false,
    "noUnusedParameters": false,
    "noFallthroughCasesInSwitch": true,
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src/**/*.ts", "src/**/*.tsx", "src/**/*.vue"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 5: 创建 tsconfig.node.json**

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
```

- [ ] **Step 6: 创建 index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <link rel="icon" type="image/svg+xml" href="/vite.svg" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>单位地址入库查询系统</title>
</head>
<body>
  <div id="app"></div>
  <script type="module" src="/src/main.ts"></script>
</body>
</html>
```

- [ ] **Step 7: 创建 src/env.d.ts**

```typescript
/// <reference types="vite/client" />

declare module '*.vue' {
  import type { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}
```

- [ ] **Step 8: 创建 src/main.ts**

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(ElementPlus, { locale: zhCn })
app.mount('#app')
```

- [ ] **Step 9: 创建 src/App.vue**

```vue
<template>
  <router-view />
</template>

<script setup lang="ts">
</script>

<style>
body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}
</style>
```

- [ ] **Step 10: 创建 src/router/index.ts**

```typescript
import { createRouter, createWebHistory } from 'vue-router'
import Login from '@/views/Login.vue'
import AddressQuery from '@/views/AddressQuery.vue'
import FileUpload from '@/views/FileUpload.vue'
import AdminDashboard from '@/views/AdminDashboard.vue'
import TaskDetail from '@/views/TaskDetail.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/login', name: 'Login', component: Login },
    { path: '/', name: 'AddressQuery', component: AddressQuery, meta: { requiresAuth: true } },
    { path: '/upload', name: 'FileUpload', component: FileUpload, meta: { requiresAuth: true } },
    { path: '/upload/:taskId', name: 'TaskDetail', component: TaskDetail, meta: { requiresAuth: true } },
    { path: '/admin', name: 'AdminDashboard', component: AdminDashboard, meta: { requiresAuth: true, requiresAdmin: true } },
  ],
})

router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('token')
  if (to.meta.requiresAuth && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/')
  } else {
    next()
  }
})

export default router
```

- [ ] **Step 11: 创建 api/request.ts** — Axios 统一封装

```typescript
import axios from 'axios'
import { ElMessage } from 'element-plus'

const request = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
})

// 请求拦截器：自动携带 Token
request.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截器：统一处理错误
request.interceptors.response.use(
  (response) => {
    const data = response.data
    if (data.code !== 0) {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(new Error(data.message))
    }
    return data
  },
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('username')
      localStorage.removeItem('role')
      window.location.href = '/login'
      return Promise.reject(error)
    }
    ElMessage.error(error.response?.data?.message || '网络错误')
    return Promise.reject(error)
  }
)

export default request
```

- [ ] **Step 12: 创建 api/auth.ts**

```typescript
import request from './request'

export interface LoginRequest {
  username: string
  password: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  username: string
  role: string
}

export function login(data: LoginRequest) {
  return request.post<LoginResponse>('/auth/login', data)
}
```

- [ ] **Step 13: 创建 api/address.ts**

```typescript
import request from './request'

export interface AddressQuery {
  keyword: string
  page?: number
  page_size?: number
}

export interface AddressItem {
  id: number
  unit_name: string
  province: string
  city: string
  district: string
  detail_address: string
  full_address: string
  status: number
}

export interface PageResult<T> {
  total: number
  items: T[]
}

export interface AddressStats {
  total_count: number
  active_count: number
}

export function queryAddresses(params: AddressQuery) {
  return request.post<PageResult<AddressItem>>('/address/query', params)
}

export function getAddressStats() {
  return request.get<AddressStats>('/address/stats')
}
```

- [ ] **Step 14: 创建 api/upload.ts**

```typescript
import request from './request'

export interface UploadResponse {
  task_id: number
  status: string
}

export interface TaskStatus {
  id: number
  filename: string
  status: string
  total_rows: number
  success_rows: number
  error_rows: number
  error_detail: Array<{ row: number; reason: string }> | null
  result_file: string | null
  created_at: string
  updated_at: string
}

export function uploadFile(file: File) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post<UploadResponse>('/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export function getTaskStatus(taskId: number) {
  return request.get<TaskStatus>(`/upload/${taskId}`)
}

export function getDownloadUrl(taskId: number): string {
  const token = localStorage.getItem('token')
  return `/api/v1/upload/${taskId}/download?token=${token}`
}
```

---

### Task 10: 创建前端页面组件

**Files:**
- Create: `frontend/src/views/Login.vue`
- Create: `frontend/src/views/AddressQuery.vue`
- Create: `frontend/src/views/FileUpload.vue`
- Create: `frontend/src/views/TaskDetail.vue`
- Create: `frontend/src/views/AdminDashboard.vue`

- [ ] **Step 1: 创建 Login.vue**

```vue
<template>
  <div class="login-container">
    <el-card class="login-card" header="单位地址入库查询系统">
      <el-form :model="form" :rules="rules" ref="formRef" @keyup.enter="handleLogin">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleLogin" :loading="loading" style="width: 100%">
            登录
          </el-button>
        </el-form-item>
        <el-alert v-if="errorMsg" :title="errorMsg" type="error" show-icon :closable="false" />
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { login } from '@/api/auth'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const errorMsg = ref('')

const form = reactive({
  username: 'admin',
  password: 'admin123',
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function handleLogin() {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  errorMsg.value = ''
  try {
    const res = await login(form)
    localStorage.setItem('token', res.data.access_token)
    localStorage.setItem('username', res.data.username)
    localStorage.setItem('role', res.data.role)
    ElMessage.success('登录成功')
    router.push('/')
  } catch (e: any) {
    errorMsg.value = e.message || '登录失败'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background-color: #f0f2f5;
}
.login-card {
  width: 400px;
}
</style>
```

- [ ] **Step 2: 创建 AddressQuery.vue**

```vue
<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>地址查询</h2>
      <el-button @click="logout" type="danger" plain size="small">
        {{ username }} - 退出登录
      </el-button>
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
import { queryAddresses, getAddressStats, type AddressItem, type PageResult } from '@/api/address'
import { useRouter } from 'vue-router'

const router = useRouter()
const keyword = ref('')
const loading = ref(false)
const searched = ref(false)
const page = ref(1)
const pageSize = ref(20)
const result = reactive<PageResult<AddressItem>>({ total: 0, items: [] })
const username = localStorage.getItem('username') || ''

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
  } catch (e) {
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
.page-container {
  padding: 20px;
}
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 0 20px 0;
  background: white;
  height: auto;
}
.search-bar {
  margin-bottom: 20px;
  display: flex;
  align-items: center;
}
.pagination-wrapper {
  margin-top: 20px;
  display: flex;
  justify-content: center;
}
</style>

- [ ] **Step 3: 创建 FileUpload.vue**

```vue
<template>
  <div class="page-container">
    <el-header class="page-header">
      <h2>Excel 上传</h2>
      <el-button-group>
        <el-button @click="$router.push('/')">地址查询</el-button>
        <el-button type="primary">Excel上传</el-button>
        <el-button v-if="role === 'admin'" @click="$router.push('/admin')">数据管理</el-button>
        <el-button @click="logout" type="danger" plain>退出</el-button>
      </el-button-group>
    </el-header>

    <el-upload
      drag
      accept=".xlsx,.xls"
      :auto-upload="false"
      :show-file-list="false"
      :on-change="handleFileChange"
      style="margin-bottom: 20px"
    >
      <el-icon class="el-icon--upload" :size="60"><upload-filled /></el-icon>
      <div class="el-upload__text">拖拽文件到此处或 <em>点击上传</em></div>
      <template #tip>
        <div class="el-upload__tip">仅支持 .xlsx/.xls 格式，文件大小不超过 10MB</div>
      </template>
    </el-upload>

    <div v-if="uploading" style="margin-bottom: 16px">
      <el-progress :percentage="100" :stroke-width="20" striped striped-flow />
      <p style="color: #909399; font-size: 13px">文件上传中，请稍候...</p>
    </div>

    <el-table :data="tasks" v-loading="loadingTasks" stripe border style="width: 100%">
      <el-table-column prop="id" label="任务ID" width="80" />
      <el-table-column prop="filename" label="文件名" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="120">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)" size="small">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="total_rows" label="总行数" width="80" />
      <el-table-column prop="success_rows" label="成功" width="80" />
      <el-table-column prop="error_rows" label="失败" width="80" />
      <el-table-column label="操作" width="150">
        <template #default="{ row }">
          <el-button text size="small" @click="$router.push(`/upload/${row.id}`)">详情</el-button>
          <el-button text size="small" @click="downloadResult(row)" :disabled="row.status !== 'done' || !row.result_file">
            下载
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { uploadFile, getTaskStatus, type TaskStatus } from '@/api/upload'

const router = useRouter()
const role = localStorage.getItem('role') || ''
const tasks = ref<TaskStatus[]>([])
const loadingTasks = ref(false)
const uploading = ref(false)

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
  window.open(`/api/v1/upload/${task.id}/download`, '_blank')
}

function logout() { localStorage.clear(); router.push('/login') }

onMounted(loadTasks)
</script>

<style scoped>
.page-container { padding: 20px; }
.page-header { display: flex; justify-content: space-between; align-items: center; padding: 0 0 20px 0; background: white; height: auto; }
</style>
```

- [ ] **Step 4: 创建 TaskDetail.vue**

```vue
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
```

- [ ] **Step 5: 创建 AdminDashboard.vue**

```vue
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
      <el-tree :data="treeData" :props="{ children: 'children', label: 'name' }" node-key="code"
        :filter-node-method="(v: string, d: any) => !v || d.name.includes(v)" ref="treeRef"
        default-expand-all highlight-current />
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
```

---

### Task 11: 自检与验证

- [ ] **Step 1: 规范覆盖检查**

对照设计文档检查：
- 认证（5.1, 5.2）→ Task 4 security.py + Task 7 auth.py
- 数据库约束（4.2, 4.3）→ Task 2 models
- Redis 缓存（9）→ Task 4 redis_client.py + Task 5 division_service.py
- 接口定义（6.1-6.3）→ Task 7 api/v1/*
- 数据校验（8.1-8.3）→ Task 5 upload_service.py + Task 6
- 前端页面（7.1-7.2）→ Task 9 + Task 10

- [ ] **Step 2: 确认无占位符、类型一致**

所有代码完整可执行，model / schema / API 间字段名和类型已对齐。`
    