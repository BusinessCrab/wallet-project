from decimal import Decimal
from http.client import responses

import pytest

from app.enum import CurrencyEnum
from app.exceptions import ExchangeRateUnavailableException


@pytest.mark.parametrize(
    "fields, balance, currency",
    [
        (
                {},
                "0",
                "rub"
        ),
        (
                {
                    "initial_balance": "50.45",
                    "currency": "usd"
                },
                "50.45",
                "usd"
        ),
        (
                {
                    "initial_balance": 10,
                    "currency": "eur"
                },
                "10",
                "eur"
        )
    ]
)
def test_create_wallet(
    api,
    fields,
    balance,
    currency,
    snapshot
):
    response = api.post(
        "/api/v1/wallets",
        json={
            "name": "   cash    ",
            **fields
        }
    )

    assert response.status_code == 200

    wallet = response.json()

    assert wallet["id"] > 0
    assert wallet["name"] == "cash"
    assert wallet["currency"] == currency
    assert Decimal(wallet["balance"]) == Decimal(balance)

    assert snapshot() == (
        {wallet["id"]: Decimal(balance)},
        []
    )

@pytest.mark.parametrize(
    "body",
    [
        {},
        {"name": "  "},
        {"name": "x" * 128},
        {"name": None},
        {
            "name": "cash",
            "initial_balance": "-0.01"
        },
        {
            "name": "cash",
            "initial_balance": "NaN"
        },
        {
            "name": "cash",
            "currency": "gbp"
        }
    ]
)
def test_invalid_wallet(api, body, snapshot):
    response = api.post(
        "/api/v1/wallets",
        json=body
    )

    assert response.status_code == 422

    assert snapshot() == ({}, [])

def test_duplicate_wallet(api, wallet, snapshot):
    response = api.post(
        "/api/v1/wallets",
        json={"name": " card "}
    )

    assert response.status_code == 409

    assert response.json() == {
        "detail": "Wallet 'card' already exists"
    }

    assert snapshot() == (
        {wallet.id: wallet.balance},
        []
    )

def test_names_and_listing_scoped_to_owner(
    api,
    make_wallet,
    other
):
    make_wallet(owner=other)

    cash = make_wallet(
        "cash",
        "12.34",
        "eur"
    )

    response = api.post(
        "/api/v1/wallets",
        json={"name": "card"}
    )

    assert response.status_code == 200

    listing = api.get("/api/v1/wallets")

    assert listing.status_code == 200

    items = {
        wallet["id"]: wallet
        for wallet in listing.json()
    }

    assert set(items) == {
        cash.id,
        response.json()["id"]
    }

    assert items[cash.id]["currency"] == "eur"

    assert Decimal(
        items[cash.id]["balance"]
    ) == Decimal("12.34")

def test_no_wallets(api, rate):
    response = api.get("/api/v1/wallets")

    assert response.status_code == 200
    assert response.json() == []

    total = api.get("/api/v1/total_balance")

    assert total.status_code == 200
    assert Decimal(total.json()["total_balance"]) == 0

    rate.assert_not_awaited()

def test_total_rubles(api, make_wallet, rate):
    make_wallet()
    make_wallet("cash", "29.99")

    response = api.get("/api/v1/total_balance")

    assert response.status_code == 200

    assert Decimal(
        response.json()["total_balance"]
    ) == Decimal('229.9900000000')

    rate.assert_not_awaited()

def test_total_converts_only_owned_wallets(
    api,
    make_wallet,
    other,
    rate
):
    make_wallet("rub", "10")
    make_wallet("usd", "2", "usd")
    make_wallet("eur", "3", "eur")

    make_wallet(
        "foreign",
        "500",
        "usd",
        owner=other
    )

    rates = {
        CurrencyEnum.USD: Decimal("90.25"),
        CurrencyEnum.EUR: Decimal("100.10")
    }

    def convert(base, target):
        assert target == CurrencyEnum.RUB

        return rates[base]

    rate.side_effect = convert

    response = api.get("/api/v1/total_balance")

    assert response.status_code == 200

    assert Decimal(
        response.json()["total_balance"]
    ) == Decimal("490.80")

    assert rate.await_count == 2

def test_total_rate_unavailable(
    api,
    make_wallet,
    rate
):
    make_wallet(currency="usd")

    rate.side_effect = ExchangeRateUnavailableException()

    response = api.get("/api/v1/total_balance")

    assert response.status_code == 503

    assert response.json() == {
        "detail": "Exchange rate is unavailable"
    }