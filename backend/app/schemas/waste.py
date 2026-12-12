
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class WasteClassificationResponse(BaseModel):
    id: int
    user_id: int
    image_path: str
    predicted_category: str
    confidence_score: float
    disposal_guidance: str | None
    confirmed_category: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WasteCategoryConfirmation(BaseModel):
    confirmed_category: str = Field(
        min_length=2,
        max_length=50
    )
