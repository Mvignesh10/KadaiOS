"""Integration tests for KadaiOS Phase 1 backend."""

from datetime import date, timedelta
from pathlib import Path
import sqlite3
import sys
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import config, dashboard, database  # noqa: E402
from app.business_time import business_stamp, business_today  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    """Provide an isolated SQLite database per test run."""
    db_file = tmp_path / "test_kadaios.db"
    monkeypatch.setattr(config, "DATABASE_PATH", db_file)
    monkeypatch.setattr(database, "DATABASE_PATH", db_file)
    with TestClient(app, base_url="http://localhost") as test_client:
        yield test_client


def test_health_and_seeded_data(client: TestClient) -> None:
    response = client.get("/api/health")
    assert client.get("/health").json() == response.json()
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["database"] == "connected"
    assert payload["shops_count"] == 3
    assert payload["products_count"] == 45


def test_list_shops_and_products(client: TestClient) -> None:
    shops_res = client.get("/api/shops")
    assert shops_res.status_code == 200
    shops = shops_res.json()
    assert len(shops) == 3
    assert all(shop["is_demo"] is True for shop in shops)

    products_res = client.get(f"/api/shops/{shops[0]['id']}/products")
    assert products_res.status_code == 200
    shop1_products = products_res.json()
    assert len(shop1_products) >= 15
    assert any(item["is_low_stock"] for item in shop1_products)
    assert any(item["expiry_date"] is not None for item in shop1_products)


def test_create_shop_and_dashboard(client: TestClient) -> None:
    assert client.post("/api/shops", json=PROFILE).status_code == 401
    assert client.post("/api/auth/register", json=REGISTER).status_code == 201
    create_res = client.post(
        "/api/shops",
        json={
            "shop_name": "Meenakshi Supermart",
            "owner_name": "Meenakshi S",
            "business_category": "Supermarket",
            "location": "Velachery, Chennai",
            "preferred_language": "en",
            "set_active": True,
        },
    )
    assert create_res.status_code == 201
    created = create_res.json()
    assert created["shop_name"] == "Meenakshi Supermart"
    assert created["is_demo"] is False

    dash_res = client.get("/api/dashboard")
    assert dash_res.status_code == 200
    dashboard = dash_res.json()
    assert dashboard["shop"]["id"] == created["id"]
    assert dashboard["language_code"] == "en"
    assert dashboard["language_name"] == "English"
    assert dashboard["product_count"] == 0
    assert len(dashboard["recent_activity"]) >= 1


