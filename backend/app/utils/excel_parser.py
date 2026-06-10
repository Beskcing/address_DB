import os
from openpyxl import load_workbook

# 标准列名（代码内部使用）
STANDARD_COLUMNS = ["单位名称", "省", "市", "区", "详细地址"]

# Excel 实际列名 → 标准列名 映射
COLUMN_NAME_MAP = {
    "单位名称": "单位名称",
    "所属省份": "省",
    "所属城市": "市",
    "所属区县": "区",
    "企业地址": "详细地址",
}


class ExcelParser:
    """Excel 文件解析器，支持按列名匹配（兼容多种列名风格）"""

    def __init__(self, file_path: str):
        self.file_path = file_path

    def _normalize_header(self, header_row: list[str]) -> dict[str, int]:
        """将实际表头映射到标准列名，返回 {标准列名: 列索引}"""
        col_index = {}
        for idx, h in enumerate(header_row):
            standard_name = COLUMN_NAME_MAP.get(h)
            if standard_name:
                col_index[standard_name] = idx
        return col_index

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

        # 映射到标准列名
        col_index = self._normalize_header(header_row)

        # 检查必需列
        missing = [c for c in STANDARD_COLUMNS if c not in col_index]
        if missing:
            wb.close()
            raise ValueError(
                f"缺少必需列: {', '.join(missing)}。"
                f"支持的表头名称: {', '.join(f'{k}(映射为{v})' for k, v in COLUMN_NAME_MAP.items())}"
            )

        # 解析数据行
        rows = []
        for row_cells in ws.iter_rows(min_row=2, values_only=True):
            row_dict = {}
            for std_name, idx in col_index.items():
                val = row_cells[idx] if idx < len(row_cells) else ""
                row_dict[std_name] = str(val or "").strip()
            rows.append(row_dict)

        wb.close()
        return rows
