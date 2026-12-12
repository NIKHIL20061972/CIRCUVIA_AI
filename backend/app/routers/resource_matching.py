
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resource_facility import ResourceFacility
from app.schemas.resource_matching import ResourceMatchingRequest
from app.services.resource_matcher import match_resource_facilities
from app.core.dependencies import get_current_user
from app.models.user import User


router = APIRouter(
    prefix="/api/resources",
    tags=["Intelligent Resource Recovery"]
)


@router.post("/match")
def find_matching_facilities(
    request: ResourceMatchingRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Retrieve currently available facilities.
    facilities = (
        db.query(ResourceFacility)
        .filter(
            ResourceFacility.is_available.is_(True),
            ResourceFacility.available_capacity_kg > 0
        )
        .all()
    )

    # Run the intelligent matching algorithm.
    result = match_resource_facilities(
        waste_category=request.waste_category,
        quantity_kg=request.quantity_kg,
        facilities=facilities,
        user_latitude=request.user_latitude,
        user_longitude=request.user_longitude
    )

    return result
