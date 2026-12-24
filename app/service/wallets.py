from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.enum import CurrencyEnum
from app.models import Wallet, User
from app.schemas import CreateWalletRequest, WalletResponse, TotalBalance
from app.repository import wallets as wallets_repository
from app.service import exchange as exchange_service
from app.transaction import transaction


async def get_total_balance(
    db: Session,
    current_user: User
) -> TotalBalance | None:
    wallets: list[Wallet] = wallets_repository.get_wallets_by_user_id(db, current_user.id)
    total_balance = Decimal(0)

    for wallet in wallets:
        if wallet.currency == CurrencyEnum.RUB:
            total_balance += wallet.balance
        else:
            exchange_rate = await exchange_service.get_exchange_rate(wallet.currency, CurrencyEnum.RUB)
            total_balance += exchange_rate * wallet.balance


    return TotalBalance(total_balance=total_balance)

def create_wallet(
    db: Session,
    current_user: User,
    wallet: CreateWalletRequest
) -> WalletResponse | None:
    with transaction(db):
        if wallets_repository.wallet_exist(db, current_user.id, wallet.name):
            raise HTTPException(
                status_code=404,
                detail=f"Wallet '{wallet.name}' already exists"
            )

        wallet: Wallet = wallets_repository.create_wallet(db, current_user.id, wallet.name, wallet.initial_balance, wallet.currency)

        return WalletResponse.model_validate(wallet)

def get_all_wallets(
    db: Session,
    current_user: User
) -> list[WalletResponse] | None:
    wallets = wallets_repository.get_wallets_by_user_id(db, current_user.id)
    return [WalletResponse.model_validate(wallet) for wallet in wallets]