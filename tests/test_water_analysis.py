"""WaterLoop AI: storing a reading and its rule-based monitoring analysis."""

from datetime import datetime, timezone

import pytest

READINGS_URL = "/api/water/readings"
ANALYSIS_URL = "/api/water/readings/{}/analysis"

LOW_PH = "Low pH detected: water is acidic."
HIGH_PH = "High pH detected: water is alkaline."
HIGH_TURBIDITY = "Elevated turbidity detected."
HIGH_CONDUCTIVITY = "High electrical conductivity detected."
LOW_LEVEL = "Low water level detected."


def _create_reading(client, user, **measurements) -> dict:
    payload = {
        "location_name": "Community Well 3",
        "water_source": "borewell",
        "reading_source": "manual",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    payload.update(measurements)

    response = client.post(READINGS_URL, json=payload, headers=user["headers"])
    assert response.status_code == 201, response.text
    return response.json()


def _analyze(client, user, reading_id: int) -> dict:
    response = client.get(
        ANALYSIS_URL.format(reading_id), headers=user["headers"]
    )
    assert response.status_code == 200, response.text
    return response.json()


def test_normal_reading_reports_normal_status(client, make_user):
    user = make_user()
    reading = _create_reading(
        client,
        user,
        ph_value=7.2,
        turbidity_ntu=2.0,
        conductivity_us_cm=400.0,
        water_level_cm=80.0,
    )

    analysis = _analyze(client, user, reading["id"])

    assert analysis["reading_id"] == reading["id"]
    assert analysis["location_name"] == "Community Well 3"
    assert analysis["monitoring_status"] == "normal"
    assert analysis["alerts"] == []
    assert len(analysis["recommendations"]) == 1
    assert analysis["recommendations"][0].startswith("No unusual measurements")
    assert "not a drinking-water safety assessment" in analysis["disclaimer"]


@pytest.mark.parametrize(
    "measurements, expected_alert",
    [
        ({"ph_value": 6.4}, LOW_PH),
        ({"ph_value": 8.6}, HIGH_PH),
        ({"turbidity_ntu": 5.1}, HIGH_TURBIDITY),
        ({"conductivity_us_cm": 1001.0}, HIGH_CONDUCTIVITY),
        ({"water_level_cm": 29.9}, LOW_LEVEL),
    ],
)
def test_out_of_range_measurements_raise_an_alert(
    client, make_user, measurements, expected_alert
):
    user = make_user()
    reading = _create_reading(client, user, **measurements)

    analysis = _analyze(client, user, reading["id"])

    assert analysis["alerts"] == [expected_alert]
    assert analysis["monitoring_status"] == "attention_required"
    assert len(analysis["recommendations"]) == 1


@pytest.mark.parametrize(
    "measurements",
    [
        {"ph_value": 6.5},
        {"ph_value": 8.5},
        {"turbidity_ntu": 5.0},
        {"conductivity_us_cm": 1000.0},
        {"water_level_cm": 30.0},
    ],
)
def test_values_at_the_threshold_do_not_raise_an_alert(client, make_user, measurements):
    user = make_user()
    reading = _create_reading(client, user, **measurements)

    analysis = _analyze(client, user, reading["id"])

    assert analysis["alerts"] == []
    assert analysis["monitoring_status"] == "normal"


def test_every_alert_is_reported_with_its_recommendation(client, make_user):
    user = make_user()
    reading = _create_reading(
        client,
        user,
        ph_value=5.0,
        turbidity_ntu=20.0,
        conductivity_us_cm=1500.0,
        water_level_cm=10.0,
    )

    analysis = _analyze(client, user, reading["id"])

    assert analysis["monitoring_status"] == "attention_required"
    assert set(analysis["alerts"]) == {
        LOW_PH,
        HIGH_TURBIDITY,
        HIGH_CONDUCTIVITY,
        LOW_LEVEL,
    }
    assert len(analysis["recommendations"]) == 4


def test_missing_measurements_are_ignored(client, make_user):
    user = make_user()
    reading = _create_reading(client, user, ph_value=7.0)

    analysis = _analyze(client, user, reading["id"])

    assert analysis["alerts"] == []
    assert analysis["monitoring_status"] == "normal"


def test_temperature_is_stored_but_not_monitored(client, make_user):
    user = make_user()
    reading = _create_reading(client, user, temperature_c=45.0)

    analysis = _analyze(client, user, reading["id"])

    assert analysis["alerts"] == []
    assert analysis["monitoring_status"] == "normal"


def test_analysis_is_scoped_to_the_reading_owner(client, make_user):
    owner = make_user()
    stranger = make_user()
    reading = _create_reading(client, owner, ph_value=5.0)

    response = client.get(
        ANALYSIS_URL.format(reading["id"]), headers=stranger["headers"]
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Water reading not found"


def test_reading_requires_at_least_one_measurement(client, make_user):
    user = make_user()

    response = client.post(
        READINGS_URL,
        json={
            "location_name": "Community Well 3",
            "water_source": "borewell",
            "reading_source": "manual",
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=user["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Provide at least one water measurement"


def test_reading_source_must_be_manual_or_sample(client, make_user):
    user = make_user()

    response = client.post(
        READINGS_URL,
        json={
            "location_name": "Community Well 3",
            "water_source": "borewell",
            "reading_source": "sensor",
            "ph_value": 7.0,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        },
        headers=user["headers"],
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Reading source must be manual or sample"
