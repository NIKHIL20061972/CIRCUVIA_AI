
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class ExchangeTransactionCreate(BaseModel):

    offer_listing_id: int = Field(gt=0)

    request_listing_id: int = Field(gt=0)

    quantity: Decimal = Field(
        gt=0,
        max_digits=10,
        decimal_places=2
    )

    notes: str | None = None


class ExchangeTransactionResponse(BaseModel):

    id: int
    offer_listing_id: int
    request_listing_id: int
    requester_id: int
    provider_id: int
    quantity: Decimal
    quantity_unit: str
    status: str
    requester_confirmed_at: datetime | None
    provider_confirmed_at: datetime | None
    completed_at: datetime | None
    notes: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
