"""Пользователи, изображения, журнал действий."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from .auth import admin, current_user, db, editor, hash_password, token, verify
from .models import AuditLog, Device, Image, Software, User

router = APIRouter(prefix="/api")
ROLE = "^(admin|editor|viewer)$"

class UserIn(BaseModel):
    login: str = Field(min_length=1, max_length=64)
    role: str = Field(pattern=ROLE)
    password: str = Field("", max_length=128)

class PasswordIn(BaseModel):
    old: str
    new: str = Field(min_length=8, max_length=128)

def found(s, model, id):
    obj = s.get(model, id)
    if not obj:
        raise HTTPException(404, "Запись не найдена")
    return obj

def check_password(password):
    if len(password) < 8:
        raise HTTPException(422, "Пароль должен быть не короче 8 символов")

@router.get("/users", dependencies=[Depends(admin)])
def users(s=Depends(db)):
    return [{"id": u.id, "login": u.login, "role": u.role} for u in s.scalars(select(User).order_by(User.id))]

@router.post("/users", status_code=201, dependencies=[Depends(admin)])
def add_user(body: UserIn, s=Depends(db)):
    check_password(body.password)
    s.add(User(login=body.login, role=body.role, password_hash=hash_password(body.password)))
    s.commit()

@router.put("/users/{id}", status_code=204)
def edit_user(id: int, body: UserIn, me: User = Depends(admin), s=Depends(db)):
    user = found(s, User, id)
    if user.id == me.id and (body.role != "admin" or body.password):
        raise HTTPException(409, "Свою роль снять нельзя, а пароль меняется в настройках")
    user.login, user.role = body.login, body.role
    if body.password:
        check_password(body.password)
        user.password_hash = hash_password(body.password)
    s.commit()

@router.delete("/users/{id}", status_code=204)
def delete_user(id: int, me: User = Depends(admin), s=Depends(db)):
    if id == me.id:
        raise HTTPException(409, "Нельзя удалить самого себя")
    s.delete(found(s, User, id))
    s.commit()

@router.post("/password")
def password(body: PasswordIn, me: User = Depends(current_user), s=Depends(db)):
    user = s.get(User, me.id)
    if not verify(body.old, user.password_hash):
        raise HTTPException(403, "Текущий пароль неверен")
    user.password_hash = hash_password(body.new)
    s.commit()
    return {"token": token(user)}

def sniff(data: bytes):
    if data.startswith(b"\x89PNG\r\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None

@router.get("/images", dependencies=[Depends(current_user)])
def images(s=Depends(db)):
    return [{"id": i.id, "name": i.name} for i in s.scalars(select(Image).order_by(Image.name))]

@router.post("/images", status_code=201, dependencies=[Depends(editor)])
async def upload(name: str, request: Request, s=Depends(db)):
    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > 2_000_000:
            raise HTTPException(413, "Файл больше 2 МБ")
    mime = sniff(bytes(data))
    if not mime:
        raise HTTPException(422, "Поддерживаются только PNG, JPEG и WebP")
    image = Image(id=uuid.uuid4().hex, name=name[:120], mime=mime, data=bytes(data))
    s.add(image)
    s.commit()
    return {"id": image.id}

@router.get("/images/{id}")  # без токена, чтобы работал <img>; id случайный
def image(id: str, s=Depends(db)):
    i = found(s, Image, id)
    return Response(i.data, media_type=i.mime, headers={"X-Content-Type-Options": "nosniff"})

@router.delete("/images/{id}", status_code=204, dependencies=[Depends(editor)])
def delete_image(id: str, s=Depends(db)):
    item = found(s, Image, id)
    for model in (Device, Software):
        s.execute(update(model).where(model.image_id == id).values(image_id=None))
    s.delete(item)
    s.commit()

@router.get("/audit", dependencies=[Depends(admin)])
def audit(s=Depends(db)):
    return [{"id": a.id, "at": a.at.isoformat() + "Z", "user": a.user, "action": a.action}
            for a in s.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(300))]
