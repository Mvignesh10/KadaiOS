"""Integration coverage for Phase 2 on isolated, migrated SQLite databases."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient

from test_api import PROFILE, REGISTER, app, business_today, client, database


@pytest.fixture()
def demo(client):
    shop, other, _ = client.get("/api/shops").json()
    shop_id = shop["id"]
    token = client.post("/api/demo/session", json={"shop_id": shop_id}).json()["token"]
    return shop_id, other["id"], {"X-KadaiOS-Demo-Session": token}


def operation(client, demo, path, payload, method="POST"):
    shop, _, headers = demo
    return client.request(method, f"/api/{path}", params={"shop_id": shop}, json=payload, headers=headers)


def read(client, demo, path, **params):
    return client.get(f"/api/{path}", params={"shop_id": demo[0], **params})


def create_payload(**fields):
    return {
        "name": "Test rice", "category": "grocery", "unit": "kg", "purchase_price_paise": 2850,
        "selling_price_paise": 3001, "opening_stock_milli": 2250, "low_stock_threshold_milli": 1000,
        "operation_id": "create-test-0001", **fields,
    }


def created(client, demo, **fields):
    response = operation(client, demo, "products", create_payload(**fields))
    assert response.status_code == 201, response.text
    return response.json()["product_id"]


def draft(payment, *items, customer=None):
    return {"payment_method": payment, "customer_name": customer,
            "items": [{"product_id": product, "quantity_milli": qty} for product, qty in items]}


def quote(client, demo, bill):
    response = operation(client, demo, "sales/preview", bill)
    assert response.status_code == 200, response.text
    return response.json()


def details(client, demo, product):
    return read(client, demo, f"products/{product}").json()


def test_products_validation_search_edits_and_archive(client, demo):
    product = created(client, demo, barcode="1234567")
    opening = details(client, demo, product)
    assert opening["product"]["quantity_milli"] == 2250
    assert opening["movements"][0]["kind"] == "opening"
    assert opening["batches"][0]["purchase_price_paise"] == 2850
    assert read(client, demo, "inventory/search", q="1234567").json()[0]["product_id"] == product
    assert read(client, demo, "inventory/search", q="பால்", category="dairy").json()[0]["name"] == "Milk"
    assert operation(client, demo, "products", create_payload(barcode="1234567")).json()["product_id"] == product
    assert operation(client, demo, "products", create_payload(name=" Test  rice ", operation_id="duplicate-name-1")).json()["detail"] == "AMBIGUOUS_PRODUCT"
    assert operation(client, demo, "products", create_payload(selling_price_paise=-1)).json()["detail"] == "INVALID_PRICE"
    invalid_unit = create_payload(name="Test box", unit="box", operation_id="fraction-box-001")
    assert operation(client, demo, "products", invalid_unit).json()["detail"] == "INVALID_QUANTITY"
    edit = {key: val for key, val in create_payload(name="New rice", selling_price_paise=5000).items()
            if key not in {"unit", "opening_stock_milli", "operation_id"}}
    edit["operation_id"] = "edit-test-000001"
    assert operation(client, demo, f"products/{product}", edit, "PUT").status_code == 200
    edited = details(client, demo, product)["product"]
    assert (edited["name"], edited["quantity_milli"], edited["selling_price_paise"], edited["barcode"]) == ("New rice", 2250, 5000, None)
    archive = {"operation_id": "archive-test-001"}
    assert operation(client, demo, f"products/{product}/archive", archive).json()["detail"] == "ARCHIVE_HAS_STOCK"
    recount = {"operation_id": "recount-test-001", "mode": "set", "reason": "recount", "product_id": product, "quantity_milli": 0}
    assert operation(client, demo, "inventory/adjust", recount).json()["updated_quantity_milli"] == 0
    assert operation(client, demo, f"products/{product}/archive", archive).status_code == 200
    assert details(client, demo, product)["product"]["archived_at"]
    assert not read(client, demo, "inventory/search", q="New rice").json()
    invalid = operation(client, demo, "sales/preview", draft("cash", (product, 1000)))
    assert invalid.json()["detail"] == "PRODUCT_ARCHIVED"


def test_batches_adjustment_and_fefo_fifo(client, demo):
    shop = demo[0]
    product = created(client, demo, opening_stock_milli=0)
    day = business_today()

    def receive(operation_id, purchase, expiry=None, qty=1000):
        body = {"product_id": product, "quantity_milli": qty, "operation_id": operation_id,
                "purchase_date": purchase.isoformat(), "expiry_date": expiry.isoformat() if expiry else None}
        response = operation(client, demo, "inventory/add", body)
        assert response.status_code == 200, response.text
        assert operation(client, demo, "inventory/add", body).json() == response.json()
        return response.json()["batch_id"]

    fresh = receive("later-expiry-000", day, day + timedelta(days=3))
    expired = receive("expired-batch-00", day - timedelta(days=3), day - timedelta(days=2))
    early = receive("early-expiry-000", day, day + timedelta(days=1), 500)
    newer = receive("newer-fifo-00000", day)
    older = receive("older-fifo-00000", day - timedelta(days=1))
    item = details(client, demo, product)["product"]
    assert (item["quantity_milli"], item["available_quantity_milli"], item["expired_quantity_milli"]) == (4500, 3500, 1000)
    assert item["is_near_expiry"]
    assert operation(client, demo, "sales/preview", draft("cash", (product, 4000))).json()["detail"] == "EXPIRED_STOCK"
    assert operation(client, demo, "sales/preview", draft("cash", (product, 5000))).json()["detail"] == "INSUFFICIENT_STOCK"
    bill = draft("upi", (product, 2000))
    preview = quote(client, demo, bill)
    receipt = operation(client, demo, "sales/confirm", {**bill, "quote": preview["quote"], "operation_id": "take-fefo-fifo"}).json()
    with database.get_db() as conn:
        consumed = conn.execute(
            "SELECT batch_id, quantity_delta_milli FROM stock_movements WHERE shop_id=? AND sale_id=? ORDER BY id",
            (shop, receipt["id"]),
        ).fetchall()
    assert [tuple(row) for row in consumed] == [(early, -500), (fresh, -1000), (older, -500)]
    assert {row["id"]: row["quantity_milli"] for row in details(client, demo, product)["batches"]} == {
        fresh: 0, expired: 1000, early: 0, newer: 1000, older: 500,
    }
    adjustment = {"operation_id": "expired-removal-01", "mode": "remove", "reason": "expired",
                  "product_id": product, "quantity_milli": 1000}
    result = operation(client, demo, "inventory/adjust", adjustment).json()
    assert result["previous_quantity_milli"] == 2500 and result["updated_quantity_milli"] == 1500
    assert operation(client, demo, "inventory/adjust", {**adjustment, "operation_id": "expired-removal-02"}).json()["detail"] == "INSUFFICIENT_STOCK"
    assert details(client, demo, product)["movements"][0]["reason"] == "expired"


def test_murugan_cash_bill_dashboard_and_restart(client, demo):
    assert client.get("/api/shops").json()[0]["shop_name"] == "Murugan Stores"
    milk, bread = (
        read(client, demo, "inventory/search", q=name).json()[0]["product_id"] for name in ("Milk", "Bread")
    )
    # Set quantities on this temporary database only.
    for product, price, count in ((milk, 3000, 3000), (bread, 4000, 8000)):
        with database.get_db() as conn:
            conn.execute("UPDATE shop_inventory SET selling_price_paise=? WHERE shop_id=? AND product_id=?", (price, demo[0], product))
            conn.execute("UPDATE inventory_batches SET quantity_milli=0 WHERE shop_id=? AND product_id=?", (demo[0], product))
            conn.execute("INSERT INTO inventory_batches (shop_id, product_id, quantity_milli, purchase_date) VALUES (?,?,?,?)",
                         (demo[0], product, count, business_today().isoformat()))
    before = read(client, demo, "money/summary").json()
    bill = draft("cash", (milk, 2000), (bread, 1000))
    preview = quote(client, demo, bill)
    assert preview["total_paise"] == 10000
    assert details(client, demo, milk)["product"]["available_quantity_milli"] == 3000
    body = {**bill, "quote": preview["quote"], "operation_id": "murugan-cash-001"}
    response = operation(client, demo, "sales/confirm", body)
    assert response.status_code == 201, response.text
    receipt = response.json()
    assert receipt["total_paise"] == receipt["received_paise"] == 10000
    assert operation(client, demo, "sales/confirm", body).json() == receipt
    conflict = operation(client, demo, "sales/confirm", {**body, "payment_method": "upi"})
    assert conflict.status_code == 409 and conflict.json()["detail"] == "DUPLICATE_OPERATION"
    milk_details = details(client, demo, milk)
    assert milk_details["product"]["available_quantity_milli"] == 1000 and milk_details["product"]["is_low_stock"]
    assert milk_details["movements"][0]["quantity_delta_milli"] == -2000
    assert details(client, demo, bread)["product"]["available_quantity_milli"] == 7000
    dashboard = read(client, demo, "dashboard/summary").json()
    assert dashboard["today_sales_paise"] == before["sales_paise"] + 10000
    assert dashboard["today_received_paise"] == before["received_paise"] + 10000
    assert read(client, demo, "money/summary").json()["cash_receipts_paise"] == before["cash_receipts_paise"] + 10000
    assert read(client, demo, "transactions", kind="sale", period="today").json()[0]["id"] == receipt["id"]
    with TestClient(app) as restarted:
        assert read(restarted, demo, f"sales/{receipt['id']}").json() == receipt
        assert operation(restarted, demo, "sales/confirm", body).json() == receipt


def test_requote_receipt_snapshot_and_credit(client, demo):
    product = created(client, demo)
    bill = draft("credit", (product, 500), customer="Fictional customer")
    original = quote(client, demo, bill)
    assert original["total_paise"] == 1501  # 1500.5 paise rounds half up.
    fields = {"operation_id": "before-sale-edit", "name": "New receipt name", "category": "grocery",
              "purchase_price_paise": 2850, "selling_price_paise": 5000, "low_stock_threshold_milli": 1000}
    assert operation(client, demo, f"products/{product}", fields, "PUT").status_code == 200
    body = {**bill, "quote": original["quote"], "operation_id": "save-credit-0001"}
    assert operation(client, demo, "sales/confirm", body).json()["detail"] == "PRICE_CHANGED"
    before = read(client, demo, "money/summary").json()
    body["quote"] = quote(client, demo, bill)["quote"]
    result = operation(client, demo, "sales/confirm", body).json()
    assert result["total_paise"] == result["outstanding_paise"] == 2500
    assert result["received_paise"] == 0
    assert operation(client, demo, f"products/{product}", {
        **fields, "name": "Renamed after sale", "selling_price_paise": 6000, "operation_id": "after-sale-edit-1",
    }, "PUT").status_code == 200
    assert read(client, demo, f"sales/{result['id']}").json()["items"][0]["product_name"] == "New receipt name"
    after = read(client, demo, "money/summary").json()
    assert after["received_paise"] == before["received_paise"]
    assert after["outstanding_paise"] == before["outstanding_paise"] + 2500
    assert after["sales_paise"] == before["sales_paise"] + 2500


def test_mid_transaction_failure_rolls_back_and_retry_works(client, demo):
    first = created(client, demo)
    second = created(client, demo, name="Second rice", operation_id="create-test-0002")
    bill = draft("cash", (first, 1000), (second, 1000))
    before = read(client, demo, "sales").json()
    body = {**bill, "quote": quote(client, demo, bill)["quote"], "operation_id": "rollback-test-01"}
    with database.get_db() as conn:
        conn.execute(f"""CREATE TRIGGER test_failure BEFORE INSERT ON sale_items WHEN NEW.product_id = {second}
                        BEGIN SELECT RAISE(ABORT, 'forced test failure'); END""")
    assert operation(client, demo, "sales/confirm", body).json()["detail"] == "TRANSACTION_FAILED"
    assert read(client, demo, "sales").json() == before
    for product in (first, second):
        state = details(client, demo, product)
        assert state["product"]["quantity_milli"] == 2250
        assert [row["kind"] for row in state["movements"]] == ["opening"]
    with database.get_db() as conn:
        conn.execute("DROP TRIGGER test_failure")
    assert operation(client, demo, "sales/confirm", body).status_code == 201


def test_concurrent_confirm_cannot_oversell(client, demo):
    product = created(client, demo, opening_stock_milli=1000)
    bill = draft("cash", (product, 1000))
    token = quote(client, demo, bill)["quote"]
    barrier = Barrier(2)

    def submit(number):
        barrier.wait(timeout=5)
        return operation(client, demo, "sales/confirm", {**bill, "quote": token, "operation_id": f"race-confirm-{number}"})

    with ThreadPoolExecutor(max_workers=2) as threads:
        results = list(threads.map(submit, (1, 2)))
    assert sorted(response.status_code for response in results) == [201, 409]
    assert next(response for response in results if response.status_code == 409).json()["detail"] == "INSUFFICIENT_STOCK"
    details_after = details(client, demo, product)
    assert details_after["product"]["quantity_milli"] == 0
    assert [move["kind"] for move in details_after["movements"]].count("sale") == 1


def test_money_idempotency_dates_and_history(client, demo):
    before = read(client, demo, "money/summary").json()
    base = {"transaction_date": business_today().isoformat(), "payment_method": "cash"}
    expense = {**base, "amount_paise": 12500, "category": "rent", "operation_id": "money-expense-01"}
    income = {**base, "amount_paise": 17555, "description": "Box deposit", "operation_id": "money-income-001"}
    assert operation(client, demo, "income", {**income, "amount_paise": 0}).json()["detail"] == "INVALID_AMOUNT"
    for kind, body in (("expenses", expense), ("income", income)):
        first = operation(client, demo, kind, body)
        assert first.status_code == 201, first.text
        assert operation(client, demo, kind, body).json() == first.json()
        assert operation(client, demo, kind, {**body, "amount_paise": 5}).json()["detail"] == "DUPLICATE_OPERATION"
    past = {**income, "transaction_date": (business_today() - timedelta(days=2)).isoformat(), "operation_id": "money-income-002"}
    assert operation(client, demo, "income", past).status_code == 201
    assert len(read(client, demo, "transactions", kind="income", period="today").json()) == 1
    assert len(read(client, demo, "transactions", kind="income", period="week").json()) == 2
    assert read(client, demo, "expenses", period="today").json()[0]["subtype"] == "rent"
    after = read(client, demo, "money/summary").json()
    assert after["received_paise"] - before["received_paise"] == 17555
    assert after["spent_paise"] - before["spent_paise"] == 12500
    assert after["net_cash_paise"] - before["net_cash_paise"] == after["net_flow_paise"] - before["net_flow_paise"] == 5055
    assert after["sales_paise"] == before["sales_paise"]
    assert read(client, demo, "dashboard").json()["today_received_paise"] == after["received_paise"]


def test_demo_session_and_private_operations_are_isolated(client, demo):
    shop, other, token = demo
    assert client.post("/api/products", params={"shop_id": shop}, json=create_payload()).status_code == 401
    assert client.post("/api/products", params={"shop_id": other}, json=create_payload(), headers=token).status_code == 401
    assert client.post("/api/demo/session", json={"shop_id": shop}, headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    demo_product = created(client, demo)
    assert client.post("/api/auth/register", json=REGISTER).status_code == 201
    private = client.post("/api/business/profile", json=PROFILE).json()["id"]
    assert client.get("/api/inventory/search", params={"shop_id": private}).json() == []
    assert client.get("/api/money/summary", params={"shop_id": private}).json()["received_paise"] == 0
    assert client.get(f"/api/products/{demo_product}", params={"shop_id": private}).status_code == 404
    private_product = client.post("/api/products", params={"shop_id": private}, json=create_payload()).json()["product_id"]
    assert client.post("/api/auth/logout").status_code == 204
    assert client.post("/api/demo/session", json={"shop_id": private}).status_code == 404
    assert client.post("/api/products", params={"shop_id": private}, json=create_payload(), headers=token).status_code == 404
    assert client.post("/api/auth/register", json={**REGISTER, "mobile": "6000000096"}).status_code == 201
    own = client.post("/api/business/profile", json={**PROFILE, "shop_name": "Different shop"}).json()["id"]
    assert client.get("/api/transactions", params={"shop_id": private}).status_code == 404
    assert client.get(f"/api/products/{private_product}", params={"shop_id": own}).status_code == 404
    assert client.get(f"/api/products/{demo_product}", params={"shop_id": other}).status_code == 404
