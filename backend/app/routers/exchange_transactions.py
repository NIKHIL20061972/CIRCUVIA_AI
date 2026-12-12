
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db

from app.models.user import User
from app.models.resource_listing import ResourceListing
from app.models.exchange_transaction import ExchangeTransaction

from app.schemas.exchange_transaction import (
    ExchangeTransactionCreate,
    ExchangeTransactionResponse
)

from app.core.dependencies import get_current_user

from app.services.exchange_transaction_service import (
    complete_exchange_transaction
)


router = APIRouter(
    prefix="/api/exchange/transactions",
    tags=["Exchange Transactions"]
)


# 1. CREATE EXCHANGE TRANSACTION

@router.post(
    "/",
    response_model=ExchangeTransactionResponse,
    status_code=status.HTTP_201_CREATED
)
def create_exchange_transaction(
    transaction_data: ExchangeTransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if (
        transaction_data.offer_listing_id
        == transaction_data.request_listing_id
    ):
        raise HTTPException(
            status_code=400,
            detail="Offer and request must be different listings"
        )

    try:
        listings = (
            db.query(ResourceListing)
            .filter(
                ResourceListing.id.in_([
                    transaction_data.offer_listing_id,
                    transaction_data.request_listing_id
                ])
            )
            .order_by(ResourceListing.id.asc())
            .with_for_update()
            .all()
        )

        listing_map = {
            listing.id: listing
            for listing in listings
        }

        offer = listing_map.get(
            transaction_data.offer_listing_id
        )

        request = listing_map.get(
            transaction_data.request_listing_id
        )

        if offer is None or request is None:
            raise HTTPException(
                status_code=404,
                detail="Offer or request listing not found"
            )

        if offer.listing_type != "offer":
            raise HTTPException(
                status_code=400,
                detail="First listing must be an offer"
            )

        if request.listing_type != "request":
            raise HTTPException(
                status_code=400,
                detail="Second listing must be a request"
            )

        if (
            not offer.is_active
            or offer.status != "available"
            or not request.is_active
            or request.status != "available"
        ):
            raise HTTPException(
                status_code=400,
                detail="One of the listings is no longer available"
            )

        if offer.user_id == current_user.id:
            raise HTTPException(
                status_code=400,
                detail="You cannot create a transaction for your own offer"
            )

        if request.user_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="You can only create transactions for your own requests"
            )

        if offer.user_id == request.user_id:
            raise HTTPException(
                status_code=400,
                detail="Offer and request must belong to different users"
            )

        if offer.resource_category != request.resource_category:
            raise HTTPException(
                status_code=400,
                detail="Resource categories do not match"
            )

        if offer.city.lower().strip() != request.city.lower().strip():
            raise HTTPException(
                status_code=400,
                detail="Offer and request must be in the same city"
            )

        if offer.item_condition != request.item_condition:
            raise HTTPException(
                status_code=400,
                detail="Resource conditions do not match"
            )

        if offer.exchange_preference != request.exchange_preference:
            raise HTTPException(
                status_code=400,
                detail="Exchange preferences do not match"
            )

        offer_unit = offer.quantity_unit.lower().strip()
        request_unit = request.quantity_unit.lower().strip()

        if offer_unit != request_unit:
            raise HTTPException(
                status_code=400,
                detail="Resource quantity units do not match"
            )

        quantity = transaction_data.quantity

        if quantity > offer.quantity:
            raise HTTPException(
                status_code=400,
                detail="Insufficient quantity in the resource offer"
            )

        if quantity > request.quantity:
            raise HTTPException(
                status_code=400,
                detail="Requested quantity is too large"
            )

        transaction = ExchangeTransaction(
            offer_listing_id=offer.id,
            request_listing_id=request.id,
            requester_id=current_user.id,
            provider_id=offer.user_id,
            quantity=quantity,
            quantity_unit=offer_unit,
            status="pending",
            notes=transaction_data.notes
        )

        db.add(transaction)
        db.commit()
        db.refresh(transaction)

        return transaction

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to create exchange transaction"
        )


# 2. GET CURRENT USER'S TRANSACTIONS

