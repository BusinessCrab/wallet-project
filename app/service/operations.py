from datetime import datetime
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.enum import OperationType
from app.models import Wallet, User, Operation
from app.schemas import OperationRequest, OperationResponse
from app.repository import wallets as wallets_repository
from app.repository import operations as operations_repository
from app.service.exchange import get_exchange_rate


def add_income(
    db: Session,
    current_user: User,
    operation: OperationRequest
) -> OperationResponse:
    if not wallets_repository.wallet_exist(db, current_user.id, operation.wallet_name):
        raise HTTPException(
            status_code=404,
            detail=f"Wallet '{operation.wallet_name}' not found"
        )

    wallet = wallets_repository.get_wallet_by_name(db, current_user.id, operation.wallet_name)
    wallet.balance += operation.amount
    operation = operations_repository.create_operation(
        db=db,
        wallet_id=wallet.id,
        type=OperationType.INCOME,
        amount=operation.amount,
        currency=wallet.currency,
        category=operation.description
    )
    db.commit()

    return OperationResponse.model_validate(operation)

def add_expense(
    db: Session,
    current_user: User,
    operation: OperationRequest
) -> OperationResponse:
    if not wallets_repository.wallet_exist(db, current_user.id, operation.wallet_name):
        raise HTTPException(
            status_code=404,
            detail=f"Wallet '{operation.wallet_name}' not found"
        )

    wallet = wallets_repository.get_wallet_by_name(db, current_user.id, operation.wallet_name)
    if wallet.balance < operation.amount:
        raise HTTPException(
            status_code=400,
            detail=f"Not enough money. Available: '{wallet.balance}'"
        )

    wallet.balance -= operation.amount
    operation: Operation | None = operations_repository.create_operation(
        db=db,
        wallet_id=wallet.id,
        type=OperationType.EXPENSE,
        amount=operation.amount,
        currency=wallet.currency,
        category=operation.description
    )
    db.commit()

    return OperationResponse.model_validate(operation)

def get_operation_list(
    db: Session,
    current_user: User,
    wallet_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None
) -> list[OperationResponse]:
    '''if wallet_id:
        wallet = wallets_repository.get_wallet_by_id(db, current_user.id, wallet_id)
        if not wallet:
            raise HTTPException(
                status_code=404,
                detail=f"Wallets '{wallet_id}' not found"
            )
        wallets_ids = [wallet.id]
    else:
        wallets = wallets_repository.get_wallets_by_user_id(db, current_user.id)
        wallets_ids = [w.id for w in wallets]

    operations = operations_repository.get_operations_list(
        db,
        wallets_ids,
        date_from,
        date_to
    )

    result = []
    for operation in operations:
        result.append(OperationResponse.model_validate(operation))
    return result'''

    if date_from is not None and date_to is not None:
        raise HTTPException(
            status_code=404,
            detail=f"Dates is not found"
        )

    if wallet_id is not None:
        wallets_repository.get_wallet_by_id(db, current_user.id, wallet_id)

    operations = operations_repository.get_operations_list(
        db=db,
        user_id=current_user.id,
        wallet_id = wallet_id,
        date_from=date_from,
        date_to=date_to
    )

    return [
        OperationResponse.model_validate(operation)
        for operation in operations
    ]

async def transfer_between_wallets(
    db: Session,
    user_id: int,
    from_wallet_id: int,
    to_wallet_id: int,
    amount: Decimal
) -> OperationResponse:
    from_wallet = wallets_repository.get_wallet_by_id(db, user_id, from_wallet_id)
    to_wallet = wallets_repository.get_wallet_by_id(db, user_id, to_wallet_id)

    if not from_wallet or not to_wallet:
        raise HTTPException(404, "Wallet not found!")

    if from_wallet.balance < amount:
        raise HTTPException(
            400,
            f"Not enough money: {from_wallet.balance} {from_wallet.currency}"
        )

    target_amount = amount
    if from_wallet.currency != to_wallet.currency:
        exchange_rate = await get_exchange_rate(
            from_wallet.currency, to_wallet.currency
        ) # get async
        target_amount = round(amount * exchange_rate, 2)

    from_wallet.balance = round(from_wallet.balance - amount, 2)
    to_wallet.balance = round(to_wallet.balance + target_amount, 2)
    operation = operations_repository.create_operation(
        db=db,
        wallet_id=from_wallet.id,
        type=OperationType.TRANSFER,
        amount=target_amount,
        currency=to_wallet.currency,
        category="Transfer"
    )

    db.add(from_wallet)
    db.add(to_wallet)
    db.add(operation)
    db.commit() # save to db

    return OperationResponse.model_validate(operation)