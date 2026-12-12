
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field, ConfigDict


class FoodListingCreate(BaseModel):
    food_name: str = Field(min_length=2, max_length=150)

    description: str | None = None

    food_category: str = Field(
        min_length=2,
        max_length=50
    )

    quantity_available: Decimal = Field(gt=0)

    quantity_unit: str = Field(
        default="servings",
        max_length=20
    )

    original_price: Decimal = Field(ge=0)

    expiry_at: datetime

    pickup_start: datetime

    pickup_end: datetime

    city: str = Field(min_length=2, max_length=100)

    pickup_address: str = Field(min_length=5)


class FoodListingResponse(BaseModel):
    id: int
    business_id: int
    food_name: str
    description: str | None
    food_category: str
    quantity_available: Decimal
    quantity_unit: str
    original_price: Decimal
    discount_percentage: Decimal
    expiry_at: datetime
    pickup_start: datetime
    pickup_end: datetime
    city: str
    pickup_address: str
    status: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
