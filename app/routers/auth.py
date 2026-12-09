"""Тіркелу және жүйеге кіру маршруттары."""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlmodel import Field, Session, SQLModel, select

from app.database.db import get_session
from app.database.models import Token, User, UserCreate, UserPublic, UserRole
from app.security import create_access_token, get_current_user, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["Кіру / Тіркелу"])


class LoginRequest(SQLModel):
    username: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=64)


def _authenticate(session: Session, username: str, password: str) -> User:
    user = session.exec(select(User).where(User.username == username)).first()
    if not user or not verify_password(password, user.password_hash):
        # Логин немесе құпиясөздің қайсысы қате екенін әдейі айтпаймыз (қауіпсіздік)
        raise HTTPException(status_code=401, detail="Логин немесе құпиясөз қате")
    return user


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED,
             summary="Жаңа пайдаланушыны тіркеу")
def register(data: UserCreate, session: Session = Depends(get_session)):
    if session.exec(select(User).where(User.username == data.username)).first():
        raise HTTPException(status_code=409, detail=f"«{data.username}» логині бос емес")
    # Жүйедегі бірінші пайдаланушы — әкімші, қалғандары — менеджер
    is_first = session.exec(select(User)).first() is None
    user = User(
        username=data.username,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role=UserRole.admin if is_first else UserRole.manager,
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return Token(access_token=create_access_token(user), user=UserPublic.model_validate(user))


@router.post("/login", response_model=Token, summary="Жүйеге кіру (JSON)")
def login(data: LoginRequest, session: Session = Depends(get_session)):
    user = _authenticate(session, data.username.strip(), data.password)
    return Token(access_token=create_access_token(user), user=UserPublic.model_validate(user))


@router.post("/token", response_model=Token, summary="Swagger UI «Authorize» үшін кіру (form-data)")
def login_form(form: OAuth2PasswordRequestForm = Depends(), session: Session = Depends(get_session)):
    user = _authenticate(session, form.username, form.password)
    return Token(access_token=create_access_token(user), user=UserPublic.model_validate(user))


@router.get("/me", response_model=UserPublic, summary="Ағымдағы пайдаланушы")
def me(current_user: User = Depends(get_current_user)):
    return current_user
