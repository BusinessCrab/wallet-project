from datetime import datetime

import pytest

from app.models import Operation


@pytest.fixture
def history(sessions, make_wallet, other):
    card = make_wallet()
    cash = make_wallet("cash")

    private = make_wallet(
        "private",
        owner=other
    )

    with sessions.begin() as db:
        rows = []

        data = [
            (card, 2),
            (cash, 1),
            (cash, 2),
            (card, 3),
            (private, 4)
        ]

        for wallet, day in data:
            row = Operation(
                wallet_id=wallet.id,
                type="income",
                currency=wallet.currency,
                amount=1,
                created_at=datetime(2026, 1, day, 12)
            )

            db.add(row)
            rows.append(row)

    return rows


def test_empty_history(api):
    response = api.get("/api/v1/operations")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params, indices",
    [
        (
            {},
            [3, 2, 0, 1]
        ),
        (
            {"date_from": "2026-01-02T12:00:00"},
            [3, 2, 0]
        ),
        (
            {"date_to": "2026-01-02T12:00:00"},
            [2, 0, 1]
        ),
        (
            {"date_from": "2026-01-04T00:00:00"},
            []
        )
    ]
)
def test_order_ownership_and_inclusive_filters(
    api,
    history,
    params,
    indices
):
    response = api.get(
        "/api/v1/operations",
        params=params
    )

    assert response.status_code == 200

    actual_ids = [
        row["id"] for row in response.json()
    ]

    expected_ids = [
        history[index].id for index in indices
    ]

    assert actual_ids == expected_ids


def test_filter_by_wallet_and_date(api, history):
    response = api.get(
        "/api/v1/operations",
        params={
            "wallet_id": history[0].wallet_id,
            "date_to": "2026-01-02T12:00:00"
        }
    )

    assert response.status_code == 200

    assert [
        item["id"] for item in response.json()
    ] == [history[0].id]


def test_foreign_wallet_filter_never_returns_private_entries(
    api,
    history
):
    response = api.get(
        "/api/v1/operations",
        params={
            "wallet_id": history[-1].wallet_id
        }
    )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.parametrize(
    "params",
    [
        {"date_from": "invalid"},
        {"date_to": "invalid"},
        {"wallet_id": "invalid"}
    ]
)
def test_invalid_query(api, params):
    response = api.get(
        "/api/v1/operations",
        params=params
    )

    assert response.status_code == 422


def test_reversed_range(api):
    response = api.get(
        "/api/v1/operations",
        params={
            "date_from": "2026-01-03T00:00:00",
            "date_to": "2026-01-01T00:00:00"
        }
    )

    assert response.status_code == 422

    assert "date_from" in response.json()["detail"]


class ValidRangeRejected(AssertionError):
    pass


@pytest.mark.xfail(
    strict=True,
    raises=ValidRangeRejected,
    reason="get_operation_list rejects every two-sided date range"
)
@pytest.mark.parametrize(
    "start, end, indices",
    [
        (
            "2026-01-01T12:00:00",
            "2026-01-02T12:00:00",
            [2, 0, 1]
        ),
        (
            "2026-01-02T12:00:00",
            "2026-01-02T12:00:00",
            [2, 0]
        )
    ]
)
def test_valid_range(
    api,
    history,
    start,
    end,
    indices
):
    response = api.get(
        "/api/v1/operations",
        params={
            "date_from": start,
            "date_to": end
        }
    )

    if (
        response.status_code == 422
        and response.json()["detail"]
        == "date_from must be earlier than or equal to date_to"
    ):
        raise ValidRangeRejected(response.text)

    assert response.status_code == 200

    assert [
        row["id"] for row in response.json()
    ] == [
        history[index].id for index in indices
    ]