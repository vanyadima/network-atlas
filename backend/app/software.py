"""API каталога ПО. Назначение устройствам только вручную."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import delete, func, select
from .auth import current_user, db, editor
from .models import Device, DeviceSoftware, Software, SoftwareCategory

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
write = [Depends(editor)]

class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)

class SoftwareIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    version: str = Field("", max_length=60)
    category_id: int
    vendor: str = Field("", max_length=120)
    description: str = ""
    icon: str = Field("", max_length=8)
    website: str = Field("", max_length=300, pattern=r"^(https?://\S+)?$")
    comment: str = ""
    image_id: str | None = None

def found(s, model, id):
    obj = s.get(model, id)
    if not obj:
        raise HTTPException(404, "Запись не найдена")
    return obj

@router.get("/categories")
def categories(s=Depends(db)):
    return [{"id": c.id, "name": c.name} for c in s.scalars(select(SoftwareCategory).order_by(SoftwareCategory.id))]

@router.post("/categories", status_code=201, dependencies=write)
def add_category(body: CategoryIn, s=Depends(db)):
    s.add(SoftwareCategory(name=body.name.strip()))
    s.commit()

@router.put("/categories/{id}", status_code=204, dependencies=write)
def rename_category(id: int, body: CategoryIn, s=Depends(db)):
    found(s, SoftwareCategory, id).name = body.name.strip()
    s.commit()

@router.delete("/categories/{id}", status_code=204, dependencies=write)
def delete_category(id: int, s=Depends(db)):
    if s.scalar(select(Software.id).where(Software.category_id == id).limit(1)):
        raise HTTPException(409, "В категории есть программы")
    s.delete(found(s, SoftwareCategory, id))
    s.commit()

@router.get("/software")
def software(s=Depends(db)):
    counts = dict(s.execute(select(DeviceSoftware.software_id, func.count()).group_by(DeviceSoftware.software_id)).all())
    return [{**{k: getattr(x, k) for k in ("id", *SoftwareIn.model_fields)}, "devices": counts.get(x.id, 0)}
            for x in s.scalars(select(Software).order_by(Software.name, Software.version))]

def save(s, item: Software, body: SoftwareIn):
    found(s, SoftwareCategory, body.category_id)
    for key, value in body.model_dump().items():
        setattr(item, key, value)
    s.add(item)
    s.commit()

@router.post("/software", status_code=201, dependencies=write)
def add(body: SoftwareIn, s=Depends(db)):
    save(s, Software(), body)

@router.put("/software/{id}", status_code=204, dependencies=write)
def edit(id: int, body: SoftwareIn, s=Depends(db)):
    save(s, found(s, Software, id), body)

@router.delete("/software/{id}", status_code=204, dependencies=write)
def remove(id: int, s=Depends(db)):
    item = found(s, Software, id)
    s.execute(delete(DeviceSoftware).where(DeviceSoftware.software_id == id))
    s.delete(item)
    s.commit()

@router.get("/devices/{id}/software")
def installed(id: int, s=Depends(db)):
    return list(s.scalars(select(DeviceSoftware.software_id).where(DeviceSoftware.device_id == id)))

@router.post("/devices/{id}/software/{software_id}", status_code=204, dependencies=write)
def assign(id: int, software_id: int, s=Depends(db)):
    found(s, Device, id)
    found(s, Software, software_id)
    s.merge(DeviceSoftware(device_id=id, software_id=software_id))
    s.commit()

@router.delete("/devices/{id}/software/{software_id}", status_code=204, dependencies=write)
def unassign(id: int, software_id: int, s=Depends(db)):
    s.delete(found(s, DeviceSoftware, (id, software_id)))
    s.commit()
