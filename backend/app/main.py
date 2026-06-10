import os
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.core.database import engine, Base
from app.core.exceptions import global_exception_handler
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

# 确保上传目录存在
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

# 挂载前端静态文件（生产模式-构建后的文件）
frontend_dist = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "dist")
if os.path.exists(frontend_dist):
    from fastapi.responses import FileResponse
    app.mount("/assets", StaticFiles(directory=os.path.join(frontend_dist, "assets")), name="frontend_assets")
    @app.middleware("http")
    async def serve_frontend_spa(request, call_next):
        response = await call_next(request)
        if response.status_code == 404 and not request.url.path.startswith("/api"):
            index_path = os.path.join(frontend_dist, "index.html")
            if os.path.exists(index_path):
                return FileResponse(index_path)
        return response
