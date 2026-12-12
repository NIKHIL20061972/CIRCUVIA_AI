
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.resource_listing import ResourceListing
from app.models.community import Community
from app.models.user import User
from app.schemas.resource_listing import (
    ResourceListingCreate,
    ResourceListingResponse
)
from app.core.dependencies import get_current_user
from app.services.resource_exchange_matcher import (
    match_resource_exchange
)


router = APIRouter(
    prefix="/api/exchange",
    tags=["Community Circular Exchange"]
)


ALLOWED_CATEGORIES = {
    "paper", "cardboard", "plastic", "metal", "glass",
    "textiles", "electronics", "furniture", "wood",
    "organic", "other"
}

ALLOWED_LISTING_TYPES = {"offer", "request"}

ALLOWED_CONDITIONS = {
    "new", "usable", "repairable", "recyclable"
}

ALLOWED_PREFERENCES = {"free", "swap", "sale"}


# 1. CREATE RESOURCE LISTING

@router.post(
    "/listings",
    response_model=ResourceListingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_resource_listing(
    listing_data: ResourceListingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    category = listing_data.resource_category.lower().strip()
    listing_type = listing_data.listing_type.lower().strip()
    condition = listing_data.item_condition.lower().strip()
    preference = listing_data.exchange_preference.lower().strip()

    if category not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=400, detail="Invalid resource category")

    if listing_type not in ALLOWED_LISTING_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Listing type must be offer or request"
        )

    if condition not in ALLOWED_CONDITIONS:
        raise HTTPException(status_code=400, detail="Invalid item condition")

    if preference not in ALLOWED_PREFERENCES:
        raise HTTPException(status_code=400, detail="Invalid exchange preference")

    if listing_data.community_id is not None:
        community = (
            db.query(Community)
            .filter(
                Community.id == listing_data.community_id,
                Community.is_active.is_(True)
            )
            .first()
        )

        if community is None:
            raise HTTPException(status_code=404, detail="Community not found")

    listing = ResourceListing(
        user_id=current_user.id,
        community_id=listing_data.community_id,
        title=listing_data.title.strip(),
        description=listing_data.description,
        resource_category=category,
        listing_type=listing_type,
        quantity=listing_data.quantity,
        quantity_unit=listing_data.quantity_unit.strip().lower(),
        item_condition=condition,
        exchange_preference=preference,
        city=listing_data.city.strip(),
        address=listing_data.address.strip(),
        status="available",
        is_active=True
    )

    db.add(listing)
    db.commit()
    db.refresh(listing)

    return listing


# 2. GET ALL AVAILABLE RESOURCE LISTINGS

@router.get(
    "/listings",
    response_model=list[ResourceListingResponse]
)
def get_resource_listings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return (
        db.query(ResourceListing)
        .filter(
            ResourceListing.is_active.is_(True),
            ResourceListing.status == "available"
        )
        .order_by(ResourceListing.created_at.desc())
        .all()
    )


# 3. GET INDIVIDUAL RESOURCE LISTING

@router.get(
    "/listings/{listing_id}",
    response_model=ResourceListingResponse
)
def get_resource_listing(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    listing = (
        db.query(ResourceListing)
        .filter(
            ResourceListing.id == listing_id,
            ResourceListing.is_active.is_(True),
            ResourceListing.status == "available"
        )
        .first()
    )

    if listing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource listing not found"
        )

    return listing


# 4. UPDATE OWN LISTING QUANTITY UNIT

@router.patch("/listings/{listing_id}/unit")
def update_listing_quantity_unit(
    listing_id: int,
    quantity_unit: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    listing = (
        db.query(ResourceListing)
        .filter(
            ResourceListing.id == listing_id,
            ResourceListing.user_id == current_user.id,
            ResourceListing.is_active.is_(True),
            ResourceListing.status == "available"
        )
        .first()
    )

    if listing is None:
        raise HTTPException(
            status_code=404,
            detail="Active listing not found or you do not own this listing"
        )

    normalized_unit = quantity_unit.strip().lower()

    if not normalized_unit or len(normalized_unit) > 20:
        raise HTTPException(
            status_code=400,
            detail="Quantity unit must contain between 1 and 20 characters"
        )

    listing.quantity_unit = normalized_unit

    db.commit()
    db.refresh(listing)

    return {
        "message": "Listing quantity unit updated successfully",
        "listing_id": listing.id,
        "quantity": float(listing.quantity),
        "quantity_unit": listing.quantity_unit
    }


# 5. INTELLIGENT RESOURCE EXCHANGE MATCHING

@router.get("/listings/{listing_id}/matches")
def find_resource_matches(
    listing_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    request_listing = (
        db.query(ResourceListing)
        .filter(
            ResourceListing.id == listing_id,
            ResourceListing.user_id == current_user.id,
            ResourceListing.is_active.is_(True),
            ResourceListing.status == "available"
        )
        .first()
    )

    if request_listing is None:
        raise HTTPException(
            status_code=404,
            detail="Resource request not found"
        )

    if request_listing.listing_type != "request":
        raise HTTPException(
            status_code=400,
            detail="Matching is available only for resource requests"
        )

    available_offers = (
        db.query(ResourceListing)
        .filter(
            ResourceListing.listing_type == "offer",
            ResourceListing.resource_category == request_listing.resource_category,
            ResourceListing.is_active.is_(True),
            ResourceListing.status == "available",
            ResourceListing.user_id != current_user.id
        )
        .all()
    )

    result = match_resource_exchange(
        request_listing=request_listing,
        available_offers=available_offers
    )

    return result
