"""Surplus food: reserving a listing, confirming collection and its rewards."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.models.environmental_impact import EnvironmentalImpact
from app.models.food import FoodListing
from app.models.food_reservation import FoodReservation

RESERVE_URL = "/api/food/reservations/"
MY_RESERVATIONS_URL = "/api/food/reservations/my-reservations"
COLLECT_URL = "/api/food/reservations/{}/collect"

FOOD_RESCUE_POINTS = 25


def _create_listing(
    db,
    business_id: int,
    quantity: str = "10.00",
    unit: str = "servings",
    status: str = "available",
    hours_to_expiry: int = 6,
) -> FoodListing:
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    listing = FoodListing(
        business_id=business_id,
        food_name="Veg Pulao",
        description="Surplus from the lunch service",
        food_category="prepared_food",
        quantity_available=Decimal(quantity),
        quantity_unit=unit,
        original_price=Decimal("120.00"),
        discount_percentage=Decimal("30.00"),
        expiry_at=now + timedelta(hours=hours_to_expiry),
        pickup_start=now + timedelta(minutes=30),
        pickup_end=now + timedelta(hours=4),
        city="Bengaluru",
        pickup_address="12 Test Road",
        status=status,
        is_active=True,
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return listing


def _reserve(client, reader, listing_id: int, quantity: str = "4.00"):
    return client.post(
        RESERVE_URL,
        json={"listing_id": listing_id, "quantity_reserved": quantity},
        headers=reader["headers"],
    )


def _collect(client, business, reservation_id: int):
    return client.post(
        COLLECT_URL.format(reservation_id), headers=business["headers"]
    )


def test_reservation_decrements_the_listing(client, db_session, make_user):
    business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"], quantity="10.00")

    response = _reserve(client, reader, listing.id, "4.00")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["listing_id"] == listing.id
    assert body["user_id"] == reader["id"]
    assert body["status"] == "reserved"
    assert body["collected_at"] is None
    assert Decimal(str(body["quantity_reserved"])) == Decimal("4.00")

    db_session.refresh(listing)
    assert listing.quantity_available == Decimal("6.00")
    assert listing.status == "available"


def test_reserving_all_available_marks_the_listing_reserved_out(
    client, db_session, make_user
):
    business = make_user(role="business")
    reader = make_user(role="ngo")
    listing = _create_listing(db_session, business["id"], quantity="10.00")

    response = _reserve(client, reader, listing.id, "10.00")

    assert response.status_code == 201
    db_session.refresh(listing)
    assert listing.quantity_available == Decimal("0.00")
    assert listing.status == "reserved_out"


def test_reservation_rejects_more_than_available(client, db_session, make_user):
    business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"], quantity="3.00")

    response = _reserve(client, reader, listing.id, "5.00")

    assert response.status_code == 400
    detail = response.json()["detail"]
    assert detail.startswith("Only 3.00")
    assert "servings" in detail

    db_session.refresh(listing)
    assert listing.quantity_available == Decimal("3.00")


def test_only_households_and_ngos_can_reserve(client, db_session, make_user):
    business = make_user(role="business")
    other_business = make_user(role="business")
    listing = _create_listing(db_session, business["id"])

    response = _reserve(client, other_business, listing.id)

    assert response.status_code == 403
    assert response.json()["detail"] == "Only households and NGOs can reserve food"


def test_reserving_an_unknown_listing_returns_404(client, make_user):
    reader = make_user(role="household")

    response = _reserve(client, reader, 999999)

    assert response.status_code == 404
    assert response.json()["detail"] == "Food listing not found"


def test_reserving_an_unavailable_listing_returns_400(
    client, db_session, make_user
):
    business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"], status="reserved_out")

    response = _reserve(client, reader, listing.id)

    assert response.status_code == 400
    assert response.json()["detail"] == "This food listing is no longer available"


def test_collection_awards_points_and_records_weight(
    client, db_session, make_user
):
    business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"], quantity="5.00", unit="kg")
    reservation = _reserve(client, reader, listing.id, "2.50").json()

    response = _collect(client, business, reservation["id"])

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "collected"
    assert body["collected_at"] is not None

    balance = client.get(
        "/api/green-points/balance", headers=reader["headers"]
    ).json()
    assert balance["total_points_earned"] == FOOD_RESCUE_POINTS

    impacts = (
        db_session.query(EnvironmentalImpact)
        .filter(EnvironmentalImpact.user_id == reader["id"])
        .all()
    )
    assert len(impacts) == 1
    assert impacts[0].activity_type == "food_rescued"
    assert impacts[0].reference_id == reservation["id"]
    assert impacts[0].food_rescued_kg == pytest.approx(2.5)


def test_collecting_servings_still_awards_points_but_no_weight(
    client, db_session, make_user
):
    business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"], quantity="10.00")
    reservation = _reserve(client, reader, listing.id, "4.00").json()

    response = _collect(client, business, reservation["id"])

    assert response.status_code == 200

    balance = client.get(
        "/api/green-points/balance", headers=reader["headers"]
    ).json()
    assert balance["total_points_earned"] == FOOD_RESCUE_POINTS

    impact = (
        db_session.query(EnvironmentalImpact)
        .filter(EnvironmentalImpact.user_id == reader["id"])
        .one()
    )
    # Servings cannot be converted to kilograms, so only the
    # activity count moves, not the rescued weight.
    assert impact.food_rescued_kg == 0


def test_collecting_the_same_reservation_twice_returns_400(
    client, db_session, make_user
):
    business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"])
    reservation = _reserve(client, reader, listing.id).json()

    first = _collect(client, business, reservation["id"])
    second = _collect(client, business, reservation["id"])

    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["detail"] == "This reservation has already been processed"

    balance = client.get(
        "/api/green-points/balance", headers=reader["headers"]
    ).json()
    assert balance["total_points_earned"] == FOOD_RESCUE_POINTS


def test_only_the_listing_business_can_confirm_collection(
    client, db_session, make_user
):
    business = make_user(role="business")
    other_business = make_user(role="business")
    reader = make_user(role="household")
    listing = _create_listing(db_session, business["id"])
    reservation = _reserve(client, reader, listing.id).json()

    response = _collect(client, other_business, reservation["id"])

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You cannot update another business's reservation"
    )

    stored = (
        db_session.query(FoodReservation)
        .filter(FoodReservation.id == reservation["id"])
        .one()
    )
    assert stored.status == "reserved"


def test_reservation_visibility_follows_the_role(client, db_session, make_user):
    business = make_user(role="business")
    first_reader = make_user(role="household")
    second_reader = make_user(role="ngo")
    listing = _create_listing(db_session, business["id"], quantity="10.00")

    _reserve(client, first_reader, listing.id, "2.00")
    _reserve(client, second_reader, listing.id, "3.00")

    first_view = client.get(
        MY_RESERVATIONS_URL, headers=first_reader["headers"]
    ).json()
    assert len(first_view) == 1
    assert first_view[0]["user_id"] == first_reader["id"]

    business_view = client.get(
        MY_RESERVATIONS_URL, headers=business["headers"]
    ).json()
    assert len(business_view) == 2
    assert {row["user_id"] for row in business_view} == {
        first_reader["id"],
        second_reader["id"],
    }
