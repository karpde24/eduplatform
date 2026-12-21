"""GoF Builder (Будівельник).

Курс — складний об'єкт (курс → модулі → уроки → питання). CourseBuilder
дозволяє збирати його покроково через fluent-інтерфейс, а CourseDirector
знає «рецепт» побудови курсу зі специфікації (JSON із форми викладача
або сид-даних).
"""
from app.core.exceptions import DomainError
from app.models import Course, CourseStatus, Level, Module
from app.patterns.factories import LessonFactory, build_question


class CourseBuilder:
    def __init__(self) -> None:
        self.reset()

    def reset(self) -> "CourseBuilder":
        self._course = Course(
            status=CourseStatus.DRAFT.value, level=Level.BEGINNER.value, price=0.0,
            short_description="", description="",
        )
        self._course.modules = []
        self._module: Module | None = None
        return self

    def with_info(self, title: str, short_description: str = "", description: str = "") -> "CourseBuilder":
        self._course.title = title.strip()
        self._course.short_description = short_description
        self._course.description = description
        return self

    def in_category(self, category_id: int) -> "CourseBuilder":
        self._course.category_id = category_id
        return self

    def taught_by(self, teacher_id: int) -> "CourseBuilder":
        self._course.teacher_id = teacher_id
        return self

    def with_level(self, level: str) -> "CourseBuilder":
        if level not in {lv.value for lv in Level}:
            raise DomainError(f"Невідомий рівень: {level}")
        self._course.level = level
        return self

    def priced(self, price: float) -> "CourseBuilder":
        if price < 0:
            raise DomainError("Ціна не може бути від'ємною")
        self._course.price = round(float(price), 2)
        return self

    def published(self, flag: bool = True) -> "CourseBuilder":
        self._course.status = (CourseStatus.PUBLISHED if flag else CourseStatus.DRAFT).value
        return self

    def add_module(self, title: str) -> "CourseBuilder":
        self._module = Module(title=title, position=len(self._course.modules))
        self._module.lessons = []
        self._course.modules.append(self._module)
        return self

    def add_lesson(self, kind: str, title: str, **data) -> "CourseBuilder":
        if self._module is None:
            raise DomainError("Спочатку додайте модуль")
        lesson = LessonFactory.create(kind, title=title, position=len(self._module.lessons), **data)
        self._module.lessons.append(lesson)
        return self

    def add_question(self, spec: dict) -> "CourseBuilder":
        if self._module is None or not self._module.lessons:
            raise DomainError("Немає уроку для питання")
        lesson = self._module.lessons[-1]
        lesson.questions.append(build_question(spec, len(lesson.questions)))
        return self

    def build(self) -> Course:
        course = self._course
        if not getattr(course, "title", None):
            raise DomainError("Назва курсу обов'язкова")
        if course.teacher_id is None or course.category_id is None:
            raise DomainError("Потрібно вказати викладача та категорію")
        if course.status == CourseStatus.PUBLISHED and not course.modules:
            raise DomainError("Не можна опублікувати курс без модулів")
        self.reset()
        return course


class CourseDirector:
    """Знає, як побудувати курс зі специфікації-словника."""

    def __init__(self, builder: CourseBuilder | None = None) -> None:
        self.builder = builder or CourseBuilder()

    def construct(self, spec: dict, teacher_id: int) -> Course:
        b = (
            self.builder.reset()
            .with_info(spec["title"], spec.get("short_description", ""), spec.get("description", ""))
            .in_category(spec["category_id"])
            .taught_by(teacher_id)
            .with_level(spec.get("level", Level.BEGINNER))
            .priced(spec.get("price", 0))
        )
        for module in spec.get("modules", []):
            b.add_module(module["title"])
            for lesson in module.get("lessons", []):
                lesson = dict(lesson)
                b.add_lesson(lesson.pop("kind"), lesson.pop("title"), **lesson)
        b.published(spec.get("publish", False))
        return b.build()
