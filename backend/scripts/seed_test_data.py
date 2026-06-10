"""
Generate 100 test unit address records directly into the database.
Run from the backend directory: python scripts/seed_test_data.py
"""
import asyncio
import sys
import os

# 确保能找到 app 模块
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.models.unit_address import UnitAddress
from app.core.config import settings

# 测试数据模板
PROVINCES = ["北京市", "上海市", "广东省", "浙江省", "江苏省"]
CITIES = {
    "北京市": ["北京市"],
    "上海市": ["上海市"],
    "广东省": ["广州市", "深圳市", "东莞市"],
    "浙江省": ["杭州市", "宁波市", "温州市"],
    "江苏省": ["南京市", "苏州市", "无锡市"],
}
DISTRICTS = {
    "北京市,北京市": ["海淀区", "朝阳区", "东城区", "西城区", "丰台区"],
    "上海市,上海市": ["浦东新区", "黄浦区", "徐汇区", "静安区", "长宁区"],
    "广东省,广州市": ["天河区", "越秀区", "海珠区", "白云区", "番禺区"],
    "广东省,深圳市": ["南山区", "福田区", "罗湖区", "宝安区", "龙岗区"],
    "广东省,东莞市": ["南城街道", "莞城街道", "万江街道", "东城街道"],
    "浙江省,杭州市": ["西湖区", "上城区", "拱墅区", "滨江区", "余杭区"],
    "浙江省,宁波市": ["海曙区", "江北区", "鄞州区", "北仑区"],
    "浙江省,温州市": ["鹿城区", "龙湾区", "瓯海区"],
    "江苏省,南京市": ["鼓楼区", "玄武区", "秦淮区", "建邺区", "栖霞区"],
    "江苏省,苏州市": ["姑苏区", "虎丘区", "吴中区", "相城区", "吴江区"],
    "江苏省,无锡市": ["梁溪区", "锡山区", "惠山区", "滨湖区"],
}

UNIT_PREFIXES = [
    "华强", "万达", "绿地", "万科", "碧桂园",
    "恒隆", "银泰", "龙湖", "金地", "保利",
    "融创", "中海", "招商", "新城", "旭辉",
]
STREETS = [
    "科技路88号", "中山大道100号", "人民路256号",
    "建设大道666号", "解放路188号", "长江路55号",
    "花园路99号", "创新大道1号", "创业路200号",
    "文化路77号", "和平大道333号", "发展大道128号",
    "商务外环路9号", "学院路18号", "工业路66号",
]


async def seed():
    engine = create_async_engine(settings.db_url, echo=False)
    session_factory = async_sessionmaker(engine, class_=AsyncSession)

    async with session_factory() as session:
        batch_size = 100
        total_records = 1000
        for batch_start in range(0, total_records, batch_size):
            records = []
            for i in range(batch_start, min(batch_start + batch_size, total_records)):
                province = PROVINCES[i % len(PROVINCES)]
                city = CITIES[province][i % len(CITIES[province])]
                district_key = f"{province},{city}"
                district = DISTRICTS[district_key][i % len(DISTRICTS[district_key])]
                prefix = UNIT_PREFIXES[i % len(UNIT_PREFIXES)]
                unit_name = f"{prefix}集团第{i+1:04d}分公司"
                detail = f"{STREETS[i % len(STREETS)]}-{i+1}号"
                full_address = f"{province}{city}{district}{detail}"

                records.append(UnitAddress(
                    unit_name=unit_name,
                    province=province,
                    city=city,
                    district=district,
                    detail_address=detail,
                    full_address=full_address,
                ))

            session.add_all(records)
            await session.commit()
            print(f"✅ 已插入 {min(batch_start + batch_size, total_records)} / {total_records} 条数据...")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
