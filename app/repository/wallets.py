from sqlalchemy.orm import Session

from app.enum import CurrencyEnum
from app.models import Wallet, User

from decimal import Decimal


def is_wallet_exist(db:Session, user_id: int, wallet_name: str) -> bool:
    return db.query(Wallet).filter(Wallet.name == wallet_name, User.id == user_id).first() is not None

def get_wallet_by_name(db: Session, user_id: int, wallet_name: str) -> Wallet | None:
    wallet: Wallet | None  = db.query(Wallet).filter(Wallet.name == wallet_name, User.id == user_id).first()
    return wallet

def get_all_wallets(db: Session, user_id: int) -> list[Wallet]:
    wallets: list[Wallet] = db.query(Wallet).filter(User.id == user_id).all()
    return wallets

def create_wallet(db: Session, user_id: int, wallet_name: str, amount: Decimal, currency: CurrencyEnum) -> Wallet:
    wallet = Wallet(name=wallet_name, balance=amount, user_id=user_id, currency=currency)

    db.add(wallet)
    db.flush()
    db.refresh(wallet)

    return wallet

def get_wallet_by_id(db: Session, user_id: int, wallet_id: int) -> Wallet:
    return db.query(Wallet).filter(Wallet.id == wallet_id,
                                            Wallet.user_id == user_id).scalar()

def add_income(db: Session, user_id: int, wallet_name: str, amount: Decimal) -> Wallet | None:
    wallet = db.query(Wallet).filter(Wallet.name == wallet_name, User.id == user_id).first()
    wallet.balance += amount
    return wallet

def add_expanse(db: Session, user_id: int, wallet_name: str, amount: Decimal) -> Wallet | None:
    wallet = db.query(Wallet).filter(Wallet.name == wallet_name, User.id == user_id).first()
    wallet.balance -= amount
    return wallet