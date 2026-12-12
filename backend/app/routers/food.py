
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.food import FoodListing
from app.models.user import User
from app.schemas.food import FoodListingCreate, FoodListingResponse
from app.core.dependencies import get_current_user


router = APIRouter(
    prefix="/api/food",
    tags=["Surplus Food Rescue"]
)


@router.post(
    "/listings",
    response_model=FoodListingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_food_listing(
    food_data: FoodListingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "business":
        raise HTTPException(
            status_code=403,
            detail="Only registered businesses can list surplus food"
        )

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    expiry_at = food_data.expiry_at
    pickup_start = food_data.pickup_start
    pickup_end = food_data.pickup_end

    if expiry_at.tzinfo is not None:
        expiry_at = expiry_at.astimezone(timezone.utc).replace(tzinfo=None)

    if pickup_start.tzinfo is not None:
        pickup_start = pickup_start.astimezone(timezone.utc).replace(tzinfo=None)

    if pickup_end.tzinfo is not None:
        pickup_end = pickup_end.astimezone(timezone.utc).replace(tzinfo=None)

    if expiry_at <= now:
        raise HTTPException(
            status_code=400,
            detail="Expired food cannot be listed"
        )

    if pickup_start >= pickup_end:
        raise HTTPException(
            status_code=400,
            detail="Pickup start must be earlier than pickup end"
        )

    if pickup_end > expiry_at:
        raise HTTPException(
            status_code=400,
            detail="Pickup must finish before food expiry"
        )

    # Time-based dynamic discount
    remaining_hours = (
        expiry_at - now
    ).total_seconds() / 3600

    if remaining_hours <= 2:
        discount = Decimal("40.00")
    elif remaining_hours <= 6:
        discount = Decimal("30.00")
    elif remaining_hours <= 12:
        discount = Decimal("20.00")
    else:
        discount = Decimal("10.00")

    food_category = food_data.food_category.lower().strip()

    allowed_categories = {
        "prepared_food",
        "bakery",
        "fruits",
        "vegetables",
        "dairy",
        "packaged_food"
    }

    if food_category not in allowed_categories:
        raise HTTPException(
            status_code=400,
            detail="Invalid food category"
        )

    listing = FoodListing(
        business_id=current_user.id,
        food_name=food_data.food_name.strip(),
        description=food_data.description,
        food_category=food_category,
        quantity_available=food_data.quantity_available,
        quantity_unit=food_data.quantity_unit.strip().lower(),
        original_price=food_data.original_price,
        discount_percentage=discount,
        expiry_at=expiry_at,
        pickup_start=pickup_start,
        pickup_end=pickup_end,
        city=food_data.city.strip(),
        pickup_address=food_data.pickup_address.strip(),
        status="available",
        is_active=True
    )

    db.add(listing)
    db.commit()
    db.refresh(listing)

    return listing


@router.get(
    "/listings",
    response_model=list[FoodListingResponse]
)
def get_available_food(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    listings = (
        db.query(FoodListing)
        .filter(
            FoodListing.is_active.is_(True),
            FoodListing.status == "available",
            FoodListing.expiry_at > now,
            FoodListing.quantity_available > 0
        )
        .order_by(FoodListing.created_at.desc())
        .all()
    )

    return listings


@router.get(
    "/listings/{listing_id}",
    response_model=FoodListingResponse
)
def get_food_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    listing = (
        db.query(FoodListing)
        .filter(
            FoodListing.id == listing_id,
            FoodListing.is_active.is_(True),
            FoodListing.status == "available",
            FoodListing.expiry_at > datetime.now(timezone.utc).replace(tzinfo=None),
            FoodListing.quantity_available > 0
        )
        .first()
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Available food listing not found"
        )

    return listing
