
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class WaterReadingCreate(BaseModel):
    community_id: int | None = Field(default=None, gt=0)

    location_name: str = Field(
        min_length=2,
        max_length=150
    )

    water_source: str = Field(
        min_length=2,
        max_length=50
    )

    ph_value: float | None = Field(
        default=None,
        ge=0,
        le=14
    )

    turbidity_ntu: float | None = Field(
        default=None,
        ge=0
    )

    conductivity_us_cm: float | None = Field(
        default=None,
        ge=0
    )

    temperature_c: float | None = Field(
        default=None,
        ge=-10,
        le=100
    )

    water_level_cm: float | None = Field(
        default=None,
        ge=0
    )

    reading_source: str = "manual"

    notes: str | None = None

    recorded_at: datetime


class WaterReadingResponse(BaseModel):
    id: int
    user_id: int
    community_id: int | None
    location_name: str
    water_source: str
    ph_value: float | None
    turbidity_ntu: float | None
    conductivity_us_cm: float | None
    temperature_c: float | None
    water_level_cm: float | None
    reading_source: str
    notes: str | None
    recorded_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
