"""Shared fixtures for the CIRCUVIA AI test suite.

The suite runs against a dedicated MySQL schema (``<DB_NAME>_test``) that is
created from the SQLAlchemy models before the session and dropped afterwards,
so the development data in the main schema is never read or written.

Each test runs inside an outer transaction that is rolled back at teardown,
which keeps tests independent without truncating tables between them.

Run from the repository root with the backend virtualenv active::

    pytest tests/ -v
"""

import sys
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import (  # noqa: E402
    Base,
    DB_HOST,
    DB_NAME,
    DB_PASSWORD,
    DB_PORT,
    DB_USER,
    get_db,
)
from app.main import app  # noqa: E402

# Import every model so Base.metadata knows the complete schema.
from app.models.community import Community  # noqa: E402,F401
from app.models.environmental_impact import EnvironmentalImpact  # noqa: E402,F401
from app.models.exchange_transaction import ExchangeTransaction  # noqa: E402,F401
from app.models.food import FoodListing  # noqa: E402,F401
from app.models.food_reservation import FoodReservation  # noqa: E402,F401
from app.models.green_points import GreenPointTransaction  # noqa: E402,F401
from app.models.resource_facility import ResourceFacility  # noqa: E402,F401
from app.models.resource_listing import ResourceListing  # noqa: E402,F401
from app.models.user import User  # noqa: E402,F401
from app.models.waste import WasteClassification  # noqa: E402,F401
from app.models.waste_recovery import WasteRecovery  # noqa: E402,F401
from app.models.water import WaterReading  # noqa: E402,F401

TEST_DB_NAME = f"{DB_NAME}_test"
DEFAULT_PASSWORD = "Password123!"


def _url(database: str | None = None) -> URL:
    return URL.create(
        "mysql+pymysql",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=int(DB_PORT),
        database=database,
        query={"charset": "utf8mb4"},
    )


def _drop_test_database() -> None:
    admin = create_engine(_url(), pool_pre_ping=True)
    try:
        with admin.begin() as connection:
            connection.execute(text(f"DROP DATABASE IF EXISTS `{TEST_DB_NAME}`"))
    finally:
        admin.dispose()


@pytest.fixture(scope="session")
def test_engine():
    """Create the throwaway test schema, then remove it after the session."""

    server = create_engine(_url(), pool_pre_ping=True)
    try:
        with server.begin() as connection:
            connection.execute(
                text(
                    f"CREATE DATABASE `{TEST_DB_NAME}` "
                    "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
            )
    finally:
        server.dispose()

    engine = create_engine(_url(TEST_DB_NAME), pool_pre_ping=True)
    Base.metadata.create_all(bind=engine)

    try:
        yield engine
    finally:
        engine.dispose()
        _drop_test_database()


@pytest.fixture()
def db_session(test_engine):
    """A session bound to an outer transaction that is rolled back afterwards."""

    connection = test_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture()
def client(db_session):
    """TestClient whose database dependency is the rolled-back session."""

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


@pytest.fixture()
def make_user(client):
    """Register a user through the API and return it with a bearer token."""

    def _make_user(
        email: str | None = None,
        password: str = DEFAULT_PASSWORD,
        role: str = "household",
        full_name: str = "Test User",
    ) -> dict:
        email = email or f"user-{uuid.uuid4().hex[:12]}@example.com"

        registered = client.post(
            "/api/auth/register",
            json={
                "full_name": full_name,
                "email": email,
                "password": password,
                "role": role,
            },
        )
        assert registered.status_code == 201, registered.text
        user = registered.json()

        logged_in = client.post(
            "/api/auth/login",
            json={"email": email, "password": password},
        )
        assert logged_in.status_code == 200, logged_in.text
        token = logged_in.json()["access_token"]

        return {
            "id": user["id"],
            "email": user["email"],
            "password": password,
            "role": user["role"],
            "token": token,
            "headers": {"Authorization": f"Bearer {token}"},
        }

    return _make_user
