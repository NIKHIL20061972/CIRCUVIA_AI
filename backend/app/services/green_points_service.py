
from sqlalchemy.orm import Session

from app.models.green_points import GreenPointTransaction


# Server-controlled reward rules.
# Users cannot choose their own reward values.
REWARD_RULES = {
    "waste_recycled": 20,
    "food_rescued": 25,
    "resource_reused": 15,
    "water_saved": 10
}


def award_green_points(
    db: Session,
    user_id: int,
    activity_type: str,
    description: str,
    reference_id: int | None = None
):
    """
    Award Green Points for a verified sustainable activity.

    This function should only be called by backend workflows
    after the corresponding activity has been verified.
    """

    activity_type = activity_type.lower().strip()

    if activity_type not in REWARD_RULES:
        raise ValueError("Invalid Green Points activity type")

    points = REWARD_RULES[activity_type]

    # Prevent duplicate rewards for the same activity reference.
    if reference_id is not None:
        existing_transaction = (
            db.query(GreenPointTransaction)
            .filter(
                GreenPointTransaction.user_id == user_id,
                GreenPointTransaction.activity_type == activity_type,
                GreenPointTransaction.reference_id == reference_id,
                GreenPointTransaction.transaction_type == "earned"
            )
            .first()
        )

        if existing_transaction:
            return existing_transaction

    transaction = GreenPointTransaction(
        user_id=user_id,
        activity_type=activity_type,
        points=points,
        transaction_type="earned",
        description=description,
        reference_id=reference_id
    )

    db.add(transaction)
    db.flush()

    return transaction


def get_green_points_balance(
    db: Session,
    user_id: int
):
    """
    Calculate the user's current Green Points balance.
    """

    transactions = (
        db.query(GreenPointTransaction)
        .filter(
            GreenPointTransaction.user_id == user_id
        )
        .all()
    )

    total_earned = sum(
        transaction.points
        for transaction in transactions
        if transaction.transaction_type == "earned"
    )

    total_spent = sum(
        transaction.points
        for transaction in transactions
        if transaction.transaction_type == "spent"
    )

    return {
        "user_id": user_id,
        "total_points_earned": total_earned,
        "total_points_spent": total_spent,
        "current_balance": total_earned - total_spent
    }
s