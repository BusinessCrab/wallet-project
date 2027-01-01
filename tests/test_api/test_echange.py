import asyncio

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import pytest

from app.enum import CurrencyEnum
from app.service import exchange


@pytest.fixture
def provider(monkeypatch):
    session = MagicMock()

    session.__aenter__.return_value = session

    response = MagicMock(
        spec=aiohttp.ClientResponse
    )

    session.get.return_value.__aenter__.return_value = response

    response.json = AsyncMock()

    monkeypatch.setattr(
        exchange.aiohttp,
        "ClientSession",
        lambda **kwargs: session
    )

    return session, response


def fetch():
    return asyncio.run(
        exchange.get_exchange_rate(
            CurrencyEnum.USD,
            CurrencyEnum.EUR
        )
    )


def test_selects_requested_currency(provider):
    session, response = provider

    response.json.return_value = {
        "usd": {
            "eur": 0.875,
            "rub": 95
        }
    }

    result = fetch()

    assert isinstance(result, Decimal)
    assert result == Decimal("0.875")

    session.get.assert_called_once()

    assert session.get.call_args.args[0].endswith(
        "/currencies/usd.json"
    )

    response.raise_for_status.assert_called_once()
    response.json.assert_awaited_once()


@pytest.mark.parametrize(
    "failure",
    [
        "timeout",
        "connection",
        "status",
        "json"
    ]
)
def test_provider_failure_uses_fallback(
    provider,
    failure
):
    session, response = provider

    if failure == "timeout":
        session.get.return_value.__aenter__.side_effect = (
            TimeoutError()
        )

    elif failure == "connection":
        session.get.return_value.__aenter__.side_effect = (
            aiohttp.ClientConnectionError()
        )

    elif failure == "status":
        response.raise_for_status.side_effect = (
            aiohttp.ClientError()
        )

    else:
        response.json.side_effect = ValueError(
            "invalid JSON"
        )

    result = fetch()

    assert result == exchange.FALLBACK_RATES[
        CurrencyEnum.USD,
        CurrencyEnum.EUR
    ]

    if failure == "status":
        response.raise_for_status.assert_called_once()
        response.json.assert_not_awaited()


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"usd": {}},
        {"usd": {"eur": None}},
        {"usd": {"eur": "unknown"}}
    ]
)
def test_malformed_rate_uses_fallback(
    provider,
    payload
):
    _, response = provider

    response.json.return_value = payload

    assert fetch() == exchange.FALLBACK_RATES[
        CurrencyEnum.USD,
        CurrencyEnum.EUR
    ]


class UnsafeRate(AssertionError):
    pass


@pytest.mark.xfail(
    strict=True,
    raises=UnsafeRate,
    reason="Provider accepts invalid numeric exchange rates"
)
@pytest.mark.parametrize(
    "invalid",
    [0, -1, True]
)
def test_invalid_numeric_rate_uses_fallback(
    provider,
    invalid
):
    _, response = provider

    response.json.return_value = {
        "usd": {
            "eur": invalid
        }
    }

    result = fetch()

    if result == Decimal(invalid):
        raise UnsafeRate(
            f"Provider returned {invalid!r}, service used {result}"
        )

    assert result == exchange.FALLBACK_RATES[
        CurrencyEnum.USD,
        CurrencyEnum.EUR
    ]


@pytest.mark.xfail(
    strict=True,
    raises=UnsafeRate,
    reason="Decimal(float) introduces binary rounding noise"
)
def test_provider_decimal_precision(provider):
    _, response = provider

    response.json.return_value = {
        "usd": {
            "eur": 0.91
        }
    }

    result = fetch()

    if result == Decimal(0.91):
        raise UnsafeRate(
            f"Expected 0.91, received {result}"
        )

    assert result == Decimal("0.91")