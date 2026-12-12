
from pydantic import BaseModel, Field, ConfigDict


class ResourceMatchingRequest(BaseModel):

    waste_category: str = Field(
        min_length=2,
        max_length=50
    )

    quantity_kg: float = Field(
        gt=0,
        le=100000
    )

    user_latitude: float | None = Field(
        default=None,
        ge=-90,
        le=90
    )

    user_longitude: float | None = Field(
        default=None,
        ge=-180,
        le=180
    )

    model_config = ConfigDict(
        str_strip_whitespace=True
    )
