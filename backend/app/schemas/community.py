
from pydantic import BaseModel, Field, ConfigDict
from datetime import datetime


class CommunityCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    description: str | None = None
    city: str = Field(min_length=2, max_length=100)
    state: str = Field(min_length=2, max_length=100)
    country: str = "India"
    postal_code: str | None = Field(default=None, max_length=15)


class CommunityResponse(BaseModel):
    id: int
    name: str
    description: str | None
    city: str
    state: str
    country: str
    postal_code: str | None
    created_by: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
