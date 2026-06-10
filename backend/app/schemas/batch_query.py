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