def test_preferences_language_update(client: TestClient) -> None:
    for lang, expected_name in [
        ("ta", "Tamil"),
        ("en", "English"),
        ("ml", "Malayalam"),
        ("te", "Telugu"),
        ("kn", "Kannada"),
        ("hi", "Hindi"),
    ]:
        res = client.put(
            "/api/preferences",
            json={"preferred_language": lang, "onboarding_completed": True},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["preferred_language"] == lang
        assert body["preferred_language_name"] == expected_name
        assert body["onboarding_completed"] is True

    dash_res = client.get("/api/dashboard")
    assert dash_res.status_code == 200
    assert dash_res.json()["language_code"] == "hi"
    assert dash_res.json()["language_name"] == "Hindi"


REGISTER = {"owner_name": "Fictional Owner", "mobile": "60000 00061", "password": "sample-passphrase"}
PROFILE = {
    "owner_name": "Fictional Owner", "shop_name": "Example Grocery", "business_category": "Grocery and provision store",
    "location": "Example Town", "preferred_language": "ta",
}
PREFERENCES = {
    "preferred_language": "kn", "opens_at": "07:30", "closes_at": "21:00", "neighbourhood_collaboration": True,
}


def test_registration_login_and_cookie_logout(client: TestClient) -> None:
    invalid = client.post("/api/auth/register", json={**REGISTER, "mobile": "123"})
    assert invalid.status_code == 422
    assert REGISTER["password"] not in invalid.text
    response = client.post("/api/auth/register", json=REGISTER)
    assert response.status_code == 201
    assert "session_token" not in response.json()
    assert "HttpOnly" in response.headers["set-cookie"] and "SameSite=strict" in response.headers["set-cookie"]
    assert response.headers["cache-control"] == "no-store"
    first = client.cookies["kadaios_session"]
    with database.get_db() as conn:
        row = conn.execute("SELECT mobile, password_hash FROM users").fetchone()
        assert row["mobile"] == "+916000000061"
        assert row["password_hash"].startswith("$argon2id$")
        assert REGISTER["password"] not in row["password_hash"]
        assert conn.execute("SELECT token_hash FROM sessions").fetchone()[0] != first
    assert client.post("/api/auth/register", json={**REGISTER, "mobile": "+91-6000000061"}).status_code == 409
    assert client.get("/api/auth/me").json()["user"]["owner_name"] == REGISTER["owner_name"]
    assert client.post("/api/auth/login", json={**REGISTER, "password": "wrong"}).status_code == 401
    assert client.post("/api/auth/login", json=REGISTER).status_code == 200
    assert client.cookies["kadaios_session"] != first
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {first}"}).status_code == 401
    token = client.cookies["kadaios_session"]
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_native_session_expiry_and_web_origin_guard(client: TestClient) -> None:
    forbidden = client.post("/api/auth/register", json=REGISTER, headers={
        "Origin": "https://untrusted.example", "Sec-Fetch-Site": "cross-site",
    })
    assert forbidden.status_code == 403
    assert client.post("/api/auth/register", json=REGISTER, headers={
        "Origin": "http://localhost:3999", "Sec-Fetch-Site": "same-site",
    }).status_code == 403
    browser = client.post("/api/auth/register", json=REGISTER, headers={
        "Origin": "http://localhost:3000", "X-KadaiOS-Client": "native",
    })
    assert browser.status_code == 403
    response = client.post("/api/auth/register", json=REGISTER, headers={"X-KadaiOS-Client": "native"})
    assert response.status_code == 201
    assert "set-cookie" not in response.headers
    headers = {"Authorization": f"Bearer {response.json()['session_token']}"}
    assert client.get("/api/auth/me", headers=headers).status_code == 200
    with database.get_db() as conn:
        conn.execute("UPDATE sessions SET expires_at = 1")
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_private_profile_and_preferences_are_scoped(client: TestClient) -> None:
    assert client.post("/api/auth/register", json=REGISTER).status_code == 201
    assert client.get("/api/auth/me").json()["profile"] is None
    created = client.post("/api/business/profile", json=PROFILE)
    assert created.status_code == 201
    shop_id = created.json()["id"]
    assert client.post("/api/business/profile", json=PROFILE).status_code == 409
    assert client.get("/api/auth/me").json()["preferences"] is None
    default = client.put("/api/business/preferences", json={"preferred_language": "ta"})
    assert default.json() == {
        "preferred_language": "ta", "opens_at": None, "closes_at": None, "neighbourhood_collaboration": False,
    }
    assert client.put("/api/business/preferences", json={**PREFERENCES, "opens_at": "25:00"}).status_code == 422
    assert client.put("/api/business/preferences", json=PREFERENCES).status_code == 200
    assert client.get("/api/business/preferences").json() == PREFERENCES
    assert client.put("/api/business/profile", json={**PROFILE, "shop_name": "Renamed Grocery"}).status_code == 200
    assert client.get("/api/business/profile").json()["shop_name"] == "Renamed Grocery"
    assert client.patch("/api/business/preferences", json={"preferred_language": "ml"}).status_code == 204
    assert client.get("/api/business/preferences").json() == {**PREFERENCES, "preferred_language": "ml"}
    assert client.get("/api/dashboard").json()["shop"]["id"] == shop_id
    summary = client.get("/api/dashboard/summary").json()
    assert summary["shop_name"] == "Renamed Grocery"
    assert summary["today_sales_paise"] == summary["today_expenses_paise"] == 0
    assert summary["recent_transactions"] == []
    assert summary["recent_events"] == summary["alerts"] == []
    assert summary["available_product_count"] == summary["near_expiry_count"] == summary["low_stock_count"] == 0
    assert client.get("/api/inventory").json() == client.get("/api/inventory/batches").json() == []
    private_reads = (
        f"/api/shops/{shop_id}", f"/api/dashboard?shop_id={shop_id}", f"/api/dashboard/summary?shop_id={shop_id}",
        f"/api/products?shop_id={shop_id}", f"/api/inventory?shop_id={shop_id}", f"/api/inventory/batches?shop_id={shop_id}",
    )
    with database.get_db() as conn:
        conn.execute("UPDATE preferences SET active_shop_id = ? WHERE id = 1", (shop_id,))

    with TestClient(app, base_url="http://localhost") as other:
        assert other.get("/api/business/profile").status_code == 401
        assert other.get("/api/preferences").json()["active_shop_id"] != shop_id
        assert other.put("/api/preferences", json={"active_shop_id": shop_id}).status_code == 404
        assert len(other.get("/api/shops").json()) == 3
        for path in private_reads:
            assert other.get(path).status_code == 404
        assert other.post("/api/auth/register", json={**REGISTER, "mobile": "6000000062"}).status_code == 201
        assert other.get("/api/business/profile").status_code == 404
        assert other.put("/api/business/profile", json=PROFILE).status_code == 404
        assert other.put("/api/business/preferences", json=PREFERENCES).status_code == 404
        for path in private_reads:
            assert other.get(path).status_code == 404
        assert other.get(f"/api/shops/{shop_id}/dashboard").status_code == 404
    assert client.get("/api/business/profile").json()["id"] == shop_id


def test_demo_stock_preferences_and_aliases(client: TestClient) -> None:
    shops = client.get("/api/shops").json()
    assert [(shop["shop_name"], shop["preferred_language"]) for shop in shops] == [
        ("Murugan Stores", "ta"), ("Raja Stores", "hi"), ("Lakshmi Mart", "te"),
    ]
    assert len({shop["location"] for shop in shops}) == 1
    assert "simulated" in shops[0]["location"]
    assert len(client.get("/api/products").json()) == 45
    milk_ids = set()
    for shop, packets in zip(shops, (3, 30, 18)):
        scope = {"shop_id": shop["id"]}
        inventory = client.get("/api/inventory", params=scope).json()
        assert {item["name"] for item in inventory} == {
            "Milk", "Rice", "Sugar", "Bread", "Biscuits", "Eggs", "Cooking oil", "Salt",
            "Toor dal", "Tea powder", "Onion", "Potato", "Tomato", "Wheat flour", "Soap",
        }
        milk = next(item for item in inventory if item["name"] == "Milk")
        milk_ids.add(milk["product_id"])
        assert milk["quantity_milli"] == packets * 1000
        assert milk["available_quantity_milli"] == packets * 1000
        assert milk["unit"] == "pack" and milk["selling_price_paise"] == 2800
        assert milk["is_low_stock"] is (packets == 3)
        assert milk["is_near_expiry"]
        batches = client.get("/api/inventory/batches", params=scope).json()
        assert {batch["shop_id"] for batch in batches} == {shop["id"]}
        assert any(batch["expiry_date"] is None for batch in batches)
        assert client.get("/api/inventory/batches", params={**scope, "product_id": milk["product_id"]}).json() == [
            batch for batch in batches if batch["product_id"] == milk["product_id"]
        ]
        for item in inventory:
            assert item["quantity_milli"] == sum(
                batch["quantity_milli"] for batch in batches if batch["product_id"] == item["product_id"]
            )
        summary = client.get("/api/dashboard/summary", params=scope).json()
        assert summary["language_code"] == shop["preferred_language"]
        assert summary["product_count"] == 15
        assert summary["low_stock_count"] == sum(item["is_low_stock"] for item in inventory) > 0
        assert summary["near_expiry_count"] == sum(item["is_near_expiry"] for item in inventory) >= 3
        assert {entry["kind"] for entry in summary["recent_transactions"]} == {"sale", "expense"}
        assert all("Simulated" in entry["title"] for entry in summary["recent_transactions"])
    assert len(milk_ids) == 1
    with database.get_db() as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        aliases = conn.execute("SELECT language, alias FROM product_aliases WHERE product_id = ?", (milk_ids.pop(),))
        aliases = {(row["language"], row["alias"]) for row in aliases}
        assert {lang for lang, _ in aliases} == {"ta", "en", "ml", "te", "kn", "hi"}
        assert {("ta", "பால்"), ("ta", "Paal")} <= aliases
        assert not conn.execute(
            """SELECT b.id FROM inventory_batches b JOIN stock_movements m ON m.batch_id = b.id
               GROUP BY b.id HAVING SUM(m.quantity_delta_milli) <> b.quantity_milli"""
        ).fetchall()
    assert client.put("/api/preferences", json={"active_shop_id": shops[1]["id"], "preferred_language": "kn"}).json()[
        "preferred_language"
    ] == "kn"
    assert client.get("/api/dashboard/summary").json()["language_code"] == "kn"
    assert client.get("/api/dashboard/summary", params={"shop_id": shops[0]["id"]}).json()["language_code"] == "ta"


def test_inventory_constraints_and_expired_quantity(client: TestClient) -> None:
    first, second, _ = client.get("/api/shops").json()
    shop = first["id"]
    scope = {"shop_id": shop}
    milk = next(item for item in client.get("/api/inventory", params=scope).json() if item["name"] == "Milk")
    product = milk["product_id"]
    today = business_today()
    with database.get_db() as conn:
        batch_id = conn.execute(
            """INSERT INTO inventory_batches (shop_id,product_id,quantity_milli,purchase_date,expiry_date)
               VALUES (?,?,?,?,?)""",
            (shop, product, 1500, (today - timedelta(days=2)).isoformat(), (today - timedelta(days=1)).isoformat()),
        ).lastrowid
        invalid_writes = (
            ("UPDATE inventory_batches SET quantity_milli = -1 WHERE id = ?", (batch_id,)),
            ("UPDATE inventory_batches SET expiry_date = '2026-02-30' WHERE id = ?", (batch_id,)),
            ("UPDATE shop_inventory SET selling_price_paise = 1.5 WHERE shop_id = ?", (shop,)),
            ("UPDATE shop_inventory SET purchase_price_paise = -1 WHERE shop_id = ?", (shop,)),
            ("""INSERT INTO shop_inventory
                (shop_id, product_id, purchase_price_paise, selling_price_paise, low_stock_threshold_milli, updated_at)
                VALUES (?,?,?,?,?,?)""", (shop, product, 1, 1, 0, business_stamp(today))),
            ("""INSERT INTO shop_inventory
                (shop_id, product_id, purchase_price_paise, selling_price_paise, low_stock_threshold_milli, updated_at)
                VALUES (?,?,?,?,?,?)""", (shop, 9999, 1, 1, 0, business_stamp(today))),
            ("""INSERT INTO stock_movements (shop_id,product_id,batch_id,occurred_at,kind,quantity_delta_milli)
                VALUES (?,?,?,?,'purchase',1000)""", (second["id"], product, batch_id, business_stamp(today))),
        )
        for query, arguments in invalid_writes:
            with pytest.raises(sqlite3.IntegrityError):
                conn.execute(query, arguments)
        assert not conn.execute("PRAGMA foreign_key_check").fetchall()
    updated = next(item for item in client.get("/api/inventory", params=scope).json() if item["name"] == "Milk")
    assert updated["quantity_milli"] == 4500
    assert updated["available_quantity_milli"] == 3000
    batches = client.get("/api/inventory/batches", params={**scope, "product_id": product}).json()
    assert next(batch for batch in batches if batch["id"] == batch_id)["is_expired"]
    assert client.get("/api/inventory/batches", params={"product_id": -1}).status_code == 422


def test_dashboard_uses_kolkata_midnight_and_exact_paise(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    day = date(2032, 1, 2)
    monkeypatch.setattr(dashboard, "business_today", lambda: day)
    assert business_stamp(day) == "2032-01-01T18:30:00Z"
    shop, other, _ = client.get("/api/shops").json()
    rice = next(item for item in client.get("/api/inventory", params={"shop_id": shop["id"]}).json() if item["name"] == "Rice")
    with database.get_db() as conn:
        for owner, timestamp in (
            (shop["id"], "2032-01-01T18:29:59Z"), (shop["id"], "2032-01-01T18:30:00Z"),
            (shop["id"], "2032-01-02T18:29:59Z"), (shop["id"], "2032-01-02T18:30:00Z"),
            (other["id"], "2032-01-01T18:30:00Z"),
        ):
            sale = conn.execute("INSERT INTO sales (shop_id,occurred_at,description) VALUES (?,?,'Test sale')",
                                (owner, timestamp)).lastrowid
            conn.execute("""INSERT INTO sale_items (sale_id,shop_id,product_id,quantity_milli,unit_price_paise)
                            VALUES (?,?,?,1125,2100)""", (sale, owner, rice["product_id"]))
            conn.execute("""INSERT INTO expenses (shop_id,occurred_at,amount_paise,category,description)
                            VALUES (?,?,23,'Test','Test expense')""", (owner, timestamp))
    summary = client.get("/api/dashboard/summary", params={"shop_id": shop["id"]}).json()
    assert summary["business_date"] == day.isoformat()
    assert summary["today_sales_paise"] == 2 * 2363
    assert summary["today_expenses_paise"] == 46
    assert summary["today_sales"] == 47.26
    assert {entry["amount_paise"] for entry in summary["recent_transactions"]} == {2363, 23}


def test_dashboard_distinguishes_expired_available_and_out_of_stock(client: TestClient) -> None:
    first, second, _ = client.get("/api/shops").json()
    today = business_today()
    scope = {"shop_id": first["id"]}
    with database.get_db() as conn:
        conn.execute(
            """UPDATE inventory_batches SET expiry_date = ? WHERE shop_id = ?
               AND product_id = (SELECT id FROM catalog_products WHERE name = 'Milk')""",
            ((today - timedelta(days=1)).isoformat(), first["id"]),
        )
    summary = client.get("/api/dashboard/summary", params=scope).json()
    assert summary["available_product_count"] == 14
    milk = {alert["kind"]: alert for alert in summary["alerts"] if alert["product"]["name"] == "Milk"}
    assert milk.keys() == {"out_of_stock", "expired"}
    assert milk["out_of_stock"]["quantity_milli"] == 0
    assert milk["expired"]["quantity_milli"] == 3000
    assert milk["expired"]["product"]["localized_names"]["ta"] == "பால்"
    assert "Paal" not in milk["expired"]["product"]["localized_names"].values()
    bread = [alert for alert in summary["alerts"] if alert["product"]["name"] == "Bread"]
    assert {alert["kind"] for alert in bread} == {"low_stock", "near_expiry"}
    assert next(alert for alert in bread if alert["kind"] == "near_expiry")["days_until_expiry"] == 2
    assert next(alert for alert in bread if alert["kind"] == "low_stock")["quantity_milli"] == 3000
    other = client.get("/api/dashboard/summary", params={"shop_id": second["id"]}).json()
    assert other["available_product_count"] == 15
    assert {a["kind"] for a in other["alerts"] if a["product"]["name"] == "Milk"} == {"near_expiry"}


def test_dashboard_recent_events_include_shop_scoped_stock_movements(client: TestClient) -> None:
    first, second, _ = client.get("/api/shops").json()
    with database.get_db() as conn:
        for shop, delta, timestamp in (
            (first, 1250, "2032-01-01T19:30:00Z"), (first, -500, "2032-01-01T19:35:00Z"),
            (second, 5000, "2032-01-01T19:40:00Z"),
        ):
            row = conn.execute(
                """SELECT b.id, b.product_id FROM inventory_batches b JOIN catalog_products p ON p.id = b.product_id
                   WHERE b.shop_id = ? AND p.name = 'Rice'""", (shop["id"],),
            ).fetchone()
            conn.execute("UPDATE inventory_batches SET quantity_milli = quantity_milli + ? WHERE id = ?", (delta, row["id"]))
            conn.execute(
                """INSERT INTO stock_movements (shop_id,product_id,batch_id,occurred_at,kind,quantity_delta_milli)
                   VALUES (?,?,?,?,'adjustment',?)""", (shop["id"], row["product_id"], row["id"], timestamp, delta),
            )
    summary = client.get("/api/dashboard/summary", params={"shop_id": first["id"]}).json()
    entries = summary["recent_events"]
    assert {entry["kind"] for entry in entries} == {"sale", "expense", "stock_in", "stock_out"}
    assert [entry["occurred_at"] for entry in entries] == sorted((entry["occurred_at"] for entry in entries), reverse=True)
    assert [(entry["kind"], entry["quantity_milli"]) for entry in entries[:2]] == [("stock_out", 500), ("stock_in", 1250)]
    assert entries[0]["movement"] == "adjustment"
    assert entries[0]["product"]["localized_names"]["hi"] == "चावल"
    other = client.get("/api/dashboard/summary", params={"shop_id": second["id"]}).json()
    assert other["recent_events"][0]["quantity_milli"] == 5000
    assert other["recent_events"][0]["occurred_at"] == "2032-01-01T19:40:00Z"


def test_legacy_migration_and_repeated_startup(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "legacy.db"
    monkeypatch.setattr(database, "DATABASE_PATH", path)
    today = business_today().isoformat()
    with database.get_db() as conn:
        conn.executescript(database.SCHEMA_SQL)
        conn.execute(
            """INSERT INTO shops (id,shop_name,owner_name,business_category,location,is_demo)
               VALUES (11,'Sri Murugan Kirana Store','Demo owner','Grocery','Legacy town',1),
                      (14,'Private shop','Private owner','Grocery','Example town',0)"""
        )
        conn.execute("INSERT INTO users (id,owner_name,mobile,password_hash) VALUES (19,'Private owner','+916000000019','saved-hash')")
        conn.execute("INSERT INTO business_profiles (user_id,shop_id) VALUES (19,14)")
        conn.execute("INSERT INTO business_preferences (shop_id,preferred_language) VALUES (14,'ml')")
        conn.execute("INSERT INTO preferences (id,active_shop_id,preferred_language,onboarding_completed) VALUES (1,11,'kn',1)")
        conn.execute(
            """INSERT INTO products (id,shop_id,name,category,unit,quantity,purchase_price,selling_price,stock_threshold)
               VALUES (32,11,'Legacy demo rice','Grains','kg',1.2345,12.345,15.678,1),
                      (38,14,'Legacy private rice','Grains','kg',2.3,12,15,1)"""
        )
        conn.execute("INSERT INTO daily_metrics (shop_id,metric_date,today_sales,today_expenses) VALUES (14,?,12.345,6.789)", (today,))
    with TestClient(app, base_url="http://localhost") as guest:
        stock = guest.get("/api/inventory", params={"shop_id": 11}).json()
        original = next(item for item in stock if item["product_id"] == 32)
        assert original["quantity_milli"] == 1235
        assert original["purchase_price_paise"] == 1235 and original["selling_price_paise"] == 1568
        assert guest.get("/api/shops/11").json()["shop_name"] == "Murugan Stores"
        assert guest.get("/api/preferences").json()["preferred_language"] == "kn"
        assert guest.get("/api/inventory", params={"shop_id": 14}).status_code == 404
        with database.get_db() as conn:
            conn.execute("UPDATE inventory_batches SET quantity_milli = 2000 WHERE shop_id = 11 AND product_id = 32")
            assert [tuple(row) for row in conn.execute("SELECT * FROM legacy_daily_totals")] == [(14, today, 1235, 679)]
            assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 2
    with TestClient(app, base_url="http://localhost") as guest:
        stock = guest.get("/api/inventory", params={"shop_id": 11}).json()
        assert next(item for item in stock if item["product_id"] == 32)["quantity_milli"] == 2000
        with database.get_db() as conn:
            assert conn.execute("SELECT COUNT(*) FROM shops WHERE is_demo = 1").fetchone()[0] == 3
            assert conn.execute("SELECT COUNT(*) FROM shop_inventory").fetchone()[0] == 47
            assert conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0] == 6
            assert conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0] == 6
            assert conn.execute("SELECT preferred_language FROM business_preferences WHERE shop_id = 14").fetchone()[0] == "ml"
            assert conn.execute("SELECT password_hash FROM users WHERE id = 19").fetchone()[0] == "saved-hash"
