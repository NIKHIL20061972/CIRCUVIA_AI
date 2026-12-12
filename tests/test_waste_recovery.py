"""Waste recovery: record creation, the duplicate 409 guard and verification."""

from types import SimpleNamespace

import pytest

from app.models.environmental_impact import EnvironmentalImpact
from app.models.resource_facility import ResourceFacility
from app.models.waste import WasteClassification
from app.models.waste_recovery import WasteRecovery

RECOVERY_URL = "/api/waste-recovery/"

DUPLICATE_DETAIL = (
    "A waste recovery record already exists for this classification"
)

QUANTITY_KG = 4.5
RECYCLE_POINTS = 20


def _create_classification(db, user_id: int, category: str = "e_waste") -> WasteClassification:
    classification = WasteClassification(
        user_id=user_id,
        image_path="uploads/waste/test.jpg",
        predicted_category=category,
        confidence_score=88.5,
    )
    db.add(classification)
    db.commit()
    db.refresh(classification)
    return classification


def _create_facility(
    db,
    owner_id: int,
    accepted=("e_waste",),
    capacity_kg: float = 100.0,
) -> ResourceFacility:
    facility = ResourceFacility(
        owner_id=owner_id,
        facility_name="Test Recovery Plant",
        facility_type="recycling",
        accepted_categories=",".join(accepted),
        processing_capacity_kg=capacity_kg,
        available_capacity_kg=capacity_kg,
        city="Bengaluru",
        address="12 Test Road",
        is_available=True,
    )
    db.add(facility)
    db.commit()
    db.refresh(facility)
    return facility


def _payload(
    classification_id: int,
    facility_id: int,
    quantity_kg: float = QUANTITY_KG,
) -> dict:
    return {
        "classification_id": classification_id,
        "facility_id": facility_id,
        "quantity_kg": quantity_kg,
    }


