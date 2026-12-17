"""Каталог ПО: python tests/software.py"""
exec(open("tests/smoke.py").read())
with TestClient(app) as c:
    c.headers["Authorization"] = "Bearer " + c.post("/api/login", json={"login": "admin", "password": "pw"}).json()["token"]
    assert c.post("/api/software", json={"name": "PostgreSQL", "category_id": 2}).status_code == 201
    assert c.post("/api/software", json={"name": "x", "category_id": 2, "website": "javascript:1"}).status_code == 422
    d = c.post("/api/devices", json={"name": "db", "type_id": 2}).json()["id"]
    assert c.post(f"/api/devices/{d}/software/1").status_code == 204
    assert c.get("/api/software").json()[0]["devices"] == 1
    assert c.delete("/api/categories/2").status_code == 409
    assert c.delete(f"/api/devices/{d}/software/1").status_code == 204
    print("SOFTWARE OK")
