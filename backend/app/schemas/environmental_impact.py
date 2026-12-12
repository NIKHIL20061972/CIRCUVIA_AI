
from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict


class EnvironmentalImpactCreate(BaseModel):

    community_id: int | None = Field(
        default=None,
        gt=0
    )

    activity_type: str = Field(
        min_length=2,
        max_length=50
    )

    waste_diverted_kg: float = Field(
        default=0,
        ge=0
    )

    food_rescued_kg: float = Field(
        default=0,
        ge=0
    )

    resources_reused_kg: float = Field(
        default=0,
        ge=0
    )

    water_saved_liters: float = Field(
        default=0,
        ge=0
    )

    co2e_saved_kg: float = Field(
        default=0,
        ge=0
    )

    description: str | None = None

    reference_id: int | None = Field(
        default=None,
        gt=0
    )


class EnvironmentalImpactResponse(BaseModel):

    id: int
    user_id: int
    community_id: int | None
    activity_type: str
    waste_diverted_kg: float
    food_rescued_kg: float
    resources_reused_kg: float
    water_saved_liters: float
    co2e_saved_kg: float
    description: str | None
    reference_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EnvironmentalImpactSummary(BaseModel):

    total_waste_diverted_kg: float
    total_food_rescued_kg: float
    total_resources_reused_kg: float
    total_water_saved_liters: float
    total_co2e_saved_kg: float
    total_activities: int
