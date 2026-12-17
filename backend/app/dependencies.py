"""API зависимостей. Создаются только пользователем."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, or_, select
from .auth import current_user, db, editor
from .models import Dependency, Device, Service, Software

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
write = [Depends(editor)]
KINDS = {"device": Device, "software": Software, "service": Service}
REF = r"^(device|software|service):\d+$"

class ServiceIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)

class DependencyIn(BaseModel):
    source: str = Field(pattern=REF)
    target: str = Field(pattern=REF)
    kind: str = Field(min_length=1, max_length=80)
    description: str = ""
    comment: str = ""

def found(s, model, id):
    obj = s.get(model, id)
    if not obj:
        raise HTTPException(404, "Запись не найдена")
    return obj

@router.get("/objects")
def objects(s=Depends(db)):
    """Всё, что можно связать зависимостью."""
    return [{"ref": f"{kind}:{x.id}", "name": f"{x.name} {getattr(x, 'version', '')}".strip()}
            for kind, model in KINDS.items() for x in s.scalars(select(model).order_by(model.name))]

@router.post("/services", status_code=201, dependencies=write)
def add_service(body: ServiceIn, s=Depends(db)):
    s.add(Service(name=body.name.strip()))
    s.commit()

@router.delete("/services/{id}", status_code=204, dependencies=write)
def remove_service(id: int, s=Depends(db)):
    item = found(s, Service, id)
    s.execute(delete(Dependency).where(or_(Dependency.source_service_id == id, Dependency.target_service_id == id)))
    s.delete(item)
    s.commit()

def ref(d: Dependency, side: str):
    return next((f"{k}:{v}" for k in KINDS if (v := getattr(d, f"{side}_{k}_id"))), None)

@router.get("/dependencies")
def dependencies(s=Depends(db)):
    return [{"id": d.id, "source": ref(d, "source"), "target": ref(d, "target"), "kind": d.kind,
             "description": d.description, "comment": d.comment}
            for d in s.scalars(select(Dependency).order_by(Dependency.id))]

def save(s, d: Dependency, body: DependencyIn):
    if body.source == body.target:
        raise HTTPException(422, "Объект не может зависеть от самого себя")
    d.kind, d.description, d.comment = body.kind.strip(), body.description, body.comment
    for side in ("source", "target"):
        kind, id = getattr(body, side).split(":")
        found(s, KINDS[kind], int(id))
        for k in KINDS:
            setattr(d, f"{side}_{k}_id", int(id) if k == kind else None)
    s.add(d)
    s.commit()

@router.post("/dependencies", status_code=201, dependencies=write)
def add(body: DependencyIn, s=Depends(db)):
    save(s, Dependency(), body)

@router.put("/dependencies/{id}", status_code=204, dependencies=write)
def edit(id: int, body: DependencyIn, s=Depends(db)):
    save(s, found(s, Dependency, id), body)

@router.delete("/dependencies/{id}", status_code=204, dependencies=write)
def remove(id: int, s=Depends(db)):
    s.delete(found(s, Dependency, id))
    s.commit()
