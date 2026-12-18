from decimal import Decimal

from tests.conftest import auth_headers


def test_create_wallet_success(db_session, client, user, auth_headers):
    # Act
    response = client.post(
        "/api/v1/wallets",
        json={
            "name": "cash",
            "initial_balance": 50
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == f"Wallet 'cash' created"
    assert response.json()["wallet"] == "cash"
    assert Decimal(str(response.json()["balance"])) == Decimal(50)

def test_create_wallet_already_exists(db_session, client, user, wallet, auth_headers):
    # Act
    response = client.post(
        "api/v1/wallets",
        json={
            "name": "card",
            "initial_balance": 50
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 404

def test_create_wallet_empty_name(db_session, client, user, wallet, auth_headers):
    # Act
    response = client.post(
        "api/v1/wallets",
        json={
            "name": "   ",
            "initial_balance": 50
        },
        headers=auth_headers
    )

    assert response.status_code == 422

def test_create_wallet_negative_initial_balance(db_session, client, user, wallet, auth_headers):
    # Act
    response = client.post(
        "api/v1/wallets",
        json={
            "name": "card",
            "initial_balance": -100.0
        },
        headers=auth_headers
    )

    assert response.status_code == 422

def test_get_balance_success(db_session, client, user, wallet, auth_headers):
    # Act
    response = client.get(
        "api/v1/balance",
        params={"wallet_name": "card"},
        headers = auth_headers
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["Wallet"] == "card"
    assert Decimal(str(response.json()["Balance"])) == Decimal(200)

def test_get_balance_not_found(db_session, client, user, auth_headers):
    # Act
    response = client.get(
        "api/v1/balance",
        params={"wallet_name": "card"},
        headers = auth_headers
    )

    # Assert
    assert response.status_code == 404

def test_get_balance_all_wallets(db_session, client, user, wallet, auth_headers):
    # Act
    response = client.get(
        "api/v1/balance",
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 200
    assert Decimal(str(response.json()["total_balance"])) == Decimal(200)