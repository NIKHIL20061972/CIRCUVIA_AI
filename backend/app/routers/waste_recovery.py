
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.user import User
from app.models.waste import WasteClassification
from app.models.resource_facility import ResourceFacility
from app.models.waste_recovery import WasteRecovery

from app.schemas.waste_recovery import (
    WasteRecoveryCreate,
    WasteRecoveryResponse,
    WasteRecoveryVerification
)

from app.core.dependencies import get_current_user

from app.services.waste_recovery_service import (
    verify_waste_recovery
)


router = APIRouter(
    prefix="/api/waste-recovery",
    tags=["Waste Recovery Verification"]
)


# 1. SUBMIT A WASTE RECOVERY RECORD

@router.post(
    "/",
    response_model=WasteRecoveryResponse,
    status_code=status.HTTP_201_CREATED
)
def create_waste_recovery(
    recovery_data: WasteRecoveryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    classification = (
        db.query(WasteClassification)
        .filter(
            WasteClassification.id == recovery_data.classification_id,
            WasteClassification.user_id == current_user.id
        )
        .first()
    )

    if classification is None:
        raise HTTPException(
            status_code=404,
            detail="Waste classification not found"
        )

    category = (
        classification.confirmed_category
        or classification.predicted_category
    ).lower().strip()

    facility = (
        db.query(ResourceFacility)
        .filter(
            ResourceFacility.id == recovery_data.facility_id,
            ResourceFacility.is_available.is_(True)
        )
        .first()
    )

    if facility is None:
        raise HTTPException(
            status_code=404,
            detail="Available recovery facility not found"
        )

    accepted_categories = [
        item.strip().lower()
        for item in facility.accepted_categories.split(",")
    ]

    if category not in accepted_categories:
        raise HTTPException(
            status_code=400,
            detail="Facility does not accept this waste category"
        )

    if facility.available_capacity_kg < recovery_data.quantity_kg:
        raise HTTPException(
            status_code=400,
            detail="Insufficient facility capacity"
        )

    existing_recovery = (
        db.query(WasteRecovery)
        .filter(
            WasteRecovery.classification_id == classification.id
        )
        .first()
    )

    if existing_recovery is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "A waste recovery record already exists "
                "for this classification"
            )
        )

    recovery = WasteRecovery(
        classification_id=classification.id,
        user_id=current_user.id,
        facility_id=facility.id,
        waste_category=category,
        quantity_kg=recovery_data.quantity_kg,
        status="pending"
    )

    db.add(recovery)

    try:
        db.commit()
        db.refresh(recovery)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create waste recovery record"
        )

    return recovery


# 2. GET CURRENT USER'S RECOVERY HISTORY

@router.get(
    "/history",
    response_model=list[WasteRecoveryResponse]
)
def get_my_waste_recoveries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return (
        db.query(WasteRecovery)
        .filter(
            WasteRecovery.user_id == current_user.id
        )
        .order_by(
            WasteRecovery.created_at.desc()
        )
        .all()
    )


# 3. VERIFY A WASTE RECOVERY ACTIVITY

@router.post(
    "/{recovery_id}/verify",
    response_model=WasteRecoveryResponse
)
def verify_recovery(
    recovery_id: int,
    verification_data: WasteRecoveryVerification,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    recovery = (
        db.query(WasteRecovery)
        .filter(
            WasteRecovery.id == recovery_id
        )
        .with_for_update()
        .first()
    )

    if recovery is None:
        raise HTTPException(
            status_code=404,
            detail="Waste recovery record not found"
        )

    facility = (
        db.query(ResourceFacility)
        .filter(
            ResourceFacility.id == recovery.facility_id
        )
        .first()
    )

    if facility is None:
        raise HTTPException(
            status_code=404,
            detail="Recovery facility not found"
        )

    # Only the facility owner can verify recovery.
    if facility.owner_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="Only the facility owner can verify this recovery"
        )

    try:
        verified_recovery = verify_waste_recovery(
            db=db,
            recovery=recovery,
            verified_by=current_user.id,
            verification_notes=verification_data.verification_notes
        )

        db.commit()
        db.refresh(verified_recovery)

        return verified_recovery

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to verify waste recovery"
        )
