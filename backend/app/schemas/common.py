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
