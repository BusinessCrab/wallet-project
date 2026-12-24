from sqlalchemy.orm import Session
from sqlalchemy import select

from app.models import User

def get_user(
    db: Session,
    login: str
) -> User | None:
    statement = select(User).where(
        User.login == login
    )

    return db.scalar(statement)

def create_user(
    db: Session,
    login: str
) -> User:
    user = User(login=login)

    db.add(user)
    db.flush()

    return user