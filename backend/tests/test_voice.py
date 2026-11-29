"""Checks parser vocabulary and isolates every voice mutation from the live database."""

from decimal import Decimal
from pathlib import Path
from uuid import uuid4
import json

import pytest

from test_api import PROFILE, REGISTER, client, database
from test_operations import created, demo, draft, operation, quote, read

from app.business_time import business_today
from app.voice_numbers import extract_numbers, normalize_voice
from app.voice_parser import Catalogue, ProductRef, parse_command, quantity_for
from app.voice_vocabulary import PRODUCT_VARIANTS
from app.seed import PRODUCTS

HERE = Path(__file__).parent


@pytest.fixture(scope="module")
def parser_catalogue():
    catalogue = Catalogue()
    for product_id, (name, _, unit, *other) in enumerate(PRODUCTS, 1):
        product = ProductRef(product_id, name, unit)
        catalogue.add(name, product, 0)
        for alias in (*other[-1], *PRODUCT_VARIANTS[name].split("|")):
            catalogue.add(alias, product, 1)
    return catalogue


def dataset(filename):
    cases = json.loads((HERE / filename).read_text(encoding="utf8"))
    return [pytest.param(case, id=f"{case['group']}-{i + 1:03d}") for i, case in enumerate(cases)]


@pytest.mark.parametrize("case", dataset("voice_commands.json") + dataset("voice_held_out.json"))
def test_text_dataset(case, parser_catalogue):
    parsed = parse_command(case["text"], case["locale"], parser_catalogue, in_bill=case["intent"] in {
        "ADD_BILL_ITEM", "REMOVE_BILL_ITEM", "UPDATE_BILL_QUANTITY",
    })
    assert parsed.intent == case["intent"]
    if case.get("product"):
        assert len(parsed.mentions) == 1
        assert parsed.mentions[0].choices[0].name == case["product"]
    if case.get("quantity"):
        actual = parsed.mentions[0].quantity if case.get("product") else parsed.quantity
        assert actual == Decimal(case["quantity"])


@pytest.mark.parametrize(("phrase", "expected"), [
    ("௨௱௫௰", "250"), ("१२.५", "12.5"), ("౩.౨౫", "3.25"), ("൧൫൦", "150"), ("೨.೫", "2.5"),
    ("two and a half", "2.5"), ("one thousand two hundred", "1200"), ("எழுபது", "70"),
    ("एक सौ पचास", "150"), ("रु 1,200.25", "1200.25"), ("நூத்தம்பது", "150"), ("முக்கால்", "0.75"),
])
def test_exact_numbers(phrase, expected):
    assert extract_numbers(tuple(normalize_voice(phrase).split()))[0].value == Decimal(expected)


def test_scaled_unit_conversion():
    assert quantity_for(Decimal(500), "g", "kg") == 500
    assert quantity_for(Decimal(250), "ml", "l") == 250
    assert quantity_for(Decimal("0.25"), "kg", "g") == 250_000
    assert quantity_for(Decimal("1.5"), "pack", "pack") is None
    assert quantity_for(Decimal(500), "g", "pack") is None
    assert quantity_for(Decimal("-2"), "kg", "kg") is None


class Voice:
    def __init__(self, client, demo, locale="ta-IN", conversation=None):
        self.client, self.demo, self.locale = client, demo, locale
        self.id = conversation or uuid4().hex

    def request(self, path, **fields):
        data = {"conversation_id": self.id, "event_id": uuid4().hex, "locale": self.locale, **fields}
        return operation(self.client, self.demo, path, data)

    def say(self, text, **fields):
        result = self.request("voice/interpret", transcript=text, **fields)
        assert result.status_code == 200, result.text
        return result.json()

    def confirm(self, pending):
        result = self.request("voice/confirm", action_id=pending)
        assert result.status_code == 200, result.text
        return result.json()

    def select(self, product_id):
        return self.request("voice/interpret", selected_product_id=product_id).json()


