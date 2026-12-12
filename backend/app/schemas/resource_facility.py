
from pydantic import BaseModel, Field, ConfigDict


class ResourceFacilityCreate(BaseModel):
    facility_name: str = Field(
        min_length=2,
        max_length=150
    )

    facility_type: str = Field(
        min_length=2,
        max_length=50
    )

    accepted_categories: list[str] = Field(
        min_length=1
    )

    processing_capacity_kg: float = Field(gt=0)

    available_capacity_kg: float = Field(ge=0)

    city: str = Field(
        min_length=2,
        max_length=100
    )

    address: str = Field(min_length=5)

    latitude: float | None = Field(
        default=None,
        ge=-90,
        le=90
    )

    longitude: float | None = Field(
        default=None,
        ge=-180,
        le=180
    )


class ResourceFacilityResponse(BaseModel):
    id: int
    owner_id: int
    facility_name: str
    facility_type: str
    accepted_categories: str
    processing_capacity_kg: float
    available_capacity_kg: float
    city: str
    address: str
    latitude: float | None
    longitude: float | None
    is_available: bool

    model_config = ConfigDict(from_attributes=True)
