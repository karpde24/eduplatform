from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user, require_roles
from app.schemas import EnrollIn, QuizSubmitIn, ReviewIn
from app.services.learning_facade import LearningFacade
from app.services.serializers import enrollment_out

router = APIRouter(tags=["Навчальний процес"])
student_or_admin = require_roles("student", "admin")


@router.get("/courses/{course_id}/quote")
def quote(course_id: int, promo_code: str | None = None, db: Session = Depends(get_db), user=Depends(get_optional_user)):
    return LearningFacade(db).quote(course_id, user, promo_code)


@router.post("/courses/{course_id}/enroll", status_code=201)
def enroll(course_id: int, data: EnrollIn, db: Session = Depends(get_db), user=Depends(student_or_admin)):
    return enrollment_out(LearningFacade(db).enroll(user, course_id, data.promo_code))


@router.post("/courses/{course_id}/cancel")
def cancel(course_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return enrollment_out(LearningFacade(db).cancel(user, course_id))


@router.get("/learn/{course_id}")
def learn(course_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return LearningFacade(db).course_view(user, course_id)


@router.get("/lessons/{lesson_id}")
def lesson(lesson_id: int, db: Session = Depends(get_db), user=Depends(get_optional_user)):
    return LearningFacade(db).get_lesson(user, lesson_id)


@router.post("/lessons/{lesson_id}/complete")
def complete(lesson_id: int, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return LearningFacade(db).complete_lesson(user, lesson_id)


@router.post("/lessons/{lesson_id}/quiz")
def submit_quiz(lesson_id: int, data: QuizSubmitIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    return LearningFacade(db).submit_quiz(user, lesson_id, data.answers)


@router.post("/courses/{course_id}/reviews", status_code=201)
def review(course_id: int, data: ReviewIn, db: Session = Depends(get_db), user=Depends(get_current_user)):
    r = LearningFacade(db).add_review(user, course_id, data.rating, data.comment)
    return {"id": r.id, "rating": r.rating, "comment": r.comment}
