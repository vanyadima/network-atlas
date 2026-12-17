"""REST API Network Atlas."""
import ipaddress, os, re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from .auth import current_user, db, editor, hash_password, token, verify
from .db import Session
from .maps import router as maps_router
from .scans import router as scans_router
from .software import router as software_router
from .dependencies import router as dependencies_router
from .admin import router as admin_router
from .mikrotik import router as mikrotik_router
from .models import AuditLog, Device, DeviceType, Interface, User

@asynccontextmanager
async def lifespan(_):
    with Session() as s:  # первый администратор создаётся один раз
        if not s.scalar(select(User.id).limit(1)):
            s.add(User(login=os.getenv("ADMIN_LOGIN", "admin"), role="admin",
                       password_hash=hash_password(os.environ["ADMIN_PASSWORD"])))
            s.commit()
    yield

app = FastAPI(title="Network Atlas", lifespan=lifespan)
app.include_router(maps_router)
app.include_router(scans_router)
app.include_router(software_router)
app.include_router(dependencies_router)
app.include_router(admin_router)
app.include_router(mikrotik_router)

def write_audit(user, action):
    with Session() as s:
        s.add(AuditLog(user=user, action=action[:200]))
        s.commit()

@app.middleware("http")
async def audit_changes(request: Request, call_next):
    response = await call_next(request)
    user = getattr(request.state, "user", None)
    if user and request.method != "GET" and response.status_code < 400:
        verb = {"POST": "Добавление или запуск", "PUT": "Изменение", "DELETE": "Удаление"}.get(request.method, request.method)
        action = "Вход в систему" if request.url.path == "/api/login" else f"{verb}: {request.url.path[5:]}"
        await run_in_threadpool(write_audit, user, action)
    return response

@app.exception_handler(RequestValidationError)
async def invalid(_, exc):
    fields = ", ".join(sorted({str(e["loc"][-1]) for e in exc.errors()}))
    return JSONResponse({"detail": f"Проверьте поля: {fields}"}, 422)

@app.exception_handler(IntegrityError)
async def conflict(_, __):
    return JSONResponse({"detail": "Конфликт: такое значение (название или MAC) уже есть, либо запись используется"}, 409)

class Login(BaseModel):
    login: str
    password: str

class InterfaceIn(BaseModel):
    name: str = Field("", max_length=60)
    ip: str | None = None
    mac: str | None = None

    @field_validator("ip")
    @classmethod
    def check_ip(cls, v):
        return str(ipaddress.ip_address(v.strip())) if v and v.strip() else None

    @field_validator("mac")
    @classmethod
    def check_mac(cls, v):
        if not v or not v.strip():
            return None
        v = v.strip().upper().replace("-", ":")
        if not re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", v):
            raise ValueError("mac")
        return v

class DeviceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    type_id: int
    vendor: str = Field("", max_length=120)
    model: str = Field("", max_length=120)
    description: str = ""
    comment: str = ""
    image_id: str | None = None
    interfaces: list[InterfaceIn] = []

class TypeIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)

def out(d: Device):
    data = {k: getattr(d, k) for k in ("id", "name", "type_id", "vendor", "model", "description", "comment", "image_id")}
    data["created_at"], data["updated_at"] = (t.isoformat() + "Z" for t in (d.created_at, d.updated_at))
    data["interfaces"] = [{"name": i.name, "ip": i.ip, "mac": i.mac} for i in d.interfaces]
    return data

def found(s, model, id):
    obj = s.get(model, id)
    if not obj:
        raise HTTPException(404, "Запись не найдена")
    return obj

def save(s, d: Device, body: DeviceIn):
    found(s, DeviceType, body.type_id)
    for key, value in body.model_dump(exclude={"interfaces"}).items():
        setattr(d, key, value)
    d.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    d.interfaces.clear()
    s.add(d)
    s.flush()  # сначала удалить старые строки, чтобы не нарушить уникальность MAC
    d.interfaces.extend(Interface(**i.model_dump()) for i in body.interfaces)
    s.commit()
    s.refresh(d)
    return out(d)

@app.get("/api/health")
def health(s=Depends(db)):
    s.execute(select(1))
    return {"status": "ok"}

@app.post("/api/login")
def login(body: Login, request: Request, s=Depends(db)):
    user = s.scalar(select(User).where(User.login == body.login))
    if not user or not verify(body.password, user.password_hash):
        raise HTTPException(401, "Неверный логин или пароль")
    request.state.user = user.login
    return {"token": token(user), "role": user.role}

@app.get("/api/types", dependencies=[Depends(current_user)])
def types(s=Depends(db)):
    return [{"id": t.id, "name": t.name} for t in s.scalars(select(DeviceType).order_by(DeviceType.id))]

@app.post("/api/types", status_code=201, dependencies=[Depends(editor)])
def add_type(body: TypeIn, s=Depends(db)):
    s.add(DeviceType(name=body.name.strip()))
    s.commit()

@app.put("/api/types/{id}", dependencies=[Depends(editor)])
def rename_type(id: int, body: TypeIn, s=Depends(db)):
    found(s, DeviceType, id).name = body.name.strip()
    s.commit()

@app.delete("/api/types/{id}", status_code=204, dependencies=[Depends(editor)])
def del_type(id: int, s=Depends(db)):
    if s.scalar(select(Device.id).where(Device.type_id == id).limit(1)):
        raise HTTPException(409, "Тип используется устройствами")
    s.delete(found(s, DeviceType, id))
    s.commit()

@app.get("/api/devices", dependencies=[Depends(current_user)])
def devices(s=Depends(db)):
    return [out(d) for d in s.scalars(select(Device).order_by(Device.name))]

@app.post("/api/devices", status_code=201, dependencies=[Depends(editor)])
def create(body: DeviceIn, s=Depends(db)):
    return save(s, Device(), body)

@app.put("/api/devices/{id}", dependencies=[Depends(editor)])
def update(id: int, body: DeviceIn, s=Depends(db)):
    return save(s, found(s, Device, id), body)

@app.delete("/api/devices/{id}", status_code=204, dependencies=[Depends(editor)])
def delete(id: int, s=Depends(db)):
    s.delete(found(s, Device, id))
    s.commit()
