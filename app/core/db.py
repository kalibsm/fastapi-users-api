from collections.abc import Generator

from sqlalchemy import create_engine
from sqlmodel import Session
from app.core.config import settings

engine = create_engine(str(settings.database_url), echo=settings.debug)


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
