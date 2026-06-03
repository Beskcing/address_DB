import re


def sanitize_text(text: str) -> str:
    """清理文本中的特殊字符"""
    if not text:
        return ""
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text.strip()


def validate_page_params(page: int, page_size: int, max_page_size: int = 100) -> tuple[int, int]:
    """校验并规范化分页参数"""
    if page < 1:
        page = 1
    if page_size < 1:
        page_size = 20
    if page_size > max_page_size:
        page_size = max_page_size
    return page, page_size
