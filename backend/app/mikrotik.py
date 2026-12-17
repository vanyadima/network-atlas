"""Имена устройств из DHCP-аренд MikroTik (REST API, RouterOS 7)."""
import base64, json, os, re, ssl, urllib.request
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from .auth import db, editor
from .models import Device, Interface

router = APIRouter(prefix="/api")

def leases():
    url = os.getenv("MIKROTIK_URL", "").rstrip("/")
    if not url:
        raise HTTPException(422, "Укажите MIKROTIK_URL, MIKROTIK_USER и MIKROTIK_PASSWORD в .env")
    auth = f"{os.getenv('MIKROTIK_USER', '')}:{os.getenv('MIKROTIK_PASSWORD', '')}".encode()
    request = urllib.request.Request(url + "/rest/ip/dhcp-server/lease",
                                     headers={"Authorization": "Basic " + base64.b64encode(auth).decode()})
    context = ssl.create_default_context()
    if os.getenv("MIKROTIK_VERIFY_TLS", "true").lower() == "false":
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    try:
        with urllib.request.urlopen(request, timeout=10, context=context) as response:
            return json.load(response)
    except (OSError, ValueError) as e:
        raise HTTPException(502, f"MikroTik не ответил: {e}")

@router.post("/mikrotik/hostnames", dependencies=[Depends(editor)])
def hostnames(s=Depends(db)):
    """Переименовывает только записи, названные IP-адресом: ручные названия не трогаются."""
    names = {x["mac-address"].upper(): x["host-name"] for x in leases() if x.get("mac-address") and x.get("host-name")}
    renamed = 0
    for i in s.scalars(select(Interface).where(Interface.mac.in_(names))).all():
        device = s.get(Device, i.device_id)
        if re.fullmatch(r"[\d.]+", device.name):
            device.name = names[i.mac][:120]
            renamed += 1
    s.commit()
    return {"leases": len(names), "renamed": renamed}
