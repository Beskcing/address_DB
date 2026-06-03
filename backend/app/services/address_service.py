from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.models.unit_address import UnitAddress
from app.schemas.address import AddressQuery, AddressItem, AddressStats, BatchQueryRequest, BatchQueryResult
from app.schemas.common import PageResult
from app.core.config import settings


class AddressService:
    PUBLIC_MAX_SIZE = 100

    def __init__(self, db: AsyncSession):
        self.db = db

    async def query_addresses(self, params: AddressQuery) -> PageResult[AddressItem]:
        keyword = params.keyword.strip()
        page = max(1, params.page)
        page_size = min(max(1, params.page_size), settings.MAX_PAGE_SIZE)

        conditions = [UnitAddress.status == 1]
        if keyword:
            conditions.append(
                or_(
                    UnitAddress.unit_name.ilike(f"%{keyword}%"),
                    UnitAddress.full_address.ilike(f"%{keyword}%"),
                    UnitAddress.detail_address.ilike(f"%{keyword}%"),
                )
            )

        stmt = select(UnitAddress).where(*conditions)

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

    async def query_public(self, keyword: str) -> list[AddressItem]:
        """公开查询：返回随机最多100条，支持单关键词搜索"""
        keyword = keyword.strip()
        conditions = [UnitAddress.status == 1]
        if keyword:
            conditions.append(
                or_(
                    UnitAddress.unit_name.ilike(f"%{keyword}%"),
                    UnitAddress.full_address.ilike(f"%{keyword}%"),
                    UnitAddress.detail_address.ilike(f"%{keyword}%"),
                )
            )

        stmt = (
            select(UnitAddress)
            .where(*conditions)
            .order_by(func.random())
            .limit(self.PUBLIC_MAX_SIZE)
        )
        result = await self.db.execute(stmt)
        items = result.scalars().all()
        return [AddressItem.model_validate(item) for item in items]

    async def batch_query(self, request: BatchQueryRequest) -> list[BatchQueryResult]:
        """批量查询：每个关键词独立搜索，各返回最多20条"""
        results: list[BatchQueryResult] = []
        for keyword in request.keywords:
            kw = keyword.strip()
            if not kw:
                results.append(BatchQueryResult(keyword=kw, items=[], total=0))
                continue

            conditions = [
                UnitAddress.status == 1,
                or_(
                    UnitAddress.unit_name.ilike(f"%{kw}%"),
                    UnitAddress.full_address.ilike(f"%{kw}%"),
                    UnitAddress.detail_address.ilike(f"%{kw}%"),
                ),
            ]

            # 总数
            count_stmt = select(func.count()).select_from(
                select(UnitAddress).where(*conditions).subquery()
            )
            total = (await self.db.execute(count_stmt)).scalar() or 0

            # 取前20条
            stmt = (
                select(UnitAddress)
                .where(*conditions)
                .order_by(UnitAddress.id.desc())
                .limit(20)
            )
            rows = (await self.db.execute(stmt)).scalars().all()

            results.append(
                BatchQueryResult(
                    keyword=kw,
                    items=[AddressItem.model_validate(r) for r in rows],
                    total=total,
                )
            )

        return results

    async def get_stats(self) -> AddressStats:
        total_stmt = select(func.count()).select_from(UnitAddress)
        active_stmt = select(func.count()).select_from(
            select(UnitAddress).where(UnitAddress.status == 1).subquery()
        )
        total = (await self.db.execute(total_stmt)).scalar() or 0
        active = (await self.db.execute(active_stmt)).scalar() or 0
        return AddressStats(total_count=total, active_count=active)