@router.get(
    "/my-transactions",
    response_model=list[ExchangeTransactionResponse]
)
def get_my_exchange_transactions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return (
        db.query(ExchangeTransaction)
        .filter(
            (
                ExchangeTransaction.requester_id == current_user.id
            )
            |
            (
                ExchangeTransaction.provider_id == current_user.id
            )
        )
        .order_by(
            ExchangeTransaction.created_at.desc()
        )
        .all()
    )


# 3. ACCEPT EXCHANGE REQUEST

@router.post(
    "/{transaction_id}/accept",
    response_model=ExchangeTransactionResponse
)
def accept_exchange_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        transaction = (
            db.query(ExchangeTransaction)
            .filter(
                ExchangeTransaction.id == transaction_id
            )
            .with_for_update()
            .first()
        )

        if transaction is None:
            raise HTTPException(
                status_code=404,
                detail="Exchange transaction not found"
            )

        if transaction.provider_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Only the resource provider can accept this request"
            )

        if transaction.status != "pending":
            raise HTTPException(
                status_code=400,
                detail="Transaction is not pending"
            )

        listings = (
            db.query(ResourceListing)
            .filter(
                ResourceListing.id.in_([
                    transaction.offer_listing_id,
                    transaction.request_listing_id
                ])
            )
            .order_by(ResourceListing.id.asc())
            .with_for_update()
            .all()
        )

        listing_map = {
            listing.id: listing
            for listing in listings
        }

        offer = listing_map.get(transaction.offer_listing_id)
        request = listing_map.get(transaction.request_listing_id)

        if offer is None or request is None:
            raise HTTPException(
                status_code=404,
                detail="Exchange listing not found"
            )

        if (
            not offer.is_active
            or offer.status != "available"
            or not request.is_active
            or request.status != "available"
        ):
            raise HTTPException(
                status_code=400,
                detail="One of the exchange listings is unavailable"
            )

        if (
            offer.quantity_unit.lower().strip()
            != transaction.quantity_unit.lower().strip()
        ):
            raise HTTPException(
                status_code=400,
                detail="Offer quantity unit has changed"
            )

        # Calculate quantities already committed to accepted
        # transactions for this offer.
        committed_offer_quantity = (
            db.query(
                func.coalesce(
                    func.sum(ExchangeTransaction.quantity),
                    0
                )
            )
            .filter(
                ExchangeTransaction.offer_listing_id == offer.id,
                ExchangeTransaction.status == "accepted"
            )
            .scalar()
        )

        committed_request_quantity = (
            db.query(
                func.coalesce(
                    func.sum(ExchangeTransaction.quantity),
                    0
                )
            )
            .filter(
                ExchangeTransaction.request_listing_id == request.id,
                ExchangeTransaction.status == "accepted"
            )
            .scalar()
        )

        if (
            committed_offer_quantity + transaction.quantity
            > offer.quantity
        ):
            raise HTTPException(
                status_code=400,
                detail="Insufficient uncommitted offer quantity"
            )

        if (
            committed_request_quantity + transaction.quantity
            > request.quantity
        ):
            raise HTTPException(
                status_code=400,
                detail="The requested quantity is already committed"
            )

        transaction.status = "accepted"

        db.commit()
        db.refresh(transaction)

        return transaction

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to accept exchange transaction"
        )


# 4. CONFIRM EXCHANGE HANDOVER

@router.post("/{transaction_id}/confirm")
def confirm_exchange_transaction(
    transaction_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    try:
        transaction = (
            db.query(ExchangeTransaction)
            .filter(
                ExchangeTransaction.id == transaction_id
            )
            .with_for_update()
            .first()
        )

        if transaction is None:
            raise HTTPException(
                status_code=404,
                detail="Exchange transaction not found"
            )

        if current_user.id not in {
            transaction.requester_id,
            transaction.provider_id
        }:
            raise HTTPException(
                status_code=403,
                detail="You are not a participant in this exchange"
            )

        result = complete_exchange_transaction(
            db=db,
            transaction=transaction,
            confirmed_by=current_user.id
        )

        db.commit()

        return result

    except ValueError as error:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to confirm exchange transaction"
        )
