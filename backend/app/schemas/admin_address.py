from pydantic import BaseModel, Field
from typing import Optional


class AddressCreate(BaseModel):
    unit_name: str = Field(..., max_length=255, description="单位名称")
    province: str = Field(..., max_length=50)
    city: str = Field(..., max_length=50)
    district: str = Field(..., max_length=50)
    detail_address: str = Field(..., max_length=500, description="详细地址")


class AddressUpdate(BaseModel):
    unit_name: Optional[str] = Field(None, max_length=255)
    province: Optional[str] = Field(None, max_length=50)
    city: Optional[str] = Field(None, max_length=50)
    district: Optional[str] = Field(None, max_length=50)
    detail_address: Optional[str] = Field(None, max_length=500)
    status: Optional[int] = None


class AddressBatchUpdate(BaseModel):
    ids: list[int]
    unit_name: Optional[str] = Field(None, max_length=255)
    province: Optional[str] = Field(None, max_length=50)
    city: Optional[str] = Field(None, max_length=50)
    district: Optional[str] = Field(None, max_length=50)
    detail_address: Optional[str] = Field(None, max_length=500)
    status: Optional[int] = None


class AddressBatchDelete(BaseModel):
    ids: list[int]
