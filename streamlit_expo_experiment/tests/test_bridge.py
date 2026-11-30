import json
from uuid import uuid4

from bridge import Visitor
from app.business_time import business_today


def packet(method, url, body=None, *, demo="", credentials="include", request_id=None):
    return {
        "id": request_id or uuid4().hex, "method": method, "url": url,
        "body": json.dumps(body) if body is not None else "",
        "demoSession": demo, "credentials": credentials,
    }


def send(visitor, request, status=200):
    response, = visitor.handle({"id": uuid4().hex, "requests": [request]})["responses"]
    assert response["status"] == status, response
    assert response["id"] == request["id"]
    return json.loads(response["body"]) if response["body"] else None


def demo_shop(visitor):
    shops = send(visitor, packet("GET", "/api/shops"))
    shop = next(entry for entry in shops if entry["shop_name"] == "Murugan Stores")["id"]
    token = send(visitor, packet("POST", "/api/demo/session", {"shop_id": shop}, credentials="omit"))["token"]
    return shop, token


def scoped(visitor, shop, token, method, path, body=None, status=200):
    separator = "&" if "?" in path else "?"
    return send(visitor, packet(method, f"/api/{path}{separator}shop_id={shop}", body, demo=token, credentials="omit"), status)


def test_billing_stock_expense_intelligence_and_visitor_isolation():
    first, second = Visitor(), Visitor()
    shop, first_token = demo_shop(first)
    other_shop, second_token = demo_shop(second)
    assert first.database != second.database and shop == other_shop

    milk = scoped(first, shop, first_token, "GET", "inventory/search?q=milk")[0]
    product_id = milk["product_id"]
    before = scoped(first, shop, first_token, "GET", f"products/{product_id}")["product"]["available_quantity_milli"]
    money = scoped(first, shop, first_token, "GET", "money/summary")
    second_money = scoped(second, shop, second_token, "GET", "money/summary")
    bill = {"payment_method": "cash", "items": [{"product_id": product_id, "quantity_milli": 1000}]}
    quote = scoped(first, shop, first_token, "POST", "sales/preview", bill)
    body = {**bill, "quote": quote["quote"], "operation_id": uuid4().hex}
    mutation = packet("POST", f"/api/sales/confirm?shop_id={shop}", body, demo=first_token, credentials="omit")
    receipt = send(first, mutation, 201)
    assert receipt == send(first, mutation, 201)
    assert receipt == scoped(first, shop, first_token, "POST", "sales/confirm", body, 201)
    assert send(first, {**mutation, "body": "{}"}, 409)["detail"] == "bridge_request_id_reused"
    assert scoped(first, shop, first_token, "GET", f"products/{product_id}")["product"]["available_quantity_milli"] == before - 1000
    assert scoped(second, shop, second_token, "GET", f"products/{product_id}")["product"]["available_quantity_milli"] == before
    assert scoped(second, shop, second_token, "GET", "money/summary") == second_money
    assert scoped(second, shop, first_token, "GET", "intelligence/stockout", status=401)

    scoped(first, shop, first_token, "POST", "expenses", {
        "transaction_date": business_today().isoformat(), "payment_method": "cash",
        "amount_paise": 12500, "category": "rent", "operation_id": uuid4().hex,
    }, 201)
    totals = scoped(first, shop, first_token, "GET", "money/summary")
    assert totals["sales_paise"] - money["sales_paise"] == receipt["total_paise"]
    assert totals["spent_paise"] - money["spent_paise"] == 12500
    for path, result in (
        ("intelligence/stockout", "products"), ("intelligence/expiry", "batches"),
        ("intelligence/recommendations", "recommendations"),
    ):
        assert result in scoped(first, shop, first_token, "GET", path)


def test_account_cookie_is_kept_in_one_visitor_and_logout_revokes_it():
    first, second = Visitor(), Visitor()
    account = {"owner_name": "Fictional Owner", "mobile": "9876543210", "password": "DemoPass-XYZ123"}
    assert "session_token" not in send(first, packet("POST", "/api/auth/register", account), 201)
    assert send(first, packet("GET", "/api/auth/me"))["user"]["owner_name"] == account["owner_name"]
    send(first, packet("GET", "/api/auth/me", credentials="omit"), 401)
    send(second, packet("GET", "/api/auth/me"), 401)
    send(first, packet("POST", "/api/auth/logout"), 204)
    send(first, packet("GET", "/api/auth/me"), 401)
    send(first, packet("POST", "/api/auth/login", {"mobile": account["mobile"], "password": account["password"]}))
    send(first, packet("GET", "/api/auth/me"))


def test_approved_routes_and_batch_order():
    visitor = Visitor()
    for url in ("https://example.com/api/shops", "//another-host/api/shops", "/api/../docs", "/docs", "/api/shops#x"):
        assert send(visitor, packet("GET", url), 403)["detail"] == "bridge_route_not_allowed"
    send(visitor, packet("POST", "/api/shops", {}), 403)
    routes = [packet("GET", path) for path in ("/api/health", "/api/shops", "/api/voice/capabilities")]
    reply = visitor.handle({"id": uuid4().hex, "requests": routes})
    assert [entry["id"] for entry in reply["responses"]] == [request["id"] for request in routes]
    assert all(entry["status"] == 200 for entry in reply["responses"])
    capabilities = json.loads(reply["responses"][-1]["body"])
    assert len(capabilities["text_locales"]) == 6


def test_tamil_tanglish_draft_confirm_and_cancel():
    visitor = Visitor()
    shop, token = demo_shop(visitor)
    conversation = uuid4().hex

    def voice(path, **body):
        request = {"conversation_id": conversation, "event_id": uuid4().hex, "locale": "ta-IN", **body}
        return scoped(visitor, shop, token, "POST", f"voice/{path}", request)

    before = scoped(visitor, shop, token, "GET", "money/summary")
    voice("interpret", transcript="ரெண்டு பால் பாக்கெட், ஒரு பிரெட் பில் போடு.")
    draft = voice("interpret", transcript="Bread வேண்டாம்.")
    assert len(draft["card"]["items"]) == 1
    review = voice("interpret", transcript="Cash.")
    assert review["pending_action_id"]
    assert scoped(visitor, shop, token, "GET", "money/summary") == before
    cancelled = voice("cancel", action_id=review["pending_action_id"])
    assert cancelled["status"] == "cancelled"
    assert scoped(visitor, shop, token, "GET", "money/summary") == before
    review = voice("interpret", transcript="ரெண்டு பால் பாக்கெட் cash பில் போடு.")
    receipt = voice("confirm", action_id=review["pending_action_id"])
    assert receipt["status"] == "saved"
