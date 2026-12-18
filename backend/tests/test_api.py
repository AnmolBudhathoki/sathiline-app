import os
os.environ["DATABASE_URL"] = "sqlite:///./test_sathiline.db"

from fastapi.testclient import TestClient
from app.main import app
from app.database.base import Base
from app.database.session import engine

Base.metadata.drop_all(bind=engine)
Base.metadata.create_all(bind=engine)
client = TestClient(app)


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_register_login_and_wrong_password():
    reg = client.post("/api/auth/register", json={
        "email": "alice@example.com",
        "password": "StrongPassword123",
        "display_name": "Alice Rai",
    })
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    bad = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "WrongPassword",
    })
    assert bad.status_code == 401

    good = client.post("/api/auth/login", json={
        "email": "alice@example.com",
        "password": "StrongPassword123",
    })
    assert good.status_code == 200

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"


def test_promo_code_validation():
    res = client.post("/api/subscriptions/apply-promo", json={"code": "SATHI50"})
    assert res.status_code == 200
    assert res.json()["total_npr"] == 149

    bad = client.post("/api/subscriptions/apply-promo", json={"code": "FAKECODE"})
    assert bad.status_code == 404
