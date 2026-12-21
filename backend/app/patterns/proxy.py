"""GoF Proxy (Замісник) — захищений доступ до матеріалів уроку.

LessonAccessProxy має той самий інтерфейс, що й реальний сервіс
RealLessonContent, але перед делегуванням перевіряє права: урок
доступний, якщо він відкритий для попереднього перегляду, користувач
записаний на курс, є його викладачем або адміністратором.
Реальний об'єкт створюється ліниво — лише після успішної перевірки.
"""
from abc import ABC, abstractmethod

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AccessDenied, NotFound
from app.models import Enrollment, Lesson, LessonKind, Role, User
from app.patterns.state import EnrollmentContext


class LessonContent(ABC):
    @abstractmethod
    def get(self, lesson_id: int) -> dict: ...


class RealLessonContent(LessonContent):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, lesson_id: int) -> dict:
        lesson = self.db.get(Lesson, lesson_id)
        data = {
            "id": lesson.id, "title": lesson.title, "kind": lesson.kind,
            "content": lesson.content, "video_url": lesson.video_url,
            "duration_min": lesson.duration_min, "module_id": lesson.module_id,
            "module_title": lesson.module.title, "course_id": lesson.module.course_id,
        }
        if lesson.kind == LessonKind.QUIZ:
            # Правильні відповіді ніколи не віддаються клієнту
            data["questions"] = [
                {
                    "id": q.id, "text": q.text, "qtype": q.qtype, "points": q.points,
                    "options": [{"id": o.id, "text": o.text} for o in q.options],
                }
                for q in lesson.questions
            ]
        return data


class LessonAccessProxy(LessonContent):
    def __init__(self, db: Session, user: User | None) -> None:
        self.db = db
        self.user = user
        self._real: RealLessonContent | None = None

    def _check_access(self, lesson: Lesson) -> None:
        if lesson.is_preview:
            return
        if self.user is None:
            raise AccessDenied("Увійдіть, щоб переглянути урок")
        course = lesson.module.course
        if self.user.role == Role.ADMIN or course.teacher_id == self.user.id:
            return
        enrollment = self.db.scalar(
            select(Enrollment).where(Enrollment.user_id == self.user.id, Enrollment.course_id == course.id)
        )
        if enrollment is None or not EnrollmentContext(enrollment).can_learn():
            raise AccessDenied("Запишіться на курс, щоб отримати доступ до уроку")

    def get(self, lesson_id: int) -> dict:
        lesson = self.db.get(Lesson, lesson_id)
        if lesson is None:
            raise NotFound("Урок не знайдено")
        self._check_access(lesson)
        if self._real is None:
            self._real = RealLessonContent(self.db)
        return self._real.get(lesson_id)
