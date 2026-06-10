import os
import uuid
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.batch_query_task import BatchQueryTask
from app.models.unit_address import UnitAddress
from app.schemas.batch_query import BatchQueryTaskStatus
from app.core.exceptions import BusinessException

logger = logging.getLogger(__name__)


class BatchQueryService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(self, filename: str, stored_filename: str, user_id: int) -> BatchQueryTask:
        task = BatchQueryTask(
            filename=filename,
            stored_filename=stored_filename,
            status="pending",
            user_id=user_id,
        )
        self.db.add(task)
        await self.db.flush()
        return task

    async def get_task(self, task_id: int) -> BatchQueryTask:
        result = await self.db.execute(
            select(BatchQueryTask).where(BatchQueryTask.id == task_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            raise BusinessException("任务不存在")
        return task

    async def get_task_status(self, task_id: int) -> BatchQueryTaskStatus:
        task = await self.get_task(task_id)
        return BatchQueryTaskStatus.model_validate(task)

    async def process_batch_query(self, task_id: int, file_path: str):
        """异步处理批量查询"""
        try:
            task = await self.get_task(task_id)
            task.status = "processing"
            await self.db.flush()

            # 解析 Excel — 读取"单位名称"列
            from openpyxl import load_workbook
            wb = load_workbook(file_path, read_only=True)
            ws = wb.active

            # 读取所有行（第一行是表头）
            keywords = []
            for row in ws.iter_rows(values_only=True):
                if row[0] and str(row[0]).strip():
                    keywords.append(str(row[0]).strip())

            wb.close()

            if not keywords:
                task.status = "done"
                task.total_keywords = 0
                task.matched_count = 0
                task.unmatched_count = 0
                await self.db.flush()
                return

            # 去重
            unique_keywords = list(set(keywords))
            task.total_keywords = len(unique_keywords)

            # 逐条查询
            all_results = []
            matched_count = 0
            unmatched_count = 0

            for keyword in unique_keywords:
                result = await self.db.execute(
                    select(UnitAddress)
                    .where(UnitAddress.status == 1)
                    .where(UnitAddress.unit_name.ilike(f"%{keyword}%"))
                    .limit(50)
                )
                items = result.scalars().all()
                if items:
                    for item in items:
                        all_results.append((
                            keyword,
                            item.province,
                            item.city,
                            item.district,
                            item.detail_address,
                            "已找到",
                        ))
                    matched_count += 1
                else:
                    all_results.append((keyword, "", "", "", "", "未找到"))
                    unmatched_count += 1

            task.matched_count = matched_count
            task.unmatched_count = unmatched_count

            # 生成结果 Excel
            from openpyxl import Workbook
            wb_out = Workbook()
            ws_out = wb_out.active
            ws_out.title = "批量查询结果"
            ws_out.append(["单位名称", "省", "市", "区", "详细地址", "查询结果"])

            for row_data in all_results:
                ws_out.append(list(row_data))

            os.makedirs("uploads/batch_query", exist_ok=True)
            result_filename = f"batch_query_{uuid.uuid4().hex}.xlsx"
            result_path = os.path.join(os.path.abspath("uploads/batch_query"), result_filename)
            wb_out.save(result_path)

            task.result_file = result_path
            task.status = "done"
            logger.info(f"批量查询任务 {task_id} 完成: 关键词 {len(unique_keywords)} 个, 匹配 {matched_count}, 未匹配 {unmatched_count}")

        except Exception as e:
            logger.error(f"批量查询任务 {task_id} 失败: {e}", exc_info=True)
            task = await self.get_task(task_id)
            task.status = "failed"
            task.error_message = str(e)
