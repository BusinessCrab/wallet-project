import asyncio
import json

import pytest

from fastapi import Request

from app.exception_handler import exception_handler
from app.exceptions import InvalidTransferException


def test_invalid_transfer_maps_to_validation_error():
    request = Request({"type": "http"})

    response = asyncio.run(
        exception_handler(
            request,
            InvalidTransferException()
        )
    )

    assert response.status_code == 422

    assert json.loads(response.body) == {
        "detail": "Invalid transfer"
    }


def test_unmapped_error_is_reraised():
    request = Request({"type": "http"})

    error = RuntimeError("unknown error")

    with pytest.raises(RuntimeError) as raised:
        asyncio.run(
            exception_handler(
                request,
                error
            )
        )

    assert raised.value is error