def fixture_stock(client, demo, name, count, price, *, expiry=None):
    product = next(item["product_id"] for item in read(client, demo, "inventory/search", q=name).json() if item["name"] == name)
    with database.get_db() as db:
        db.execute("UPDATE shop_inventory SET selling_price_paise=? WHERE shop_id=? AND product_id=?",
                   (price, demo[0], product))
        db.execute("UPDATE inventory_batches SET quantity_milli=0 WHERE shop_id=? AND product_id=?", (demo[0], product))
        db.execute(
            """INSERT INTO inventory_batches(shop_id, product_id, quantity_milli, purchase_date, expiry_date)
               VALUES (?, ?, ?, ?, ?)""", (demo[0], product, count, "2000-01-01", expiry),
        )
    return product


def available(client, demo, product):
    return read(client, demo, f"products/{product}").json()["product"]["available_quantity_milli"]


def test_murugan_spoken_confirmation_corrected_bill_and_duplicate_event(client, demo):
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    bread = fixture_stock(client, demo, "Bread", 8000, 4000)
    before = read(client, demo, "money/summary").json()
    dashboard_before = read(client, demo, "dashboard/summary").json()
    voice = Voice(client, demo)
    eligible = voice.say("ரெண்டு பால் பாக்கெட், ஒரு பிரெட் பில் போடு.")
    assert eligible["card"]["total_paise"] == 10000
    assert eligible["required"] == "bill_payment"
    assert eligible["pending_action_id"] is None
    assert [available(client, demo, p) for p in (milk, bread)] == [3000, 8000]
    corrected = voice.say("Bread வேண்டாம்.")
    assert corrected["card"]["total_paise"] == 6000
    assert corrected["required"] == "bill_payment"
    assert corrected["pending_action_id"] is None
    review = voice.say("Cash.")
    assert review["card"]["total_paise"] == 6000
    assert read(client, demo, "money/summary").json() == before
    key = review["pending_action_id"]
    assert quote(client, demo, draft("cash", (milk, 2000)))["total_paise"] == review["card"]["total_paise"]
    assert voice.say("சரி", action_id=None)["message_code"] == "nothing"
    event = uuid4().hex
    receipt = voice.say("சரி, பில் போடு.", event_id=event, action_id=key)
    assert receipt["status"] == "saved"
    assert voice.say("சரி, பில் போடு.", event_id=event, action_id=key) == receipt
    assert voice.confirm(key) == receipt
    assert voice.request("voice/interpret", transcript="cancel", event_id=event).status_code == 409
    sale = receipt["card"]["receipt"]
    assert sale["total_paise"] == sale["received_paise"] == 6000
    assert [entry["product_id"] for entry in sale["items"]] == [milk]
    assert [available(client, demo, p) for p in (milk, bread)] == [1000, 8000]
    after = read(client, demo, "money/summary").json()
    assert after["sales_paise"] - before["sales_paise"] == after["cash_receipts_paise"] - before["cash_receipts_paise"] == 6000
    assert after["bill_count"] == before["bill_count"] + 1
    assert read(client, demo, f"sales/{sale['id']}").json() == sale
    dashboard_after = read(client, demo, "dashboard/summary").json()
    assert dashboard_after["today_sales_paise"] - dashboard_before["today_sales_paise"] == 6000
    assert dashboard_after["today_received_paise"] - dashboard_before["today_received_paise"] == 6000
    history = read(client, demo, "transactions", kind="sale").json()
    assert sum(row["id"] == sale["id"] for row in history) == 1
    with database.get_db() as db:
        movements = db.execute("SELECT product_id, quantity_delta_milli FROM stock_movements WHERE sale_id=?",
                               (sale["id"],)).fetchall()
        assert [tuple(row) for row in movements] == [(milk, -2000)]
    assert voice.say("remove milk")["message_code"] == "history_fix"


