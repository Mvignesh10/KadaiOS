from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from streamlit.testing.v1 import AppTest

from streamlit_demo.backend_adapter import DemoError, DemoSession
from app.business_time import business_today

APP = Path(__file__).resolve().parents[1] / "app.py"
SHOP = 1


@pytest.fixture
def demo():
    session = DemoSession()
    try:
        yield session
    finally:
        session.close()


def lookup(session, name, shop=SHOP):
    return next(row for row in session.call("GET", "/api/inventory/search", shop=shop) if row["name"] == name)


def dashboard(session):
    return session.call("GET", "/api/dashboard", shop=SHOP)


def test_tamil_bill_with_correction_confirmation_and_receipt(demo):
    before = dashboard(demo)
    milk = lookup(demo, "Milk")
    bread = lookup(demo, "Bread")

    def voice(text, *, action=None, event=None):
        return demo.voice(SHOP, "ta", "/api/voice/interpret", event_id=event or uuid4().hex,
                          transcript=text, action_id=action)

    first = voice("ரெண்டு பால் பாக்கெட், ஒரு பிரெட் பில் போடு.")
    assert first["card"]["total_paise"] == 2 * milk["selling_price_paise"] + bread["selling_price_paise"]
    corrected = voice("Bread வேண்டாம்.")
    total = 2 * milk["selling_price_paise"]
    assert corrected["card"]["total_paise"] == total
    assert dashboard(demo)["today_bill_count"] == before["today_bill_count"]
    review = voice("Cash.")
    assert review["confirmation_required"]
    action = review["pending_action_id"]
    event = uuid4().hex
    saved = voice("சரி, பில் போடு.", action=action, event=event)
    assert saved["status"] == "saved"
    assert voice("சரி, பில் போடு.", action=action, event=event) == saved
    assert voice("சரி, பில் போடு.", action=action)["card"] == saved["card"]
    receipt = saved["card"]["receipt"]
    assert demo.call("GET", f"/api/sales/{receipt['id']}", shop=SHOP)["total_paise"] == total
    assert lookup(demo, "Milk")["available_quantity_milli"] == milk["available_quantity_milli"] - 2000
    assert lookup(demo, "Bread")["available_quantity_milli"] == bread["available_quantity_milli"]
    after = dashboard(demo)
    assert after["today_bill_count"] == before["today_bill_count"] + 1
    assert after["today_sales_paise"] == before["today_sales_paise"] + total
    assert after["today_received_paise"] == before["today_received_paise"] + total
    movements = demo.call("GET", "/api/inventory/movements", shop=SHOP)
    assert sum(row["quantity_delta_milli"] for row in movements if row["sale_id"] == receipt["id"]) == -2000


def test_product_batch_cashflow_and_intelligence(demo):
    def post(path, **data):
        return demo.call("POST", f"/api/{path}", shop=SHOP, data={"operation_id": uuid4().hex, **data})

    before = demo.call("GET", "/api/money/summary", shop=SHOP)
    day = business_today().isoformat()
    product = dict(name="Fictional spice", category="grocery", purchase_price_paise=1800,
                   selling_price_paise=2400, low_stock_threshold_milli=500)
    pid = post("products", **product, unit="kg", opening_stock_milli=500)["product_id"]
    demo.call("PUT", f"/api/products/{pid}", shop=SHOP,
              data={**product, "name": "Fictional spice mix", "operation_id": uuid4().hex})
    post("inventory/add", product_id=pid, quantity_milli=1500, purchase_price_paise=1800,
         purchase_date=day, expiry_date=day)
    details = demo.call("GET", f"/api/products/{pid}", shop=SHOP)
    assert details["product"]["name"] == "Fictional spice mix"
    assert sum(batch["quantity_milli"] for batch in details["batches"]) == 2000
    post("income", amount_paise=2000, transaction_date=day, payment_method="upi", description="Sample income")
    post("expenses", amount_paise=1000, transaction_date=day, payment_method="cash", category="transport")
    summary = demo.call("GET", "/api/money/summary", shop=SHOP)
    assert summary["net_flow_paise"] == before["net_flow_paise"] + 1000
    history = demo.call("GET", "/api/transactions", shop=SHOP)
    assert {row["kind"] for row in history} >= {"income", "expense", "inventory", "sale"}
    expiry = demo.call("GET", "/api/intelligence/expiry", shop=SHOP)
    new_batch = next(row for row in expiry["batches"] if row["product_id"] == pid and row["state"] == "today")
    assert new_batch["cost_paise"] == 2700 and new_batch["action"] == "sell_earliest"
    assert any(row["action"] == "remove_expired" for row in expiry["batches"])
    forecast = demo.call("GET", "/api/intelligence/stockout", shop=SHOP)["products"]
    rice = next(row for row in forecast if row["name"] == "Rice")
    assert rice["average_daily_milli"] > 0
    assert rice["recommended_milli"] is not None
    recommendations = demo.call("GET", "/api/intelligence/recommendations", shop=SHOP)
    assert recommendations["business"]["best_products"]
    assert recommendations["recommendations"]


