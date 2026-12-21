from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.schemas import (AttemptReviewIn, CourseIn, CourseUpdateIn, LessonIn, LessonUpdateIn,
                         ModuleIn, QuestionIn, StatusIn)
from app.services.learning_facade import LearningFacade
from app.services.serializers import attempt_out
from app.services.teacher_service import TeacherService

router = APIRouter(prefix="/teacher", tags=["Кабінет викладача"])
teacher_only = require_roles("teacher", "admin")


def service(db: Session = Depends(get_db), user=Depends(teacher_only)) -> TeacherService:
    return TeacherService(db, user)


@router.get("/stats")
def stats(s: TeacherService = Depends(service)):
    return s.stats()


@router.post("/courses", status_code=201)
def create_course(data: CourseIn, s: TeacherService = Depends(service)):
    return s.course_editor(s.create_course(data.model_dump()).id)


@router.get("/courses/{course_id}")
def course_editor(course_id: int, s: TeacherService = Depends(service)):
    return s.course_editor(course_id)


@router.patch("/courses/{course_id}")
def update_course(course_id: int, data: CourseUpdateIn, s: TeacherService = Depends(service)):
    s.update_course(course_id, data.model_dump(exclude_none=True))
    return s.course_editor(course_id)


@router.post("/courses/{course_id}/status")
def set_status(course_id: int, data: StatusIn, s: TeacherService = Depends(service)):
    s.set_status(course_id, data.status)
    return s.course_editor(course_id)


@router.post("/courses/{course_id}/modules", status_code=201)
def add_module(course_id: int, data: ModuleIn, s: TeacherService = Depends(service)):
    s.add_module(course_id, data.title)
    return s.course_editor(course_id)


@router.delete("/modules/{module_id}", status_code=204)
def delete_module(module_id: int, s: TeacherService = Depends(service)):
    s.delete_module(module_id)


@router.post("/modules/{module_id}/lessons", status_code=201)
def add_lesson(module_id: int, data: LessonIn, s: TeacherService = Depends(service)):
    lesson = s.add_lesson(module_id, data.model_dump(exclude_none=True))
    return s.course_editor(lesson.module.course_id)


@router.patch("/lessons/{lesson_id}")
def update_lesson(lesson_id: int, data: LessonUpdateIn, s: TeacherService = Depends(service)):
    lesson = s.update_lesson(lesson_id, data.model_dump(exclude_none=True))
    return s.course_editor(lesson.module.course_id)


@router.delete("/lessons/{lesson_id}", status_code=204)
def delete_lesson(lesson_id: int, s: TeacherService = Depends(service)):
    s.delete_lesson(lesson_id)


@router.post("/lessons/{lesson_id}/questions", status_code=201)
def add_question(lesson_id: int, data: QuestionIn, s: TeacherService = Depends(service)):
    lesson = s.add_question(lesson_id, data.model_dump())
    return s.course_editor(lesson.module.course_id)


@router.get("/attempts/pending")
def pending(s: TeacherService = Depends(service)):
    return [attempt_out(a, with_answers=True) for a in s.pending_attempts()]


@router.get("/attempts/recent")
def recent(s: TeacherService = Depends(service)):
    return [attempt_out(a) for a in s.recent_attempts()]


@router.post("/attempts/{attempt_id}/review")
def review_attempt(attempt_id: int, data: AttemptReviewIn, db: Session = Depends(get_db), user=Depends(teacher_only)):
    return attempt_out(LearningFacade(db).review_attempt(user, attempt_id, data.points, data.comment), with_answers=True)
