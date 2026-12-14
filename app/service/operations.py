from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Wallet
from app.schemas import OperationRequest
from app.repository import wallets as wallets_repository

def add_income(db: Session, operation: OperationRequest):
    if not wallets_repository.is_wallet_exist(db, operation.wallet_name):
        raise HTTPException(
            status_code=404,
            detail=f"Wallet '{operation.wallet_name}' not found"
        )

    wallet: Wallet | None = wallets_repository.add_income(db, operation.wallet_name, operation.amount)
    db.commit()

    return {
        "message": "Income added",
        "wallet": operation.wallet_name,
        "amount": operation.amount,
        "description": operation.description,
        "new_balance": wallet.balance
    }

def add_expense(db: Session, operation: OperationRequest):
    if not wallets_repository.is_wallet_exist(db, operation.wallet_name):
        return HTTPException(
            status_code=404,
            detail=f"Wallet '{operation.wallet_name}' not found"
        )

    wallet = wallets_repository.get_wallet_by_name(db, operation.wallet_name)
    if wallet.balance < operation.amount:
        raise HTTPException(
            status_code=404,
            detail=f"Not enough money. Available: '{wallet.balance}'"
        )

    wallet: Wallet | None = wallets_repository.add_expanse(db, operation.wallet_name, operation.amount)
    db.commit()

    return {
        "message": "Expanse added",
        "wallet": operation.wallet_name,
        "amount": operation.amount,
        "description": operation.description,
        "new_balance": wallet.balance
    }