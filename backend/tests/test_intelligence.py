"""Phase 4 integration cases use pytest's isolated SQLite database."""

from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.business_intelligence import trend
from app.business_time import business_stamp, business_today
from app.stock_intelligence import expiry_state
from test_api import PROFILE, REGISTER, app, client, database
from test_operations import created, demo, draft, operation, quote, read
from test_voice import Voice, fixture_stock


def intel(client, demo, path):
    response = client.get(f"/api/intelligence/{path}", params={"shop_id": demo[0]}, headers=demo[2])
    assert response.status_code == 200, response.text
    return response.json()


def test_milk_forecast_dashboard_voice_and_confirmed_restock(client, demo):
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    initial = intel(client, demo, f"stockout/{milk}")
    forecast = initial["products"][0]
    assert initial["assumptions"] == {"supplier_days": 2, "buffer_days": 1, "coverage_days": 7}
    assert (forecast["observed_days"], forecast["average_daily_milli"], forecast["days_remaining"]) == (7, 2000, 1.5)
    assert (forecast["reorder_point_milli"], forecast["risk"]) == (6000, "critical")
    assert forecast["recommended_milli"] % 1000 == 0
    home = read(client, demo, "dashboard/summary").json()["intelligence"]
    assert home["critical_count"] >= 1
    recommendation = next(row for row in home["recommendations"] if row["category"] == "stockout")
    assert recommendation["evidence"] == forecast
    voice = Voice(client, demo)
    assert voice.say("பால் எப்போ தீரும்?")["card"]["forecasts"] == [forecast]
    assert voice.say("Milk stock eppo theerum?")["card"]["forecasts"] == [forecast]
    action = voice.say("ரெண்டு பால் பாக்கெட் பில் போடு.")
    assert action["required"] == "bill_payment"
    review = voice.say("Cash")
    assert voice.confirm(review["pending_action_id"])["status"] == "saved"
    after_sale = intel(client, demo, f"stockout/{milk}")["products"][0]
    assert (after_sale["available_milli"], after_sale["days_remaining"], after_sale["average_daily_milli"]) == (1000, 0.5, 2000)
    result = operation(client, demo, "inventory/add", {
        "operation_id": "phase4-milk-restock", "product_id": milk, "quantity_milli": 12000,
        "purchase_date": business_today().isoformat(), "purchase_price_paise": 2400,
    })
    assert result.is_success, result.text
    after_stock = intel(client, demo, f"stockout/{milk}")["products"][0]
    assert after_stock["days_remaining"] == 6.5
    assert after_stock["risk"] != "critical"
    assert after_stock["recommended_milli"] < forecast["recommended_milli"]
    assert read(client, demo, "dashboard/summary").json()["intelligence"]["critical_count"] == home["critical_count"] - 1
    assert voice.say("பால் எப்போ தீரும்?")["card"]["forecasts"] == [after_stock]
    sales = read(client, demo, "transactions", product_id=milk).json()
    assert sales and all(entry["kind"] == "sale" for entry in sales)
    assert all(any(line["product_id"] == milk for line in read(client, demo, f"sales/{entry['id']}").json()["items"]) for entry in sales)