def test_two_visitors_cannot_share_mutations_or_conversations(demo, monkeypatch, tmp_path):
    from app import database

    private_path = tmp_path / "private.sqlite3"
    monkeypatch.setattr(database, "DATABASE_PATH", private_path)
    other = DemoSession()
    try:
        assert demo.path != other.path
        milk = lookup(demo, "Milk")
        other_milk = lookup(other, "Milk")
        body = {
            "operation_id": uuid4().hex, "product_id": milk["product_id"], "quantity_milli": 1000,
            "purchase_date": business_today().isoformat(),
        }
        with ThreadPoolExecutor(max_workers=2) as runners:
            mutated = runners.submit(demo.call, "POST", "/api/inventory/add", shop=SHOP, data=body)
            isolated = runners.submit(lookup, other, "Milk")
            mutated.result()
            assert isolated.result() == other_milk
        assert lookup(demo, "Milk")["available_quantity_milli"] == milk["available_quantity_milli"] + 1000
        assert lookup(other, "Milk") == other_milk
        result = demo.voice(SHOP, "en", "/api/voice/interpret", event_id=uuid4().hex,
                            transcript="Create a bill for one milk packet cash")
        token, action = demo.token(SHOP), result["pending_action_id"]
        assert action
        with pytest.raises(DemoError) as exc:
            other.call("POST", "/api/auth/register", data={})
        assert exc.value.status == 404
        foreign = other._request("POST", "/api/voice/confirm",
                                 {"locale": "en-IN", "event_id": uuid4().hex,
                                  "conversation_id": demo.conversations[SHOP], "action_id": action},
                                 {"shop_id": SHOP}, {"X-KadaiOS-Demo-Session": token})
        assert foreign.status_code == 401
        other_reply = demo.voice(2, "en", "/api/voice/confirm", event_id=uuid4().hex, action_id=action)
        assert other_reply["error"] == "STALE_ACTION"
        assert not private_path.exists()
    finally:
        other.close()


def start_app():
    app = AppTest.from_file(str(APP), default_timeout=20).run()
    assert not app.exception
    app.selectbox(key="first_shop").select(SHOP).run()
    app.button[0].click().run()
    assert not app.exception
    return app


def navigate(app, page):
    if page in {"nav.home", "tool.bills", "nav.speak", "tool.stock", "nav.more"}:
        return app.button(key=f"tab_{page}").click().run()
    app.button(key="tab_nav.more").click().run()
    return app.button(key=f"more_{page}").click().run()


