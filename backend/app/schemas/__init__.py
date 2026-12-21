"""Pydantic-схеми вхідних даних REST API."""
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=6)
    role: Literal["student", "teacher"] = "student"
    bio: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    full_name: str | None = None
    bio: str | None = None


class EnrollIn(BaseModel):
    promo_code: str | None = None


class QuizSubmitIn(BaseModel):
    answers: dict[str, Any]


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = ""


class AttemptReviewIn(BaseModel):
    points: dict[str, float]
    comment: str | None = None


class OptionIn(BaseModel):
    text: str
    is_correct: bool = False


class QuestionIn(BaseModel):
    text: str
    qtype: Literal["single", "multiple", "text"] = "single"
    points: int = 1
    correct_text: str | None = None
    options: list[OptionIn] = []


class LessonIn(BaseModel):
    kind: Literal["video", "text", "quiz"]
    title: str
    content: str | None = None
    video_url: str | None = None
    duration_min: int | None = None
    is_preview: bool = False
    questions: list[QuestionIn] = []


class LessonUpdateIn(BaseModel):
    title: str | None = None
    content: str | None = None
    video_url: str | None = None
    duration_min: int | None = None
    is_preview: bool | None = None


class ModuleIn(BaseModel):
    title: str
    lessons: list[LessonIn] = []


class CourseIn(BaseModel):
    title: str = Field(min_length=3)
    short_description: str = ""
    description: str = ""
    category_id: int
    level: Literal["beginner", "intermediate", "advanced"] = "beginner"
    price: float = Field(default=0, ge=0)
    publish: bool = False
    modules: list[ModuleIn] = []


class CourseUpdateIn(BaseModel):
    title: str | None = None
    short_description: str | None = None
    description: str | None = None
    category_id: int | None = None
    level: Literal["beginner", "intermediate", "advanced"] | None = None
    price: float | None = Field(default=None, ge=0)


class StatusIn(BaseModel):
    status: Literal["draft", "published", "archived"]


class CategoryIn(BaseModel):
    name: str
    slug: str
    description: str | None = None


class PromoIn(BaseModel):
    code: str = Field(min_length=3, max_length=40)
    discount_percent: int = Field(ge=1, le=100)
    valid_until: datetime | None = None
    max_uses: int | None = None
    is_active: bool = True


class UserAdminIn(BaseModel):
    role: Literal["student", "teacher", "admin"] | None = None
    is_active: bool | None = None


class UserCreateIn(RegisterIn):
    role: Literal["student", "teacher", "admin"] = "teacher"
