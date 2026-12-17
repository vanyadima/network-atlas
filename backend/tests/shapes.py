"""Области, карта программ, имена из MikroTik: python tests/shapes.py"""
exec(open("tests/smoke.py").read())
from app import mikrotik
mikrotik.leases = lambda: [{"mac-address": "AA:00:00:00:00:09", "host-name": "pc-ivan"}]
with TestClient(app) as c:
    c.headers["Authorization"] = "Bearer " + c.post("/api/login", json={"login": "admin", "password": "pw"}).json()["token"]
    shape = {"kind": "area", "color": "#ff0000", "x": 0, "y": 0, "w": 100, "h": 80}
    assert c.post("/api/maps/1/shapes", json=shape).status_code == 201
    assert c.get("/api/maps/1").json()["shapes"][0]["w"] == 100
    assert c.put("/api/software-map/software:1", json={"x": 1, "y": 2}).status_code == 204
    c.post("/api/devices", json={"name": "10.0.0.9", "type_id": 1, "interfaces": [{"mac": "AA:00:00:00:00:09"}]})
    assert c.post("/api/mikrotik/hostnames").json()["renamed"] == 1
    print("SHAPES OK")
