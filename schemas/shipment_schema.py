from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


class ShipmentCreate(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid"
    )

    product_id: int = Field(gt=0)

    quantity: int = Field(gt=0)

    destination: str = Field(
        min_length=3,
        max_length=200
    )


class ShipmentStatusUpdate(BaseModel):

    status: Literal[
        "IN_TRANSIT",
        "DELIVERED",
        "CANCELLED"
    ]


class ShipmentResponse(BaseModel):

    model_config = ConfigDict(
        from_attributes=True
    )

    id: int
    tracking_number: str
    product_id: int
    quantity: int
    destination: str
    status: str
    created_at: datetime
    updated_at: datetime
