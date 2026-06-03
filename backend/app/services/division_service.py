import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.admin_division import AdminDivision
from app.core.redis_client import redis_client


class DivisionService:
    CACHE_KEY = "admin_divisions:all"
    CACHE_TTL = 3600  # 1小时

    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_all_divisions(self) -> list[dict]:
        """获取所有行政区划，优先从缓存读取"""
        # 尝试从缓存获取
        cached = await redis_client.get(self.CACHE_KEY)
        if cached:
            return json.loads(cached) if isinstance(cached, str) else cached

        # 从数据库读取
        result = await self.db.execute(
            select(AdminDivision).order_by(AdminDivision.code)
        )
        divisions = result.scalars().all()
        data = [
            {
                "code": d.code,
                "name": d.name,
                "parent_code": d.parent_code,
                "level": d.level,
            }
            for d in divisions
        ]

        # 写入缓存（异步，不阻塞）
        await redis_client.set(self.CACHE_KEY, data, ex=self.CACHE_TTL)
        return data

    async def get_by_level(self, level: int) -> list[dict]:
        all_divs = await self.get_all_divisions()
        return [d for d in all_divs if d["level"] == level]

    async def get_children(self, parent_code: str) -> list[dict]:
        all_divs = await self.get_all_divisions()
        return [d for d in all_divs if d["parent_code"] == parent_code]

    async def validate_division(self, province: str, city: str, district: str) -> bool:
        """校验省市区是否在行政区划字典中"""
        all_divs = await self.get_all_divisions()
        names = {d["name"] for d in all_divs}
        return province in names and city in names and district in names
