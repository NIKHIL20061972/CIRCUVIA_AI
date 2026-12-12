"""Authentication guarantees: registration, login and bearer-token access."""

from app.models.user import User


def _register_payload(**overrides) -> dict:
    payload = {
        "full_name": "Asha Rao",
        "email": "asha@example.com",
        "password": "Password123!",
        "role": "household",
    }
    payload.update(overrides)
    return payload


def test_register_returns_created_user_without_secrets(client):
    response = client.post("/api/auth/register", json=_register_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "asha@example.com"
    assert body["role"] == "household"
    assert body["is_active"] is True
    assert isinstance(body["id"], int)
    assert "password" not in body
    assert "hashed_password" not in body


def test_register_normalises_email_to_lowercase(client):
    response = client.post(
        "/api/auth/register",
        json=_register_payload(email="Asha.Rao@Example.COM"),
    )

    assert response.status_code == 201
    assert response.json()["email"] == "asha.rao@example.com"


def test_register_rejects_duplicate_email(client):
    assert client.post("/api/auth/register", json=_register_payload()).status_code == 201

    duplicate = client.post("/api/auth/register", json=_register_payload())

    assert duplicate.status_code == 409
    assert duplicate.json()["detail"] == "Email is already registered"


def test_register_rejects_duplicate_email_case_insensitively(client):
    assert client.post("/api/auth/register", json=_register_payload()).status_code == 201

    duplicate = client.post(
        "/api/auth/register",
        json=_register_payload(email="ASHA@EXAMPLE.COM"),
    )

    assert duplicate.status_code == 409


def test_register_rejects_unknown_role(client):
    response = client.post(
        "/api/auth/register",
        json=_register_payload(role="admin"),
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid registration role"


def test_register_rejects_short_password(client):
    response = client.post(
        "/api/auth/register",
        json=_register_payload(password="short"),
    )

    assert response.status_code == 422


def test_login_returns_bearer_token(client, make_user):
    user = make_user()

    response = client.post(
        "/api/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_is_case_insensitive_on_email(client, make_user):
    user = make_user(email="mixed.case@example.com")

    response = client.post(
        "/api/auth/login",
        json={"email": "MIXED.CASE@EXAMPLE.COM", "password": user["password"]},
    )

    assert response.status_code == 200


def test_login_rejects_wrong_password(client, make_user):
    user = make_user()

    response = client.post(
        "/api/auth/login",
        json={"email": user["email"], "password": "WrongPassword123!"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_rejects_unknown_email(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "nobody@example.com", "password": "Password123!"},
    )

    assert response.status_code == 401


def test_login_rejects_inactive_account(client, make_user, db_session):
    user = make_user()

    record = db_session.query(User).filter(User.id == user["id"]).one()
    record.is_active = False
    db_session.commit()

    response = client.post(
        "/api/auth/login",
        json={"email": user["email"], "password": user["password"]},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "This account is inactive"


def test_me_without_token_is_rejected(client):
    response = client.get("/api/auth/me")

    assert response.status_code == 401
    assert response.json()["detail"]


def test_me_with_invalid_token_is_rejected(client):
    response = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer not-a-real-token"},
    )

    assert response.status_code == 401
    assert response.json()["detail"] == "Could not validate credentials"


def test_me_returns_the_token_owner(client, make_user):
    user = make_user(email="owner@example.com", role="business")

    response = client.get("/api/auth/me", headers=user["headers"])

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user["id"]
    assert body["email"] == "owner@example.com"
    assert body["role"] == "business"


def test_tokens_are_scoped_to_their_owner(client, make_user):
    first = make_user(email="first@example.com")
    second = make_user(email="second@example.com")

    response = client.get("/api/auth/me", headers=second["headers"])

    assert response.status_code == 200
    assert response.json()["id"] == second["id"]
    assert response.json()["id"] != first["id"]
