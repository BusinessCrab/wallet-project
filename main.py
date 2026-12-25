from fastapi import FastAPI

from app.api.v1.wallets import router as wallets_router
from app.api.v1.operations import router as operations_router
from app.api.v1.users import router as users_router
from app.database import Base, engine
from app.exception_handler import exception_handler
from app.exceptions import BaseException

app = FastAPI()

app.add_exception_handler(
    BaseException,
    exception_handler
)

app.include_router(
    users_router,
    prefix="/api/v1",
    tags=["users"]
)

app.include_router(
    wallets_router,
    prefix="/api/v1",
    tags=["wallets"]
)

app.include_router(
    operations_router,
    prefix="/api/v1",
    tags=["operations"]
)

Base.metadata.create_all(bind=engine)