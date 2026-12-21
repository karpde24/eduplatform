"""GoF Template Method (Шаблонний метод) — формування звітів.

Метод generate() фіксує скелет алгоритму: зібрати дані → обробити →
відсортувати → підсумувати → підготувати графік. Підкласи
перевизначають лише окремі кроки.
"""
from abc import ABC, abstractmethod
from collections import defaultdict

from sqlalchemy import extract, func, select
from sqlalchemy.orm import Session

from app.models import (Certificate, Course, CourseStatus, Enrollment, EnrollmentStatus,
                        Payment, Review, Role, User, utcnow)

MONTHS = ["Січ", "Лют", "Бер", "Кві", "Тра", "Чер", "Лип", "Сер", "Вер", "Жов", "Лис", "Гру"]


class ReportTemplate(ABC):
    key: str
    title: str

    def generate(self, db: Session, **params) -> dict:
        raw = self.collect(db, **params)
        rows = self.sort(self.process(raw))
        return {
            "key": self.key,
            "title": self.title,
            "generated_at": utcnow().isoformat(timespec="seconds"),
            "params": params,
            "columns": self.columns(),
            "rows": rows,
            "summary": self.summarize(rows),
            "chart": self.chart(rows),
        }

    @abstractmethod
    def collect(self, db: Session, **params): ...

    @abstractmethod
    def process(self, raw) -> list[dict]: ...

    @abstractmethod
    def columns(self) -> list[dict]: ...

    # --- hooks (необов'язкові кроки)
    def sort(self, rows: list[dict]) -> list[dict]:
        return rows

    def summarize(self, rows: list[dict]) -> dict:
        return {}

    def chart(self, rows: list[dict]) -> dict | None:
        return None


class CoursePopularityReport(ReportTemplate):
    key = "popularity"
    title = "Популярність курсів"

    def collect(self, db, **params):
        courses = db.scalars(select(Course).where(Course.status == CourseStatus.PUBLISHED)).all()
        return [
            (c, len(c.enrollments),
             sum(1 for e in c.enrollments if e.status == EnrollmentStatus.COMPLETED),
             [r.rating for r in c.reviews])
            for c in courses
        ]

    def process(self, raw):
        return [
            {
                "course": c.title, "category": c.category.name, "teacher": c.teacher.full_name,
                "students": n, "completed": done,
                "completion_rate": round(100 * done / n, 1) if n else 0.0,
                "rating": round(sum(rs) / len(rs), 2) if rs else None,
            }
            for c, n, done, rs in raw
        ]

    def columns(self):
        return [
            {"key": "course", "label": "Курс"}, {"key": "category", "label": "Категорія"},
            {"key": "teacher", "label": "Викладач"}, {"key": "students", "label": "Студентів"},
            {"key": "completed", "label": "Завершили"}, {"key": "completion_rate", "label": "% завершення"},
            {"key": "rating", "label": "Рейтинг"},
        ]

    def sort(self, rows):
        return sorted(rows, key=lambda r: (-r["students"], r["course"]))

    def summarize(self, rows):
        return {
            "Курсів": len(rows),
            "Усього записів": sum(r["students"] for r in rows),
            "Найпопулярніший": rows[0]["course"] if rows else "—",
        }

    def chart(self, rows):
        return {"type": "bar", "x": "course", "y": "students", "data": rows[:8]}


class TeacherRatingReport(ReportTemplate):
    key = "teachers"
    title = "Рейтинг викладачів"

    def collect(self, db, **params):
        teachers = db.scalars(select(User).where(User.role == Role.TEACHER)).all()
        data = []
        for t in teachers:
            course_ids = [c.id for c in t.courses]
            ratings = db.scalars(select(Review.rating).where(Review.course_id.in_(course_ids))).all() if course_ids else []
            students = db.scalar(select(func.count(Enrollment.id)).where(Enrollment.course_id.in_(course_ids))) if course_ids else 0
            certs = db.scalar(select(func.count(Certificate.id)).where(Certificate.course_id.in_(course_ids))) if course_ids else 0
            data.append((t, len(course_ids), list(ratings), students, certs))
        return data

    def process(self, raw):
        rows = []
        for t, n_courses, ratings, students, certs in raw:
            avg = round(sum(ratings) / len(ratings), 2) if ratings else 0.0
            # Інтегральний бал: рейтинг × (1 + частка завершень)
            score = round(avg * (1 + (certs / students if students else 0)), 2)
            rows.append({
                "teacher": t.full_name, "courses": n_courses, "students": students,
                "reviews": len(ratings), "avg_rating": avg, "certificates": certs, "score": score,
            })
        return rows

    def columns(self):
        return [
            {"key": "teacher", "label": "Викладач"}, {"key": "courses", "label": "Курсів"},
            {"key": "students", "label": "Студентів"}, {"key": "reviews", "label": "Відгуків"},
            {"key": "avg_rating", "label": "Сер. оцінка"}, {"key": "certificates", "label": "Сертифікатів"},
            {"key": "score", "label": "Інтегральний бал"},
        ]

    def sort(self, rows):
        return sorted(rows, key=lambda r: -r["score"])

    def summarize(self, rows):
        return {
            "Викладачів": len(rows),
            "Найкращий викладач": rows[0]["teacher"] if rows else "—",
            "Середня оцінка": round(sum(r["avg_rating"] for r in rows) / len(rows), 2) if rows else 0,
        }

    def chart(self, rows):
        return {"type": "bar", "x": "teacher", "y": "avg_rating", "data": rows}


class FinancialReport(ReportTemplate):
    key = "finance"
    title = "Фінансові показники"

    def collect(self, db, year: int | None = None, **params):
        year = year or utcnow().year
        payments = db.scalars(select(Payment).where(extract("year", Payment.created_at) == year)).all()
        return year, payments

    def process(self, raw):
        year, payments = raw
        by_month: dict[int, dict] = defaultdict(lambda: {"revenue": 0.0, "discounts": 0.0, "sales": 0})
        by_course: dict[str, float] = defaultdict(float)
        for p in payments:
            m = by_month[p.created_at.month]
            m["revenue"] += p.amount
            m["discounts"] += p.original_amount - p.amount
            m["sales"] += 1
            by_course[p.course.title] += p.amount
        self._by_course = sorted(by_course.items(), key=lambda kv: -kv[1])
        return [
            {"month": MONTHS[i - 1], "sales": by_month[i]["sales"],
             "revenue": round(by_month[i]["revenue"], 2), "discounts": round(by_month[i]["discounts"], 2)}
            for i in range(1, 13)
        ]

    def columns(self):
        return [
            {"key": "month", "label": "Місяць"}, {"key": "sales", "label": "Продажів"},
            {"key": "revenue", "label": "Дохід, грн"}, {"key": "discounts", "label": "Знижки, грн"},
        ]

    def summarize(self, rows):
        total = round(sum(r["revenue"] for r in rows), 2)
        sales = sum(r["sales"] for r in rows)
        return {
            "Дохід за рік, грн": total,
            "Продажів": sales,
            "Середній чек, грн": round(total / sales, 2) if sales else 0,
            "Топ-курс за доходом": self._by_course[0][0] if self._by_course else "—",
        }

    def chart(self, rows):
        return {"type": "line", "x": "month", "y": "revenue", "data": rows}


REPORTS: dict[str, ReportTemplate] = {r.key: r for r in (CoursePopularityReport(), TeacherRatingReport(), FinancialReport())}
