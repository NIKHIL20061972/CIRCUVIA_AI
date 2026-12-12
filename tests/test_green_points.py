"""Green Points totals: earned, spent, balance and reward-rule values."""

import pytest

from app.models.green_points import GreenPointTransaction
from app.services.green_points_service import (
    REWARD_RULES,
    award_green_points,
    get_green_points_balance,
)


def _balance(client, user) -> dict:
    response = client.get("/api/green-points/balance", headers=user["headers"])
    assert response.status_code == 200, response.text
    return response.json()


def test_balance_for_a_new_user_is_zero(client, make_user):
    user = make_user()

    body = _balance(client, user)

    assert body == {
        "user_id": user["id"],
        "total_points_earned": 0,
        "total_points_spent": 0,
        "current_balance": 0,
    }


def test_balance_requires_authentication(client):
    response = client.get("/api/green-points/balance")

    assert response.status_code == 401


@pytest.mark.parametrize("activity_type, expected_points", sorted(REWARD_RULES.items()))
def test_reward_rules_award_their_documented_values(
    client, db_session, make_user, activity_type, expected_points
):
    user = make_user()

    award_green_points(
        db=db_session,
        user_id=user["id"],
        activity_type=activity_type,
        description=f"{activity_type} test",
    )
    db_session.commit()

    assert _balance(client, user)["total_points_earned"] == expected_points


def test_earned_and_spent_are_totalled_separately(client, db_session, make_user):
    user = make_user()

    award_green_points(
        db=db_session,
        user_id=user["id"],
        activity_type="waste_recycled",
        description="Verified recycling",
        reference_id=101,
    )
    db_session.add(
        GreenPointTransaction(
            user_id=user["id"],
            activity_type="reward_redemption",
            points=8,
            transaction_type="spent",
            description="Redeemed 8 points",
        )
    )
    db_session.commit()

    body = _balance(client, user)

    assert body["total_points_earned"] == REWARD_RULES["waste_recycled"]
    assert body["total_points_spent"] == 8
    assert body["current_balance"] == REWARD_RULES["waste_recycled"] - 8


def test_balance_never_goes_below_earned_minus_spent(client, db_session, make_user):
    user = make_user()

    award_green_points(
        db=db_session,
        user_id=user["id"],
        activity_type="water_saved",
        description="Water saved",
    )
    db_session.add(
        GreenPointTransaction(
            user_id=user["id"],
            activity_type="reward_redemption",
            points=25,
            transaction_type="spent",
            description="Overspent",
        )
    )
    db_session.commit()

    body = _balance(client, user)

    assert body["total_points_earned"] == REWARD_RULES["water_saved"]
    assert body["total_points_spent"] == 25
    assert body["current_balance"] == REWARD_RULES["water_saved"] - 25


def test_same_activity_reference_is_awarded_only_once(client, db_session, make_user):
    user = make_user()

    first = award_green_points(
        db=db_session,
        user_id=user["id"],
        activity_type="waste_recycled",
        description="Verified recycling",
        reference_id=42,
    )
    second = award_green_points(
        db=db_session,
        user_id=user["id"],
        activity_type="waste_recycled",
        description="Verified recycling",
        reference_id=42,
    )
    db_session.commit()

    assert first.id == second.id
    rows = (
        db_session.query(GreenPointTransaction)
        .filter(GreenPointTransaction.user_id == user["id"])
        .count()
    )
    assert rows == 1
    assert _balance(client, user)["total_points_earned"] == REWARD_RULES["waste_recycled"]


def test_unknown_activity_type_is_rejected(db_session, make_user):
    user = make_user()

    with pytest.raises(ValueError, match="Invalid Green Points activity type"):
        award_green_points(
            db=db_session,
            user_id=user["id"],
            activity_type="free_money",
            description="Should not be awarded",
        )


def test_totals_are_scoped_to_the_requesting_user(client, db_session, make_user):
    first = make_user()
    second = make_user()

    award_green_points(
        db=db_session,
        user_id=first["id"],
        activity_type="food_rescued",
        description="Food rescued",
        reference_id=1,
    )
    award_green_points(
        db=db_session,
        user_id=first["id"],
        activity_type="resource_reused",
        description="Resource reused",
        reference_id=2,
    )
    award_green_points(
        db=db_session,
        user_id=second["id"],
        activity_type="water_saved",
        description="Water saved",
    )
    db_session.commit()

    first_body = _balance(client, first)
    second_body = _balance(client, second)

    assert first_body["user_id"] == first["id"]
    assert first_body["total_points_earned"] == (
        REWARD_RULES["food_rescued"] + REWARD_RULES["resource_reused"]
    )
    assert second_body["user_id"] == second["id"]
    assert second_body["total_points_earned"] == REWARD_RULES["water_saved"]

    history = client.get("/api/green-points/history", headers=first["headers"]).json()
    assert len(history) == 2
    assert {row["user_id"] for row in history} == {first["id"]}


def test_service_balance_matches_the_endpoint(db_session, make_user):
    user = make_user()

    award_green_points(
        db=db_session,
        user_id=user["id"],
        activity_type="waste_recycled",
        description="Verified recycling",
    )
    db_session.commit()

    assert get_green_points_balance(db_session, user["id"]) == {
        "user_id": user["id"],
        "total_points_earned": REWARD_RULES["waste_recycled"],
        "total_points_spent": 0,
        "current_balance": REWARD_RULES["waste_recycled"],
    }
