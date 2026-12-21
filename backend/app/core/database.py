"""Робота з базою даних (Singleton) та залежність get_db для FastAPI."""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.patterns.singleton import SingletonMeta


class Database(metaclass=SingletonMeta):
    """Тримає єдиний engine і фабрику сесій для всього застосунку."""

    def __init__(self) -> None:
        url = Settings().database_url
        connect_args = {"check_same_thread": False} if url.startswith("sqlite") else {}
        self.engine = create_engine(url, connect_args=connect_args)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, expire_on_commit=False
        )

    def create_all(self) -> None:
        from app.models import Base  # noqa: WPS433 — імпорт усіх моделей

        Base.metadata.create_all(self.engine)

    def drop_all(self) -> None:
        from app.models import Base

        Base.metadata.drop_all(self.engine)

    def session(self) -> Session:
        return self.session_factory()


def get_db() -> Iterator[Session]:
    db = Database().session()
    try:
        yield db
    finally:
        db.close()
