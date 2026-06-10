import os
import uuid
import logging
from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.config import settings
from app.core.security import require_admin, require_admin_for_download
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
    current_user: User = Depends(require_admin),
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
    current_user: User = Depends(require_admin),
):
    service = UploadService(db)
    task = await service.get_task_status(task_id)
    return ApiResponse(data=task)


@router.get("/{task_id}/download")
async def download_result(
    task_id: int,
    token: str = Query(None, description="用于浏览器下载的 token（可选，也可用 Authorization header）"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin_for_download),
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
