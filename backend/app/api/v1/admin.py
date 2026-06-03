from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import require_admin
from app.models.user import User
from app.models.admin_division import AdminDivision
from app.schemas.common import ApiResponse
from app.services.division_service import DivisionService
from app.core.exceptions import BusinessException

router = APIRouter(prefix="/admin", tags=["管理员"])


@router.post("/init", response_model=ApiResponse)
async def init_database(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """初始化数据库（导入示例行政区划数据）"""
    result = await db.execute(select(func.count()).select_from(AdminDivision))
    count = result.scalar() or 0
    if count > 0:
        raise BusinessException("行政区划数据已存在，无需重复初始化")

    sample_data = [
        AdminDivision(code="110000", name="北京市", parent_code=None, level=1),
        AdminDivision(code="110100", name="北京市", parent_code="110000", level=2),
        AdminDivision(code="110101", name="东城区", parent_code="110100", level=3),
        AdminDivision(code="110102", name="西城区", parent_code="110100", level=3),
        AdminDivision(code="110105", name="朝阳区", parent_code="110100", level=3),
        AdminDivision(code="110106", name="丰台区", parent_code="110100", level=3),
        AdminDivision(code="110107", name="石景山区", parent_code="110100", level=3),
        AdminDivision(code="110108", name="海淀区", parent_code="110100", level=3),
        AdminDivision(code="110109", name="门头沟区", parent_code="110100", level=3),
        AdminDivision(code="110111", name="房山区", parent_code="110100", level=3),
        AdminDivision(code="310000", name="上海市", parent_code=None, level=1),
        AdminDivision(code="310100", name="上海市", parent_code="310000", level=2),
        AdminDivision(code="310101", name="黄浦区", parent_code="310100", level=3),
        AdminDivision(code="310104", name="徐汇区", parent_code="310100", level=3),
        AdminDivision(code="310105", name="长宁区", parent_code="310100", level=3),
        AdminDivision(code="310106", name="静安区", parent_code="310100", level=3),
        AdminDivision(code="310107", name="普陀区", parent_code="310100", level=3),
        AdminDivision(code="310109", name="虹口区", parent_code="310100", level=3),
        AdminDivision(code="310110", name="杨浦区", parent_code="310100", level=3),
        AdminDivision(code="440000", name="广东省", parent_code=None, level=1),
        AdminDivision(code="440100", name="广州市", parent_code="440000", level=2),
        AdminDivision(code="440103", name="荔湾区", parent_code="440100", level=3),
        AdminDivision(code="440104", name="越秀区", parent_code="440100", level=3),
        AdminDivision(code="440105", name="海珠区", parent_code="440100", level=3),
        AdminDivision(code="440106", name="天河区", parent_code="440100", level=3),
        AdminDivision(code="440300", name="深圳市", parent_code="440000", level=2),
        AdminDivision(code="440303", name="罗湖区", parent_code="440300", level=3),
        AdminDivision(code="440304", name="福田区", parent_code="440300", level=3),
        AdminDivision(code="440305", name="南山区", parent_code="440300", level=3),
        AdminDivision(code="440306", name="宝安区", parent_code="440300", level=3),
        AdminDivision(code="420000", name="湖北省", parent_code=None, level=1),
        AdminDivision(code="420100", name="武汉市", parent_code="420000", level=2),
        AdminDivision(code="420102", name="江岸区", parent_code="420100", level=3),
        AdminDivision(code="420103", name="江汉区", parent_code="420100", level=3),
        AdminDivision(code="420104", name="硚口区", parent_code="420100", level=3),
        AdminDivision(code="420105", name="汉阳区", parent_code="420100", level=3),
        AdminDivision(code="420106", name="武昌区", parent_code="420100", level=3),
        AdminDivision(code="420107", name="青山区", parent_code="420100", level=3),
        AdminDivision(code="420111", name="洪山区", parent_code="420100", level=3),
    ]
    for div in sample_data:
        db.add(div)

    return ApiResponse(message="数据库初始化成功")


@router.get("/divisions", response_model=ApiResponse[list[dict]])
async def get_divisions(
    level: int = Query(None, description="按级别筛选: 1=省, 2=市, 3=区"),
    parent_code: str = Query(None, description="按父级编码筛选"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    service = DivisionService(db)
    if level is not None:
        data = await service.get_by_level(level)
    elif parent_code:
        data = await service.get_children(parent_code)
    else:
        data = await service.get_all_divisions()
    return ApiResponse(data=data)
