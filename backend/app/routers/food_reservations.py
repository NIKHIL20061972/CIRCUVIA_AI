
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.models.food import FoodListing
from app.models.food_reservation import FoodReservation
from app.models.user import User

from app.schemas.food_reservation import (
    FoodReservationCreate,
    FoodReservationResponse
)

from app.core.dependencies import get_current_user

from app.services.food_rescue_impact_service import (
    record_verified_food_rescue
)


router = APIRouter(
    prefix="/api/food/reservations",
    tags=["Food Reservations"]
)


# 1. CREATE FOOD RESERVATION

@router.post(
    "/",
    response_model=FoodReservationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_food_reservation(
    reservation_data: FoodReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role not in {"household", "ngo"}:
        raise HTTPException(
            status_code=403,
            detail="Only households and NGOs can reserve food"
        )

    try:
        now = datetime.now(timezone.utc).replace(tzinfo=None)

        listing = (
            db.query(FoodListing)
            .filter(
                FoodListing.id == reservation_data.listing_id
            )
            .with_for_update()
            .first()
        )

        if listing is None:
            raise HTTPException(
                status_code=404,
                detail="Food listing not found"
            )

        if listing.business_id == current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Businesses cannot reserve their own food"
            )

        if (
            not listing.is_active
            or listing.status != "available"
            or listing.expiry_at <= now
            or listing.pickup_end <= now
        ):
            raise HTTPException(
                status_code=400,
                detail="This food listing is no longer available"
            )

        requested_quantity = reservation_data.quantity_reserved

        if requested_quantity > listing.quantity_available:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Only {listing.quantity_available} "
                    f"{listing.quantity_unit} are available"
                )
            )

        reservation = FoodReservation(
            listing_id=listing.id,
            user_id=current_user.id,
            quantity_reserved=requested_quantity,
            status="reserved"
        )

        listing.quantity_available -= requested_quantity

        if listing.quantity_available == 0:
            listing.status = "reserved_out"

        db.add(reservation)
        db.commit()
        db.refresh(reservation)

        return reservation

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create food reservation"
        )


# 2. GET RESERVATIONS BASED ON USER ROLE

@router.get(
    "/my-reservations",
    response_model=list[FoodReservationResponse]
)
def get_my_food_reservations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(FoodReservation)

    if current_user.role == "business":

        # Businesses see reservations made for their own listings.
        reservations = (
            query
            .join(
                FoodListing,
                FoodReservation.listing_id == FoodListing.id
            )
            .filter(
                FoodListing.business_id == current_user.id
            )
            .order_by(
                FoodReservation.reserved_at.desc()
            )
            .all()
        )

    else:

        # Households and NGOs see reservations they created.
        reservations = (
            query
            .filter(
                FoodReservation.user_id == current_user.id
            )
            .order_by(
                FoodReservation.reserved_at.desc()
            )
            .all()
        )

    return reservations


# 3. CONFIRM FOOD COLLECTION AND RECORD IMPACT

@router.post(
    "/{reservation_id}/collect",
    response_model=FoodReservationResponse
)
def mark_food_as_collected(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "business":
        raise HTTPException(
            status_code=403,
            detail="Only businesses can confirm food collection"
        )

    try:
        reservation = (
            db.query(FoodReservation)
            .filter(
                FoodReservation.id == reservation_id
            )
            .with_for_update()
            .first()
        )

        if reservation is None:
            raise HTTPException(
                status_code=404,
                detail="Food reservation not found"
            )

        if reservation.listing.business_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You cannot update another business's reservation"
            )

        if reservation.status != "reserved":
            raise HTTPException(
                status_code=400,
                detail="This reservation has already been processed"
            )

        # Mark food as collected.
        reservation.status = "collected"

        reservation.collected_at = (
            datetime.now(timezone.utc).replace(tzinfo=None)
        )

        # Award Green Points and record environmental impact.
        record_verified_food_rescue(
            db=db,
            reservation=reservation
        )

        # Commit collection, rewards and impact together.
        db.commit()
        db.refresh(reservation)

        return reservation

    except HTTPException:
        db.rollback()
        raise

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
            detail="Unable to confirm food collection and record impact"
        )
