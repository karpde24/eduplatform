"""Конфігурація застосунку (Singleton)."""
import os
from pathlib import Path

from app.patterns.singleton import SingletonMeta

BASE_DIR = Path(__file__).resolve().parent.parent.parent  # каталог backend/


class Settings(metaclass=SingletonMeta):
    """Єдине джерело налаштувань; значення читаються зі змінних оточення."""

    def __init__(self) -> None:
        self.app_name: str = "EduPlatform"
        self.database_url: str = os.getenv(
            "DATABASE_URL", f"sqlite:///{BASE_DIR / 'eduplatform.db'}"
        )
        self.secret_key: str = os.getenv("SECRET_KEY", "dev-only-secret-key-change-me-in-production-0123456789")
        self.token_ttl_minutes: int = int(os.getenv("TOKEN_TTL_MINUTES", "720"))
        self.cors_origins: list[str] = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        self.media_dir: Path = BASE_DIR / "media"
        self.frontend_dist: Path = BASE_DIR.parent / "frontend" / "dist"
        # Частка балів, починаючи з якої тест вважається складеним
        self.quiz_pass_threshold: float = float(os.getenv("QUIZ_PASS_THRESHOLD", "0.6"))
        # Знижка для постійних студентів (LoyaltyPricing)
        self.loyalty_discount_percent: int = int(os.getenv("LOYALTY_DISCOUNT", "10"))
        self.loyalty_min_completed: int = int(os.getenv("LOYALTY_MIN_COMPLETED", "2"))
