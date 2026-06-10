from sqlalchemy import String, SmallInteger, Index
from sqlalchemy.orm import Mapped, mapped_column
from app.core.database import Base


class AdminDivision(Base):
    __tablename__ = "admin_divisions"

    code: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    parent_code: Mapped[str] = mapped_column(String(20), nullable=True, index=True)
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False)

    __table_args__ = (
        Index("idx_admin_division_level", "level"),
    )
