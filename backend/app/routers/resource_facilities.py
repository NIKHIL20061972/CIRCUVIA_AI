
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resource_facility import ResourceFacility
from app.models.user import User
from app.schemas.resource_facility import (
    ResourceFacilityCreate,
    ResourceFacilityResponse
)
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/api/resources/facilities",
    tags=["Intelligent Resource Recovery"]
)


ALLOWED_FACILITY_TYPES = {
    "recycling",
    "composting",
    "reuse",
    "recovery"
}


@router.post(
    "/",
    response_model=ResourceFacilityResponse,
    status_code=status.HTTP_201_CREATED
)
def create_resource_facility(
    facility_data: ResourceFacilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only businesses and recyclers can register facilities.
    if current_user.role not in {"business", "recycler"}:
        raise HTTPException(
            status_code=403,
            detail="Only businesses and recyclers can register facilities"
        )

    facility_type = facility_data.facility_type.lower().strip()

    if facility_type not in ALLOWED_FACILITY_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Invalid facility type"
        )

    if (
        facility_data.available_capacity_kg
        > facility_data.processing_capacity_kg
    ):
        raise HTTPException(
            status_code=400,
            detail="Available capacity cannot exceed total processing capacity"
        )

    categories = [
        category.lower().strip()
        for category in facility_data.accepted_categories
        if category.strip()
    ]

    if not categories:
        raise HTTPException(
            status_code=400,
            detail="At least one valid waste category is required"
        )

    facility = ResourceFacility(
        owner_id=current_user.id,
        facility_name=facility_data.facility_name.strip(),
        facility_type=facility_type,
        accepted_categories=",".join(sorted(set(categories))),
        processing_capacity_kg=facility_data.processing_capacity_kg,
        available_capacity_kg=facility_data.available_capacity_kg,
        city=facility_data.city.strip(),
        address=facility_data.address.strip(),
        latitude=facility_data.latitude,
        longitude=facility_data.longitude,
        is_available=facility_data.available_capacity_kg > 0
    )

    db.add(facility)
    db.commit()
    db.refresh(facility)

    return facility


@router.get(
    "/",
    response_model=list[ResourceFacilityResponse]
)
def get_resource_facilities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return (
        db.query(ResourceFacility)
        .filter(
            ResourceFacility.is_available.is_(True),
            ResourceFacility.available_capacity_kg > 0
        )
        .order_by(ResourceFacility.facility_name.asc())
        .all()
    )


@router.get(
    "/{facility_id}",
    response_model=ResourceFacilityResponse
)
def get_resource_facility(
    facility_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    facility = (
        db.query(ResourceFacility)
        .filter(
            ResourceFacility.id == facility_id,
            ResourceFacility.is_available.is_(True)
        )
        .first()
    )

    if facility is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource facility not found"
        )

    return facility
