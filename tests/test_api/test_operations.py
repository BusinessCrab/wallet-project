from datetime import datetime
from decimal import Decimal

import pytest

from app.repository import operations


@pytest.mark.parametrize(
    "kind, amount, expected",
    [
        ("income", "50.25", "250.25"),
        ("expense", "50.25", "149.75"),
        ("expense", "200", "0")
    ]
)
def test_post_operation(
    api,
    wallet,
    snapshot,
    kind,
    amount,
    expected
):
    response = api.post(
        f"/api/v1/operations/{kind}",
        json={
            "wallet_name": "  card  ",
            "amount": amount,
            "description": "Example"
        }
    )

    assert response.status_code == 200

    data = response.json()

    balances, entries = snapshot()

    assert balances == {
        wallet.id: Decimal(expected)
    }

    entry, = entries

    assert data["id"] == entry.id
    assert data["wallet_id"] == entry.wallet_id == wallet.id
    assert data["type"] == entry.type == kind
    assert data["currency"] == entry.currency == "rub"

    assert (
        Decimal(data["amount"])
        == entry.amount
        == Decimal(amount)
    )

    assert data["category"] == entry.category == "Example"
    assert data["subcategory"] is None

    assert (
        datetime.fromisoformat(data["created_at"])
        == entry.created_at
    )


def test_repeated_decimal_operations(
    api,
    make_wallet,
    snapshot
):
    usd = make_wallet(
        "cash",
        "0",
        "usd"
    )

    operations_data = [
        ("income", "0.10"),
        ("income", "0.20"),
        ("expense", "0.30")
    ]

    for kind, amount in operations_data:
        response = api.post(
            f"/api/v1/operations/{kind}",
            json={
                "wallet_name": usd.name,
                "amount": amount
            }
        )

        assert response.status_code == 200
        assert response.json()["currency"] == "usd"
        assert response.json()["category"] is None

    balances, entries = snapshot()

    assert balances == {usd.id: 0}

    assert [entry.type for entry in entries] == [
        "income",
        "income",
        "expense"
    ]


@pytest.mark.parametrize(
    "kind",
    ["income", "expense"]
)
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"wallet_name": "card"},
        {"amount": 10},
        {
            "wallet_name": "   ",
            "amount": 10
        },
        {
            "wallet_name": "x" * 128,
            "amount": 10
        },
        {
            "wallet_name": "card",
            "amount": 0
        },
        {
            "wallet_name": "card",
            "amount": "-0.01"
        },
        {
            "wallet_name": "card",
            "amount": "NaN"
        },
        {
            "wallet_name": "card",
            "amount": "abc"
        },
        {
            "wallet_name": "card",
            "amount": 10,
            "description": "x" * 256
        }
    ]
)
def test_invalid_operation(
    api,
    wallet,
    snapshot,
    kind,
    body
):
    response = api.post(
        f"/api/v1/operations/{kind}",
        json=body
    )

    assert response.status_code == 422

    assert snapshot() == (
        {wallet.id: wallet.balance},
        []
    )


@pytest.mark.parametrize(
    "kind",
    ["income", "expense"]
)
@pytest.mark.parametrize(
    "name",
    ["missing", "private"]
)
def test_missing_or_unowned_wallet(
    api,
    make_wallet,
    other,
    snapshot,
    kind,
    name
):
    private = make_wallet(
        "private",
        owner=other
    )

    response = api.post(
        f"/api/v1/operations/{kind}",
        json={
            "wallet_name": name,
            "amount": 1
        }
    )

    assert response.status_code == 404

    assert response.json() == {
        "detail": f"Wallet '{name}' not found"
    }

    assert snapshot() == (
        {private.id: private.balance},
        []
    )


def test_same_name_affects_only_owner(
    api,
    other,
    wallet,
    make_wallet,
    snapshot
):
    theirs = make_wallet(owner=other)

    response = api.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": wallet.name,
            "amount": 1
        }
    )

    assert response.status_code == 200

    balances, entries = snapshot()

    assert balances == {
        wallet.id: 199,
        theirs.id: 200
    }

    assert [
        entry.wallet_id for entry in entries
    ] == [wallet.id]


def test_insufficient_funds(
    api,
    wallet,
    snapshot
):
    response = api.post(
        "/api/v1/operations/expense",
        json={
            "wallet_name": wallet.name,
            "amount": "200.01"
        }
    )

    assert response.status_code == 400

    assert "Insufficient funds" in response.json()["detail"]

    assert snapshot() == (
        {wallet.id: wallet.balance},
        []
    )


@pytest.mark.parametrize(
    "kind",
    ["income", "expense"]
)
def test_rollback_after_flush(
    api,
    wallet,
    snapshot,
    monkeypatch,
    kind
):
    original = operations.create_operation

    def fail_after_write(*args, **kwargs):
        original(*args, **kwargs)

        raise RuntimeError("write interrupted")

    monkeypatch.setattr(
        operations,
        "create_operation",
        fail_after_write
    )

    with pytest.raises(
        RuntimeError,
        match="write interrupted"
    ):
        api.post(
            f"/api/v1/operations/{kind}",
            json={
                "wallet_name": "card",
                "amount": 1
            }
        )

    assert snapshot() == (
        {wallet.id: wallet.balance},
        []
    )