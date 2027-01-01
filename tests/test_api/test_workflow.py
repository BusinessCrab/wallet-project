from decimal import Decimal


def test_wallet_lifecycle_over_http(client):
    prefix = "/api/v1"

    def post(path, **body):
        response = client.post(
            prefix + path,
            json=body
        )

        assert response.status_code == 200, response.text

        return response.json()

    def get(path, **params):
        response = client.get(
            prefix + path,
            params=params
        )

        assert response.status_code == 200, response.text

        return response.json()

    # Register user.

    user = post(
        "/users",
        login="demo"
    )

    client.headers["Authorization"] = (
        f"Bearer {user['login']}"
    )

    assert get("/users/me") == user

    # Create wallets.

    card = post(
        "/wallets",
        name="card",
        initial_balance="10.00"
    )

    cash = post(
        "/wallets",
        name="cash"
    )

    # Add income.

    income = post(
        "/operations/income",
        wallet_name="card",
        amount="100.50"
    )

    # Transfer money.

    transfer = post(
        "/operations/transfer",
        from_wallet_id=card["id"],
        to_wallet_id=cash["id"],
        amount="25.25"
    )

    # Add expense.

    expense = post(
        "/operations/expense",
        wallet_name="cash",
        amount="4.70"
    )

    # Attempt to spend more than available.

    rejected = client.post(
        prefix + "/operations/expense",
        json={
            "wallet_name": "cash",
            "amount": "20.56"
        }
    )

    assert rejected.status_code == 400

    # Verify both wallet balances.

    wallets = {
        wallet["name"]: Decimal(wallet["balance"])
        for wallet in get("/wallets")
    }

    assert wallets == {
        "card": Decimal("85.25"),
        "cash": Decimal("20.55")
    }

    # Verify total balance.

    total = get("/total_balance")

    assert Decimal(
        total["total_balance"]
    ) == Decimal("105.80")

    # Verify operation history.

    history = get("/operations")

    assert [
        row["id"] for row in history
    ] == [
        expense["id"],
        transfer["id"],
        income["id"]
    ]

    # Verify wallet filtering.

    cash_history = get(
        "/operations",
        wallet_id=cash["id"]
    )

    assert [
        row["id"] for row in cash_history
    ] == [
        expense["id"]
    ]