def test_bread_expiry_cost_expired_billing_and_voice(client, demo):
    today = business_today()
    tomorrow = today + timedelta(days=1)
    bread = fixture_stock(client, demo, "Bread", 5000, 4000, expiry=tomorrow.isoformat())
    with database.get_db() as db:
        db.execute(
            "UPDATE inventory_batches SET purchase_price_paise=3000 WHERE shop_id=? AND product_id=? AND quantity_milli=5000",
            (demo[0], bread),
        )
        expired = db.execute(
            """INSERT INTO inventory_batches (shop_id,product_id,quantity_milli,purchase_date,expiry_date)
               VALUES (?,?,2000,'2000-01-01',?)""", (demo[0], bread, (today - timedelta(days=1)).isoformat()),
        ).lastrowid
    payload = intel(client, demo, "expiry")
    live = next(row for row in payload["batches"] if row["product_id"] == bread and row["state"] == "tomorrow")
    old = next(row for row in payload["batches"] if row["batch_id"] == expired)
    assert live["cost_paise"] == 15000 and live["action"] == "sell_earliest"
    assert old["cost_paise"] is None and old["action"] == "remove_expired" and old["potential_retail_paise"] is None
    assert read(client, demo, "products/" + str(bread)).json()["product"]["available_quantity_milli"] == 5000
    failed = operation(client, demo, "sales/preview", draft("cash", (bread, 6000)))
    assert failed.json()["detail"] == "EXPIRED_STOCK"
    voice = Voice(client, demo, "en-IN")
    assert voice.say("Which bread batches are expiring soon?")["card"]["batches"] == [live]
    assert voice.say("Bread expiry cost")["card"]["expiry"]["cost_paise"] == 15000
    assert voice.say("Expired products bread")["card"]["batches"] == [old]
    home = read(client, demo, "dashboard/summary").json()["intelligence"]
    assert home["cost_paise"] == payload["summary"]["cost_paise"]
    assert home["near_expiry_count"] == payload["summary"]["near_expiry_count"]
    missing_confirmation = operation(client, demo, "inventory/adjust", {"product_id": bread, "mode": "remove", "reason": "expired", "quantity_milli": 2000})
    assert missing_confirmation.status_code == 422
    adjustment = operation(client, demo, "inventory/adjust", {
        "operation_id": "phase4-remove-expired", "product_id": bread, "mode": "remove", "reason": "expired",
        "quantity_milli": 2000,
    })
    assert adjustment.is_success
    assert expired not in {row["batch_id"] for row in intel(client, demo, "expiry")["batches"]}


@pytest.mark.parametrize(("days", "state"), [
    (None, "unknown"), (-1, "expired"), (0, "today"), (1, "tomorrow"), (3, "three_days"),
    (4, "seven_days"), (7, "seven_days"), (8, "clear"),
])
def test_expiry_classification(days, state):
    assert expiry_state(days) == state


def test_fefo_only_allocates_each_days_demand_once(client, demo):
    milk = fixture_stock(client, demo, "Milk", 5000, 3000, expiry=business_today().isoformat())
    with database.get_db() as db:
        db.execute(
            """INSERT INTO inventory_batches (shop_id,product_id,quantity_milli,purchase_date,expiry_date)
               VALUES (?,?,5000,'2000-01-01',?)""",
            (demo[0], milk, (business_today() + timedelta(days=1)).isoformat()),
        )
    batches = [row for row in intel(client, demo, "expiry")["batches"] if row["product_id"] == milk]
    assert [row["estimated_unsold_milli"] for row in batches] == [3000, 3000]


def test_new_product_and_observed_zero_days(client, demo):
    product = created(client, demo, name="QA Fractional oats")
    new = intel(client, demo, f"stockout/{product}")["products"][0]
    assert new["observed_days"] == 0 and new["average_daily_milli"] is None and new["days_remaining"] is None
    assert new["risk"] == "insufficient_data"
    today = business_today()
    with database.get_db() as db:
        db.execute("UPDATE stock_movements SET occurred_at=? WHERE shop_id=? AND product_id=?",
                   (business_stamp(today - timedelta(days=5), 9), demo[0], product))
    zero = intel(client, demo, f"stockout/{product}")["products"][0]
    assert zero["observed_days"] == 5 and zero["average_daily_milli"] == 0 and zero["days_remaining"] is None
    with database.get_db() as db:
        sale_id = db.execute(
            "INSERT INTO sales (shop_id,occurred_at,description,payment_method) VALUES (?,?,'Fixture','cash')",
            (demo[0], business_stamp(today - timedelta(days=1), 12)),
        ).lastrowid
        db.execute("INSERT INTO sale_items (sale_id,shop_id,product_id,quantity_milli,unit_price_paise) VALUES (?,?,?,1250,3000)",
                   (sale_id, demo[0], product))
    fractional = intel(client, demo, f"stockout/{product}")["products"][0]
    assert fractional["average_daily_milli"] == 250
    assert fractional["days_remaining"] == 9
    assert fractional["reorder_point_milli"] == 750 and fractional["recommended_milli"] == 250
    with database.get_db() as db:
        db.execute("UPDATE catalog_products SET unit='pouch' WHERE id=?", (product,))
    assert intel(client, demo, f"stockout/{product}")["products"][0]["recommended_milli"] == 1000
    with database.get_db() as db:
        db.execute("UPDATE inventory_batches SET quantity_milli=0 WHERE shop_id=? AND product_id=?", (demo[0], product))
    assert intel(client, demo, f"stockout/{product}")["products"][0]["risk"] == "critical"