def test_clarification_quantity_correction_and_cancel(client, demo):
    milk = fixture_stock(client, demo, "Milk", 6000, 3000)
    bread = fixture_stock(client, demo, "Bread", 8000, 4000)
    money_before = read(client, demo, "money/summary").json()
    history_before = read(client, demo, "transactions").json()
    voice = Voice(client, demo)
    assert voice.say("பில் போடு")["required"] == "product"
    assert voice.say("பால்")["required"] == "quantity"
    with database.get_db() as db:
        row = db.execute("SELECT state_json FROM voice_conversations WHERE conversation_id=?", (voice.id,)).fetchone()
        legacy = json.loads(row["state_json"])
        legacy["draft"]["waiting"] = milk
        db.execute("UPDATE voice_conversations SET state_json=? WHERE conversation_id=?", (json.dumps(legacy), voice.id))
    assert voice.say("ரெண்டு")["required"] == "bill_payment"
    review = voice.say("Cash")
    assert review["card"]["total_paise"] == 6000
    updated = voice.say("change quantity to three")
    assert updated["card"]["total_paise"] == 9000
    assert voice.confirm(review["pending_action_id"])["error"] == "STALE_ACTION"
    assert voice.say("Add one more")["card"]["total_paise"] == 12000
    assert voice.say("oru bread add pannu")["card"]["total_paise"] == 16000
    multiple = voice.say("ஒன்னு கூட சேர்த்துக்கோ")
    assert multiple["required"] == "choice"
    assert voice.select(bread)["card"]["total_paise"] == 20000
    cancelled = voice.say("don't confirm the bill")
    assert cancelled["status"] == "cancelled"
    assert [available(client, demo, p) for p in (milk, bread)] == [6000, 8000]
    assert read(client, demo, "money/summary").json() == money_before
    assert read(client, demo, "transactions").json() == history_before
    assert voice.say("yes")["message_code"] == "nothing"


def test_stock_writes_validation_and_ambiguous_quantity(client, demo):
    rice = fixture_stock(client, demo, "Rice", 1000, 3000)
    milk = fixture_stock(client, demo, "Milk", 1000, 3000)
    fixture_stock(client, demo, "Bread", 2000, 4000, expiry="2000-01-02")
    voice = Voice(client, demo, "en-IN")
    assert voice.say("Add 500 grams of rice")["required"] == "purchase_date"
    review = voice.say("today")
    assert review["card"]["quantity_milli"] == 500
    assert available(client, demo, rice) == 1000
    assert voice.confirm(review["pending_action_id"])["card"]["products"][0]["available_quantity_milli"] == 1500
    assert voice.say("bill one and a half packets of milk")["error"] == "INVALID_QUANTITY"
    assert voice.say("bill two milk packets")["error"] == "INSUFFICIENT_STOCK"
    assert voice.say("bill one bread packet")["error"] == "EXPIRED_STOCK"
    assert voice.say("bill 2 packets and 3 packets of milk")["error"] == "AMBIGUOUS_QUANTITY"
    assert voice.say("bill one milk and two milk")["error"] == "AMBIGUOUS_QUANTITY"
    assert voice.say("bill two milk and bananas")["error"] == "PRODUCT_NOT_FOUND"
    assert voice.say("bill milk cash UPI")["error"] == "AMBIGUOUS_PAYMENT"
    assert available(client, demo, milk) == 1000


def test_bill_asks_for_each_missing_quantity_before_review(client, demo):
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    bread = fixture_stock(client, demo, "Bread", 8000, 4000)
    voice = Voice(client, demo, "en-IN")
    first = voice.say("bill milk and bread")
    assert first["required"] == "quantity"
    assert "Milk" in first["message"]
    second = voice.say("two")
    assert second["required"] == "quantity"
    assert "Bread" in second["message"]
    assert second["pending_action_id"] is None
    assert voice.say("one")["required"] == "bill_payment"
    review = voice.say("cash")
    assert review["card"]["total_paise"] == 10000
    assert {line["product_id"]: line["quantity_milli"] for line in review["card"]["items"]} == {milk: 2000, bread: 1000}


