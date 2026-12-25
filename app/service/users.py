from fastapi import HTTPException

from sqlalchemy.orm import Session

from app import transaction
from app.repository import users as users_repository
from app.schemas import UserResponse
from app.transaction import transaction
from app.exceptions import UserAlreadyExistsException

def create_user(
    db: Session,
    login: str
) -> UserResponse:
    with transaction(db):
        if users_repository.get_user(db, login):
            raise UserAlreadyExistsException(login)

        user = users_repository.create_user(db, login)

        return UserResponse.model_validate(user)