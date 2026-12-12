from app.services.water_analyzer import analyze_water_reading
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.water import WaterReading
from app.models.community import Community
from app.models.user import User
from app.schemas.water import (
    WaterReadingCreate,
    WaterReadingResponse
)
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/api/water",
    tags=["WaterLoop AI"]
)


@router.post(
    "/readings",
    response_model=WaterReadingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_water_reading(
    reading_data: WaterReadingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Require at least one measurement.
    measurements = [
        reading_data.ph_value,
        reading_data.turbidity_ntu,
        reading_data.conductivity_us_cm,
        reading_data.temperature_c,
        reading_data.water_level_cm
    ]

    if all(value is None for value in measurements):
        raise HTTPException(
            status_code=400,
            detail="Provide at least one water measurement"
        )

    # Validate reading source.
    reading_source = reading_data.reading_source.lower().strip()

    if reading_source not in {"manual", "sample"}:
        raise HTTPException(
            status_code=400,
            detail="Reading source must be manual or sample"
        )

    # Validate community if provided.
    if reading_data.community_id is not None:
        community = (
            db.query(Community)
            .filter(
                Community.id == reading_data.community_id,
                Community.is_active.is_(True)
            )
            .first()
        )

        if community is None:
            raise HTTPException(
                status_code=404,
                detail="Community not found"
            )

    recorded_at = reading_data.recorded_at

    if recorded_at.tzinfo is not None:
        recorded_at = recorded_at.astimezone(
            timezone.utc
        ).replace(tzinfo=None)

    reading = WaterReading(
        user_id=current_user.id,
        community_id=reading_data.community_id,
        location_name=reading_data.location_name.strip(),
        water_source=reading_data.water_source.lower().strip(),
        ph_value=reading_data.ph_value,
        turbidity_ntu=reading_data.turbidity_ntu,
        conductivity_us_cm=reading_data.conductivity_us_cm,
        temperature_c=reading_data.temperature_c,
        water_level_cm=reading_data.water_level_cm,
        reading_source=reading_source,
        notes=reading_data.notes,
        recorded_at=recorded_at
    )

    db.add(reading)
    db.commit()
    db.refresh(reading)

    return reading


@router.get(
    "/readings",
    response_model=list[WaterReadingResponse]
)
def get_water_readings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    readings = (
        db.query(WaterReading)
        .filter(
            WaterReading.user_id == current_user.id
        )
        .order_by(WaterReading.recorded_at.desc())
        .all()
    )

    return readings


@router.get(
    "/readings/{reading_id}",
    response_model=WaterReadingResponse
)
def get_water_reading(
    reading_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reading = (
        db.query(WaterReading)
        .filter(
            WaterReading.id == reading_id,
            WaterReading.user_id == current_user.id
        )
        .first()
    )

    if reading is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Water reading not found"
        )

    return reading

@router.get("/readings/{reading_id}/analysis")
def analyze_saved_water_reading(
    reading_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reading = (
        db.query(WaterReading)
        .filter(
            WaterReading.id == reading_id,
            WaterReading.user_id == current_user.id
        )
        .first()
    )

    if reading is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Water reading not found"
        )

    return analyze_water_reading(reading)
