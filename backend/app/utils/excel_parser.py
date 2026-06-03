import os
import pandas as pd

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
            if ext == ".xlsx":
                df = pd.read_excel(self.file_path, engine="openpyxl")
            else:
                df = pd.read_excel(self.file_path, engine="xlrd")
        except Exception as e:
            raise ValueError(f"文件格式错误或已损坏: {e}")

        if df.empty:
            return []

        # 检查表头
        headers = set(df.columns.str.strip())
        missing = REQUIRED_COLUMNS - headers
        if missing:
            raise ValueError(f"缺少必需列: {', '.join(sorted(missing))}。需要: {', '.join(sorted(REQUIRED_COLUMNS))}")

        # 解析数据行
        rows = []
        for _, row in df.iterrows():
            row_dict = {}
            for col in REQUIRED_COLUMNS:
                val = row.get(col)
                if pd.isna(val):
                    val = ""
                row_dict[col] = str(val).strip()
            rows.append(row_dict)

        return rows
