from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import Conflict, DomainError
from app.core.security import require_roles
from app.models import Category, Course, Enrollment, Payment, PromoCode, User
from app.patterns.factories import UserFactory
from app.patterns.reports import REPORTS
from app.repositories import CategoryRepository, CourseRepository, PromoCodeRepository, UserRepository
from app.schemas import CategoryIn, PromoIn, StatusIn, UserAdminIn, UserCreateIn
from app.services.serializers import course_card, user_out
from app.services.teacher_service import TeacherService

router = APIRouter(prefix="/admin", tags=["Адміністрування"])
admin_only = require_roles("admin")


@router.get("/dashboard")
def dashboard(db: Session = Depends(get_db), _=Depends(admin_only)):
    return {
        "users": db.scalar(select(func.count(User.id))),
        "courses": db.scalar(select(func.count(Course.id))),
        "enrollments": db.scalar(select(func.count(Enrollment.id))),
        "revenue": round(db.scalar(select(func.coalesce(func.sum(Payment.amount), 0))), 2),
    }


@router.get("/users")
def users(db: Session = Depends(get_db), _=Depends(admin_only)):
    return [user_out(u) for u in db.scalars(select(User).order_by(User.id))]


@router.post("/users", status_code=201)
def create_user(data: UserCreateIn, db: Session = Depends(get_db), _=Depends(admin_only)):
    repo = UserRepository(db)
    if repo.by_email(data.email):
        raise Conflict("Користувач з таким email уже існує")
    user = repo.add(UserFactory.create(data.role, email=data.email, full_name=data.full_name,
                                       password=data.password, bio=data.bio))
    db.commit()
    return user_out(user)


@router.patch("/users/{user_id}")
def update_user(user_id: int, data: UserAdminIn, db: Session = Depends(get_db), admin=Depends(admin_only)):
    user = UserRepository(db).get_or_404(user_id)
    if user.id == admin.id and (data.is_active is False or (data.role and data.role != "admin")):
        raise DomainError("Не можна змінити роль або заблокувати власний обліковий запис")
    if data.role:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
    db.commit()
    return user_out(user)


@router.get("/courses")
def courses(db: Session = Depends(get_db), _=Depends(admin_only)):
    repo = CourseRepository(db)
    return [course_card(c, repo.rating(c.id), repo.students_count(c.id)) for c in repo.search(only_published=False, sort="new")]


@router.post("/courses/{course_id}/status")
def course_status(course_id: int, data: StatusIn, db: Session = Depends(get_db), admin=Depends(admin_only)):
    TeacherService(db, admin).set_status(course_id, data.status)
    return {"ok": True}


@router.post("/categories", status_code=201)
def create_category(data: CategoryIn, db: Session = Depends(get_db), _=Depends(admin_only)):
    cat = CategoryRepository(db).add(Category(**data.model_dump()))
    db.commit()
    return {"id": cat.id, "name": cat.name, "slug": cat.slug}


@router.put("/categories/{cat_id}")
def update_category(cat_id: int, data: CategoryIn, db: Session = Depends(get_db), _=Depends(admin_only)):
    cat = CategoryRepository(db).get_or_404(cat_id)
    for k, v in data.model_dump().items():
        setattr(cat, k, v)
    db.commit()
    return {"id": cat.id, "name": cat.name, "slug": cat.slug}


@router.delete("/categories/{cat_id}", status_code=204)
def delete_category(cat_id: int, db: Session = Depends(get_db), _=Depends(admin_only)):
    cat = CategoryRepository(db).get_or_404(cat_id)
    if cat.courses:
        raise DomainError("Категорія містить курси")
    db.delete(cat)
    db.commit()


def _promo_out(p: PromoCode) -> dict:
    return {"id": p.id, "code": p.code, "discount_percent": p.discount_percent, "is_active": p.is_active,
            "valid_until": p.valid_until.isoformat() if p.valid_until else None,
            "max_uses": p.max_uses, "used_count": p.used_count}


@router.get("/promo-codes")
def promo_codes(db: Session = Depends(get_db), _=Depends(admin_only)):
    return [_promo_out(p) for p in db.scalars(select(PromoCode).order_by(PromoCode.id))]


@router.post("/promo-codes", status_code=201)
def create_promo(data: PromoIn, db: Session = Depends(get_db), _=Depends(admin_only)):
    values = data.model_dump()
    values["code"] = values["code"].upper()
    promo = PromoCodeRepository(db).add(PromoCode(**values))
    db.commit()
    return _promo_out(promo)


@router.patch("/promo-codes/{promo_id}")
def toggle_promo(promo_id: int, db: Session = Depends(get_db), _=Depends(admin_only)):
    promo = PromoCodeRepository(db).get_or_404(promo_id)
    promo.is_active = not promo.is_active
    db.commit()
    return _promo_out(promo)


@router.get("/reports")
def reports_list(_=Depends(admin_only)):
    return [{"key": k, "title": r.title} for k, r in REPORTS.items()]


@router.get("/reports/{key}")
def report(key: str, year: int | None = None, db: Session = Depends(get_db), _=Depends(admin_only)):
    if key not in REPORTS:
        raise DomainError("Невідомий звіт")
    params = {"year": year} if key == "finance" else {}
    return REPORTS[key].generate(db, **params)
