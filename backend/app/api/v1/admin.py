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
from app.schemas.address import AddressItem
from app.schemas.common import PageResult
from app.schemas.admin_address import AddressCreate, AddressUpdate, AddressBatchUpdate, AddressBatchDelete
from app.schemas.admin_division import DivisionCreate, DivisionUpdate
from app.models.unit_address import UnitAddress
from sqlalchemy import or_, update as sa_update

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


# ========== 行政区划 CRUD ==========


@router.post("/division", response_model=ApiResponse[dict])
async def admin_create_division(
    params: DivisionCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """新增行政区划（自动生成编码）"""
    service = DivisionService(db)
    try:
        div = await service.add_division(params.name, params.parent_code)
        return ApiResponse(data={
            "code": div.code,
            "name": div.name,
            "parent_code": div.parent_code,
            "level": div.level,
        }, message="创建成功")
    except ValueError as e:
        raise BusinessException(str(e))


@router.put("/division/{code}", response_model=ApiResponse[dict])
async def admin_update_division(
    code: str,
    params: DivisionUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """更新行政区划名称"""
    service = DivisionService(db)
    div = await service.update_division(code, params.name)
    if not div:
        raise BusinessException("行政区划不存在")
    return ApiResponse(data={
        "code": div.code,
        "name": div.name,
        "parent_code": div.parent_code,
        "level": div.level,
    }, message="更新成功")


@router.delete("/division/{code}", response_model=ApiResponse)
async def admin_delete_division(
    code: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """删除行政区划（无子级时）"""
    service = DivisionService(db)
    try:
        success = await service.delete_division(code)
        if not success:
            raise BusinessException("行政区划不存在")
        return ApiResponse(message="删除成功")
    except ValueError as e:
        raise BusinessException(str(e))


# ========== 地址 CRUD ==========


@router.get("/address/list", response_model=ApiResponse[PageResult[AddressItem]])
async def admin_list_address(
    keyword: str = Query("", description="搜索关键词"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    conditions = []
    if keyword:
        keyword = keyword.strip()
        conditions.append(
            or_(
                UnitAddress.unit_name.ilike(f"%{keyword}%"),
                UnitAddress.full_address.ilike(f"%{keyword}%"),
                UnitAddress.detail_address.ilike(f"%{keyword}%"),
            )
        )

    # 总数
    count_stmt = select(func.count()).select_from(
        select(UnitAddress).where(*conditions).subquery()
    )
    total = (await db.execute(count_stmt)).scalar() or 0

    # 分页
    offset = (page - 1) * page_size
    result = await db.execute(
        select(UnitAddress)
        .where(*conditions)
        .order_by(UnitAddress.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = result.scalars().all()

    return ApiResponse(data=PageResult(
        total=total,
        items=[AddressItem.model_validate(item) for item in items],
    ))


@router.get("/address/{address_id}", response_model=ApiResponse[AddressItem])
async def admin_get_address(
    address_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(UnitAddress).where(UnitAddress.id == address_id))
    addr = result.scalar_one_or_none()
    if not addr:
        raise BusinessException("地址不存在")
    return ApiResponse(data=AddressItem.model_validate(addr))


@router.post("/address", response_model=ApiResponse[AddressItem])
async def admin_create_address(
    params: AddressCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    # 校验行政区划
    div_service = DivisionService(db)
    divisions = await div_service.get_all_divisions()
    division_names = {d["name"] for d in divisions}
    if params.province not in division_names:
        raise BusinessException(f"省'{params.province}'不存在于行政区划字典")
    if params.city not in division_names:
        raise BusinessException(f"市'{params.city}'不存在于行政区划字典")
    if params.district not in division_names:
        raise BusinessException(f"区'{params.district}'不存在于行政区划字典")

    full_address = f"{params.province}{params.city}{params.district}{params.detail_address}"
    addr = UnitAddress(
        unit_name=params.unit_name,
        province=params.province,
        city=params.city,
        district=params.district,
        detail_address=params.detail_address,
        full_address=full_address,
    )
    db.add(addr)
    await db.flush()
    return ApiResponse(data=AddressItem.model_validate(addr), message="创建成功")


@router.put("/address/{address_id}", response_model=ApiResponse[AddressItem])
async def admin_update_address(
    address_id: int,
    params: AddressUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(UnitAddress).where(UnitAddress.id == address_id))
    addr = result.scalar_one_or_none()
    if not addr:
        raise BusinessException("地址不存在")

    update_data = params.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(addr, field, value)

    # 如果省/市/区/详细地址有变更，重新生成 full_address
    if any(f in update_data for f in ["province", "city", "district", "detail_address"]):
        addr.full_address = f"{addr.province}{addr.city}{addr.district}{addr.detail_address}"

    await db.flush()
    await db.refresh(addr)
    return ApiResponse(data=AddressItem.model_validate(addr), message="更新成功")


@router.delete("/address/{address_id}", response_model=ApiResponse)
async def admin_delete_address(
    address_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    result = await db.execute(select(UnitAddress).where(UnitAddress.id == address_id))
    addr = result.scalar_one_or_none()
    if not addr:
        raise BusinessException("地址不存在")
    addr.status = 0  # 软删除
    await db.flush()
    return ApiResponse(message="删除成功")


@router.post("/address/batch-delete", response_model=ApiResponse)
async def admin_batch_delete_address(
    params: AddressBatchDelete,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if not params.ids:
        raise BusinessException("请选择要删除的地址")

    stmt = (
        sa_update(UnitAddress)
        .where(UnitAddress.id.in_(params.ids))
        .values(status=0)
    )
    await db.execute(stmt)
    await db.flush()
    return ApiResponse(message=f"成功删除 {len(params.ids)} 条记录")


@router.post("/address/batch-update", response_model=ApiResponse)
async def admin_batch_update_address(
    params: AddressBatchUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    if not params.ids:
        raise BusinessException("请选择要修改的地址")

    update_data = params.model_dump(exclude={"ids"}, exclude_unset=True)
    if not update_data:
        raise BusinessException("请提供要修改的字段")

    stmt = (
        sa_update(UnitAddress)
        .where(UnitAddress.id.in_(params.ids))
        .values(**update_data)
    )
    await db.execute(stmt)
    await db.flush()
    return ApiResponse(message=f"成功更新 {len(params.ids)} 条记录")
