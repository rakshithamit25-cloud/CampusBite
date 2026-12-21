import os
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.database import Base, get_db
from app.main import app
from app.seed import seed_catalog


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSession()
    seed_catalog(db)
    db.close()

    def override():
        session = TestingSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def session(client, name, hostel="Test Hostel"):
    res = client.post("/api/session", json={"name": name, "hostel": hostel})
    assert res.status_code == 200
    return res.json()


def test_create_and_join_group(client):
    host = session(client, "Asha")
    guest = session(client, "Bala")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "Floor 3", "budget_inr": 150, "preference": "veg"},
    )
    assert created.status_code == 200
    code = created.json()["room_code"]
    assert len(code) == 6
    joined = client.post(
        f"/api/groups/join?student_id={guest['id']}",
        json={"room_code": code, "budget_inr": 120, "preference": "any"},
    )
    assert joined.status_code == 200
    assert joined.json()["member_count"] == 2


def test_duplicate_join_is_idempotent(client):
    host = session(client, "Asha")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "Floor 3", "budget_inr": 150},
    )
    code = created.json()["room_code"]
    again = client.post(
        f"/api/groups/join?student_id={host['id']}",
        json={"room_code": code, "budget_inr": 150},
    )
    assert again.json()["member_count"] == 1


def test_cart_rejects_over_budget(client):
    host = session(client, "Asha")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "Solo", "budget_inr": 80, "preference": "any"},
    )
    code = created.json()["room_code"]
    client.post(
        f"/api/groups/{code}/restaurant/r_biryani_bowl?student_id={host['id']}",
    )
    res = client.post(
        f"/api/groups/{code}/cart?student_id={host['id']}",
        json={"menu_item_id": "bb_chicken_biryani", "quantity": 2},
    )
    assert res.status_code == 409


def test_veg_filter_on_cart(client):
    host = session(client, "Asha")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "Veg", "budget_inr": 400, "preference": "veg"},
    )
    code = created.json()["room_code"]
    client.post(f"/api/groups/{code}/restaurant/r_biryani_bowl?student_id={host['id']}")
    res = client.post(
        f"/api/groups/{code}/cart?student_id={host['id']}",
        json={"menu_item_id": "bb_chicken_biryani", "quantity": 1},
    )
    assert res.status_code == 409


def test_place_requires_confirmations(client):
    host = session(client, "Asha")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "Floor 3", "budget_inr": 250, "preference": "veg"},
    )
    code = created.json()["room_code"]
    opt = client.post(f"/api/groups/{code}/optimize?student_id={host['id']}&apply=true")
    assert opt.status_code == 200
    placed = client.post(f"/api/groups/{code}/place?student_id={host['id']}", json={"confirm": True})
    assert placed.status_code == 409
    client.patch(f"/api/groups/{code}/me?student_id={host['id']}", json={"confirmed": True})
    placed = client.post(f"/api/groups/{code}/place?student_id={host['id']}", json={"confirm": True})
    assert placed.status_code == 200
    body = placed.json()
    assert body["simulated"] is True
    assert body["ok"] is True
    assert "SIMULATED" in body["warning"]


def test_optimizer_apply_respects_budgets(client):
    host = session(client, "Asha")
    guest = session(client, "Bala")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "AI table", "budget_inr": 100, "preference": "veg"},
    )
    code = created.json()["room_code"]
    client.post(
        f"/api/groups/join?student_id={guest['id']}",
        json={"room_code": code, "budget_inr": 100, "preference": "veg"},
    )
    opt = client.post(f"/api/groups/{code}/optimize?student_id={host['id']}&apply=true")
    assert opt.status_code == 200
    quote = opt.json()["quote"]
    for bill in quote["bills"]:
        assert bill["contribution_paise"] <= bill["budget_paise"]


def test_assistant_five_friends(client):
    res = client.post("/api/assistant", json={"message": "We are 5 friends. Our budget is ₹100 each. Suggest dinner."})
    assert res.status_code == 200
    body = res.json()
    assert body["intent"]["people"] == 5
    assert body["intent"]["budget_inr"] == 100
    assert body["plan"] is not None
    assert "budget" in body["reply"].lower() or "₹" in body["reply"]


def test_coupons_simulated_mode(client):
    host = session(client, "Asha")
    created = client.post(
        f"/api/groups?student_id={host['id']}",
        json={"hostel_name": "Maple PG", "group_name": "Coupon room", "budget_inr": 250, "preference": "veg"},
    )
    code = created.json()["room_code"]
    res = client.get(f"/api/groups/{code}/coupons?student_id={host['id']}")
    assert res.status_code == 200
    body = res.json()
    assert body["simulated"] is True
    assert body["mcp_tool"] == "fetch_food_coupons"
    assert len(body["coupons"]) >= 1
