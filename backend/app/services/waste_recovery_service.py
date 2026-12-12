
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.waste_recovery import WasteRecovery
from app.models.resource_facility import ResourceFacility
from app.models.waste import WasteClassification

from app.services.green_points_service import (
    award_green_points
)

from app.services.environmental_impact_service import (
    record_environmental_impact
)


def verify_waste_recovery(
    db: Session,
    recovery: WasteRecovery,
    verified_by: int,
    verification_notes: str | None = None
):
    """
    Verify a waste recovery activity and record its rewards
    and environmental impact.

    All operations are committed together by the API router.
    """

    if recovery.status == "verified":
        raise ValueError("Waste recovery is already verified")

    if recovery.status != "pending":
        raise ValueError("Invalid waste recovery status")

    facility = (
        db.query(ResourceFacility)
        .filter(
            ResourceFacility.id == recovery.facility_id
        )
        .with_for_update()
        .first()
    )

    if facility is None:
        raise ValueError("Recovery facility not found")

    if not facility.is_available:
        raise ValueError("Recovery facility is unavailable")

    if facility.available_capacity_kg < recovery.quantity_kg:
        raise ValueError("Insufficient facility capacity")

    classification = (
        db.query(WasteClassification)
        .filter(
            WasteClassification.id == recovery.classification_id,
            WasteClassification.user_id == recovery.user_id
        )
        .first()
    )

    if classification is None:
        raise ValueError("Waste classification not found")

    if (
        classification.confirmed_category
        and classification.confirmed_category.lower()
        != recovery.waste_category.lower()
    ):
        raise ValueError("Recovery category does not match confirmed category")

    # Update recovery status.
    recovery.status = "verified"
    recovery.verified_by = verified_by
    recovery.verification_notes = verification_notes
    recovery.verified_at = datetime.now(timezone.utc).replace(tzinfo=None)

    # Deduct verified quantity from facility capacity.
    facility.available_capacity_kg -= recovery.quantity_kg

    if facility.available_capacity_kg <= 0:
        facility.available_capacity_kg = 0
        facility.is_available = False

    # Award Green Points for verified recycling.
    award_green_points(
        db=db,
        user_id=recovery.user_id,
        activity_type="waste_recycled",
        description=(
            f"Verified recycling of {recovery.quantity_kg} kg "
            f"of {recovery.waste_category}"
        ),
        reference_id=recovery.id
    )

    # Record environmental contribution.
    record_environmental_impact(
        db=db,
        user_id=recovery.user_id,
        activity_type="waste_recycled",
        community_id=None,
        waste_diverted_kg=recovery.quantity_kg,
        description=(
            f"Verified recovery of {recovery.quantity_kg} kg "
            f"of {recovery.waste_category}"
        ),
        reference_id=recovery.id
    )

    db.flush()

    return recovery
