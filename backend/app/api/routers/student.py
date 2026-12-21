from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFound
from app.core.security import get_current_user
from app.models import Certificate, TestAttempt
from app.patterns.recommendation import default_recommender
from app.repositories import CourseRepository, EnrollmentRepository, NotificationRepository
from app.services.serializers import (attempt_out, certificate_out, course_card, enrollment_out,
                                      notification_out)

router = APIRouter(tags=["Кабінет студента"])


@router.get("/me/enrollments")
def my_enrollments(db: Session = Depends(get_db), user=Depends(get_current_user)):
    return [enrollment_out(e) for e in EnrollmentRepository(db).for_user(user.id)]


@router.get("/me/certificates")
def my_certificates(db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = db.scalars(select(Certificate).where(Certificate.user_id == user.id).order_by(Certificate.issued_at.desc()))
    return [certificate_out(c) for c in rows]


@router.get("/me/attempts")
def my_attempts(db: Session = Depends(get_db), user=Depends(get_current_user)):
    rows = db.scalars(select(TestAttempt).where(TestAttempt.user_id == user.id).order_by(TestAttempt.created_at.desc()).limit(30))
    return [attempt_out(a) for a in rows]


@router.get("/me/recommendations")
def recommendations(db: Session = Depends(get_db), user=Depends(get_current_user)):
    repo = CourseRepository(db)
    return [{**course_card(c, repo.rating(c.id), repo.students_count(c.id)), "reason": reason}
            for c, reason in default_recommender(db).recommend(user, limit=4)]


@router.get("/certificates/{number}")
def verify_certificate(number: str, db: Session = Depends(get_db)):
    cert = db.scalar(select(Certificate).where(Certificate.number == number))
    if cert is None:
        raise NotFound("Сертифікат не знайдено")
    return certificate_out(cert)


@router.get("/notifications")
def notifications(db: Session = Depends(get_db), user=Depends(get_current_user)):
    items = NotificationRepository(db).for_user(user.id)
    return {"unread": sum(1 for n in user.notifications if not n.is_read),
            "items": [notification_out(n) for n in items]}


@router.post("/notifications/read-all")
def read_all(db: Session = Depends(get_db), user=Depends(get_current_user)):
    for n in user.notifications:
        n.is_read = True
    db.commit()
    return {"ok": True}
