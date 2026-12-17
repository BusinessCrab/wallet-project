from typing import Generator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from fastapi.testclient import TestClient

from app.database import Base
from app.dependency import get_db
from main import app
from decimal import Decimal
from app.models import User, Wallet

TEST_DATABASE_URL = "sqlite:///./finance.db"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)
def get_test_db() -> Generator[Session, None, None]:
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = get_test_db

@pytest.fixture()
def client():
    yield TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    # create table before the start
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)

@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()

@pytest.fixture()
def user(db_session: Session) -> User:
    user = User(login="test")
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture()
def wallet(db_session: Session, user: User) -> Wallet:
    wallet = Wallet(
        name="card",
        balance=Decimal("200"),
        user_id=user.id
    )

    db_session.add(wallet)
    db_session.commit()
    return wallet

@pytest.fixture()
def auth_headers(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {user.login}"}