from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.address import AddressQuery, AddressItem, AddressStats, BatchQueryRequest, BatchQueryResult
from app.schemas.common import ApiResponse, PageResult
from app.services.address_service import AddressService

router = APIRouter(prefix="/address", tags=["地址查询"])


@router.post("/query", response_model=ApiResponse[PageResult[AddressItem]])
async def query_address(
    params: AddressQuery,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """登录用户查询（支持分页、关键词）"""
    service = AddressService(db)
    result = await service.query_addresses(params)
    return ApiResponse(data=result)


@router.get("/public", response_model=ApiResponse[list[AddressItem]])
async def query_public(
    keyword: str = Query("", description="搜索关键词（可选，不传则返回随机100条）"),
    db: AsyncSession = Depends(get_db),
):
    """公开查询：无需登录，返回随机最多100条，支持单关键词搜索"""
    service = AddressService(db)
    items = await service.query_public(keyword)
    return ApiResponse(data=items)


@router.get("/stats", response_model=ApiResponse[AddressStats])
async def address_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AddressService(db)
    stats = await service.get_stats()
    return ApiResponse(data=stats)


@router.post("/batch-query", response_model=ApiResponse[list[BatchQueryResult]])
async def batch_query(
    request: BatchQueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """批量查询：一次传入多个关键词，各自返回匹配结果（需登录）"""
    service = AddressService(db)
    results = await service.batch_query(request)
    return ApiResponse(data=results)
