from sqlalchemy import String, SmallInteger, BigInteger, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base
from datetime import datetime
from sqlalchemy import func


class UnitAddress(Base):
    __tablename__ = "unit_addresses"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    unit_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    province: Mapped[str] = mapped_column(String(50), nullable=False)
    city: Mapped[str] = mapped_column(String(50), nullable=False)
    district: Mapped[str] = mapped_column(String(50), nullable=False)
    detail_address: Mapped[str] = mapped_column(String(500), nullable=False)
    full_address: Mapped[str] = mapped_column(String(1000), index=True)
    status: Mapped[int] = mapped_column(SmallInteger, default=1)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("unit_name", "full_address", name="uq_unit_name_full_address"),
        Index("idx_province_city_district", "province", "city", "district"),
        Index("idx_status", "status"),
    )
