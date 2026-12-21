from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import NotFound
from app.core.security import get_optional_user
from app.models import CourseStatus, Role, User
from app.repositories import CategoryRepository, CourseRepository, EnrollmentRepository
from app.services.learning_facade import LearningFacade
from app.services.serializers import course_card, course_detail

router = APIRouter(tags=["Каталог курсів"])


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    return [{"id": c.id, "name": c.name, "slug": c.slug, "description": c.description,
             "courses": sum(1 for x in c.courses if x.status == CourseStatus.PUBLISHED)}
            for c in CategoryRepository(db).all()]


@router.get("/teachers")
def teachers(db: Session = Depends(get_db)):
    rows = db.scalars(select(User).where(User.role == Role.TEACHER, User.is_active.is_(True)).order_by(User.full_name))
    return [{"id": t.id, "full_name": t.full_name, "bio": t.bio,
             "courses": sum(1 for c in t.courses if c.status == CourseStatus.PUBLISHED)} for t in rows]


@router.get("/courses")
def list_courses(
    q: str | None = None,
    category: int | None = None,
    level: str | None = None,
    teacher: int | None = None,
    price: str | None = Query(None, pattern="^(free|paid)$"),
    sort: str = "popular",
    db: Session = Depends(get_db),
):
    repo = CourseRepository(db)
    courses = repo.search(q=q, category_id=category, level=level, teacher_id=teacher, price=price, sort=sort)
    return [course_card(c, repo.rating(c.id), repo.students_count(c.id)) for c in courses]


@router.get("/courses/{course_id}")
def get_course(course_id: int, db: Session = Depends(get_db), user=Depends(get_optional_user)):
    repo = CourseRepository(db)
    course = repo.get_or_404(course_id)
    if course.status != CourseStatus.PUBLISHED and not (
        user and (user.role == Role.ADMIN or user.id == course.teacher_id)
    ):
        raise NotFound("Курс не знайдено")
    data = course_detail(course, repo.rating(course.id), repo.students_count(course.id))
    enrollment = EnrollmentRepository(db).find(user.id, course.id) if user else None
    data["enrollment"] = {"status": enrollment.status} if enrollment else None
    data["quote"] = LearningFacade(db).pricing.quote(course, user).to_dict()
    return data
