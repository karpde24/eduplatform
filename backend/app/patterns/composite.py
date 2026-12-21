"""GoF Composite (Компонувальник).

Структура курсу — дерево: Курс → Модулі → Уроки. Клієнтський код
(розрахунок прогресу, тривалості, попередній перегляд програми) працює
з будь-яким вузлом однаково через інтерфейс CourseComponent.
"""
from abc import ABC, abstractmethod

from app.models import Course


class CourseComponent(ABC):
    def __init__(self, node_id: int, title: str) -> None:
        self.id = node_id
        self.title = title

    @abstractmethod
    def duration(self) -> int: ...

    @abstractmethod
    def lesson_ids(self) -> set[int]: ...

    def lesson_count(self) -> int:
        return len(self.lesson_ids())

    def progress(self, completed: set[int]) -> float:
        ids = self.lesson_ids()
        return round(100 * len(ids & completed) / len(ids), 1) if ids else 0.0

    def is_completed(self, completed: set[int]) -> bool:
        ids = self.lesson_ids()
        return bool(ids) and ids <= completed

    @abstractmethod
    def to_dict(self, completed: set[int] | None = None) -> dict: ...


class LessonLeaf(CourseComponent):
    def __init__(self, node_id, title, kind, minutes, is_preview) -> None:
        super().__init__(node_id, title)
        self.kind = kind
        self.minutes = minutes
        self.is_preview = is_preview

    def duration(self) -> int:
        return self.minutes

    def lesson_ids(self) -> set[int]:
        return {self.id}

    def to_dict(self, completed=None) -> dict:
        return {
            "id": self.id, "title": self.title, "kind": self.kind,
            "duration_min": self.minutes, "is_preview": self.is_preview,
            "completed": self.id in (completed or set()),
        }


class CompositeComponent(CourseComponent):
    node_type = "composite"

    def __init__(self, node_id: int, title: str) -> None:
        super().__init__(node_id, title)
        self.children: list[CourseComponent] = []

    def add(self, child: CourseComponent) -> "CompositeComponent":
        self.children.append(child)
        return self

    def duration(self) -> int:
        return sum(c.duration() for c in self.children)

    def lesson_ids(self) -> set[int]:
        ids: set[int] = set()
        for child in self.children:
            ids |= child.lesson_ids()
        return ids

    def to_dict(self, completed=None) -> dict:
        completed = completed or set()
        return {
            "id": self.id, "title": self.title, "type": self.node_type,
            "duration_min": self.duration(), "lesson_count": self.lesson_count(),
            "progress": self.progress(completed),
            "children": [c.to_dict(completed) for c in self.children],
        }


class ModuleComposite(CompositeComponent):
    node_type = "module"


class CourseComposite(CompositeComponent):
    node_type = "course"


def build_course_tree(course: Course) -> CourseComposite:
    root = CourseComposite(course.id, course.title)
    for module in course.modules:
        node = ModuleComposite(module.id, module.title)
        for lesson in module.lessons:
            node.add(LessonLeaf(lesson.id, lesson.title, lesson.kind, lesson.duration_min, lesson.is_preview))
        root.add(node)
    return root
