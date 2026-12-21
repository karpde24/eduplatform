"""GoF State (Стан) — життєвий цикл запису на курс.

Поведінка запису (чи можна навчатись, завершити, скасувати) залежить
від поточного стану. Кожен стан — окремий клас; переходи виконує сам стан,
тому немає розгалужених if/else по полю status.
"""
from abc import ABC

from app.core.exceptions import InvalidTransition
from app.models import Enrollment, EnrollmentStatus, utcnow


class EnrollmentState(ABC):
    status: EnrollmentStatus
    title: str

    def __init__(self, context: "EnrollmentContext") -> None:
        self.context = context

    def can_learn(self) -> bool:
        return False

    def complete(self) -> None:
        raise InvalidTransition(f"Неможливо завершити курс у стані «{self.title}»")

    def cancel(self) -> None:
        raise InvalidTransition(f"Неможливо скасувати запис у стані «{self.title}»")

    def reactivate(self) -> None:
        raise InvalidTransition(f"Неможливо відновити запис у стані «{self.title}»")


class ActiveState(EnrollmentState):
    status = EnrollmentStatus.ACTIVE
    title = "Навчається"

    def can_learn(self) -> bool:
        return True

    def complete(self) -> None:
        self.context.enrollment.completed_at = utcnow()
        self.context.transition_to(CompletedState)

    def cancel(self) -> None:
        self.context.transition_to(CancelledState)


class CompletedState(EnrollmentState):
    status = EnrollmentStatus.COMPLETED
    title = "Завершено"

    def can_learn(self) -> bool:
        return True  # матеріали лишаються доступними для повторення


class CancelledState(EnrollmentState):
    status = EnrollmentStatus.CANCELLED
    title = "Скасовано"

    def reactivate(self) -> None:
        self.context.transition_to(ActiveState)


_STATES = {s.status.value: s for s in (ActiveState, CompletedState, CancelledState)}


class EnrollmentContext:
    def __init__(self, enrollment: Enrollment) -> None:
        self.enrollment = enrollment
        self._state: EnrollmentState = _STATES[enrollment.status](self)

    @property
    def state(self) -> EnrollmentState:
        return self._state

    def transition_to(self, state_cls: type[EnrollmentState]) -> None:
        self._state = state_cls(self)
        self.enrollment.status = state_cls.status.value

    def can_learn(self) -> bool:
        return self._state.can_learn()

    def complete(self) -> None:
        self._state.complete()

    def cancel(self) -> None:
        self._state.cancel()

    def reactivate(self) -> None:
        self._state.reactivate()
