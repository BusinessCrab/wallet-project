from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Wallet
from app.schemas import CreateWalletRequest
from app.repository import wallets as wallets_repository

def get_balance(wallet_name: str | None = None):
    db: Session = SessionLocal()
    try:
        if wallet_name is None:
            wallets: list[Wallet] = wallets_repository.get_all_wallets(db)
            return {"total_balance": sum(wallet.amount for wallet in wallets)}

        wallet = wallets_repository.get_wallet_by_name(db, wallet_name)

        if wallet is None:
            raise HTTPException(
                status_code=404,
                detail=f"Wallet '{wallet_name}' not found"
            )

        return {"Wallet": wallet_name, "Balance": wallet.balance}
    finally:
        db.close()

def create_wallet(wallet: CreateWalletRequest):
    db: Session = SessionLocal()
    try:
        if wallets_repository.is_wallet_exist(db, wallet.name):
            raise HTTPException(
                status_code=404,
                detail=f"Wallet '{wallet.name}' already exists"
            )

        wallet: Wallet = wallets_repository.create_wallet(db, wallet.name, wallet.initial_balance)
        db.commit()

        return {
            "message": f"Wallet '{wallet.name}' created",
            "wallet": wallet.name,
            "balance": wallet.balance
        }
    finally:
        db.close()