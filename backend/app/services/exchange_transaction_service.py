
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.exchange_transaction import ExchangeTransaction
from app.models.resource_listing import ResourceListing

from app.services.green_points_service import award_green_points
from app.services.environmental_impact_service import record_environmental_impact


def current_utc_time():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def complete_exchange_transaction(
    db: Session,
    transaction: ExchangeTransaction,
    confirmed_by: int
):
    """
    Complete an exchange only after provider acceptance
    and confirmation by both participants.
    """

    if transaction.status != "accepted":
        raise ValueError(
            "The provider must accept the exchange before confirmation"
        )

    now = current_utc_time()

    if confirmed_by == transaction.requester_id:
        if transaction.requester_confirmed_at is not None:
            raise ValueError("Requester has already confirmed this exchange")

        transaction.requester_confirmed_at = now

    elif confirmed_by == transaction.provider_id:
        if transaction.provider_confirmed_at is not None:
            raise ValueError("Provider has already confirmed this exchange")

        transaction.provider_confirmed_at = now

    else:
        raise ValueError(
            "Only exchange participants can confirm this transaction"
        )

    if (
        transaction.requester_confirmed_at is None
        or transaction.provider_confirmed_at is None
    ):
        db.flush()

        return {
            "completed": False,
            "status": "accepted",
            "message": "Confirmation recorded. Waiting for the other participant."
        }

    offer = (
        db.query(ResourceListing)
        .filter(ResourceListing.id == transaction.offer_listing_id)
        .with_for_update()
        .first()
    )

    request = (
        db.query(ResourceListing)
        .filter(ResourceListing.id == transaction.request_listing_id)
        .with_for_update()
        .first()
    )

    if offer is None or request is None:
        raise ValueError("Exchange listing not found")

    if (
        offer.listing_type != "offer"
        or request.listing_type != "request"
    ):
        raise ValueError("Invalid exchange listing types")

    if (
        not offer.is_active
        or offer.status != "available"
        or not request.is_active
        or request.status != "available"
    ):
        raise ValueError("One of the exchange listings is unavailable")

    if offer.resource_category != request.resource_category:
        raise ValueError("Resource categories do not match")

    if (
        offer.quantity_unit.lower().strip()
        != transaction.quantity_unit.lower().strip()
        or request.quantity_unit.lower().strip()
        != transaction.quantity_unit.lower().strip()
    ):
        raise ValueError("Resource quantity units do not match")

    if (
        offer.quantity < transaction.quantity
        or request.quantity < transaction.quantity
    ):
        raise ValueError("Insufficient remaining listing quantity")

    transaction.status = "completed"
    transaction.completed_at = now

    offer.quantity -= transaction.quantity

    if offer.quantity <= 0:
        offer.quantity = 0
        offer.status = "completed"
        offer.is_active = False

    request.quantity -= transaction.quantity

    if request.quantity <= 0:
        request.quantity = 0
        request.status = "completed"
        request.is_active = False

    participants = {
        transaction.requester_id,
        transaction.provider_id
    }

    for participant_id in participants:
        award_green_points(
            db=db,
            user_id=participant_id,
            activity_type="resource_reused",
            description=(
                f"Completed reuse exchange of {transaction.quantity} "
                f"{transaction.quantity_unit} of {offer.resource_category}"
            ),
            reference_id=transaction.id
        )

    unit = transaction.quantity_unit.lower().strip()

    if unit in {"kg", "kilogram", "kilograms"}:
        reused_quantity_kg = float(transaction.quantity)
    elif unit in {"g", "gram", "grams"}:
        reused_quantity_kg = float(transaction.quantity) / 1000
    else:
        reused_quantity_kg = 0

    for participant_id in participants:
        record_environmental_impact(
            db=db,
            user_id=participant_id,
            community_id=request.community_id,
            activity_type="resource_reused",
            resources_reused_kg=reused_quantity_kg,
            description=(
                f"Completed resource exchange: {transaction.quantity} "
                f"{unit} of {offer.resource_category}"
            ),
            reference_id=transaction.id
        )

    db.flush()

    return {
        "completed": True,
        "status": "completed",
        "transaction_id": transaction.id,
        "quantity_exchanged": float(transaction.quantity),
        "quantity_unit": transaction.quantity_unit,
        "resources_reused_kg": reused_quantity_kg,
        "green_points_per_participant": 15,
        "message": "Exchange completed and impact recorded."
    }
