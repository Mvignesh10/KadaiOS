"""Verify the Railway demo profile without using the development database."""

import pytest
from fastapi.testclient import TestClient

from test_api import REGISTER, client, database

from app.main import create_app


@pytest.fixture
def public_client(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "railway-demo.db")
    with TestClient(create_app(public_demo=True), base_url="http://web.up.railway.app") as test_client:
        yield test_client


def test_demo_has_only_seeded_shops_and_hides_account_and_development_routes(public_client):
    health = public_client.get("/health")
    assert health.json()["public_demo"] is True
    assert health.headers["cache-control"] == "no-store"
    assert len(public_client.get("/api/shops").json()) == 3
    assert all(shop["is_demo"] for shop in public_client.get("/api/shops").json())
    with database.get_db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    for path in ("/docs", "/redoc", "/openapi.json", "/api/auth/me", "/api/business/profile"):
        assert public_client.get(path).status_code == 404
    assert public_client.post("/api/auth/register", json=REGISTER).status_code == 404
    before = public_client.get("/api/preferences").json()
    assert public_client.put("/api/preferences", json={"preferred_language": "hi"}).status_code == 404
    assert public_client.get("/api/preferences").json() == before


def test_public_demo_sessions_are_scoped_and_credit_receipts_omit_customer_names(public_client):
    shop, other, _ = public_client.get("/api/shops").json()
    browser = {"Origin": "https://web.up.railway.app", "Sec-Fetch-Site": "same-origin"}
    issue = public_client.post("/api/demo/session", headers=browser, json={"shop_id": shop["id"]})
    assert issue.status_code == 200
    headers = {**browser, "X-KadaiOS-Demo-Session": issue.json()["token"]}
    scope = {"shop_id": shop["id"]}
    assert public_client.post(
        "/api/demo/session", headers={"Origin": "https://other.example", "Sec-Fetch-Site": "cross-site"},
        json=scope,
    ).status_code == 403
    assert public_client.get("/api/intelligence/stockout", headers=headers, params={"shop_id": other["id"]}).status_code == 401
    assert public_client.get("/api/intelligence/stockout", params=scope).status_code == 401
    forecast = public_client.get("/api/intelligence/stockout", headers=headers, params=scope).json()
    milk = next(product["product_id"] for product in forecast["products"] if product["name"] == "Milk")
    bill = {"customer_name": "Sample customer", "payment_method": "credit",
            "items": [{"product_id": milk, "quantity_milli": 1000}]}
    quote = public_client.post("/api/sales/preview", params=scope, headers=headers, json=bill)
    assert quote.status_code == 200 and quote.json()["customer_name"] is None
    payload = {**bill, "quote": quote.json()["quote"], "operation_id": "public-demo-bill-001"}
    confirmed = public_client.post("/api/sales/confirm", params=scope, headers=headers, json=payload)
    assert confirmed.status_code == 201
    assert confirmed.json()["customer_name"] is None
    assert public_client.get(f"/api/sales/{confirmed.json()['id']}", params=scope).json()["customer_name"] is None
    assert public_client.post("/api/sales/confirm", params=scope, headers=headers, json=payload).json() == confirmed.json()


def test_public_demo_refuses_to_start_with_an_account_database(client):
    assert client.get("/docs").status_code == 200
    assert client.get("/health").json()["public_demo"] is False
    assert client.post("/api/auth/register", json=REGISTER).status_code == 201
    with pytest.raises(RuntimeError, match="requires a demo-only SQLite volume"):
        with TestClient(create_app(public_demo=True)):
            pytest.fail("The public demo accepted a private database")
    with database.get_db() as conn:
        assert conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 1
