from urllib import response

import pytest
from sqlalchemy import select

from app.models import User

def test_registration_and_profile(client, sessions):
    response = client.post(
        "/api/v1/users",
        json={"login": "new-user"}
    )

    assert response.status_code == 200

    with sessions() as db:
        user = db.scalars(select(User)).one()

        assert user.login == "new-user"

        assert response.json() == {
            "id": user.id,
            "login": user.login
        }

    response_me = client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer new-user"}
    )

    assert response_me.status_code == 200
    assert response_me.json() == response.json()

def test_duplicate_user(client, user, sessions):
    response = client.post(
        "/api/v1/users",
        json={"login": user.login}
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": "User 'alice' already exists"
    }

    with sessions() as db:
        assert db.scalars(select(User.id)).all() == [user.id]

@pytest.mark.parametrize(
    "body",
    [
        {},
        {"login": None},
        {"login": "x" * 128}
    ]
)
def test_invalid_registration(client, body, sessions):
    response = client.post(
        "/api/v1/users",
        json=body
    )

    assert response.status_code == 422

    with sessions() as db:
        assert db.scalar(select(User.id)) is None

@pytest.mark.parametrize(
    "method, path, body",
    [
        ("GET", "users/me", None),
        ("GET", "wallets", None),
        ("GET", "total_balance", None),
        ("GET", "operations", None),

        (
            "POST",
            "wallets",
            {"name": "cash"}
        ),

        (
            "POST",
            "operations/income",
            {
                "wallet_name": "card",
                "amount": 1
            }
        ),

        (
            "POST",
            "operations/expense",
            {
                "wallet_name": "card",
                "amount": 1
            }
        ),

        (
            "POST",
            "operations/transfer",
            {
                "from_wallet_id": 1,
                "to_wallet_id": 2,
                "amount": 1
            }
        )
    ]
)
@pytest.mark.parametrize(
    "auth",
    [
        None,
        "Bearer unknown"
    ]
)
def test_protected_routes(
    client,
    method,
    path,
    body,
    auth,
    snapshot
):
    headers = {"Authorization": auth} if auth else {}

    response = client.request(
        method,
        f"/api/v1/{path}",
        json=body,
        headers=headers
    )

    assert response.status_code == 401
    assert response.json()["detail"]

    assert snapshot() == ({}, [])

def test_wrong_auth_scheme(client, user):
    response = client.get(
        "/api/v1/users/me",
        headers={
            "Authorization": f"Basic {user.login}"
        }
    )

    assert response.status_code == 401