from sqlalchemy.orm import Session
from sqlalchemy import select

from app.enum import CurrencyEnum
from app.models import Wallet

from decimal import Decimal


def wallet_exist(
    db:Session,
    user_id: int,
    wallet_name: str
) -> bool:
    statement = select(
        select(Wallet.id)
        .where(
            Wallet.user_id == user_id,
            Wallet.name == wallet_name
        )
        .exists()
    )

    return bool(db.scalar(statement))

def get_wallet_by_id(
    db: Session,
    user_id: int,
    wallet_id: int
) -> Wallet | None:
    statement = select(Wallet).where(
        Wallet.user_id == user_id,
        Wallet.id == wallet_id
    )

    return db.scalar(statement)

def get_wallet_by_name(
    db: Session,
    user_id: int,
    wallet_name: str
) -> Wallet | None:
    statement = select(Wallet).where(
        Wallet.user_id == user_id,
        Wallet.name == wallet_name
    )

    return db.scalar(statement)

def get_wallets_by_user_id(
    db: Session,
    user_id: int
) -> list[Wallet]:
    statement = (
        select(Wallet)
        .where(Wallet.user_id == user_id)
    )
    # wallets: list[Wallet] = db.query(Wallet).filter(User.id == user_id).all()
    return list(db.scalars(statement))

def create_wallet(
    db: Session,
    user_id: int,
    wallet_name: str,
    amount: Decimal,
    currency: CurrencyEnum
) -> Wallet:
    wallet = Wallet(
        name=wallet_name,
        balance=amount,
        user_id=user_id,
        currency=currency
    )

    db.add(wallet)
    db.flush()

    return wallet