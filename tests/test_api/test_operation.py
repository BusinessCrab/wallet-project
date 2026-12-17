from decimal import Decimal

from uvicorn.config import resolve_reload_patterns


def test_add_income_success(db_session, client, wallet, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/income",
        json={
            "wallet_name": "card",
            "amount": 50.0,
            "description": "Salary"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == "Income added"
    assert response.json()["wallet"] == wallet.name
    assert Decimal(str(response.json()["amount"])) == Decimal(50)
    assert Decimal(str(response.json()["new_balance"])) == Decimal(250)
    assert response.json()["description"] == "Salary"

def test_add_income_empty_name(db_session, client, wallet, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/income",
        json={
            "wallet_name": "    ",
            "amount": 100.0,
            "description": "Salary"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 422

def test_add_income_wallet_not_exist(db_session, client, user, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/income",
        json={
            "wallet_name": "card",
            "amount": 100.0,
            "description": "Salary"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 404

def test_add_expense_unauthorized(db_session, client):
    # Act
    response = client.post(
        "/api/v1/operations/income",
        json={
            "wallet_name": "card",
            "amount": 100.0,
            "description": "Food"
        },
        headers={"Authorization": f"Bearer notexists"}
    )

    # Assert
    assert response.status_code == 401

def test_add_expense_success(db_session, client, wallet, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": "card",
            "amount": 50.0,
            "description": "Food"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 200
    assert response.json()["message"] == "Expense added"
    assert response.json()["wallet"] == wallet.name
    assert Decimal(str(response.json()["amount"])) == Decimal(50)
    assert Decimal(str(response.json()["new_balance"])) == Decimal(150)
    assert response.json()["description"] == "Food"


def test_add_expense_negative_amount(db_session, client, wallet, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": "card",
            "amount": -100.0,
            "description": "Food"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 422

def test_add_expense_empty_name(db_session, client, wallet, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": "    ",
            "amount": 100.0,
            "description": "Food"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 422

def test_add_expense_wallet_not_exist(db_session, client, user, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": "card",
            "amount": 100.0,
            "description": "Food"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 404

def test_add_expense_unauthorized(db_session, client):
    # Act
    response = client.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": "card",
            "amount": 100.0,
            "description": "Food"
        },
        headers={"Authorization": f"Bearer notexists"}
    )

    # Assert
    assert response.status_code == 401

def test_add_expense_not_enough_money(db_session, client, wallet, auth_headers):
    # Act
    response = client.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": "card",
            "amount": 250.0,
            "description": "Food"
        },
        headers=auth_headers
    )

    # Assert
    assert response.status_code == 400