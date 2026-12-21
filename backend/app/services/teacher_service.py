"""Сервіс кабінету викладача: керування курсами та статистика успішності."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import AccessDenied, DomainError, NotFound
from app.models import (AttemptStatus, Course, CourseStatus, EnrollmentStatus, Lesson, Module,
                        TestAttempt, User)
from app.patterns.builder import CourseDirector
from app.patterns.factories import LessonFactory, build_question
from app.patterns.observer import DomainEvent, Event, EventBus
from app.repositories import CourseRepository


class TeacherService:
    def __init__(self, db: Session, teacher: User) -> None:
        self.db = db
        self.teacher = teacher
        self.courses = CourseRepository(db)

    def _own(self, course_id: int) -> Course:
        course = self.courses.get_or_404(course_id)
        if course.teacher_id != self.teacher.id and self.teacher.role != "admin":
            raise AccessDenied("Це не ваш курс")
        return course

    def _own_module(self, module_id: int) -> Module:
        module = self.db.get(Module, module_id)
        if module is None:
            raise NotFound("Модуль не знайдено")
        self._own(module.course_id)
        return module

    def _own_lesson(self, lesson_id: int) -> Lesson:
        lesson = self.db.get(Lesson, lesson_id)
        if lesson is None:
            raise NotFound("Урок не знайдено")
        self._own(lesson.module.course_id)
        return lesson

    def my_courses(self) -> list[Course]:
        return list(self.db.scalars(select(Course).where(Course.teacher_id == self.teacher.id).order_by(Course.id)))

    def create_course(self, spec: dict) -> Course:
        course = CourseDirector().construct(spec, self.teacher.id)
        self.db.add(course)
        self.db.commit()
        return course

    def update_course(self, course_id: int, data: dict) -> Course:
        course = self._own(course_id)
        for field in ("title", "short_description", "description", "level", "price", "category_id"):
            if data.get(field) is not None:
                setattr(course, field, data[field])
        self.db.commit()
        return course

    def set_status(self, course_id: int, status: str) -> Course:
        course = self._own(course_id)
        if status == CourseStatus.PUBLISHED and not any(m.lessons for m in course.modules):
            raise DomainError("Додайте хоча б один урок перед публікацією")
        was_published = course.status == CourseStatus.PUBLISHED
        course.status = status
        if status == CourseStatus.PUBLISHED and not was_published:
            EventBus().publish(DomainEvent(Event.COURSE_PUBLISHED, self.db, {
                "course_id": course.id, "course_title": course.title, "category_id": course.category_id}))
        self.db.commit()
        return course

    def add_module(self, course_id: int, title: str) -> Module:
        course = self._own(course_id)
        module = Module(title=title, position=len(course.modules))
        course.modules.append(module)
        self.db.commit()
        return module

    def delete_module(self, module_id: int) -> None:
        self.db.delete(self._own_module(module_id))
        self.db.commit()

    def add_lesson(self, module_id: int, data: dict) -> Lesson:
        module = self._own_module(module_id)
        data = dict(data)
        lesson = LessonFactory.create(data.pop("kind"), position=len(module.lessons), **data)
        module.lessons.append(lesson)
        self.db.commit()
        return lesson

    def update_lesson(self, lesson_id: int, data: dict) -> Lesson:
        lesson = self._own_lesson(lesson_id)
        for field in ("title", "content", "video_url", "duration_min", "is_preview"):
            if data.get(field) is not None:
                setattr(lesson, field, data[field])
        self.db.commit()
        return lesson

    def delete_lesson(self, lesson_id: int) -> None:
        self.db.delete(self._own_lesson(lesson_id))
        self.db.commit()

    def add_question(self, lesson_id: int, spec: dict) -> Lesson:
        lesson = self._own_lesson(lesson_id)
        if lesson.kind != "quiz":
            raise DomainError("Питання можна додавати лише до тесту")
        lesson.questions.append(build_question(spec, len(lesson.questions)))
        self.db.commit()
        return lesson

    def pending_attempts(self) -> list[TestAttempt]:
        return [a for a in self.db.scalars(
            select(TestAttempt).where(TestAttempt.status == AttemptStatus.PENDING_REVIEW)
            .order_by(TestAttempt.created_at)
        ) if a.lesson.module.course.teacher_id == self.teacher.id or self.teacher.role == "admin"]

    def recent_attempts(self, limit: int = 20) -> list[TestAttempt]:
        own = [c.id for c in self.my_courses()]
        rows = self.db.scalars(select(TestAttempt).order_by(TestAttempt.created_at.desc()).limit(300))
        return [a for a in rows if a.lesson.module.course_id in own][:limit]

    def stats(self) -> list[dict]:
        result = []
        for c in self.my_courses():
            enrollments = c.enrollments
            quiz_ids = {l.id for m in c.modules for l in m.lessons if l.kind == "quiz"}
            attempts = [a for a in self.db.scalars(select(TestAttempt).where(TestAttempt.lesson_id.in_(quiz_ids)))] if quiz_ids else []
            graded = [a for a in attempts if a.status == AttemptStatus.GRADED]
            ratings = [r.rating for r in c.reviews]
            done = sum(1 for e in enrollments if e.status == EnrollmentStatus.COMPLETED)
            result.append({
                "course_id": c.id, "title": c.title, "status": c.status,
                "students": len(enrollments), "completed": done,
                "completion_rate": round(100 * done / len(enrollments), 1) if enrollments else 0,
                "attempts": len(attempts),
                "avg_score": round(sum(a.percent for a in graded) / len(graded), 1) if graded else None,
                "pass_rate": round(100 * sum(a.passed for a in graded) / len(graded), 1) if graded else None,
                "pending": sum(1 for a in attempts if a.status == AttemptStatus.PENDING_REVIEW),
                "rating": round(sum(ratings) / len(ratings), 2) if ratings else None,
                "revenue": round(sum(e.price_paid for e in enrollments), 2),
            })
        return result

    def course_editor(self, course_id: int) -> dict:
        c = self._own(course_id)
        return {
            "id": c.id, "title": c.title, "short_description": c.short_description,
            "description": c.description, "level": c.level, "price": c.price, "status": c.status,
            "category_id": c.category_id,
            "modules": [
                {"id": m.id, "title": m.title, "lessons": [
                    {"id": l.id, "title": l.title, "kind": l.kind, "content": l.content,
                     "video_url": l.video_url, "duration_min": l.duration_min, "is_preview": l.is_preview,
                     "questions": [
                         {"id": q.id, "text": q.text, "qtype": q.qtype, "points": q.points,
                          "correct_text": q.correct_text,
                          "options": [{"id": o.id, "text": o.text, "is_correct": o.is_correct} for o in q.options]}
                         for q in l.questions]}
                    for l in m.lessons]}
                for m in c.modules
            ],
        }
