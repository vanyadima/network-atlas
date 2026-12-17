"""Роли, изображения, журнал: python tests/admin.py"""
exec(open("tests/smoke.py").read())
with TestClient(app) as c:
    def auth(login, password):
        return {"Authorization": "Bearer " + c.post("/api/login", json={"login": login, "password": password}).json()["token"]}
    boss = auth("admin", "pw")
    assert c.post("/api/users", headers=boss, json={"login": "v", "role": "viewer", "password": "12345678"}).status_code == 201
    viewer = auth("v", "12345678")
    assert c.post("/api/services", headers=viewer, json={"name": "a"}).status_code == 403
    assert c.get("/api/users", headers=viewer).status_code == 403
    r = c.post("/api/images?name=a.png", headers=boss, content=b"\x89PNG\r\n123")
    assert r.status_code == 201, r.text
    assert c.get("/api/images/" + r.json()["id"]).headers["content-type"] == "image/png"
    assert c.post("/api/images?name=a.svg", headers=boss, content=b"<svg/>").status_code == 422
    assert c.post("/api/password", headers=viewer, json={"old": "12345678", "new": "abcdefgh"}).status_code == 200
    assert c.get("/api/devices", headers=viewer).status_code == 401
    assert c.get("/api/audit", headers=boss).json()
    print("ADMIN OK")
