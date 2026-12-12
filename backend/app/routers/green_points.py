
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.green_points import GreenPointTransaction
from app.schemas.green_points import (
    GreenPointTransactionResponse,
    GreenPointsBalance
)
from app.core.dependencies import get_current_user
from app.services.green_points_service import (
    get_green_points_balance
)


router = APIRouter(
    prefix="/api/green-points",
    tags=["Green Points and Rewards"]
)


# 1. GET CURRENT USER'S GREEN POINTS BALANCE

@router.get(
    "/balance",
    response_model=GreenPointsBalance
)
def get_my_green_points(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    return get_green_points_balance(
        db=db,
        user_id=current_user.id
    )


# 2. GET CURRENT USER'S REWARD HISTORY

@router.get(
    "/history",
    response_model=list[GreenPointTransactionResponse]
)
def get_my_reward_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    transactions = (
        db.query(GreenPointTransaction)
        .filter(
            GreenPointTransaction.user_id == current_user.id
        )
        .order_by(
            GreenPointTransaction.created_at.desc()
        )
        .all()
    )

    return transactions
