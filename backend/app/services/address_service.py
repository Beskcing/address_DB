from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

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
