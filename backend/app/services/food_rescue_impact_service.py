
from sqlalchemy.orm import Session

from app.models.food_reservation import FoodReservation

from app.services.green_points_service import (
    award_green_points
)

from app.services.environmental_impact_service import (
    record_environmental_impact
)


def record_verified_food_rescue(
    db: Session,
    reservation: FoodReservation
):
    """
    Award Green Points and record environmental impact
    after a business confirms food collection.

    The reservation status must already be 'collected'.
    All database changes are committed by the calling router.
    """

    if reservation.status != "collected":
        raise ValueError(
            "Food must be collected before rewards are awarded"
        )

    listing = reservation.listing

    quantity = float(reservation.quantity_reserved)
    unit = listing.quantity_unit.lower().strip()

    # Convert to kilograms only when the unit supports it.
    if unit in {"kg", "kilogram", "kilograms"}:
        rescued_quantity_kg = quantity

    elif unit in {"g", "gram", "grams"}:
        rescued_quantity_kg = quantity / 1000

    else:
        # Servings and other non-weight units cannot be
        # reliably converted into kilograms.
        rescued_quantity_kg = 0

    # Award points to the household or NGO that collected food.
    award_green_points(
        db=db,
        user_id=reservation.user_id,
        activity_type="food_rescued",
        description=(
            f"Collected {quantity} {unit} of "
            f"{listing.food_name}"
        ),
        reference_id=reservation.id
    )

    # Record the verified food rescue activity.
    record_environmental_impact(
        db=db,
        user_id=reservation.user_id,
        activity_type="food_rescued",
        community_id=None,
        food_rescued_kg=rescued_quantity_kg,
        description=(
            f"Verified collection of {quantity} {unit} "
            f"of {listing.food_name}"
        ),
        reference_id=reservation.id
    )

    db.flush()

    return {
        "reservation_id": reservation.id,
        "user_id": reservation.user_id,
        "food_name": listing.food_name,
        "quantity_collected": quantity,
        "quantity_unit": unit,
        "food_rescued_kg": rescued_quantity_kg,
        "green_points_awarded": 25
    }
