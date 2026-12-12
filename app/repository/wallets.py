from sqlalchemy.orm import Session

from app.models import Wallet

from decimal import Decimal


def is_wallet_exist(db:Session, wallet_name: str) -> bool:
    return db.query(Wallet).filter(Wallet.name == wallet_name).first() is not None

def get_wallet_by_name(db: Session, wallet_name: str) -> Wallet | None:
    wallet: Wallet | None  = db.query(Wallet).filter(Wallet.name == wallet_name).first()
    return wallet

def get_all_wallets(db: Session) -> list[Wallet]:
    wallets: list[Wallet] = db.query(Wallet).all()
    return wallets

def create_wallet(db: Session, wallet_name: str, amount: Decimal) -> Wallet:
    wallet = Wallet(name=wallet_name, balance=amount)

    db.add(wallet)
    db.flush()
    db.refresh(wallet)

    return wallet

def add_income(db: Session, wallet_name: str, amount: Decimal) -> Wallet | None:
    wallet = db.query(Wallet).filter(Wallet.name == wallet_name).first()
    wallet.balance += amount
    return wallet

def add_expanse(db: Session, wallet_name: str, amount: Decimal) -> Wallet | None:
    wallet = db.query(Wallet).filter(Wallet.name == wallet_name).first()
    wallet.balance -= amount
    return wallet