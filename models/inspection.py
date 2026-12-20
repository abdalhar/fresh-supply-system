from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    Float,
    String,
    DateTime,
    ForeignKey
)

from core.database import Base


class InspectionModel(Base):

    __tablename__ = "inspections"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False,
        index=True
    )

    current_temperature = Column(
        Float,
        nullable=False
    )

    max_temperature = Column(
        Float,
        nullable=False
    )

    status = Column(
        String(20),
        nullable=False
    )

    inspected_at = Column(
        DateTime,
        default=lambda: datetime.now(
            timezone.utc
        ).replace(tzinfo=None)
    )