def test_preferences_and_notifications_are_scoped_repeatable_and_persist(client, demo):
    stockout = intel(client, demo, "stockout")
    assert stockout["assumptions"]["supplier_days"] == 2
    invalid = operation(client, demo, "intelligence/preferences", {"supplier_days": 0}, "PUT")
    assert invalid.status_code == 422
    options = {"supplier_days": 3, "buffer_days": 2, "coverage_days": 8}
    assert operation(client, demo, "intelligence/preferences", options, "PUT").json() == options
    first = intel(client, demo, "notifications")
    assert first and first[0]["category"] == "expired" and not first[0]["read"]
    note = first[0]["id"]
    for _ in range(2):
        assert operation(client, demo, f"intelligence/notifications/{note}/read", {}).json() == {"read": True}
    second = intel(client, demo, "notifications")
    assert [row["id"] for row in first] == [row["id"] for row in second]
    assert second[0]["read"]
    other = client.post("/api/demo/session", json={"shop_id": demo[1]}).json()["token"]
    other_shop = (demo[1], demo[0], {"X-KadaiOS-Demo-Session": other})
    assert intel(client, other_shop, "preferences")["supplier_days"] == 2
    invalid = client.get("/api/intelligence/stockout", params={"shop_id": demo[1]}, headers=demo[2])
    assert invalid.status_code == 401
    with TestClient(app, base_url="http://localhost") as restarted:
        assert intel(restarted, demo, "preferences") == options
        assert intel(restarted, demo, "notifications")[0]["read"]
        assert len(intel(restarted, demo, "notifications")) == len(first)


def test_private_summary_requires_owner_and_no_records_yet(client, demo):
    assert client.post("/api/auth/register", json=REGISTER).status_code == 201
    shop = client.post("/api/business/profile", json=PROFILE).json()["id"]
    private = (shop, demo[0], {})
    summary = intel(client, private, "business-summary")
    assert summary["week"]["sales_paise"] == 0
    assert summary["sales_comparison"] == {"state": "insufficient_data", "change_pct": None}
    assert intel(client, private, "stockout")["products"] == []
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/intelligence/business-summary", params={"shop_id": shop}, headers=demo[2]).status_code == 404


def test_business_analytics_reports_historical_values_and_credit(client, demo):
    paid_fixture = created(client, demo, name="QA accounting line")
    bill = draft("credit", (paid_fixture, 1000), customer="Fictional test")
    review = quote(client, demo, bill)
    response = operation(client, demo, "sales/confirm", {**bill, "quote": review["quote"], "operation_id": "phase4-credit-bill"})
    assert response.status_code == 201, response.text
    with database.get_db() as db:
        timestamp = business_stamp(business_today() - timedelta(days=2), 9)
        db.execute("UPDATE sales SET occurred_at=? WHERE id=?", (timestamp, response.json()["id"]))
        db.execute("UPDATE shop_inventory SET selling_price_paise=9999 WHERE shop_id=? AND product_id=?", (demo[0], paid_fixture))
    result = intel(client, demo, "business-summary")
    week, previous = result["week"], result["previous_week"]
    assert result["observed_days"] == 14
    assert week["sales_paise"] == 130301 and previous["sales_paise"] == 77000
    assert result["sales_comparison"] == {"state": "up", "change_pct": 69.2}
    assert week["bill_count"] == 9
    assert week["credit_paise"] == result["outstanding_paise"] == 3001
    assert week["expense_paise"] == 22000
    assert week["expense_categories"] == [{"category": "transport", "amount_paise": 22000}]
    assert week["other_income_paise"] == 2500
    assert week["received_paise"] == week["cash_paise"] + week["upi_paise"]
    assert week["net_flow_paise"] == week["received_paise"] - week["expense_paise"]
    assert result["best_products"][0]["name"] == "Rice"
    assert {row["name"] for row in result["slow_products"]} >= {"Salt", "Soap"}
    assert "QA accounting line" not in {row["name"] for row in result["slow_products"]}
    assert result["today"]["sales_paise"] == read(client, demo, "dashboard/summary").json()["today_sales_paise"]
    tips = intel(client, demo, "recommendations")["recommendations"]
    assert tips[0]["category"] == "expired"
    assert [row["priority"] for row in tips] == sorted(row["priority"] for row in tips)
    assert Voice(client, demo, "en-IN").say("How is my business doing this week?")["card"]["business"] == result
    assert trend(200, 0, True)["change_pct"] is None
    assert trend(200, 100, False)["state"] == "insufficient_data"


