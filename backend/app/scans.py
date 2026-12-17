"""API подсетей, заданий и конфликтов."""
import ipaddress
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import delete, select, update
from .auth import current_user, db, editor
from .models import Device, DeviceType, Interface, ScanJob, ScanResult, Subnet

router = APIRouter(prefix="/api", dependencies=[Depends(current_user)])
write = [Depends(editor)]
iso = lambda t: t.isoformat() + "Z" if t else None

class SubnetIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    cidr: str
    scanner: str = Field("local", min_length=1, max_length=40)

    @field_validator("cidr")
    @classmethod
    def check(cls, v):
        net = ipaddress.IPv4Network(v.strip(), strict=False)
        if not 16 <= net.prefixlen <= 30:
            raise ValueError("cidr")
        return str(net)

class ScanIn(BaseModel):
    subnet_ids: list[int]

class Resolve(BaseModel):
    action: str = Field(pattern="^(assign|new|ignore)$")
    device_id: int | None = None

def found(s, model, id):
    obj = s.get(model, id) if id else None
    if not obj:
        raise HTTPException(404, "Запись не найдена")
    return obj

@router.get("/subnets")
def subnets(s=Depends(db)):
    ips = s.execute(select(Interface.device_id, Interface.ip).where(Interface.ip.is_not(None))).all()
    result = []
    for n in s.scalars(select(Subnet).order_by(Subnet.id)):
        net = ipaddress.ip_network(n.cidr)
        job = s.scalar(select(ScanJob).where(ScanJob.subnet_id == n.id).order_by(ScanJob.id.desc()).limit(1))
        result.append({
            "id": n.id, "name": n.name, "cidr": n.cidr, "scanner": n.scanner, "mask": str(net.netmask),
            "devices": len({d for d, ip in ips if ipaddress.ip_address(ip) in net}),
            "job": job and {"status": job.status, "checked": job.checked, "total": job.total, "found": job.found,
                            "error": job.error, "started_at": iso(job.started_at), "finished_at": iso(job.finished_at)}})
    return result

@router.post("/subnets", status_code=201, dependencies=write)
def add(body: SubnetIn, s=Depends(db)):
    s.add(Subnet(**body.model_dump()))
    s.commit()

@router.put("/subnets/{id}", status_code=204, dependencies=write)
def edit(id: int, body: SubnetIn, s=Depends(db)):
    for key, value in body.model_dump().items():
        setattr(found(s, Subnet, id), key, value)
    s.commit()

@router.delete("/subnets/{id}", status_code=204, dependencies=write)
def remove(id: int, s=Depends(db)):
    subnet = found(s, Subnet, id)
    jobs = select(ScanJob.id).where(ScanJob.subnet_id == id)
    s.execute(delete(ScanResult).where(ScanResult.job_id.in_(jobs)))
    s.execute(delete(ScanJob).where(ScanJob.subnet_id == id))
    s.delete(subnet)
    s.commit()

@router.post("/scans", status_code=202, dependencies=write)
def scan(body: ScanIn, s=Depends(db)):
    for id in set(body.subnet_ids):
        found(s, Subnet, id)
        busy = select(ScanJob.id).where(ScanJob.subnet_id == id, ScanJob.status.in_(["queued", "running"]))
        if not s.scalar(busy.limit(1)):
            s.add(ScanJob(subnet_id=id))
    s.commit()

def row(r):
    return {"id": r.id, "device_id": r.device_id, "ip": r.ip, "mac": r.mac, "outcome": r.outcome, "seen_at": iso(r.seen_at)}

@router.get("/results")
def results(s=Depends(db)):
    query = select(ScanResult).order_by(ScanResult.id.desc())
    conflicts = s.scalars(query.where(ScanResult.outcome == "conflict")).all()
    new = s.scalars(query.where(ScanResult.outcome == "new").limit(50)).all()
    return [row(r) for r in [*conflicts, *new]]

@router.get("/devices/{id}/history")
def history(id: int, s=Depends(db)):
    query = select(ScanResult).where(ScanResult.device_id == id).order_by(ScanResult.id.desc()).limit(20)
    return [row(r) for r in s.scalars(query)]

@router.post("/results/{id}/resolve", status_code=204, dependencies=write)
def resolve(id: int, body: Resolve, s=Depends(db)):
    r = found(s, ScanResult, id)
    if r.outcome != "conflict":
        raise HTTPException(409, "Конфликт уже разрешён")
    if body.action != "ignore":
        if body.action == "new":
            kind = s.scalar(select(DeviceType.id).where(DeviceType.name == "Компьютер")) or s.scalar(select(DeviceType.id))
            device = Device(name=r.ip, type_id=kind)
            s.add(device)
            s.flush()
        else:
            device = found(s, Device, body.device_id)
        target = next((i for i in device.interfaces if i.mac == r.mac), None) or \
            next((i for i in device.interfaces if i.ip == r.ip), None)
        s.execute(update(Interface).where(Interface.ip == r.ip).values(ip=None))
        s.execute(update(Interface).where(Interface.mac == r.mac).values(mac=None))
        if not target:
            target = Interface()
            device.interfaces.append(target)
        s.flush()
        if target.id:
            s.refresh(target)
        target.ip, target.mac, r.device_id = r.ip, r.mac, device.id
    r.outcome = "resolved"
    s.commit()
