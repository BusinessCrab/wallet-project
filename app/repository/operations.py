from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session
from sqlalchemy import select

from app.enum import CurrencyEnum, OperationType
from app.models import Operation, Wallet


def create_operation(
    db: Session,
    wallet_id: int,
    type: str,
    amount: Decimal,
    currency: CurrencyEnum,
    category: str | None = None,
    subcategory: str | None = None
) -> Operation:
    operation = Operation(
        wallet_id=wallet_id,
        type=type,
        amount=amount,
        currency=currency,
        category=category,
        subcategory=subcategory
    )

    db.add(operation)
    db.flush()

    return operation

def get_operations_list(
    db: Session,
    user_id: int,
    wallet_id: int | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> list[Operation]:
    '''query = db.query(Operation).filter(Operation.wallet_id.in_(wallet_ids))

    if date_from:
        query = query.filter(Operation.created_at >= date_from)

    if date_to:
        query = query.filter(Operation.created_at >= date_to)

    return query.all()'''

    statement = (
        select(Operation)
        .join(Wallet, Operation.wallet_id == Wallet.id)
        .where(Wallet.user_id == user_id)
    )

    if wallet_id is not None:
        statement = statement.where(
            Operation.wallet_id == wallet_id
        )

    if date_from is not None:
        statement = statement.where(
            Operation.created_at >= date_from
        )

    if date_to is not None:
        statement = statement.where(
            Operation.created_at <= date_to
        )

    statement = statement.order_by(
        Operation.created_at.desc(),
        Operation.id.desc()
    )

    return list(db.scalars(statement))