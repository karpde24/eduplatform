"""Узагальнений репозиторій: ізолює доступ до БД від бізнес-логіки (GRASP Pure Fabrication)."""
from typing import Generic, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import NotFound

T = TypeVar("T")


class Repository(Generic[T]):
    model: type[T]
    not_found_message = "Об'єкт не знайдено"

    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, obj_id: int) -> T | None:
        return self.db.get(self.model, obj_id)

    def get_or_404(self, obj_id: int) -> T:
        obj = self.get(obj_id)
        if obj is None:
            raise NotFound(self.not_found_message)
        return obj

    def list(self, **filters) -> list[T]:
        return list(self.db.scalars(select(self.model).filter_by(**filters)))

    def add(self, obj: T) -> T:
        self.db.add(obj)
        self.db.flush()
        return obj

    def delete(self, obj: T) -> None:
        self.db.delete(obj)
