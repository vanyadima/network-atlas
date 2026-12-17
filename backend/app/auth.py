"""Пароли (scrypt), JWT и проверка ролей."""
import hashlib, hmac, os, secrets, time
import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .db import Session
from .models import User

SECRET = os.environ["SECRET_KEY"]
bearer = HTTPBearer(auto_error=False)

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=salt.encode(), n=2**14, r=8, p=1).hex()
    return f"{salt}${digest}"

def verify(password: str, stored: str) -> bool:
    return hmac.compare_digest(hash_password(password, stored.split("$")[0]), stored)

def token(user: User) -> str:
    return jwt.encode({"sub": str(user.id), "v": user.password_hash[-12:], "exp": int(time.time()) + 43200}, SECRET, "HS256")

def db():
    with Session() as session:
        yield session

def current_user(request: Request, cred: HTTPAuthorizationCredentials | None = Depends(bearer), s=Depends(db)) -> User:
    try:
        claims = jwt.decode(cred.credentials, SECRET, ["HS256"])
        user = s.get(User, int(claims["sub"]))
        if user and claims.get("v") != user.password_hash[-12:]:
            user = None  # пароль сменён
    except (AttributeError, jwt.PyJWTError):
        user = None
    if not user:
        raise HTTPException(401, "Требуется вход в систему")
    request.state.user = user.login
    return user

def editor(user: User = Depends(current_user)) -> User:
    if user.role not in ("admin", "editor"):
        raise HTTPException(403, "Недостаточно прав для изменения данных")
    return user

def admin(user: User = Depends(current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Доступно только администратору")
    return user
