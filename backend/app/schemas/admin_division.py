from pydantic import BaseModel, Field
from typing import Optional


class DivisionCreate(BaseModel):
    name: str = Field(..., max_length=200, description="名称")
    parent_code: Optional[str] = Field(None, description="父级编码")


class DivisionUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=200, description="名称")
