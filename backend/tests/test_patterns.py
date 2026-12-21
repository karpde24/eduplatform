"""Модульні тести реалізацій GoF-патернів."""
import pytest

from app.core.config import Settings
from app.core.database import Database
from app.core.exceptions import DomainError, InvalidTransition
from app.models import AnswerOption, Course, Enrollment, Lesson, Module, PromoCode, Question
from app.patterns.builder import CourseBuilder
from app.patterns.composite import build_course_tree
from app.patterns.factories import LessonFactory, UserFactory
from app.patterns.grading import MultipleChoiceGrader, QuizGrader, TextAnswerGrader
from app.patterns.observer import DomainEvent, Event, EventBus, Observer
from app.patterns.pricing import FreePricing, PromoCodePricing, RegularPricing
from app.patterns.state import EnrollmentContext


def test_singletons_return_same_instance():
    assert Settings() is Settings()
    assert Database() is Database()
    assert EventBus() is EventBus()


def test_user_factory_creates_roles():
    teacher = UserFactory.create("teacher", email="T@Mail.com", full_name=" Ivan ", password="secret1")
    assert teacher.role == "teacher" and teacher.email == "t@mail.com" and teacher.bio
    with pytest.raises(DomainError):
        UserFactory.create("guest", email="a@a.a", full_name="x", password="secret1")


def test_lesson_factory_validates_kind_specific_data():
    video = LessonFactory.create("video", title="Intro", video_url="/v.mp4")
    assert video.kind == "video" and video.duration_min == 10
    with pytest.raises(DomainError):
        LessonFactory.create("video", title="No url")
    quiz = LessonFactory.create("quiz", title="Q", questions=[{"text": "?", "qtype": "text", "correct_text": "a"}])
    assert len(quiz.questions) == 1


def test_builder_requires_teacher_and_category():
    with pytest.raises(DomainError):
        CourseBuilder().with_info("Курс").build()
    course = (CourseBuilder().with_info("Курс").in_category(1).taught_by(1).priced(100)
              .add_module("M1").add_lesson("text", "L1", content="текст").build())
    assert course.modules[0].lessons[0].title == "L1"


def _tree():
    course = Course(id=1, title="C")
    m1, m2 = Module(id=1, title="M1"), Module(id=2, title="M2")
    m1.lessons = [Lesson(id=1, title="a", kind="text", duration_min=5, is_preview=False),
                  Lesson(id=2, title="b", kind="video", duration_min=10, is_preview=False)]
    m2.lessons = [Lesson(id=3, title="c", kind="quiz", duration_min=5, is_preview=False)]
    course.modules = [m1, m2]
    return build_course_tree(course)


def test_composite_aggregates_duration_and_progress():
    tree = _tree()
    assert tree.duration() == 20 and tree.lesson_count() == 3
    assert tree.progress({1, 2}) == 66.7
    assert tree.children[0].is_completed({1, 2})
    assert not tree.is_completed({1, 2})


def test_pricing_strategies():
    assert FreePricing().calculate(500).final == 0
    assert RegularPricing().calculate(500).final == 500
    quote = PromoCodePricing(PromoCode(code="X", discount_percent=20)).calculate(1000)
    assert quote.final == 800 and quote.discount == 200


def _question(qtype, correct, total=4, points=2, text=None):
    q = Question(id=1, text="?", qtype=qtype, points=points, correct_text=text)
    q.options = [AnswerOption(id=i, text=str(i), is_correct=i in correct) for i in range(1, total + 1)]
    return q


def test_grading_strategies():
    multi = _question("multiple", {1, 2})
    assert MultipleChoiceGrader().grade(multi, [1, 2]).points == 2
    assert MultipleChoiceGrader().grade(multi, [1, 3]).points == 0
    assert MultipleChoiceGrader().grade(multi, [1]).points == 1
    txt = _question("text", set(), text="Factory Method")
    assert TextAnswerGrader().grade(txt, "  factory   method ").correct
    assert TextAnswerGrader().grade(txt, "factory").needs_review
    single = _question("single", {3}, points=1)
    result = QuizGrader().grade([single], {"1": 3})
    assert result["score"] == 1 and not result["needs_review"]


def test_enrollment_state_transitions():
    e = Enrollment(status="active")
    ctx = EnrollmentContext(e)
    assert ctx.can_learn()
    ctx.complete()
    assert e.status == "completed" and e.completed_at is not None
    with pytest.raises(InvalidTransition):
        ctx.cancel()
    e2 = Enrollment(status="active")
    ctx2 = EnrollmentContext(e2)
    ctx2.cancel()
    assert not ctx2.can_learn()
    ctx2.reactivate()
    assert e2.status == "active"


def test_event_bus_notifies_subscribers():
    received = []

    class Spy(Observer):
        def update(self, event):
            received.append(event.name)

    bus, spy = EventBus(), Spy()
    bus.subscribe(Event.COURSE_COMPLETED, spy)
    bus.publish(DomainEvent(Event.COURSE_COMPLETED, db=None))
    bus.publish(DomainEvent(Event.LESSON_COMPLETED, db=None))
    bus.unsubscribe(Event.COURSE_COMPLETED, spy)
    assert received == [Event.COURSE_COMPLETED]
