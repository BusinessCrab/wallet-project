from decimal import Decimal
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import URL, create_engine, event, select
from sqlalchemy.orm import sessionmaker

from app import database, dependency
from app.enum import CurrencyEnum
from app.models import Operation, User, Wallet


@pytest.fixture
def sessions(tmp_path, monkeypatch):
    url = URL.create(
        "sqlite",
        database=str(tmp_path / "test.sqlite")
    )

    engine = create_engine(
        url,
        connect_args={"check_same_thread": False}
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")

    factory = sessionmaker(
        bind=engine,
        autoflush=False,
        expire_on_commit=False
    )

    monkeypatch.setattr(database, "engine", engine)

    try:
        database.Base.metadata.create_all(engine)
        yield factory
    finally:
        engine.dispose()

@pytest.fixture(autouse=True)
def block_live_rates(monkeypatch):
    def unexpected_http(*args, **kwargs):
        pytest.fail(
            "Live exchange requests are disable"
            "Use a mocked exchange rate"
        )

    monkeypatch.setattr(
        "aiohttp.ClientSession",
        unexpected_http
    )

@pytest.fixture
def rate(monkeypatch):
    mock = AsyncMock(return_value=Decimal("90.25"))

    monkeypatch.setattr(
        "app.service.operations.get_exchange_rate",
        mock
    )

    monkeypatch.setattr(
        "app.service.exchange.get_exchange_rate",
        mock
    )

    return mock

@pytest.fixture
def client(sessions, monkeypatch):
    from main import app

    def get_test_db():
        with sessions() as db:
            yield db

    monkeypatch.setitem(
        app.dependency_overrides,
        dependency.get_db,
        get_test_db
    )

    with TestClient(app) as http:
        yield http

@pytest.fixture
def make_user(sessions):
    def create(login: str) -> User:
        with sessions.begin() as db:
            user = User(login=login)
            db.add(user)

        return user

    return create

@pytest.fixture
def user(make_user) -> User:
    return make_user("alice")

@pytest.fixture
def other(make_user) -> User:
    return make_user("bob")

@pytest.fixture
def api(client, user):
    client.headers["Authorization"] = f"Bearer {user.login}"

    return client

@pytest.fixture
def make_wallet(sessions, user):
    def create(
        name: str  = "card",
        balance: str = "200.000",
        currency: str = "rub",
        owner: User | None = None
    ) -> Wallet:
        with sessions.begin() as db:
            wallet = Wallet(
                name=name,
                balance=Decimal(balance),
                currency=CurrencyEnum(currency),
                user_id=(owner or user).id
            )

            db.add(wallet)

        return wallet

    return create

@pytest.fixture
def wallet(make_wallet) -> Wallet:
    return make_wallet()

@pytest.fixture
def snapshot(sessions):
    def read():
        with sessions() as db:
            balances = dict(
                db.execute(
                    select(Wallet.id, Wallet.balance)
                ).all()
            )

            entries = list(
                db.scalars(
                    select(Operation).order_by(Operation.id)
                )
            )

            return balances, entries

    return read