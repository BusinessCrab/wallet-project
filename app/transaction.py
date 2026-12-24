from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy.orm import Session

@contextmanager
def transaction(db: Session) -> Iterator[None]:
    try:
        yield
        db.commit()

    except Exception:
        db.rollback()
        raise