"""GoF Strategy (Стратегія) — оцінювання відповідей на питання тесту.

Для кожного типу питання є окремий алгоритм перевірки. QuizGrader
делегує оцінювання стратегії, що відповідає типу питання.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models import Question, QuestionType


@dataclass
class GradeResult:
    question_id: int
    points: float
    max_points: float
    needs_review: bool = False
    correct: bool = False


class GradingStrategy(ABC):
    @abstractmethod
    def grade(self, question: Question, answer) -> GradeResult: ...


class SingleChoiceGrader(GradingStrategy):
    def grade(self, question, answer) -> GradeResult:
        correct_ids = {o.id for o in question.options if o.is_correct}
        try:
            ok = int(answer) in correct_ids
        except (TypeError, ValueError):
            ok = False
        return GradeResult(question.id, question.points if ok else 0, question.points, correct=ok)


class MultipleChoiceGrader(GradingStrategy):
    """Часткове зарахування: (правильні − хибні вибори) / кількість правильних."""

    def grade(self, question, answer) -> GradeResult:
        correct_ids = {o.id for o in question.options if o.is_correct}
        try:
            chosen = {int(a) for a in (answer or [])}
        except (TypeError, ValueError):
            chosen = set()
        hits = len(chosen & correct_ids)
        misses = len(chosen - correct_ids)
        ratio = max(0.0, (hits - misses) / len(correct_ids)) if correct_ids else 0.0
        points = round(question.points * ratio, 2)
        return GradeResult(question.id, points, question.points, correct=ratio == 1.0)


class TextAnswerGrader(GradingStrategy):
    """Точний збіг зараховується автоматично, інакше — на перевірку викладачу."""

    @staticmethod
    def normalize(value: str) -> str:
        return " ".join(str(value or "").lower().split())

    def grade(self, question, answer) -> GradeResult:
        if question.correct_text and self.normalize(answer) == self.normalize(question.correct_text):
            return GradeResult(question.id, question.points, question.points, correct=True)
        return GradeResult(question.id, 0, question.points, needs_review=True)


GRADERS: dict[str, GradingStrategy] = {
    QuestionType.SINGLE: SingleChoiceGrader(),
    QuestionType.MULTIPLE: MultipleChoiceGrader(),
    QuestionType.TEXT: TextAnswerGrader(),
}


class QuizGrader:
    def __init__(self, graders: dict[str, GradingStrategy] | None = None) -> None:
        self.graders = graders or GRADERS

    def grade(self, questions: list[Question], answers: dict) -> dict:
        results = []
        for q in questions:
            strategy = self.graders[q.qtype]
            results.append(strategy.grade(q, answers.get(str(q.id))))
        score = round(sum(r.points for r in results), 2)
        max_score = float(sum(r.max_points for r in results))
        return {
            "score": score,
            "max_score": max_score,
            "needs_review": any(r.needs_review for r in results),
            "details": [r.__dict__ for r in results],
        }
