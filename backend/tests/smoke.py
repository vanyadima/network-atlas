"""Дымовой тест на SQLite: python tests/smoke.py (из каталога backend, нужен httpx)."""
import os, subprocess, sys, tempfile
os.environ.update(DATABASE_URL=f"sqlite:///{tempfile.mkdtemp()}/t.db", SECRET_KEY="x" * 40, ADMIN_PASSWORD="pw")
sys.path.insert(0, ".")
subprocess.run(["alembic", "upgrade", "head"], check=True)
from fastapi.testclient import TestClient
from app.main import app

with TestClient(app) as c:
    assert c.get("/api/devices").status_code == 401
    t = c.post("/api/login", json={"login": "admin", "password": "pw"}).json()["token"]
    c.headers["Authorization"] = f"Bearer {t}"
    body = {"name": "srv", "type_id": 2, "interfaces": [{"ip": "10.0.0.1", "mac": "aa-bb-cc-dd-ee-ff"}]}
    r = c.post("/api/devices", json=body)
    assert r.status_code == 201, r.text
    url = f"/api/devices/{r.json()['id']}"
    assert c.put(url, json=body).status_code == 200
    assert c.post("/api/devices", json=body).status_code == 409
    assert c.delete("/api/types/2").status_code == 409
    n = c.post("/api/maps/1/nodes", json={"device_id": 1, "x": 0, "y": 0})
    assert n.status_code == 201, n.text
    c.post("/api/devices", json={"name": "sw", "type_id": 5})
    c.post("/api/maps/1/nodes", json={"device_id": 2, "x": 9, "y": 9})
    a, b = [x["id"] for x in c.get("/api/maps/1").json()["nodes"]]
    assert c.post("/api/maps/1/edges", json={"source": b, "target": a}).status_code == 201
    assert c.post("/api/maps/1/edges", json={"source": a, "target": b}).status_code == 409
    assert c.delete(f"/api/nodes/{a}").status_code == 204
    assert c.get("/api/maps/1").json()["edges"] == []
    assert c.delete(url).status_code == 204
    print("OK")
