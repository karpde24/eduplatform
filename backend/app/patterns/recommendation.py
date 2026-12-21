"""GoF Strategy (Стратегія) — формування рекомендованих курсів."""
from abc import ABC, abstractmethod

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Course, CourseStatus, Enrollment, Level, User

_LEVEL_ORDER = [Level.BEGINNER, Level.INTERMEDIATE, Level.ADVANCED]


class RecommendationStrategy(ABC):
    reason: str

    def __init__(self, db: Session) -> None:
        self.db = db

    def _enrolled_ids(self, user: User) -> set[int]:
        return set(self.db.scalars(select(Enrollment.course_id).where(Enrollment.user_id == user.id)))

    def _popular_query(self):
        return (
            select(Course)
            .outerjoin(Enrollment, Enrollment.course_id == Course.id)
            .where(Course.status == CourseStatus.PUBLISHED)
            .group_by(Course.id)
            .order_by(func.count(Enrollment.id).desc(), Course.id)
        )

    @abstractmethod
    def recommend(self, user: User, limit: int) -> list[Course]: ...


class PopularityRecommendation(RecommendationStrategy):
    reason = "Популярне серед студентів"

    def recommend(self, user, limit):
        enrolled = self._enrolled_ids(user)
        return [c for c in self.db.scalars(self._popular_query()) if c.id not in enrolled][:limit]


class CategoryRecommendation(RecommendationStrategy):
    reason = "Схоже на ваші курси"

    def recommend(self, user, limit):
        enrolled = self._enrolled_ids(user)
        if not enrolled:
            return []
        cats = set(self.db.scalars(select(Course.category_id).where(Course.id.in_(enrolled))))
        query = self._popular_query().where(Course.category_id.in_(cats))
        return [c for c in self.db.scalars(query) if c.id not in enrolled][:limit]


class LevelUpRecommendation(RecommendationStrategy):
    reason = "Наступний рівень"

    def recommend(self, user, limit):
        enrolled_courses = [e.course for e in user.enrollments]
        enrolled = {c.id for c in enrolled_courses}
        wanted = set()
        for c in enrolled_courses:
            idx = _LEVEL_ORDER.index(Level(c.level))
            if idx + 1 < len(_LEVEL_ORDER):
                wanted.add((c.category_id, _LEVEL_ORDER[idx + 1].value))
        result = [
            c for c in self.db.scalars(self._popular_query())
            if c.id not in enrolled and (c.category_id, c.level) in wanted
        ]
        return result[:limit]


class Recommender:
    """Комбінує кілька стратегій у порядку пріоритету, усуваючи дублікати."""

    def __init__(self, strategies: list[RecommendationStrategy]) -> None:
        self.strategies = strategies

    def recommend(self, user: User, limit: int = 4) -> list[tuple[Course, str]]:
        seen: set[int] = set()
        result: list[tuple[Course, str]] = []
        for strategy in self.strategies:
            for course in strategy.recommend(user, limit):
                if course.id not in seen:
                    seen.add(course.id)
                    result.append((course, strategy.reason))
                if len(result) >= limit:
                    return result
        return result


def default_recommender(db: Session) -> Recommender:
    return Recommender([LevelUpRecommendation(db), CategoryRecommendation(db), PopularityRecommendation(db)])
