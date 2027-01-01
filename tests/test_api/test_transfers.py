from decimal import Decimal

import pytest

from app.enum import CurrencyEnum
from app.exceptions import ExchangeRateUnavailableException
from app.repository import operations


def transfer(api, source, target, amount):
    return api.post(
        "/api/v1/operations/transfer",
        json={
            "from_wallet_id": source,
            "to_wallet_id": target,
            "amount": amount
        }
    )


@pytest.mark.parametrize(
    "amount",
    ["0.01", "25.75", "200.00"]
)
def test_same_currency_transfer(
    api,
    wallet,
    make_wallet,
    snapshot,
    rate,
    amount
):
    target = make_wallet("cash", "10")

    response = transfer(
        api,
        wallet.id,
        target.id,
        amount
    )

    assert response.status_code == 200

    rate.assert_not_awaited()

    balances, entries = snapshot()

    assert balances == {
        wallet.id: wallet.balance - Decimal(amount),
        target.id: target.balance + Decimal(amount)
    }

    assert sum(balances.values()) == 210

    entry, = entries

    data = response.json()

    assert data["id"] == entry.id
    assert data["type"] == entry.type == "transfer"
    assert data["wallet_id"] == entry.wallet_id == wallet.id

    assert (
        Decimal(data["amount"])
        == entry.amount
        == Decimal(amount)
    )

    assert data["currency"] == entry.currency == "rub"

    history = api.get("/api/v1/operations")

    assert history.status_code == 200

    assert [
        row["id"] for row in history.json()
    ] == [entry.id]


def test_cross_currency_rounds_credit(
    api,
    make_wallet,
    snapshot,
    rate
):
    source = make_wallet(
        "dollars",
        "15",
        "usd"
    )

    target = make_wallet(
        "cash",
        "3",
        "rub"
    )

    rate.return_value = Decimal("90.257")

    response = transfer(
        api,
        source.id,
        target.id,
        "1.25"
    )

    assert response.status_code == 200

    rate.assert_awaited_once_with(
        CurrencyEnum.USD,
        CurrencyEnum.RUB
    )

    balances, entries = snapshot()

    # 1.25 * 90.257 = 112.82125

    assert balances == {
        source.id: Decimal("13.75"),
        target.id: Decimal("115.82")
    }

    entry, = entries

    assert entry.id == response.json()["id"]

    assert (
        entry.amount
        == Decimal(response.json()["amount"])
        == Decimal("112.82")
    )

    assert entry.currency == response.json()["currency"] == "rub"


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": 0},
        {"amount": -1},
        {"amount": "0.001"},
        {"amount": None},
        {"amount": "10000000000000000.00"},
        {"amount": "Infinity"},
        {"from_wallet_id": 0},
        {"to_wallet_id": -1},
        {"to_wallet_id": None}
    ]
)
def test_invalid_transfer(
    api,
    wallet,
    make_wallet,
    snapshot,
    changes
):
    target = make_wallet("cash")

    body = {
        "from_wallet_id": wallet.id,
        "to_wallet_id": target.id,
        "amount": 1
    }

    response = api.post(
        "/api/v1/operations/transfer",
        json={
            **body,
            **changes
        }
    )

    assert response.status_code == 422

    assert snapshot() == (
        {
            wallet.id: 200,
            target.id: 200
        },
        []
    )


def test_same_wallet_rejected(
    api,
    wallet,
    snapshot
):
    response = transfer(
        api,
        wallet.id,
        wallet.id,
        10
    )

    assert response.status_code == 422

    assert snapshot() == (
        {wallet.id: 200},
        []
    )


def test_insufficient_funds_before_conversion(
    api,
    wallet,
    make_wallet,
    rate,
    snapshot
):
    target = make_wallet(
        "euros",
        "5",
        "eur"
    )

    response = transfer(
        api,
        wallet.id,
        target.id,
        "200.01"
    )

    assert response.status_code == 400

    assert "Insufficient funds" in response.json()["detail"]

    rate.assert_not_awaited()

    assert snapshot() == (
        {
            wallet.id: 200,
            target.id: 5
        },
        []
    )


def test_conversion_failure_leaves_both_balances_unchanged(
    api,
    wallet,
    make_wallet,
    snapshot,
    rate
):
    target = make_wallet(
        "euros",
        "5",
        "eur"
    )

    rate.side_effect = ExchangeRateUnavailableException()

    response = transfer(
        api,
        wallet.id,
        target.id,
        15
    )

    assert response.status_code == 503

    assert response.json() == {
        "detail": "Exchange rate is unavailable"
    }

    assert snapshot() == (
        {
            wallet.id: 200,
            target.id: 5
        },
        []
    )


def test_rollback_after_both_updates_and_insert(
    api,
    wallet,
    make_wallet,
    snapshot,
    monkeypatch
):
    target = make_wallet("cash", "5")

    original = operations.create_operation

    def interrupt(*args, **kwargs):
        original(*args, **kwargs)

        raise RuntimeError("interrupted after flush")

    monkeypatch.setattr(
        operations,
        "create_operation",
        interrupt
    )

    with pytest.raises(
        RuntimeError,
        match="interrupted after flush"
    ):
        transfer(
            api,
            wallet.id,
            target.id,
            40
        )

    assert snapshot() == (
        {
            wallet.id: 200,
            target.id: 5
        },
        []
    )


class MissingWalletNameError(AssertionError):
    pass


@pytest.mark.xfail(
    strict=True,
    raises=MissingWalletNameError,
    reason="Transfer reads .name from a missing wallet"
)
@pytest.mark.parametrize(
    "side",
    ["source", "target"]
)
@pytest.mark.parametrize(
    "foreign",
    [False, True],
    ids=["absent", "other-owner"]
)
def test_unavailable_wallet(
    api,
    wallet,
    make_wallet,
    other,
    snapshot,
    side,
    foreign
):
    invalid_id = (
        make_wallet(owner=other).id
        if foreign
        else wallet.id + 100
    )

    source, target = (
        (invalid_id, wallet.id)
        if side == "source"
        else (wallet.id, invalid_id)
    )

    before = snapshot()

    try:
        response = transfer(
            api,
            source,
            target,
            10
        )

    except AttributeError as exc:
        if exc.name != "name" or exc.obj is not None:
            raise

        raise MissingWalletNameError(str(exc)) from exc

    finally:
        assert snapshot() == before

    assert response.status_code == 404

    assert response.json()["detail"] == (
        f"Wallet '{invalid_id}' not found"
    )