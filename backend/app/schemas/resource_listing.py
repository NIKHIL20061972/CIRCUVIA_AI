
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class ResourceListingCreate(BaseModel):

    community_id: int | None = Field(
        default=None,
        gt=0
    )

    title: str = Field(
        min_length=2,
        max_length=150
    )

    description: str | None = None

    resource_category: str = Field(
        min_length=2,
        max_length=50
    )

    listing_type: str = Field(
        min_length=3,
        max_length=20
    )

    quantity: Decimal = Field(gt=0)

    quantity_unit: str = Field(
        default="kg",
        max_length=30
    )

    item_condition: str = Field(
        default="usable",
        max_length=30
    )

    exchange_preference: str = Field(
        default="free",
        max_length=30
    )

    city: str = Field(
        min_length=2,
        max_length=100
    )

    address: str = Field(min_length=5)


class ResourceListingResponse(BaseModel):

    id: int
    user_id: int
    community_id: int | None
    title: str
    description: str | None
    resource_category: str
    listing_type: str
    quantity: Decimal
    quantity_unit: str
    item_condition: str
    exchange_preference: str
    city: str
    address: str
    status: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
