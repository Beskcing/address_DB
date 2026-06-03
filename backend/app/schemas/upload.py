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
