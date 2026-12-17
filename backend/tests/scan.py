"""Логика сканирования с подменённым arping: python tests/scan.py"""
exec(open("tests/smoke.py").read())
from app import scanner

macs = {"10.1.0.1": "AA:00:00:00:00:01"}
scanner.probe = lambda ip: macs.get(ip)
with TestClient(app) as c:
    c.headers["Authorization"] = "Bearer " + c.post("/api/login", json={"login": "admin", "password": "pw"}).json()["token"]
    assert c.post("/api/subnets", json={"name": "t", "cidr": "10.1.0.5/29"}).status_code == 201

    def scan():
        c.post("/api/scans", json={"subnet_ids": [1]})
        with scanner.Session() as s:
            job = s.scalar(scanner.select(scanner.ScanJob.id).where(scanner.ScanJob.status == "queued"))
        scanner.run(job)
        return c.get("/api/results").json()

    assert scan()[0]["outcome"] == "new"
    total = len(c.get("/api/devices").json())
    scan()
    assert len(c.get("/api/devices").json()) == total
    macs["10.1.0.1"] = "AA:00:00:00:00:02"
    conflict = scan()[0]
    assert conflict["outcome"] == "conflict"
    r = c.post(f"/api/results/{conflict['id']}/resolve", json={"action": "assign", "device_id": conflict["device_id"]})
    assert r.status_code == 204, r.text
    assert c.get("/api/subnets").json()[0]["devices"] == 1
    print("SCAN OK")