@pytest.mark.parametrize(("locale", "text", "intent"), [
    ("ta-IN", "பால் இன்னும் எத்தனை நாள் இருக்கும்?", "GET_STOCKOUT_PREDICTION"),
    ("ta-IN", "என்ன சரக்கு வாங்கணும்?", "GET_RESTOCK_RECOMMENDATION"),
    ("ta-IN", "எந்தப் பொருள் சீக்கிரம் காலியாகும்?", "GET_CRITICAL_STOCK"),
    ("ta-IN", "எந்தப் பொருள் காலாவதியாகப் போகுது?", "GET_NEAR_EXPIRY"),
    ("ta-IN", "என்ன பொருள் விற்காம இருக்கு?", "GET_SLOW_MOVING_PRODUCTS"),
    ("ta-IN", "இந்த வாரம் வியாபாரம் எப்படி?", "GET_BUSINESS_SUMMARY"),
    ("ta-IN", "எந்தப் பொருள் நல்லா விக்குது?", "GET_BEST_SELLING_PRODUCTS"),
    ("ta-IN", "என்ன செலவு அதிகமா இருக்கு?", "GET_EXPENSE_INSIGHTS"),
    ("ta-IN", "கடைக்கு ஏதாவது ஐடியா சொல்லு.", "GET_SMART_RECOMMENDATIONS"),
    ("ta-IN", "Arisi evlo order pannanum?", "GET_RESTOCK_QUANTITY"),
    ("ta-IN", "Enna stock vaanganum?", "GET_RESTOCK_RECOMMENDATION"),
    ("ta-IN", "Endha product expiry aagapoguthu?", "GET_NEAR_EXPIRY"),
    ("ta-IN", "Intha week sales epdi iruku?", "GET_BUSINESS_SUMMARY"),
    ("ta-IN", "Endha product fast ah selling aaguthu?", "GET_BEST_SELLING_PRODUCTS"),
    ("ta-IN", "Enna expense adhigama iruku?", "GET_EXPENSE_INSIGHTS"),
    ("ta-IN", "Kadaikku smart tips sollu.", "GET_SMART_RECOMMENDATIONS"),
    ("en-IN", "When will milk run out?", "GET_STOCKOUT_PREDICTION"),
    ("en-IN", "Which products need restocking?", "GET_RESTOCK_RECOMMENDATION"),
    ("en-IN", "How much rice should I order?", "GET_RESTOCK_QUANTITY"),
    ("en-IN", "How much inventory value is at risk?", "GET_EXPIRY_COST_EXPOSURE"),
    ("en-IN", "What are my best-selling products?", "GET_BEST_SELLING_PRODUCTS"),
    ("en-IN", "Which products are not selling?", "GET_SLOW_MOVING_PRODUCTS"),
    ("en-IN", "Compare sales", "GET_SALES_TREND"),
    ("en-IN", "Where am I spending the most money?", "GET_EXPENSE_INSIGHTS"),
    ("en-IN", "Give me business recommendations", "GET_SMART_RECOMMENDATIONS"),
    ("ml-IN", "പാൽ എപ്പോൾ തീരും?", "GET_STOCKOUT_PREDICTION"),
    ("ml-IN", "എന്ത് വാങ്ങണം?", "GET_RESTOCK_RECOMMENDATION"),
    ("ml-IN", "കാലാവധി തീരുന്ന സാധനങ്ങൾ", "GET_NEAR_EXPIRY"),
    ("ml-IN", "ഈ ആഴ്ചയിലെ വിൽപ്പന", "GET_BUSINESS_SUMMARY"),
    ("ml-IN", "ഏറ്റവും കൂടുതൽ വിറ്റത്", "GET_BEST_SELLING_PRODUCTS"),
    ("ml-IN", "വ്യാപാര നിർദ്ദേശങ്ങൾ", "GET_SMART_RECOMMENDATIONS"),
    ("te-IN", "పాలు ఎప్పుడు అయిపోతుంది?", "GET_STOCKOUT_PREDICTION"),
    ("te-IN", "ఏ సరుకు కొనాలి?", "GET_RESTOCK_RECOMMENDATION"),
    ("te-IN", "గడువు దగ్గరపడుతున్న వస్తువులు", "GET_NEAR_EXPIRY"),
    ("te-IN", "ఈ వారం అమ్మకాలు", "GET_BUSINESS_SUMMARY"),
    ("te-IN", "ఎక్కువగా అమ్ముడైనవి", "GET_BEST_SELLING_PRODUCTS"),
    ("te-IN", "వ్యాపార సూచనలు", "GET_SMART_RECOMMENDATIONS"),
    ("kn-IN", "ಹಾಲು ಯಾವಾಗ ಖಾಲಿಯಾಗುತ್ತದೆ?", "GET_STOCKOUT_PREDICTION"),
    ("kn-IN", "ಯಾವ ಸರಕು ತರಬೇಕು?", "GET_RESTOCK_RECOMMENDATION"),
    ("kn-IN", "ಅವಧಿ ಮುಗಿಯಲಿರುವ ವಸ್ತುಗಳು", "GET_NEAR_EXPIRY"),
    ("kn-IN", "ಈ ವಾರದ ಮಾರಾಟ", "GET_BUSINESS_SUMMARY"),
    ("kn-IN", "ಹೆಚ್ಚು ಮಾರಾಟವಾದ ವಸ್ತುಗಳು", "GET_BEST_SELLING_PRODUCTS"),
    ("kn-IN", "ವ್ಯಾಪಾರ ಸಲಹೆಗಳು", "GET_SMART_RECOMMENDATIONS"),
    ("hi-IN", "दूध कब खत्म होगा?", "GET_STOCKOUT_PREDICTION"),
    ("hi-IN", "क्या खरीदना चाहिए?", "GET_RESTOCK_RECOMMENDATION"),
    ("hi-IN", "जल्द एक्सपायर सामान", "GET_NEAR_EXPIRY"),
    ("hi-IN", "इस हफ्ते की बिक्री", "GET_BUSINESS_SUMMARY"),
    ("hi-IN", "सबसे ज्यादा बिकने वाले", "GET_BEST_SELLING_PRODUCTS"),
    ("hi-IN", "व्यापार सुझाव", "GET_SMART_RECOMMENDATIONS"),
])
def test_read_only_intelligence_voice(client, demo, locale, text, intent):
    result = Voice(client, demo, locale).say(text)
    assert result["intent"] == intent
    assert result["status"] == "answer" and not result["pending_action_id"]
    assert result["card"]["kind"] == "intelligence"
    assert result["locale"] == locale and result["message"]


def test_unknown_forecast_product_clarifies_without_writing(client, demo):
    voice = Voice(client, demo, "en-IN")
    unknown = voice.say("When will dragon fruit run out?")
    assert unknown["required"] == "product"
    assert unknown["error"] == "PRODUCT_NOT_FOUND"
    answer = voice.say("Milk")
    assert answer["status"] == "answer" and answer["intent"] == "GET_STOCKOUT_PREDICTION"
    assert len(answer["card"]["forecasts"]) == 1

