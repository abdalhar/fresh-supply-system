from datetime import datetime, timezone
from pydantic import BaseModel, Field, ConfigDict, field_validator


class ProductCreate(BaseModel):
    model_config = ConfigDict(
        str_strip_whitespace=True,
        allow_inf_nan=False
    )

    sku: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=50)
    quantity: int = Field(ge=0)
    max_temperature: float
    expiry_date: datetime

    @field_validator("expiry_date")
    @classmethod
    def validate_expiry_date(cls, value):
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc).replace(tzinfo=None)

        if value <= datetime.now(timezone.utc).replace(tzinfo=None):
            raise ValueError("Expiry date must be in the future")

        return value


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    category: str
    quantity: int
    max_temperature: float
    expiry_date: datetime
    created_at: datetime


class TemperatureCheck(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    current_temp: float