def test_voice_bill_rolls_back_after_partial_write(client, demo):
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    bread = fixture_stock(client, demo, "Bread", 8000, 4000)
    voice = Voice(client, demo, "en-IN")
    before = read(client, demo, "money/summary").json()
    review = voice.say("bill two milk and one bread cash")
    assert review["card"]["total_paise"] == 10000
    with database.get_db() as conn:
        conn.execute(f"""CREATE TRIGGER test_voice_failure BEFORE INSERT ON sale_items WHEN NEW.product_id = {bread}
                        BEGIN SELECT RAISE(ABORT, 'forced test failure'); END""")
    event = uuid4().hex
    failed = voice.request("voice/confirm", action_id=review["pending_action_id"], event_id=event)
    assert failed.status_code == 503
    assert failed.json()["detail"] == "TRANSACTION_FAILED"
    assert read(client, demo, "money/summary").json() == before
    assert [available(client, demo, p) for p in (milk, bread)] == [3000, 8000]
    with database.get_db() as conn:
        conn.execute("DROP TRIGGER test_voice_failure")
    retry = voice.request("voice/confirm", action_id=review["pending_action_id"], event_id=event)
    assert retry.json()["status"] == "saved"
    assert [available(client, demo, p) for p in (milk, bread)] == [1000, 7000]


def test_requote_requires_fresh_confirmation(client, demo):
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    voice = Voice(client, demo, "en-IN")
    review = voice.say("bill two milk packets cash")
    old = review["pending_action_id"]
    with database.get_db() as db:
        db.execute("UPDATE shop_inventory SET selling_price_paise=3200 WHERE shop_id=? AND product_id=?", (demo[0], milk))
    changed = voice.confirm(old)
    assert changed["error"] == "PRICE_CHANGED"
    assert changed["card"]["total_paise"] == 6400
    assert available(client, demo, milk) == 3000
    assert changed["pending_action_id"] != old
    assert voice.confirm(old)["error"] == "STALE_ACTION"
    assert voice.confirm(changed["pending_action_id"])["status"] == "saved"


def test_expense_income_and_read_only_summaries(client, demo):
    assert client.get("/api/voice/capabilities").json()["microphone_and_voices_depend_on_device"]
    voice = Voice(client, demo)
    before = read(client, demo, "money/summary").json()
    assert voice.say("கரண்ட் பில் ஐநூறு ரூபா செலவு.")["required"] == "money_payment"
    review = voice.say("யுபிஐ")
    assert review["card"]["category"] == "electricity"
    assert review["card"]["amount_paise"] == 50000
    assert voice.confirm(review["pending_action_id"])["status"] == "saved"
    assert voice.say("பிற வரவு இருநூறு ரூபா")["required"] == "description"
    assert voice.say("காலிப் பெட்டி")["required"] == "money_payment"
    review = voice.say("cash")
    assert voice.confirm(review["pending_action_id"])["status"] == "saved"
    assert voice.say("இன்றைய செலவு")["card"]["spent_paise"] == before["spent_paise"] + 50000
    assert voice.say("வரவு செலவு")["card"]["received_paise"] == before["received_paise"] + 20000
    history = voice.say("பரிவர்த்தனை வரலாறு")["card"]["entries"]
    assert any(item["kind"] == "income" and item["title"] == "காலிப் பெட்டி" for item in history)
    assert voice.say("இன்னைக்கு எவ்ளோ வித்தோம்")["card"]["sales_paise"] == before["sales_paise"]


