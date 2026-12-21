"""GoF Factory Method (Фабричний метод).

* UserFactory — створює користувачів різних ролей. Спільний алгоритм
  створення описано в базовому класі UserCreator, а ролі-специфічні кроки
  (validate/customize) перевизначаються в підкласах.
* LessonFactory — створює уроки різних типів (відео, текст, тест).
  Нові типи уроків додаються реєстрацією нового творця без зміни
  існуючого коду (принцип відкритості/закритості, OCP).
"""
from abc import ABC, abstractmethod

from app.core.exceptions import DomainError
from app.core.security import hash_password
from app.models import AnswerOption, Lesson, LessonKind, Question, QuestionType, Role, User


# --------------------------------------------------------------- Користувачі
class UserCreator(ABC):
    role: Role

    def create(self, *, email: str, full_name: str, password: str, **extra) -> User:
        if len(password) < 6:
            raise DomainError("Пароль має містити щонайменше 6 символів")
        self.validate(extra)
        user = User(
            email=email.strip().lower(),
            full_name=full_name.strip(),
            password_hash=hash_password(password),
            role=self.role.value,
        )
        self.customize(user, extra)
        return user

    def validate(self, extra: dict) -> None:  # hook
        return None

    def customize(self, user: User, extra: dict) -> None:  # hook
        return None


class StudentCreator(UserCreator):
    role = Role.STUDENT


class TeacherCreator(UserCreator):
    role = Role.TEACHER

    def customize(self, user: User, extra: dict) -> None:
        user.bio = extra.get("bio") or "Викладач платформи EduPlatform"


class AdminCreator(UserCreator):
    role = Role.ADMIN


class UserFactory:
    _creators: dict[str, UserCreator] = {
        Role.STUDENT: StudentCreator(),
        Role.TEACHER: TeacherCreator(),
        Role.ADMIN: AdminCreator(),
    }

    @classmethod
    def create(cls, role: str, **data) -> User:
        creator = cls._creators.get(role)
        if creator is None:
            raise DomainError(f"Невідома роль: {role}")
        return creator.create(**data)


# --------------------------------------------------------------------- Уроки
def build_question(spec: dict, position: int = 0) -> Question:
    qtype = spec.get("qtype", QuestionType.SINGLE)
    question = Question(
        text=spec["text"],
        qtype=qtype,
        points=int(spec.get("points", 1)),
        position=spec.get("position", position),
        correct_text=spec.get("correct_text"),
    )
    if qtype != QuestionType.TEXT:
        options = spec.get("options", [])
        if len(options) < 2:
            raise DomainError("Питання з вибором має містити щонайменше 2 варіанти")
        if not any(o.get("is_correct") for o in options):
            raise DomainError("Позначте хоча б одну правильну відповідь")
        question.options = [
            AnswerOption(text=o["text"], is_correct=bool(o.get("is_correct"))) for o in options
        ]
    return question


class LessonCreator(ABC):
    kind: LessonKind

    def create(self, *, title: str, position: int = 0, is_preview: bool = False, **data) -> Lesson:
        if not title or not title.strip():
            raise DomainError("Назва уроку обов'язкова")
        self.validate(data)
        lesson = Lesson(
            title=title.strip(), kind=self.kind.value, position=position, is_preview=is_preview
        )
        self.fill(lesson, data)
        return lesson

    def validate(self, data: dict) -> None:
        return None

    @abstractmethod
    def fill(self, lesson: Lesson, data: dict) -> None: ...


class VideoLessonCreator(LessonCreator):
    kind = LessonKind.VIDEO

    def validate(self, data: dict) -> None:
        if not data.get("video_url"):
            raise DomainError("Для відеолекції потрібне посилання на відео")

    def fill(self, lesson: Lesson, data: dict) -> None:
        lesson.video_url = data["video_url"]
        lesson.content = data.get("content", "")
        lesson.duration_min = int(data.get("duration_min") or 10)


class TextLessonCreator(LessonCreator):
    kind = LessonKind.TEXT

    def validate(self, data: dict) -> None:
        if not data.get("content"):
            raise DomainError("Текстовий матеріал не може бути порожнім")

    def fill(self, lesson: Lesson, data: dict) -> None:
        lesson.content = data["content"]
        words = len(lesson.content.split())
        lesson.duration_min = int(data.get("duration_min") or max(3, round(words / 180)))


class QuizLessonCreator(LessonCreator):
    kind = LessonKind.QUIZ

    def fill(self, lesson: Lesson, data: dict) -> None:
        lesson.content = data.get("content", "Дайте відповіді на питання модуля.")
        questions = data.get("questions", [])
        lesson.questions = [build_question(q, i) for i, q in enumerate(questions)]
        lesson.duration_min = int(data.get("duration_min") or max(5, 2 * len(questions)))


class LessonFactory:
    _creators: dict[str, LessonCreator] = {
        LessonKind.VIDEO: VideoLessonCreator(),
        LessonKind.TEXT: TextLessonCreator(),
        LessonKind.QUIZ: QuizLessonCreator(),
    }

    @classmethod
    def register(cls, kind: str, creator: LessonCreator) -> None:
        cls._creators[kind] = creator

    @classmethod
    def create(cls, kind: str, **data) -> Lesson:
        creator = cls._creators.get(kind)
        if creator is None:
            raise DomainError(f"Невідомий тип уроку: {kind}")
        return creator.create(**data)
