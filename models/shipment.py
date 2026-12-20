from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey
)

from core.database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ShipmentModel(Base):

    __tablename__ = "shipments"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    tracking_number = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False
    )

    product_id = Column(
        Integer,
        ForeignKey("products.id"),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )

    destination = Column(
        String(200),
        nullable=False
    )

    status = Column(
        String(30),
        default="PENDING",
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=utc_now
    )

    updated_at = Column(
        DateTime,
        default=utc_now,
        onupdate=utc_now
    )
