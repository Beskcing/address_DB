import os
from openpyxl import load_workbook

REQUIRED_COLUMNS = {"单位名称", "省", "市", "区", "详细地址"}


class ExcelParser:
    """Excel 文件解析器，支持按列名匹配"""

    def __init__(self, file_path: str):
        self.file_path = file_path

    def parse(self) -> list[dict]:
        """解析 Excel 文件，返回行字典列表"""
        if not os.path.exists(self.file_path):
            raise ValueError("文件不存在")

        ext = os.path.splitext(self.file_path)[1].lower()
        if ext not in (".xlsx", ".xls"):
            raise ValueError("仅支持 .xlsx/.xls 格式文件")

        try:
            wb = load_workbook(self.file_path, read_only=True, data_only=True)
        except Exception as e:
            raise ValueError(f"文件格式错误或已损坏: {e}")

        ws = wb.active
        if ws is None or ws.max_row is None or ws.max_row < 2:
            wb.close()
            return []

        # 读取表头（第一行）
        header_row = [str(cell.value or "").strip() for cell in list(ws.iter_rows(min_row=1, max_row=1))[0]]

        # 检查必需列
        missing = REQUIRED_COLUMNS - set(header_row)
        if missing:
            wb.close()
            raise ValueError(f"缺少必需列: {', '.join(sorted(missing))}。需要: {', '.join(sorted(REQUIRED_COLUMNS))}")

        # 建立列名到索引的映射
        col_index = {}
        for col_name in REQUIRED_COLUMNS:
            for idx, h in enumerate(header_row):
                if h == col_name:
                    col_index[col_name] = idx
                    break

        # 解析数据行
        rows = []
        for row_cells in ws.iter_rows(min_row=2, values_only=True):
            row_dict = {}
            for col_name, idx in col_index.items():
                val = row_cells[idx] if idx < len(row_cells) else ""
                row_dict[col_name] = str(val or "").strip()
            rows.append(row_dict)

        wb.close()
        return rows