def test_all_pages_in_six_languages():
    app = start_app()
    try:
        for language in ("en", "ta", "ml", "te", "kn", "hi"):
            app.selectbox(key="language").select(language).run()
            for page in ("nav.home", "tool.bills", "nav.speak", "tool.stock", "tool.money", "feature.stockWarnings",
                         "feature.saveProducts", "feature.smartTips", "ops.history", "settings.title", "nav.more"):
                navigate(app, page)
                assert app.session_state.page == page
                assert not app.exception, (language, page, app.exception)
                assert not app.error, (language, page, app.error)
    finally:
        app.session_state.demo.close()


def test_streamlit_manual_bill_and_reset():
    app = start_app()
    try:
        demo = app.session_state.demo
        before = dashboard(demo)["today_bill_count"]
        navigate(app, "tool.bills")
        pid = lookup(demo, "Milk")["product_id"]
        app.selectbox(key="bill_product").select(pid).run()
        next(btn for btn in app.button if btn.label == "Add or update bill item").click().run()
        next(btn for btn in app.button if btn.label == "Review bill").click().run()
        assert dashboard(demo)["today_bill_count"] == before
        operation_id = app.session_state.shop_ui[SHOP]["bill_review"][2]["operation_id"]
        app.run()
        assert app.session_state.shop_ui[SHOP]["bill_review"][2]["operation_id"] == operation_id
        app.button(key="confirm_bill_review").click().run()
        app.run()
        assert not app.exception
        assert dashboard(demo)["today_bill_count"] == before + 1
        assert app.session_state.shop_ui[SHOP]["receipt"]
        navigate(app, "settings.title")
        app.checkbox[0].check().run()
        next(btn for btn in app.button if btn.label == "Reset demo data").click().run()
        assert not app.exception and app.session_state.demo.path != demo.path
        assert not demo.path.exists()
        assert dashboard(app.session_state.demo)["today_bill_count"] == before
    finally:
        app.session_state.demo.close()


def test_streamlit_alias_requires_confirmation_and_stays_in_the_shop():
    app = start_app()
    try:
        demo = app.session_state.demo
        milk = lookup(demo, "Milk")["product_id"]
        path = f"/api/products/{milk}/aliases"
        navigate(app, "tool.stock")
        app.selectbox(key="stock_product").select(milk).run()
        next(field for field in app.text_input if field.label == "Product nickname").input("Sample Moo")
        next(btn for btn in app.button if btn.label == "Review nickname").click().run()
        assert not app.exception
        assert demo.call("GET", path, shop=SHOP) == []
        app.button(key="voice_confirm").click().run()
        assert not app.exception
        assert [row["alias"] for row in demo.call("GET", path, shop=SHOP)] == ["Sample Moo"]
        assert demo.call("GET", path, shop=2) == []
        result = demo.voice(SHOP, "en", "/api/voice/interpret", event_id=uuid4().hex,
                            transcript="How much Sample Moo is left?")
        assert milk in result["entities"]["product_ids"]
    finally:
        app.session_state.demo.close()


def test_home_shortcuts_and_typed_voice_cancellation():
    app = start_app()
    try:
        for page in ("tool.bills", "tool.stock", "tool.money", "feature.stockWarnings",
                     "feature.saveProducts", "feature.smartTips"):
            app.button(key=f"card_{page}").click().run()
            assert app.session_state.page == page and not app.exception
            navigate(app, "nav.home")

        app.button(key="home_type").click().run()
        assert app.session_state.page == "nav.speak"
        app.text_input(key=f"command_{SHOP}").input("Create a bill for one milk packet cash")
        next(btn for btn in app.button if btn.label == "Send command").click().run()
        assert app.session_state.shop_ui[SHOP]["voice_reply"]["confirmation_required"]
        demo = app.session_state.demo
        count = dashboard(demo)["today_bill_count"]
        app.button(key="voice_cancel").click().run()
        assert app.session_state.shop_ui[SHOP]["voice_reply"]["status"] == "cancelled"
        assert dashboard(demo)["today_bill_count"] == count
    finally:
        app.session_state.demo.close()
