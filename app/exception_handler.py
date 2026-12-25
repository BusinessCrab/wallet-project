from fastapi import Request
from fastapi.responses import JSONResponse

from app.exceptions import (
    WalletNotFoundException,
    WalletAlreadyExistsException,
    InsufficientFundsException,
    UserAlreadyExistsException,
    ExchangeRateUnavailableException,
    InvalidTransferException,
    InvalidDateRangeException
)

EXCEPTION_STATUS_CODES = {
    WalletNotFoundException: 404,
    WalletAlreadyExistsException: 409,
    InsufficientFundsException: 400,
    UserAlreadyExistsException: 409,
    ExchangeRateUnavailableException: 503,
    InvalidTransferException: 422,
    InvalidDateRangeException: 422
}

async def exception_handler(
    request: Request,
    exception: Exception
) -> JSONResponse:
    status_code = EXCEPTION_STATUS_CODES.get(type(exception))

    if status_code is None:
        raise exception

    return JSONResponse(
        status_code=status_code,
        content={"detail": str(exception) or "Error"}
    )