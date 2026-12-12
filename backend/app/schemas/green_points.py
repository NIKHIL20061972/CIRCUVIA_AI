
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class GreenPointTransactionCreate(BaseModel):

    activity_type: str = Field(
        min_length=2,
        max_length=50
    )

    points: int = Field(
        gt=0,
        le=10000
    )

    description: str | None = None

    reference_id: int | None = Field(
        default=None,
        gt=0
    )


class GreenPointTransactionResponse(BaseModel):

    id: int
    user_id: int
    activity_type: str
    points: int
    transaction_type: str
    description: str | None
    reference_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GreenPointsBalance(BaseModel):

    user_id: int
    total_points_earned: int
    total_points_spent: int
    current_balance: int
