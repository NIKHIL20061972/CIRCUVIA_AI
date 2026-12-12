
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class FoodReservationCreate(BaseModel):
    listing_id: int = Field(gt=0)

    quantity_reserved: Decimal = Field(gt=0)


class FoodReservationResponse(BaseModel):
    id: int
    listing_id: int
    user_id: int
    quantity_reserved: Decimal
    status: str
    reserved_at: datetime
    collected_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
