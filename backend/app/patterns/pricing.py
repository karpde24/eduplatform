"""GoF Strategy (Стратегія) — розрахунок вартості курсу.

Кожна стратегія інкапсулює власне правило ціноутворення. PricingContext
формує перелік застосовних стратегій і обирає найвигіднішу для студента.
"""
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.exceptions import DomainError
from app.models import Course, Enrollment, EnrollmentStatus, PromoCode, User, utcnow


@dataclass
class PriceQuote:
    original: float
    final: float
    strategy: str
    description: str
    promo_code: str | None = None

    @property
    def discount(self) -> float:
        return round(self.original - self.final, 2)

    def to_dict(self) -> dict:
        return {**asdict(self), "discount": self.discount}


class PricingStrategy(ABC):
    name: str

    @abstractmethod
    def calculate(self, base_price: float) -> PriceQuote: ...


class FreePricing(PricingStrategy):
    name = "free"

    def calculate(self, base_price: float) -> PriceQuote:
        return PriceQuote(base_price, 0.0, self.name, "Безкоштовний курс")


class RegularPricing(PricingStrategy):
    name = "regular"

    def calculate(self, base_price: float) -> PriceQuote:
        return PriceQuote(base_price, base_price, self.name, "Звичайна ціна")


class PercentDiscountPricing(PricingStrategy):
    """Базова стратегія відсоткової знижки; підкласи задають джерело знижки."""

    def __init__(self, percent: int) -> None:
        self.percent = max(0, min(100, percent))

    def calculate(self, base_price: float) -> PriceQuote:
        final = round(base_price * (100 - self.percent) / 100, 2)
        return PriceQuote(base_price, final, self.name, self.describe())

    def describe(self) -> str:
        return f"Знижка {self.percent}%"


class PromoCodePricing(PercentDiscountPricing):
    name = "promo"

    def __init__(self, promo: PromoCode) -> None:
        super().__init__(promo.discount_percent)
        self.promo = promo

    def calculate(self, base_price: float) -> PriceQuote:
        quote = super().calculate(base_price)
        quote.promo_code = self.promo.code
        return quote

    def describe(self) -> str:
        return f"Промокод {self.promo.code}: −{self.percent}%"


class LoyaltyPricing(PercentDiscountPricing):
    name = "loyalty"

    def describe(self) -> str:
        return f"Знижка постійного студента −{self.percent}%"


class PricingContext:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.settings = Settings()

    def find_promo(self, code: str | None) -> PromoCode | None:
        if not code:
            return None
        promo = self.db.scalar(select(PromoCode).where(func.upper(PromoCode.code) == code.strip().upper()))
        if promo is None or not promo.is_active:
            raise DomainError("Промокод недійсний")
        if promo.valid_until and promo.valid_until < utcnow():
            raise DomainError("Термін дії промокоду минув")
        if promo.max_uses is not None and promo.used_count >= promo.max_uses:
            raise DomainError("Ліміт використань промокоду вичерпано")
        return promo

    def candidate_strategies(self, course: Course, user: User | None, promo_code: str | None) -> list[PricingStrategy]:
        if course.price <= 0:
            return [FreePricing()]
        strategies: list[PricingStrategy] = [RegularPricing()]
        promo = self.find_promo(promo_code)
        if promo:
            strategies.append(PromoCodePricing(promo))
        if user is not None:
            completed = self.db.scalar(
                select(func.count(Enrollment.id)).where(
                    Enrollment.user_id == user.id, Enrollment.status == EnrollmentStatus.COMPLETED
                )
            )
            if completed >= self.settings.loyalty_min_completed:
                strategies.append(LoyaltyPricing(self.settings.loyalty_discount_percent))
        return strategies

    def quote(self, course: Course, user: User | None = None, promo_code: str | None = None) -> PriceQuote:
        quotes = [s.calculate(course.price) for s in self.candidate_strategies(course, user, promo_code)]
        return min(quotes, key=lambda q: q.final)
