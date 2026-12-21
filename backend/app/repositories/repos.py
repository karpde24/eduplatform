from sqlalchemy import func, or_, select

from app.models import (Category, Course, CourseStatus, Enrollment, Notification, PromoCode,
                        Review, User)

from .base import Repository


class UserRepository(Repository[User]):
    model = User
    not_found_message = "Користувача не знайдено"

    def by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email.strip().lower()))


class CategoryRepository(Repository[Category]):
    model = Category
    not_found_message = "Категорію не знайдено"

    def all(self) -> list[Category]:
        return list(self.db.scalars(select(Category).order_by(Category.name)))


class CourseRepository(Repository[Course]):
    model = Course
    not_found_message = "Курс не знайдено"

    def search(self, *, q=None, category_id=None, level=None, teacher_id=None,
               price=None, sort="popular", only_published=True) -> list[Course]:
        stmt = (
            select(Course)
            .join(User, Course.teacher_id == User.id)
            .outerjoin(Enrollment, Enrollment.course_id == Course.id)
            .group_by(Course.id)
        )
        if only_published:
            stmt = stmt.where(Course.status == CourseStatus.PUBLISHED)
        if q:
            like = f"%{q.strip()}%"
            stmt = stmt.where(or_(Course.title.ilike(like), Course.short_description.ilike(like),
                                  User.full_name.ilike(like)))
        if category_id:
            stmt = stmt.where(Course.category_id == category_id)
        if level:
            stmt = stmt.where(Course.level == level)
        if teacher_id:
            stmt = stmt.where(Course.teacher_id == teacher_id)
        if price == "free":
            stmt = stmt.where(Course.price == 0)
        elif price == "paid":
            stmt = stmt.where(Course.price > 0)
        order = {
            "popular": [func.count(Enrollment.id).desc(), Course.id],
            "new": [Course.created_at.desc()],
            "price_asc": [Course.price.asc()],
            "price_desc": [Course.price.desc()],
        }.get(sort, [Course.id])
        return list(self.db.scalars(stmt.order_by(*order)))

    def rating(self, course_id: int) -> tuple[float | None, int]:
        avg, cnt = self.db.execute(
            select(func.avg(Review.rating), func.count(Review.id)).where(Review.course_id == course_id)
        ).one()
        return (round(avg, 2) if avg else None), cnt

    def students_count(self, course_id: int) -> int:
        return self.db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id == course_id))


class EnrollmentRepository(Repository[Enrollment]):
    model = Enrollment
    not_found_message = "Запис на курс не знайдено"

    def find(self, user_id: int, course_id: int) -> Enrollment | None:
        return self.db.scalar(
            select(Enrollment).where(Enrollment.user_id == user_id, Enrollment.course_id == course_id)
        )

    def for_user(self, user_id: int) -> list[Enrollment]:
        return list(self.db.scalars(
            select(Enrollment).where(Enrollment.user_id == user_id).order_by(Enrollment.enrolled_at.desc())
        ))


class PromoCodeRepository(Repository[PromoCode]):
    model = PromoCode


class NotificationRepository(Repository[Notification]):
    model = Notification

    def for_user(self, user_id: int, limit: int = 30) -> list[Notification]:
        return list(self.db.scalars(
            select(Notification).where(Notification.user_id == user_id)
            .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit)
        ))
