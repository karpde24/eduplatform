"""GoF Observer (Спостерігач).

EventBus (суб'єкт, Singleton) розсилає доменні події підписаним
спостерігачам. Бізнес-логіка (LearningFacade) лише публікує події
й нічого не знає про те, хто і як на них реагує (слабке зв'язування).
"""
import logging
from abc import ABC, abstractmethod
from collections import defaultdict
from dataclasses import dataclass, field
from enum import StrEnum

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.patterns.singleton import SingletonMeta

log = logging.getLogger("eduplatform.events")


class Event(StrEnum):
    USER_REGISTERED = "user.registered"
    COURSE_ENROLLED = "course.enrolled"
    LESSON_COMPLETED = "lesson.completed"
    QUIZ_SUBMITTED = "quiz.submitted"
    QUIZ_REVIEWED = "quiz.reviewed"
    COURSE_COMPLETED = "course.completed"
    CERTIFICATE_ISSUED = "certificate.issued"
    COURSE_PUBLISHED = "course.published"


@dataclass
class DomainEvent:
    name: Event
    db: Session
    payload: dict = field(default_factory=dict)


class Observer(ABC):
    @abstractmethod
    def update(self, event: DomainEvent) -> None: ...


class EventBus(metaclass=SingletonMeta):
    ANY = "*"

    def __init__(self) -> None:
        self._subscribers: dict[str, list[Observer]] = defaultdict(list)

    def subscribe(self, event: str, observer: Observer) -> None:
        if observer not in self._subscribers[event]:
            self._subscribers[event].append(observer)

    def unsubscribe(self, event: str, observer: Observer) -> None:
        if observer in self._subscribers[event]:
            self._subscribers[event].remove(observer)

    def publish(self, event: DomainEvent) -> None:
        for observer in [*self._subscribers[event.name], *self._subscribers[self.ANY]]:
            observer.update(event)

    def clear(self) -> None:
        self._subscribers.clear()


# ----------------------------------------------------------- Спостерігачі
class NotificationObserver(Observer):
    """Створює внутрішні сповіщення користувачам (дзвіночок в інтерфейсі)."""

    def update(self, event: DomainEvent) -> None:
        from app.models import Course, Enrollment, Notification, Role, User

        p, db = event.payload, event.db

        def notify(user_id, title, message, kind="info", link=None):
            db.add(Notification(user_id=user_id, title=title, message=message, kind=kind, link=link))

        match event.name:
            case Event.USER_REGISTERED:
                notify(p["user_id"], "Ласкаво просимо!", "Обирайте курс у каталозі та починайте навчання.", "welcome", "/catalog")
            case Event.COURSE_ENROLLED:
                notify(p["user_id"], "Ви записані на курс", f"Курс «{p['course_title']}» додано до вашого кабінету.", "enrollment", f"/learn/{p['course_id']}")
                notify(p["teacher_id"], "Новий студент", f"{p['user_name']} записався на «{p['course_title']}».", "teacher")
            case Event.QUIZ_SUBMITTED if p.get("needs_review"):
                notify(p["teacher_id"], "Тест очікує перевірки", f"{p['user_name']}: «{p['lesson_title']}».", "review", "/teacher/reviews")
            case Event.QUIZ_REVIEWED:
                notify(p["user_id"], "Тест перевірено", f"«{p['lesson_title']}»: {p['score']}/{p['max_score']} балів.", "grade", f"/learn/{p['course_id']}")
            case Event.CERTIFICATE_ISSUED:
                notify(p["user_id"], "Сертифікат отримано 🎓", f"Вітаємо із завершенням курсу «{p['course_title']}»!", "certificate", f"/certificates/{p['number']}")
            case Event.COURSE_PUBLISHED:
                # Повідомляємо студентів, що вчились у тій самій категорії
                student_ids = set(db.scalars(
                    select(Enrollment.user_id).join(Course).where(Course.category_id == p["category_id"])
                ))
                if not student_ids:
                    student_ids = set(db.scalars(select(User.id).where(User.role == Role.STUDENT)))
                for uid in student_ids:
                    notify(uid, "Новий курс", f"Опубліковано курс «{p['course_title']}».", "new_course", f"/courses/{p['course_id']}")


class AuditLogObserver(Observer):
    """Пише всі події в журнал застосунку."""

    def update(self, event: DomainEvent) -> None:
        safe = {k: v for k, v in event.payload.items() if not isinstance(v, (list, dict))}
        log.info("event=%s %s", event.name, safe)


def register_default_observers(bus: EventBus | None = None) -> EventBus:
    bus = bus or EventBus()
    bus.clear()
    notifications = NotificationObserver()
    for ev in (Event.USER_REGISTERED, Event.COURSE_ENROLLED, Event.QUIZ_SUBMITTED,
               Event.QUIZ_REVIEWED, Event.CERTIFICATE_ISSUED, Event.COURSE_PUBLISHED):
        bus.subscribe(ev, notifications)
    bus.subscribe(EventBus.ANY, AuditLogObserver())
    return bus
