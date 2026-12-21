"""GoF Facade (Фасад) — єдина точка входу до підсистеми навчання.

Запис на курс, проходження уроків і тестів, видача сертифікатів
вимагають узгодженої роботи багатьох компонентів: стратегій ціни та
оцінювання, станів запису, компонувальника структури курсу, замісника
доступу, шини подій, репозиторіїв. Фасад приховує цю складність від
REST-контролерів: роутер викликає один метод фасаду.
"""
import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import AccessDenied, Conflict, DomainError, NotFound
from app.models import (AttemptStatus, Certificate, Course, CourseStatus, Enrollment, Lesson,
                        LessonKind, LessonProgress, Payment, Review, TestAttempt, User, utcnow)
from app.patterns.composite import build_course_tree
from app.patterns.grading import QuizGrader
from app.patterns.observer import DomainEvent, Event, EventBus
from app.patterns.pricing import PricingContext
from app.patterns.proxy import LessonAccessProxy
from app.patterns.state import EnrollmentContext
from app.repositories import CourseRepository, EnrollmentRepository


class LearningFacade:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.courses = CourseRepository(db)
        self.enrollments = EnrollmentRepository(db)
        self.pricing = PricingContext(db)
        self.grader = QuizGrader()
        self.bus = EventBus()
        self.settings = Settings()

    # ------------------------------------------------------------- helpers
    def _publish(self, name: Event, **payload) -> None:
        self.bus.publish(DomainEvent(name, self.db, payload))

    def _published_course(self, course_id: int) -> Course:
        course = self.courses.get_or_404(course_id)
        if course.status != CourseStatus.PUBLISHED:
            raise NotFound("Курс недоступний")
        return course

    def _enrollment_for_lesson(self, user: User, lesson: Lesson) -> Enrollment:
        enrollment = self.enrollments.find(user.id, lesson.module.course_id)
        if enrollment is None or not EnrollmentContext(enrollment).can_learn():
            raise AccessDenied("Ви не записані на цей курс")
        return enrollment

    # ------------------------------------------------------------ запис
    def quote(self, course_id: int, user: User | None, promo_code: str | None = None) -> dict:
        course = self._published_course(course_id)
        return self.pricing.quote(course, user, promo_code).to_dict()

    def enroll(self, user: User, course_id: int, promo_code: str | None = None) -> Enrollment:
        course = self._published_course(course_id)
        if course.teacher_id == user.id:
            raise DomainError("Викладач не може записатися на власний курс")
        enrollment = self.enrollments.find(user.id, course_id)
        if enrollment is not None:
            ctx = EnrollmentContext(enrollment)
            if ctx.can_learn():
                raise Conflict("Ви вже записані на цей курс")
            ctx.reactivate()
            self.db.commit()
            return enrollment

        quote = self.pricing.quote(course, user, promo_code)
        if quote.final > 0 or quote.original > 0:
            self.db.add(Payment(user_id=user.id, course_id=course.id, original_amount=quote.original,
                                amount=quote.final, strategy=quote.strategy, promo_code=quote.promo_code))
        if quote.promo_code:
            promo = self.pricing.find_promo(quote.promo_code)
            promo.used_count += 1
        enrollment = self.enrollments.add(Enrollment(user_id=user.id, course_id=course.id, price_paid=quote.final))
        self._publish(Event.COURSE_ENROLLED, user_id=user.id, user_name=user.full_name,
                      course_id=course.id, course_title=course.title, teacher_id=course.teacher_id,
                      amount=quote.final)
        self.db.commit()
        return enrollment

    def cancel(self, user: User, course_id: int) -> Enrollment:
        enrollment = self.enrollments.find(user.id, course_id)
        if enrollment is None:
            raise NotFound("Запис не знайдено")
        EnrollmentContext(enrollment).cancel()
        self.db.commit()
        return enrollment

    # ---------------------------------------------------------- навчання
    def course_view(self, user: User, course_id: int) -> dict:
        course = self.courses.get_or_404(course_id)
        enrollment = self.enrollments.find(user.id, course_id)
        is_owner = course.teacher_id == user.id or user.role == "admin"
        if not is_owner and (enrollment is None or not EnrollmentContext(enrollment).can_learn()):
            raise AccessDenied("Ви не записані на цей курс")
        completed = enrollment.completed_lesson_ids if enrollment else set()
        tree = build_course_tree(course)
        return {
            "course": {"id": course.id, "title": course.title, "teacher": course.teacher.full_name},
            "enrollment_status": enrollment.status if enrollment else None,
            "certificate": enrollment.certificate.number if enrollment and enrollment.certificate else None,
            "tree": tree.to_dict(completed),
        }

    def get_lesson(self, user: User | None, lesson_id: int) -> dict:
        data = LessonAccessProxy(self.db, user).get(lesson_id)
        if user is not None and data["kind"] == LessonKind.QUIZ:
            last = self.db.scalar(
                select(TestAttempt).where(TestAttempt.user_id == user.id, TestAttempt.lesson_id == lesson_id)
                .order_by(TestAttempt.created_at.desc(), TestAttempt.id.desc())
            )
            data["last_attempt"] = (
                {"score": last.score, "max_score": last.max_score, "passed": last.passed,
                 "status": last.status, "percent": last.percent, "teacher_comment": last.teacher_comment}
                if last else None
            )
        return data

    def complete_lesson(self, user: User, lesson_id: int, *, _by_quiz: bool = False) -> dict:
        lesson = self.db.get(Lesson, lesson_id)
        if lesson is None:
            raise NotFound("Урок не знайдено")
        enrollment = self._enrollment_for_lesson(user, lesson)
        if lesson.kind == LessonKind.QUIZ and not _by_quiz:
            raise DomainError("Тест зараховується після успішного проходження")
        if lesson_id not in enrollment.completed_lesson_ids:
            enrollment.progress.append(LessonProgress(lesson_id=lesson_id))
            self.db.flush()
            self._publish(Event.LESSON_COMPLETED, user_id=user.id, lesson_id=lesson_id)
        tree = build_course_tree(enrollment.course)
        if tree.is_completed(enrollment.completed_lesson_ids) and enrollment.certificate is None:
            self._finish_course(enrollment)
        self.db.commit()
        return {"progress": tree.progress(enrollment.completed_lesson_ids),
                "course_completed": enrollment.status == "completed",
                "certificate": enrollment.certificate.number if enrollment.certificate else None}

    def submit_quiz(self, user: User, lesson_id: int, answers: dict) -> dict:
        lesson = self.db.get(Lesson, lesson_id)
        if lesson is None or lesson.kind != LessonKind.QUIZ:
            raise NotFound("Тест не знайдено")
        self._enrollment_for_lesson(user, lesson)
        result = self.grader.grade(lesson.questions, {str(k): v for k, v in answers.items()})
        passed = (not result["needs_review"]
                  and result["max_score"] > 0
                  and result["score"] / result["max_score"] >= self.settings.quiz_pass_threshold)
        attempt = TestAttempt(
            user_id=user.id, lesson_id=lesson_id, score=result["score"], max_score=result["max_score"],
            passed=passed, answers={str(k): v for k, v in answers.items()}, details=result["details"],
            status=(AttemptStatus.PENDING_REVIEW if result["needs_review"] else AttemptStatus.GRADED).value,
        )
        self.db.add(attempt)
        self.db.flush()
        self._publish(Event.QUIZ_SUBMITTED, user_id=user.id, user_name=user.full_name,
                      lesson_id=lesson_id, lesson_title=lesson.title,
                      teacher_id=lesson.module.course.teacher_id, needs_review=result["needs_review"])
        progress = None
        if passed:
            progress = self.complete_lesson(user, lesson_id, _by_quiz=True)
        self.db.commit()
        return {"attempt_id": attempt.id, "score": attempt.score, "max_score": attempt.max_score,
                "percent": attempt.percent, "passed": passed, "status": attempt.status,
                "threshold": int(self.settings.quiz_pass_threshold * 100), "progress": progress}

    def review_attempt(self, teacher: User, attempt_id: int, points: dict[str, float], comment: str | None) -> TestAttempt:
        attempt = self.db.get(TestAttempt, attempt_id)
        if attempt is None:
            raise NotFound("Спробу не знайдено")
        course = attempt.lesson.module.course
        if course.teacher_id != teacher.id and teacher.role != "admin":
            raise AccessDenied("Це не ваш курс")
        details = []
        for d in attempt.details:
            d = dict(d)
            if str(d["question_id"]) in points:
                d["points"] = max(0.0, min(float(points[str(d["question_id"])]), d["max_points"]))
                d["needs_review"] = False
            details.append(d)
        attempt.details = details
        attempt.score = round(sum(d["points"] for d in details), 2)
        attempt.status = AttemptStatus.GRADED.value
        attempt.passed = attempt.max_score > 0 and attempt.score / attempt.max_score >= self.settings.quiz_pass_threshold
        attempt.teacher_comment = comment
        attempt.reviewed_by_id = teacher.id
        attempt.reviewed_at = utcnow()
        self._publish(Event.QUIZ_REVIEWED, user_id=attempt.user_id, lesson_title=attempt.lesson.title,
                      score=attempt.score, max_score=attempt.max_score, course_id=course.id)
        if attempt.passed:
            self.complete_lesson(attempt.user, attempt.lesson_id, _by_quiz=True)
        self.db.commit()
        return attempt

    # --------------------------------------------------------- завершення
    def _final_score(self, enrollment: Enrollment) -> float:
        quiz_ids = [l.id for m in enrollment.course.modules for l in m.lessons if l.kind == LessonKind.QUIZ]
        if not quiz_ids:
            return 100.0
        best = []
        for lid in quiz_ids:
            pct = self.db.scalar(
                select(func.max(TestAttempt.score * 100.0 / TestAttempt.max_score))
                .where(TestAttempt.user_id == enrollment.user_id, TestAttempt.lesson_id == lid,
                       TestAttempt.max_score > 0)
            )
            best.append(pct or 0)
        return round(sum(best) / len(best), 1)

    def _finish_course(self, enrollment: Enrollment) -> None:
        EnrollmentContext(enrollment).complete()
        number = f"EDU-{utcnow():%Y}-{secrets.token_hex(3).upper()}"
        enrollment.certificate = Certificate(
            number=number, user_id=enrollment.user_id, course_id=enrollment.course_id,
            final_score=self._final_score(enrollment),
        )
        self.db.flush()
        self._publish(Event.COURSE_COMPLETED, user_id=enrollment.user_id, course_id=enrollment.course_id)
        self._publish(Event.CERTIFICATE_ISSUED, user_id=enrollment.user_id, number=number,
                      course_title=enrollment.course.title)

    # ------------------------------------------------------------ відгуки
    def add_review(self, user: User, course_id: int, rating: int, comment: str) -> Review:
        if not 1 <= rating <= 5:
            raise DomainError("Оцінка має бути від 1 до 5")
        if self.enrollments.find(user.id, course_id) is None:
            raise AccessDenied("Залишати відгук можуть лише студенти курсу")
        review = self.db.scalar(select(Review).where(Review.user_id == user.id, Review.course_id == course_id))
        if review is None:
            review = Review(user_id=user.id, course_id=course_id, rating=rating, comment=comment)
            self.db.add(review)
        else:
            review.rating, review.comment = rating, comment
        self.db.commit()
        return review
