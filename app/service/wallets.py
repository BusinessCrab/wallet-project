from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Wallet, User
from app.schemas import CreateWalletRequest
from app.repository import wallets as wallets_repository

def get_balance(db: Session, current_user: User, wallet_name: str | None = None):
    if wallet_name is None:
        wallets: list[Wallet] = wallets_repository.get_all_wallets(db, current_user.id)
        return {"total_balance": sum(wallet.balance for wallet in wallets)}

    wallet = wallets_repository.get_wallet_by_name(db, current_user.id, wallet_name)

    if wallet is None:
        raise HTTPException(
            status_code=404,
            detail=f"Wallet '{wallet_name}' not found"
        )

    return {"Wallet": wallet_name, "Balance": wallet.balance}

def create_wallet(db: Session, current_user: User, wallet: CreateWalletRequest):
    if wallets_repository.is_wallet_exist(db, current_user.id, wallet.name):
        raise HTTPException(
            status_code=404,
            detail=f"Wallet '{wallet.name}' already exists"
        )

    wallet: Wallet = wallets_repository.create_wallet(db, current_user.id, wallet.name, wallet.initial_balance)
    db.commit()

    return {
        "message": f"Wallet '{wallet.name}' created",
        "wallet": wallet.name,
        "balance": wallet.balance
    }