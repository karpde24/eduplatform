from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import AccessDenied, Conflict
from app.core.security import create_access_token, get_current_user, verify_password
from app.patterns.factories import UserFactory
from app.patterns.observer import DomainEvent, Event, EventBus
from app.repositories import UserRepository
from app.schemas import LoginIn, ProfileIn, RegisterIn
from app.services.serializers import user_out

router = APIRouter(prefix="/auth", tags=["Автентифікація"])


def _token_response(user):
    return {"access_token": create_access_token(user.id, user.role), "token_type": "bearer", "user": user_out(user)}


@router.post("/register", status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    users = UserRepository(db)
    if users.by_email(data.email):
        raise Conflict("Користувач з таким email уже існує")
    user = users.add(UserFactory.create(data.role, email=data.email, full_name=data.full_name,
                                        password=data.password, bio=data.bio))
    EventBus().publish(DomainEvent(Event.USER_REGISTERED, db, {"user_id": user.id}))
    db.commit()
    return _token_response(user)


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = UserRepository(db).by_email(data.email)
    if user is None or not verify_password(data.password, user.password_hash):
        raise AccessDenied("Невірний email або пароль")
    if not user.is_active:
        raise AccessDenied("Обліковий запис заблоковано")
    return _token_response(user)


@router.get("/me")
def me(user=Depends(get_current_user)):
    return user_out(user)


@router.patch("/me")
def update_me(data: ProfileIn, user=Depends(get_current_user), db: Session = Depends(get_db)):
    if data.full_name:
        user.full_name = data.full_name
    if data.bio is not None:
        user.bio = data.bio
    db.commit()
    return user_out(user)