def test_alias_ambiguity_learning_removal_and_fuzzy_confirmation(client, demo):
    product = created(client, demo, name="Aavin Green Milk")
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    with database.get_db() as conn:
        rows = [(product, "en", "milk pouch", "milk pouch"), (milk, "en", "milk pouch", "milk pouch")]
        conn.executemany("INSERT INTO product_aliases(product_id,language,alias,normalized_alias) VALUES(?,?,?,?)", rows)
    voice = Voice(client, demo, "en-IN")
    ambiguous = voice.say("how much milk pouch is left")
    assert ambiguous["error"] == "AMBIGUOUS_PRODUCT"
    assert sorted(item["id"] for item in ambiguous["card"]["products"]) == sorted([milk, product])
    assert voice.select(product)["card"]["products"][0]["product_id"] == product
    suggested = voice.say("check stock milkk")
    assert suggested["required"] == "choice"
    assert voice.select(milk)["card"]["products"][0]["product_id"] == milk
    assert voice.say("Call Missing Brand Milk, green packet")["error"] == "PRODUCT_NOT_FOUND"
    review = voice.say("Call Aavin Green Milk, green packet")
    assert review["pending_action_id"]
    assert voice.say("check stock green packet")["error"] == "PRODUCT_NOT_FOUND"
    review = voice.request(f"products/{product}/aliases", alias="green packet").json()
    saved = voice.confirm(review["pending_action_id"])
    alias_id = saved["card"]["aliases"][0]["id"]
    assert saved["card"]["aliases"][0]["created_at"]
    later = Voice(client, demo, "en-IN")
    assert later.say("how much green packet is left")["card"]["products"][0]["product_id"] == product
    assert client.get(f"/api/products/{product}/aliases", params={"shop_id": demo[0]}, headers=demo[2]).json()[0]["id"] == alias_id
    assert operation(client, demo, f"products/{product}/aliases/{alias_id}", {}, "DELETE").status_code == 204
    assert later.say("check stock green packet")["error"] == "PRODUCT_NOT_FOUND"


def test_conversation_isolation_expiry_and_invalid_auth(client, demo, monkeypatch):
    milk = fixture_stock(client, demo, "Milk", 3000, 3000)
    first = Voice(client, demo, "en-IN")
    old = first.say("bill one milk cash")["pending_action_id"]
    assert Voice(client, demo, "en-IN").confirm(old)["error"] == "STALE_ACTION"
    different_token = client.post("/api/demo/session", json={"shop_id": demo[0]}).json()["token"]
    other_session = (demo[0], demo[1], {"X-KadaiOS-Demo-Session": different_token})
    assert Voice(client, other_session, "en-IN", first.id).confirm(old)["error"] == "STALE_ACTION"
    other_token = client.post("/api/demo/session", json={"shop_id": demo[1]}).json()["token"]
    other_shop = (demo[1], demo[0], {"X-KadaiOS-Demo-Session": other_token})
    assert Voice(client, other_shop, "en-IN", first.id).confirm(old)["error"] == "STALE_ACTION"
    denied = client.post("/api/voice/confirm", params={"shop_id": demo[0]}, json={"conversation_id": first.id,
                         "event_id": uuid4().hex, "action_id": old, "locale": "en-IN"})
    assert denied.status_code == 401
    with database.get_db() as conn:
        row = conn.execute("SELECT state_json FROM voice_conversations WHERE conversation_id=?", (first.id,)).fetchone()
        assert "bill one milk cash" not in row["state_json"]
    from app import voice_service
    instant = voice_service.time()
    monkeypatch.setattr(voice_service, "time", lambda: instant + voice_service.ACTION_SECONDS + 1)
    assert first.confirm(old)["error"] == "STALE_ACTION"
    assert available(client, demo, milk) == 3000
    assert client.post("/api/auth/register", json=REGISTER).status_code == 201
    private = client.post("/api/business/profile", json=PROFILE).json()["id"]
    owned = Voice(client, (private, demo[0], {}), "en-IN")
    assert owned.say("today sales")["card"]["sales_paise"] == 0
    assert client.post("/api/auth/logout").status_code == 204
    assert owned.request("voice/interpret", transcript="today sales").status_code == 404
