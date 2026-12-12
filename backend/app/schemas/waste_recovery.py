
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class WasteRecoveryCreate(BaseModel):

    classification_id: int = Field(gt=0)

    facility_id: int = Field(gt=0)

    quantity_kg: float = Field(
        gt=0,
        le=100000
    )


class WasteRecoveryVerification(BaseModel):

    verification_notes: str | None = None


class WasteRecoveryResponse(BaseModel):

    id: int
    classification_id: int
    user_id: int
    facility_id: int
    waste_category: str
    quantity_kg: float
    status: str
    verified_by: int | None
    verification_notes: str | None
    verified_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
