from fastapi import APIRouter, Depends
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
