import os
import uuid
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.upload_task import UploadTask
from app.models.unit_address import UnitAddress
from app.schemas.upload import TaskStatusResponse
from app.core.exceptions import BusinessException
from app.utils.excel_parser import ExcelParser

logger = logging.getLogger(__name__)


class UploadService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, filename: str, stored_filename: str) -> UploadTask:
        task = UploadTask(
            filename=filename,
            stored_filename=stored_filename,
            status="pending",
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def get_task(self, task_id: int) -> UploadTask:
        result = await self.db.execute(select(UploadTask).where(UploadTask.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            raise BusinessException("任务不存在")
        return task

    async def get_task_status(self, task_id: int) -> TaskStatusResponse:
        task = await self.get_task(task_id)
        return TaskStatusResponse.model_validate(task)

    async def _load_existing_keys(self) -> set[str]:
        """加载数据库中已有的 (unit_name|full_address) 唯一键集合"""
        result = await self.db.execute(
            select(UnitAddress.unit_name, UnitAddress.full_address)
        )
        return {f"{row[0]}|{row[1]}" for row in result.fetchall()}

    async def process_upload(self, task_id: int, file_path: str):
        """异步处理上传文件"""
        try:
            task = await self.get_task(task_id)
            task.status = "processing"
            await self.db.flush()

            # 解析 Excel
            parser = ExcelParser(file_path)
            rows = parser.parse()

            if not rows:
                task.status = "done"
                task.total_rows = 0
                task.success_rows = 0
                task.error_rows = 0
                await self.db.flush()
                return

            task.total_rows = len(rows)
            error_details = []
            success_count = 0

            # 预加载行政区划（一次性加载，避免循环查询）
            from app.services.division_service import DivisionService
            div_service = DivisionService(self.db)
            # 先自动补齐缺失的行政区划
            divisions = await div_service.auto_add_missing_divisions(rows)
            division_names = {d["name"] for d in divisions}

            # 预加载数据库中已有的唯一键（用于去重）
            existing_db_keys = await self._load_existing_keys()

            seen_in_file = set()  # 文件内去重

            for row_idx, row in enumerate(rows, start=2):
                errors = []

                # 基本校验
                unit_name = (row.get("单位名称") or "").strip()
                province = (row.get("省") or "").strip()
                city = (row.get("市") or "").strip()
                district = (row.get("区") or "").strip()
                detail = (row.get("详细地址") or "").strip()

                if not unit_name:
                    errors.append("单位名称为空")
                if not province:
                    errors.append("省为空")
                if not city:
                    errors.append("市为空")
                if not district:
                    errors.append("区为空")
                if not detail:
                    errors.append("详细地址为空")

                # 字段长度截断
                if unit_name and len(unit_name) > 255:
                    errors.append(f"单位名称长度{len(unit_name)}超过255，已截断")
                    unit_name = unit_name[:255]

                if detail and len(detail) > 500:
                    errors.append(f"详细地址长度{len(detail)}超过500，已截断")
                    detail = detail[:500]

                full_address = f"{province}{city}{district}{detail}"
                if len(full_address) > 1000:
                    errors.append(f"完整地址长度超过1000，已截断")
                    full_address = full_address[:1000]

                # 行政区划校验
                if province and province not in division_names:
                    errors.append(f"省'{province}'不存在于行政区划字典")
                if city and city not in division_names:
                    errors.append(f"市'{city}'不存在于行政区划字典")
                if district and district not in division_names:
                    errors.append(f"区'{district}'不存在于行政区划字典")

                # 重复性校验
                dedup_key = f"{unit_name}|{full_address}"
                if unit_name and full_address:
                    # 检查文件内重复
                    if dedup_key in seen_in_file:
                        errors.append("与文件中已有行数据重复，已跳过")
                    else:
                        seen_in_file.add(dedup_key)

                    # 检查数据库中是否已存在
                    if not errors and dedup_key in existing_db_keys:
                        errors.append("数据库中已存在相同的单位名称和地址，已跳过")

                if errors:
                    error_details.append({"row": row_idx, "reason": "; ".join(errors)})
                    continue

                # 入库
                addr = UnitAddress(
                    unit_name=unit_name,
                    province=province,
                    city=city,
                    district=district,
                    detail_address=detail,
                    full_address=full_address,
                )
                self.db.add(addr)
                # 加入已存在集合，防止本次上传后续行重复插入
                existing_db_keys.add(dedup_key)
                success_count += 1

            task.success_rows = success_count
            task.error_rows = len(error_details)
            task.error_detail = error_details
            task.status = "done"

            # 生成结果文件
            if error_details:
                result_path = await self._generate_result_file(file_path, rows, error_details)
                task.result_file = result_path

            logger.info(f"任务 {task_id} 处理完成: 成功 {success_count}, 失败 {len(error_details)}")

        except Exception as e:
            logger.error(f"任务 {task_id} 处理失败: {e}", exc_info=True)
            task = await self.get_task(task_id)
            task.status = "failed"
            task.error_detail = [{"row": 0, "reason": f"文件处理异常: {str(e)}"}]

    async def _generate_result_file(self, file_path: str, rows: list[dict], errors: list[dict]) -> str:
        """生成带错误标记的结果文件"""
        from openpyxl import Workbook
        error_rows_set = {e["row"] for e in errors}

        wb = Workbook()
        ws = wb.active
        ws.title = "处理结果"

        # 表头
        headers = list(rows[0].keys()) + ["处理结果", "错误原因"]
        ws.append(headers)

        # 数据行
        for idx, row in enumerate(rows, start=2):
            result_row = [row.get(h, "") for h in rows[0].keys()]
            if idx in error_rows_set:
                result_row.append("失败")
                for e in errors:
                    if e["row"] == idx:
                        result_row.append(e["reason"])
            else:
                result_row.append("成功")
                result_row.append("")
            ws.append(result_row)

        os.makedirs("uploads", exist_ok=True)
        result_filename = f"result_{uuid.uuid4().hex}.xlsx"
        result_path = os.path.join(os.path.abspath("uploads"), result_filename)
        wb.save(result_path)
        return result_path
