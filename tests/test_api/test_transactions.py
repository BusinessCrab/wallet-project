from unittest.mock import Mock

import pytest

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models import User
from app.transaction import transaction


def test_commit_failure_rolls_back_and_session_is_reusable(
    sessions,
    user
):
    with sessions() as db:
        with pytest.raises(IntegrityError):
            with transaction(db):
                db.add(
                    User(login="first")
                )

                db.flush()

                # Duplicate login causes a database error.
                db.add(
                    User(login=user.login)
                )

        assert not db.in_transaction()

        with transaction(db):
            db.add(
                User(login="second")
            )

    with sessions() as db:
        logins = set(
            db.scalars(select(User.login))
        )

        assert logins == {
            user.login,
            "second"
        }


def test_error_propagates_and_never_commits():
    session = Mock()

    error = RuntimeError("interrupted")

    with pytest.raises(RuntimeError) as raised:
        with transaction(session):
            raise error

    assert raised.value is error

    session.rollback.assert_called_once_with()
    session.commit.assert_not_called()