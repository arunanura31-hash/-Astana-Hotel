"""
Қауіпсіздік: құпиясөзді хэштеу және JWT-токен арқылы аутентификация.

* Құпиясөз дерекқорда ашық сақталмайды — PBKDF2-SHA256 (тұз + 200 000 итерация) хэші сақталады.
* Сәтті кіргеннен кейін пайдаланушыға JWT-токен беріледі (12 сағат жарамды).
* Қорғалған маршруттар `Depends(get_current_user)` арқылы токенді тексереді.
"""
import base64
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlmodel import Session

from app.database.db import get_session
from app.database.models import User

# Құпия кілт айнымалы ортадан алынады (.env / docker-compose). Әзірлеуге арналған әдепкі мән бар.
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-me-in-production-2026")
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 12
PBKDF2_ITERATIONS = 200_000

# Swagger UI-дағы «Authorize» батырмасы осы URL арқылы токен алады
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2${PBKDF2_ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        _, iterations, salt_b64, digest_b64 = stored_hash.split("$")
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(),
                                     base64.b64decode(salt_b64), int(iterations))
        return hmac.compare_digest(digest, base64.b64decode(digest_b64))  # уақыт бойынша қауіпсіз салыстыру
    except (ValueError, TypeError):
        return False


def create_access_token(user: User) -> str:
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role.value,
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_EXPIRE_HOURS),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme),
    session: Session = Depends(get_session),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Жүйеге кіру қажет немесе токен жарамсыз",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    user = session.get(User, user_id)
    if user is None:
        raise unauthorized
    return user
