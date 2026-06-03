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


class BatchQueryResult(BaseModel):
    """单个关键词的批量查询结果"""
    keyword: str
    items: list[AddressItem]
    total: int
