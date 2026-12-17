"""Зависимости: python tests/dependencies.py"""
exec(open("tests/smoke.py").read())
with TestClient(app) as c:
    c.headers["Authorization"] = "Bearer " + c.post("/api/login", json={"login": "admin", "password": "pw"}).json()["token"]
    c.post("/api/services", json={"name": "web"})
    c.post("/api/devices", json={"name": "db", "type_id": 2})
    ref = next(o["ref"] for o in c.get("/api/objects").json() if o["name"] == "db")
    body = {"source": "service:1", "target": ref, "kind": "использует"}
    assert c.post("/api/dependencies", json=body).status_code == 201
    assert c.post("/api/dependencies", json={**body, "target": "service:1"}).status_code == 422
    assert c.get("/api/dependencies").json()[0]["target"] == ref
    assert c.delete("/api/services/1").status_code == 204
    assert c.get("/api/dependencies").json() == []
    print("DEPENDENCIES OK")
