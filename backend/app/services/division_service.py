import json
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.admin_division import AdminDivision
from app.core.redis_client import redis_client

logger = logging.getLogger(__name__)


class DivisionService:
    CACHE_KEY = "admin_divisions:all"
    CACHE_TTL = 3600  # 1小时

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _clear_cache(self):
        """清除行政区划缓存"""
        await redis_client.delete(self.CACHE_KEY)

    async def _generate_code(self, parent_code: str | None, level: int) -> str:
        """自动生成行政区划编码"""
        if level == 1:
            # 省: XX0000，XX = 最大序号+1
            result = await self.db.execute(
                select(func.max(AdminDivision.code)).where(AdminDivision.level == 1)
            )
            max_code = result.scalar()
            if max_code:
                seq = int(max_code[:2]) + 1
            else:
                seq = 11  # 从 11 开始（11=北京）
            return f"{seq:02d}0000"
        elif level == 2:
            # 市: XXXX00，前2位继承省，后2位为省内最大序号+1
            result = await self.db.execute(
                select(func.max(AdminDivision.code))
                .where(AdminDivision.parent_code == parent_code)
                .where(AdminDivision.level == 2)
            )
            max_code = result.scalar()
            prefix = parent_code[:2]
            if max_code:
                seq = int(max_code[2:4]) + 1
            else:
                seq = 1
            return f"{prefix}{seq:02d}00"
        elif level == 3:
            # 区: XXXXXX，前4位继承市，后2位为市内最大序号+1
            result = await self.db.execute(
                select(func.max(AdminDivision.code))
                .where(AdminDivision.parent_code == parent_code)
                .where(AdminDivision.level == 3)
            )
            max_code = result.scalar()
            prefix = parent_code[:4]
            if max_code:
                seq = int(max_code[4:6]) + 1
            else:
                seq = 1
            return f"{prefix}{seq:02d}"
        return ""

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

    async def add_division(self, name: str, parent_code: str | None) -> AdminDivision:
        """新增行政区划，自动生成编码"""
        all_divs = await self.get_all_divisions()
        names = {d["name"] for d in all_divs}
        if name in names:
            raise ValueError(f"行政区划'{name}'已存在")

        # 确定级别
        if parent_code is None:
            level = 1
        else:
            parent = next((d for d in all_divs if d["code"] == parent_code), None)
            if not parent:
                # 按编码长度推断
                if len(parent_code) == 2:
                    parent_code = f"{parent_code}0000"
                level = 2 if parent_code.endswith("00") and parent_code[2:4] != "00" else 3
            else:
                level = parent["level"] + 1

        code = await self._generate_code(parent_code, level)
        div = AdminDivision(code=code, name=name, parent_code=parent_code, level=level)
        self.db.add(div)
        await self.db.flush()
        await self._clear_cache()
        return div

    async def update_division(self, code: str, name: str) -> AdminDivision | None:
        """更新行政区划名称"""
        result = await self.db.execute(
            select(AdminDivision).where(AdminDivision.code == code)
        )
        div = result.scalar_one_or_none()
        if not div:
            return None
        div.name = name
        await self.db.flush()
        await self._clear_cache()
        return div

    async def delete_division(self, code: str) -> bool:
        """删除行政区划（无子级时）"""
        # 检查是否有子级
        children = await self.get_children(code)
        if children:
            raise ValueError(f"存在子级行政区划，无法删除")
        result = await self.db.execute(
            select(AdminDivision).where(AdminDivision.code == code)
        )
        div = result.scalar_one_or_none()
        if not div:
            return False
        await self.db.delete(div)
        await self.db.flush()
        await self._clear_cache()
        return True

    async def auto_add_missing_divisions(self, rows: list[dict]) -> list[dict]:
        """上传时自动补齐缺失的行政区划，返回更新后的全量数据"""
        all_divs = await self.get_all_divisions()
        division_names = {d["name"] for d in all_divs}
        name_to_div = {d["name"]: d for d in all_divs}

        added = []

        for row in rows:
            province = (row.get("省") or "").strip()
            city = (row.get("市") or "").strip()
            district = (row.get("区") or "").strip()

            # 检查省
            if province and province not in division_names:
                try:
                    div = await self.add_division(province, None)
                    division_names.add(province)
                    name_to_div[province] = {"code": div.code, "name": div.name, "parent_code": div.parent_code, "level": div.level}
                    added.append(province)
                except ValueError:
                    pass

            # 检查市（需要省的编码）
            if city and city not in division_names and province:
                parent_info = name_to_div.get(province)
                if parent_info:
                    try:
                        div = await self.add_division(city, parent_info["code"])
                        division_names.add(city)
                        name_to_div[city] = {"code": div.code, "name": div.name, "parent_code": div.parent_code, "level": div.level}
                        added.append(city)
                    except ValueError:
                        pass

            # 检查区（需要市的编码）
            if district and district not in division_names and city:
                parent_info = name_to_div.get(city)
                if parent_info:
                    try:
                        div = await self.add_division(district, parent_info["code"])
                        division_names.add(district)
                        name_to_div[district] = {"code": div.code, "name": div.name, "parent_code": div.parent_code, "level": div.level}
                        added.append(district)
                    except ValueError:
                        pass

        if added:
            logger.info(f"自动补齐行政区划: {', '.join(added)}")

        # 返回更新后的全量数据
        return await self.get_all_divisions()