def test_create_recovery_returns_pending_record(client, db_session, make_user):
    user = make_user()
    classification = _create_classification(db_session, user["id"])
    facility = _create_facility(db_session, user["id"])

    response = client.post(
        RECOVERY_URL,
        json=_payload(classification.id, facility.id),
        headers=user["headers"],
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["classification_id"] == classification.id
    assert body["facility_id"] == facility.id
    assert body["user_id"] == user["id"]
    assert body["waste_category"] == "e_waste"
    assert body["quantity_kg"] == QUANTITY_KG
    assert body["status"] == "pending"
    assert body["verified_by"] is None


def test_second_recovery_for_same_classification_returns_409(
    client, db_session, make_user
):
    user = make_user()
    classification = _create_classification(db_session, user["id"])
    facility = _create_facility(db_session, user["id"])
    payload = _payload(classification.id, facility.id)

    first = client.post(RECOVERY_URL, json=payload, headers=user["headers"])
    second = client.post(RECOVERY_URL, json=payload, headers=user["headers"])

    assert first.status_code == 201
    assert second.status_code == 409
    assert second.json()["detail"] == DUPLICATE_DETAIL


def test_duplicate_attempt_does_not_insert_a_second_row(
    client, db_session, make_user
):
    user = make_user()
    classification = _create_classification(db_session, user["id"])
    facility = _create_facility(db_session, user["id"])
    payload = _payload(classification.id, facility.id)

    client.post(RECOVERY_URL, json=payload, headers=user["headers"])
    client.post(RECOVERY_URL, json=payload, headers=user["headers"])

    rows = (
        db_session.query(WasteRecovery)
        .filter(WasteRecovery.classification_id == classification.id)
        .count()
    )
    assert rows == 1


def test_duplicate_guard_is_per_classification_not_per_user(
    client, db_session, make_user
):
    user = make_user()
    facility = _create_facility(db_session, user["id"])
    first_classification = _create_classification(db_session, user["id"])
    second_classification = _create_classification(db_session, user["id"])

    first = client.post(
        RECOVERY_URL,
        json=_payload(first_classification.id, facility.id),
        headers=user["headers"],
    )
    second = client.post(
        RECOVERY_URL,
        json=_payload(second_classification.id, facility.id),
        headers=user["headers"],
    )

    assert first.status_code == 201
    assert second.status_code == 201


def test_cannot_recover_another_users_classification(client, db_session, make_user):
    owner = make_user()
    stranger = make_user()
    classification = _create_classification(db_session, owner["id"])
    facility = _create_facility(db_session, owner["id"])

    response = client.post(
        RECOVERY_URL,
        json=_payload(classification.id, facility.id),
        headers=stranger["headers"],
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Waste classification not found"


def test_recovery_requires_authentication(client, db_session, make_user):
    user = make_user()
    classification = _create_classification(db_session, user["id"])
    facility = _create_facility(db_session, user["id"])

    response = client.post(
        RECOVERY_URL,
        json=_payload(classification.id, facility.id),
    )

    assert response.status_code == 401


def test_facility_must_accept_the_waste_category(client, db_session, make_user):
    user = make_user()
    classification = _create_classification(db_session, user["id"], category="plastic")
    facility = _create_facility(db_session, user["id"], accepted=("e_waste", "glass"))

    response = client.post(
        RECOVERY_URL,
        json=_payload(classification.id, facility.id),
        headers=user["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Facility does not accept this waste category"


def test_recovery_is_rejected_when_capacity_is_insufficient(
    client, db_session, make_user
):
    user = make_user()
    classification = _create_classification(db_session, user["id"])
    facility = _create_facility(db_session, user["id"], capacity_kg=2.0)

    response = client.post(
        RECOVERY_URL,
        json=_payload(classification.id, facility.id, quantity_kg=5.0),
        headers=user["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Insufficient facility capacity"


# --- Verification ---------------------------------------------------------


def _recycler_with_facility(make_user, db, capacity_kg: float = 100.0):
    """A recycler who owns an e-waste facility, plus that facility."""

    recycler = make_user(role="recycler")
    facility = _create_facility(db, recycler["id"], capacity_kg=capacity_kg)
    return recycler, facility


def _pending_recovery(
    client,
    db,
    owner: dict,
    facility,
    quantity_kg: float = QUANTITY_KG,
) -> dict:
    classification = _create_classification(db, owner["id"])
    response = client.post(
        RECOVERY_URL,
        json=_payload(classification.id, facility.id, quantity_kg),
        headers=owner["headers"],
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture()
def recovery_setup(client, db_session, make_user):
    """A pending recovery plus the recycler who owns its facility."""

    def _setup(
        capacity_kg: float = 100.0,
        quantity_kg: float = QUANTITY_KG,
    ) -> SimpleNamespace:
        owner = make_user()
        recycler, facility = _recycler_with_facility(
            make_user, db_session, capacity_kg
        )
        recovery = _pending_recovery(
            client, db_session, owner, facility, quantity_kg
        )
        return SimpleNamespace(
            owner=owner,
            recycler=recycler,
            facility=facility,
            recovery=recovery,
        )

    return _setup


def _verify(client, recovery_id: int, headers: dict, notes: str | None = None):
    return client.post(
        f"/api/waste-recovery/{recovery_id}/verify",
        json={"verification_notes": notes},
        headers=headers,
    )


def test_verification_marks_the_record_verified(client, recovery_setup):
    setup = recovery_setup()

    response = _verify(
        client,
        setup.recovery["id"],
        setup.recycler["headers"],
        notes="Checked at the gate",
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert body["status"] == "verified"
    assert body["verified_by"] == setup.recycler["id"]
    assert body["verification_notes"] == "Checked at the gate"
    assert body["verified_at"] is not None


def test_verification_awards_twenty_recycle_points(client, recovery_setup):
    setup = recovery_setup()

    _verify(client, setup.recovery["id"], setup.recycler["headers"])

    balance = client.get(
        "/api/green-points/balance", headers=setup.owner["headers"]
    ).json()
    assert balance["total_points_earned"] == RECYCLE_POINTS
    assert balance["current_balance"] == RECYCLE_POINTS

    history = client.get(
        "/api/green-points/history", headers=setup.owner["headers"]
    ).json()
    assert len(history) == 1
    assert history[0]["activity_type"] == "waste_recycled"
    assert history[0]["transaction_type"] == "earned"
    assert history[0]["points"] == RECYCLE_POINTS
    assert history[0]["reference_id"] == setup.recovery["id"]
    assert history[0]["user_id"] == setup.owner["id"]


def test_verification_records_environmental_impact(
    client, db_session, recovery_setup
):
    setup = recovery_setup()

    _verify(client, setup.recovery["id"], setup.recycler["headers"])

    impacts = (
        db_session.query(EnvironmentalImpact)
        .filter(EnvironmentalImpact.user_id == setup.owner["id"])
        .all()
    )
    assert len(impacts) == 1
    impact = impacts[0]
    assert impact.activity_type == "waste_recycled"
    assert impact.reference_id == setup.recovery["id"]
    assert impact.waste_diverted_kg == pytest.approx(QUANTITY_KG)
    assert impact.food_rescued_kg == 0

    summary = client.get(
        "/api/environmental-impact/summary", headers=setup.owner["headers"]
    ).json()
    assert summary["total_waste_diverted_kg"] == pytest.approx(QUANTITY_KG)
    assert summary["total_activities"] == 1


def test_verification_deducts_facility_capacity(client, db_session, recovery_setup):
    setup = recovery_setup(capacity_kg=100.0)

    _verify(client, setup.recovery["id"], setup.recycler["headers"])

    db_session.refresh(setup.facility)
    assert setup.facility.available_capacity_kg == pytest.approx(95.5)
    assert setup.facility.is_available is True


def test_verification_at_exact_capacity_empties_the_facility(
    client, db_session, recovery_setup
):
    setup = recovery_setup(capacity_kg=QUANTITY_KG)

    _verify(client, setup.recovery["id"], setup.recycler["headers"])

    db_session.refresh(setup.facility)
    assert setup.facility.available_capacity_kg == pytest.approx(0.0)
    assert setup.facility.is_available is False


def test_verifying_the_same_record_twice_returns_400(
    client, db_session, recovery_setup
):
    setup = recovery_setup()

    first = _verify(client, setup.recovery["id"], setup.recycler["headers"])
    second = _verify(client, setup.recovery["id"], setup.recycler["headers"])

    assert first.status_code == 200
    assert second.status_code == 400
    assert second.json()["detail"] == "Waste recovery is already verified"

    # The rejected call must not repeat any of the first call's side effects.
    balance = client.get(
        "/api/green-points/balance", headers=setup.owner["headers"]
    ).json()
    assert balance["total_points_earned"] == RECYCLE_POINTS

    impacts = (
        db_session.query(EnvironmentalImpact)
        .filter(EnvironmentalImpact.user_id == setup.owner["id"])
        .count()
    )
    assert impacts == 1

    db_session.refresh(setup.facility)
    assert setup.facility.available_capacity_kg == pytest.approx(95.5)


def test_only_the_facility_owner_can_verify(client, recovery_setup):
    setup = recovery_setup()

    response = _verify(client, setup.recovery["id"], setup.owner["headers"])

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "Only the facility owner can verify this recovery"
    )

    pending = client.get(
        "/api/waste-recovery/history", headers=setup.owner["headers"]
    ).json()
    assert [row["status"] for row in pending] == ["pending"]
