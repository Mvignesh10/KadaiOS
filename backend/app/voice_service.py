"""Scoped voice conversations and confirmation through the Phase 2 write services."""

from dataclasses import asdict
from decimal import Decimal
import json
import sqlite3
from time import time
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError

from app.business_time import business_today
from app.commerce import (
    confirm_bill, money_summary, preview_bill, quote_bill_items, record_expense, record_income, transaction_history,
)
from app.inventory import list_stock
from app.intelligence_vocabulary import INTELLIGENCE_INTENTS
from app.operation_schemas import BillConfirmation, BillDraft, BillItem, ExpenseEntry, IncomeEntry, Operation, StockAddition
from app.shop_operations import add_stock, digest, now, product_row, run_once, search_products
from app.voice_messages import message, scaled_text, spoken_unit
from app.voice_intelligence import answer as intelligence_answer
from app.voice_numbers import normalize_voice
from app.voice_parser import Catalogue, Command, Mention, ProductRef, load_catalogue, parse_command, quantity_for

STATE_SECONDS = 20 * 60
ACTION_SECONDS = 8 * 60
READS = {"GET_TODAY_SALES", "GET_TODAY_EXPENSES", "GET_MONEY_SUMMARY", "GET_TRANSACTION_HISTORY", "CHECK_LOW_STOCK", "GET_NEAR_EXPIRY", "HELP"}
EDIT_INTENTS = {"CREATE_BILL", "ADD_BILL_ITEM", "UPDATE_BILL_QUANTITY", "REMOVE_BILL_ITEM", "NEW_BILL"}


def load_state(conn: sqlite3.Connection, shop: int, owner: str, conversation: str) -> dict:
    row = conn.execute(
        """SELECT state_json FROM voice_conversations
           WHERE shop_id=? AND session_hash=? AND conversation_id=? AND expires_at>?""",
        (shop, owner, conversation, int(time())),
    ).fetchone()
    return json.loads(row[0]) if row else {}


def save_state(conn: sqlite3.Connection, shop: int, owner: str, conversation: str, state: dict) -> None:
    instant = int(time())
    conn.execute("DELETE FROM voice_conversations WHERE expires_at <= ?", (instant,))
    conn.execute(
        """INSERT INTO voice_conversations VALUES (?, ?, ?, ?, ?)
           ON CONFLICT (shop_id, session_hash, conversation_id) DO UPDATE
           SET expires_at=excluded.expires_at, state_json=excluded.state_json""",
        (shop, owner, conversation, instant + STATE_SECONDS, json.dumps(state, ensure_ascii=False)),
    )


def response(command: Command, code: str, *, status: str = "answer", card: dict | None = None,
             required: str | None = None, error: str | None = None, action: str | None = None, **values) -> dict:
    return {
        "intent": command.intent, "status": status, "locale": command.locale,
        "message": message(code, command.locale, **values), "message_code": code,
        "card": card, "required": required, "pending_action_id": action, "confirmation_required": action is not None,
        "error": error,
        "entities": {
            "product_ids": [mention.choices[0].id for mention in command.mentions if len(mention.choices) == 1
                            and mention.quality == "exact"],
            "payment_method": command.payment, "amount_paise": command.amount_paise, "category": command.category,
            "quantity": str(command.quantity) if command.quantity is not None else None, "unit": command.unit,
            "match_quality": "clarification_required" if required else "recognized" if command.intent != "UNKNOWN" else "unknown",
        },
    }


def localized_product(conn: sqlite3.Connection, shop: int, product_id: int, locale: str) -> dict:
    row = next((item for item in list_stock(conn, shop, business_today()) if item.product_id == product_id), None)
    if row is None:
        product_row(conn, shop, product_id)
        raise HTTPException(404, "PRODUCT_NOT_FOUND")
    return {**row.model_dump(), "name": row.localized_names.get(locale[:2], row.name)}


def stock_values(item: dict, locale: str, quantity: int | None = None) -> dict[str, str]:
    return {
        "product": item["name"], "quantity": scaled_text(item["available_quantity_milli"] if quantity is None else quantity, 3),
        "unit": spoken_unit(item["unit"], locale),
    }


def ready(state: dict, command: Command, kind: str, params: dict, card: dict, code: str, **values) -> dict:
    action_id = f"voice-{uuid4().hex}"
    state["action"] = {"id": action_id, "kind": kind, "params": params, "card": card, "until": int(time()) + ACTION_SECONDS}
    return response(command, code, status="review", action=action_id, card=card, **values)


def choose(state: dict, command: Command, mention: Mention) -> dict:
    choices = [asdict(choice) for choice in mention.choices]
    state["choices"] = {"items": choices, "quantity": str(mention.quantity) if mention.quantity is not None else None,
                        "unit": mention.unit, "intent": command.intent, "more": command.add_more,
                        "description": command.description}
    return response(command, "choose", status="clarify", required="choice", card={"kind": "choices", "products": choices},
                    error="AMBIGUOUS_PRODUCT" if len(choices) > 1 else None)


def ask_product(command: Command, *, unknown: bool = False) -> dict:
    return response(command, "unknown_product" if unknown else "product", status="clarify", required="product",
                    error="PRODUCT_NOT_FOUND" if unknown else None)


def ask_quantity(command: Command, product: dict, *, invalid: bool = False) -> dict:
    return response(command, "invalid_qty" if invalid else "quantity", status="clarify", required="quantity",
                    error="INVALID_QUANTITY" if invalid else None, product=product["name"])


def bill_waiting(draft: dict) -> list[int]:
    waiting = draft.setdefault("waiting", [])
    # Conversations created before this change stored one product ID.
    if isinstance(waiting, int):
        waiting = draft["waiting"] = [waiting]
    return waiting


def bill_response(conn: sqlite3.Connection, shop: int, state: dict, command: Command) -> dict:
    draft = state["draft"]
    waiting = bill_waiting(draft)
    if waiting:
        item = localized_product(conn, shop, waiting[0], command.locale)
        return ask_quantity(command, item)
    if not draft["items"]:
        return ask_product(command)
    items = [BillItem.model_validate(item) for item in draft["items"]]
    payment = draft.get("payment")
    pricing = quote_bill_items(conn, shop, items) if not payment else preview_bill(
        conn, shop, BillDraft(items=items, payment_method=payment),
    )
    display = {item.product_id: item for item in list_stock(conn, shop, business_today())}
    lines = []
    for line in pricing["items"]:
        item = display[line["product_id"]]
        lines.append({**line, "display_name": item.localized_names.get(command.locale[:2], line["product_name"])})
    card = {"kind": "bill", "items": lines, "total_paise": pricing["total_paise"], "payment_method": payment}
    total = scaled_text(pricing["total_paise"], 2)
    if not payment:
        return response(command, "bill_payment", status="clarify", required="bill_payment", card=card, total=total)
    params = {"items": [item.model_dump() for item in items], "payment_method": payment, "quote": pricing["quote"]}
    return ready(state, command, "bill", params, card, "bill_review", total=total)


def bill_turn(conn: sqlite3.Connection, shop: int, state: dict, command: Command) -> dict:
    draft = state.get("draft")
    explicit_new = command.intent == "NEW_BILL" or (command.intent == "CREATE_BILL" and command.mentions)
    if not draft or draft["kind"] != "bill" or explicit_new:
        draft = state["draft"] = {"kind": "bill", "items": []}
    waiting = bill_waiting(draft)
    if command.payment:
        draft["payment"] = command.payment
    if command.intent in {"REMOVE_BILL_ITEM", "UPDATE_BILL_QUANTITY"} and not draft["items"] and not waiting:
        if state.get("last_receipt"):
            state.pop("draft", None)
            return response(command, "history_fix", card={"kind": "receipt", "receipt": state["last_receipt"]})

    mentions = command.mentions
    if not mentions and (command.quantity is not None or command.intent in {"REMOVE_BILL_ITEM", "UPDATE_BILL_QUANTITY"}):
        ids = waiting[:1] or [item["product_id"] for item in draft["items"]]
        products = []
        for product_id in ids:
            item = product_row(conn, shop, product_id)
            products.append(ProductRef(product_id, item["name"], item["unit"]))
        if products:
            mentions = [Mention(0, 0, tuple(products), command.quantity, command.unit, "ambiguous" if len(products) > 1 else "exact")]

    if len(mentions) > 20:
        return response(command, "invalid_qty", status="clarify", required="quantity", error="INVALID_QUANTITY")
    if command.missing and "unmatched_item" in command.missing:
        return ask_product(command, unknown=True)
    if not mentions and not command.payment and command.intent not in {"CREATE_BILL", "NEW_BILL", "FOLLOW_UP"}:
        return ask_product(command, unknown=True)

    for mention in mentions:
        if mention.quality != "exact" or len(mention.choices) != 1:
            return choose(state, command, mention)
        product = mention.choices[0]
        existing = next((item for item in draft["items"] if item["product_id"] == product.id), None)
        if command.intent == "REMOVE_BILL_ITEM":
            if existing:
                draft["items"].remove(existing)
            if product.id in waiting:
                waiting.remove(product.id)
            continue
        raw_quantity = mention.quantity
        if raw_quantity is None:
            if (command.intent != "CREATE_BILL" or existing is None) and product.id not in waiting:
                waiting.append(product.id)
            continue
        quantity = quantity_for(raw_quantity, mention.unit, product.unit)
        if quantity is None:
            if product.id in waiting:
                waiting.remove(product.id)
            waiting.insert(0, product.id)
            return ask_quantity(command, asdict(product), invalid=True)
        if existing and (command.add_more or command.intent == "ADD_BILL_ITEM"):
            quantity += existing["quantity_milli"]
        item = BillItem(product_id=product.id, quantity_milli=quantity).model_dump()
        if existing:
            existing.update(item)
        else:
            draft["items"].append(item)
        if product.id in waiting:
            waiting.remove(product.id)
    return bill_response(conn, shop, state, command)


def stock_query(conn: sqlite3.Connection, shop: int, state: dict, command: Command) -> dict:
    if not command.mentions:
        state["draft"] = {"kind": "stock_query"}
        return ask_product(command, unknown=command.normalized not in {"stock", "check stock"})
    if any(mention.quality != "exact" or len(mention.choices) != 1 for mention in command.mentions):
        state["draft"] = {"kind": "stock_query"}
        return choose(state, command, next(mention for mention in command.mentions if mention.quality != "exact"))
    products = [localized_product(conn, shop, mention.choices[0].id, command.locale) for mention in command.mentions[:10]]
    state.pop("draft", None)
    state["last_product"] = products[-1]["product_id"]
    return response(command, "stock", card={"kind": "stock", "products": products}, **stock_values(products[0], command.locale))


def stock_turn(conn: sqlite3.Connection, shop: int, state: dict, command: Command) -> dict:
    draft = state.setdefault("draft", {"kind": "stock_add"})
    if command.mentions and any(mention.quality != "exact" for mention in command.mentions):
        return choose(state, command, next(mention for mention in command.mentions if mention.quality != "exact"))
    if len(command.mentions) > 1 or "unmatched_item" in command.missing:
        return ask_product(command, unknown=True)
    mention = command.mentions[0] if command.mentions else None
    if mention:
        product_id = mention.choices[0].id
        if product_id != draft.get("product_id"):
            draft.pop("quantity_milli", None)
        draft["product_id"] = product_id
    if not draft.get("product_id"):
        return ask_product(command)
    item = localized_product(conn, shop, draft["product_id"], command.locale)
    value = mention.quantity if mention else command.quantity if command.purchase_date != "invalid" else None
    if not mention and command.purchase_date and command.purchase_date != "today":
        value = None
    if value is not None:
        qty = quantity_for(value, mention.unit if mention else command.unit, item["unit"])
        if qty is None:
            return ask_quantity(command, item, invalid=True)
        draft["quantity_milli"] = qty
    if not draft.get("quantity_milli"):
        return ask_quantity(command, item)
    if command.purchase_date:
        day = business_today().isoformat() if command.purchase_date == "today" else command.purchase_date
        if day == "invalid" or day > business_today().isoformat():
            return response(command, "date_error", status="clarify", required="purchase_date", error="INVALID_DATE")
        draft["purchase_date"] = day
    if not draft.get("purchase_date"):
        return response(command, "stock_date", status="clarify", required="purchase_date",
                        card={"kind": "stock", "products": [item]})
    params = {key: draft[key] for key in ("product_id", "quantity_milli", "purchase_date")}
    card = {"kind": "stock_add", "product": item, **params}
    return ready(state, command, "stock_add", params, card, "stock_review",
                 **stock_values(item, command.locale, draft["quantity_milli"]))


def money_turn(conn: sqlite3.Connection, shop: int, state: dict, command: Command, kind: str) -> dict:
    draft = state.setdefault("draft", {"kind": kind})
    if command.quantity is not None and command.amount_paise is None:
        return response(command, "amount", status="clarify", required="amount", error="INVALID_AMOUNT")
    if command.amount_paise:
        draft["amount_paise"] = command.amount_paise
    if command.category and kind == "expense":
        draft["category"] = command.category
    if command.description:
        draft["description"] = command.description
    elif kind == "income" and draft.get("asking_description") and command.intent == "UNKNOWN":
        draft["description"] = command.original.strip()
    if command.payment:
        if command.payment == "credit":
            return response(command, "money_payment", status="clarify", required="money_payment", error="INVALID_PAYMENT")
        draft["payment_method"] = command.payment
    if command.purchase_date:
        day = business_today().isoformat() if command.purchase_date == "today" else command.purchase_date
        if day == "invalid" or not "2000-01-01" <= day <= business_today().isoformat():
            return response(command, "date_error", status="clarify", error="INVALID_DATE")
        draft["transaction_date"] = day
    if not draft.get("amount_paise"):
        return response(command, "amount", status="clarify", required="amount")
    if kind == "expense" and not draft.get("category"):
        return response(command, "category", status="clarify", required="category")
    if kind == "income" and not draft.get("description"):
        draft["asking_description"] = True
        return response(command, "description", status="clarify", required="description")
    if not draft.get("payment_method"):
        return response(command, "money_payment", status="clarify", required="money_payment")
    keys = ("amount_paise", "payment_method", "category", "description")
    params = {key: draft[key] for key in keys if key in draft}
    params["transaction_date"] = draft.get("transaction_date") or business_today().isoformat()
    model = ExpenseEntry if kind == "expense" else IncomeEntry
    model.model_validate({**params, "operation_id": "voice-validation"})
    return ready(state, command, kind, params, {"kind": kind, **params}, f"{kind}_review",
                 total=scaled_text(params["amount_paise"], 2))


def alias_rows(conn: sqlite3.Connection, shop: int, product_id: int) -> list[dict]:
    product_row(conn, shop, product_id, active=False)
    return [dict(row) for row in conn.execute(
        """SELECT a.id, a.alias, a.language, d.created_at FROM product_aliases a
           LEFT JOIN voice_alias_details d ON a.id=d.alias_id
           WHERE a.shop_id=? AND a.product_id=? ORDER BY a.alias COLLATE NOCASE, a.id""", (shop, product_id),
    )]


def alias_preview(conn: sqlite3.Connection, shop: int, state: dict, command: Command,
                  product: int, alias: str, catalogue: Catalogue | None = None) -> dict:
    item = localized_product(conn, shop, product, command.locale)
    clean = normalize_voice(alias)
    if not 2 <= len(alias) <= 72 or not clean or not any(char.isalpha() for char in clean):
        return response(command, "failed", status="error", error="INVALID_ALIAS")
    catalogue = catalogue or load_catalogue(conn, shop)
    matching = catalogue.entries.get(tuple(clean.split()), {})
    spoken = parse_command(alias, command.locale)
    if any(candidate != product for candidate in matching) or spoken.intent in {"CONFIRM_ACTION", "CANCEL_ACTION"}:
        return response(command, "alias_taken", status="error", error="ALIAS_IN_USE")
    return ready(state, command, "alias", {"product_id": product, "alias": alias, "language": command.locale[:2]},
                 {"kind": "alias", "product": item, "alias": alias}, "alias_review", alias=alias, product=item["name"])


def save_alias(conn: sqlite3.Connection, shop: int, params: dict) -> dict:
    product = params["product_id"]
    product_row(conn, shop, product)
    clean = normalize_voice(params["alias"])
    matches = load_catalogue(conn, shop).entries.get(tuple(clean.split()), {})
    if any(candidate != product for candidate in matches):
        raise HTTPException(409, "ALIAS_IN_USE")
    existing = conn.execute(
        "SELECT id FROM product_aliases WHERE shop_id=? AND language=? AND normalized_alias=?",
        (shop, params["language"], clean),
    ).fetchone()
    if existing:
        return {"id": existing[0], **params}
    inserted = conn.execute(
        "INSERT INTO product_aliases (product_id, shop_id, language, alias, normalized_alias) VALUES (?, ?, ?, ?, ?)",
        (product, shop, params["language"], params["alias"], clean),
    ).lastrowid
    conn.execute("INSERT INTO voice_alias_details VALUES (?, ?)", (inserted, now()))
    return {"id": inserted, **params}


def read_answer(conn: sqlite3.Connection, shop: int, command: Command) -> dict:
    if command.intent == "HELP":
        return response(command, "help")
    if command.intent == "GET_TRANSACTION_HISTORY":
        return response(command, "history", card={"kind": "history", "entries": transaction_history(conn, shop)[:8]})
    if command.intent in {"CHECK_LOW_STOCK", "GET_NEAR_EXPIRY"}:
        near = command.intent == "GET_NEAR_EXPIRY"
        inventory = [item for item in search_products(conn, shop)
                     if (item.is_near_expiry if near else item.is_low_stock)]
        products = [{**item.model_dump(), "name": item.localized_names.get(command.locale[:2], item.name)} for item in inventory[:12]]
        return response(command, "near" if near else "low", card={"kind": "stock", "products": products})
    totals = money_summary(conn, shop)
    code, field = {
        "GET_TODAY_SALES": ("sales", "sales_paise"), "GET_TODAY_EXPENSES": ("expenses", "spent_paise"),
        "GET_MONEY_SUMMARY": ("summary", "sales_paise"),
    }[command.intent]
    return response(command, code, card={"kind": "summary", **totals}, total=scaled_text(totals[field], 2))


ERROR_MESSAGES = {
    "INSUFFICIENT_STOCK": "stock_short", "EXPIRED_STOCK": "stock_expired", "INVALID_QUANTITY": "invalid_qty",
    "INVALID_DATE": "date_error", "PRODUCT_NOT_FOUND": "unknown_product", "PRODUCT_ARCHIVED": "unknown_product",
    "ALIAS_IN_USE": "alias_taken", "PRICE_CHANGED": "requote",
}


def business_error(command: Command, error: str) -> dict:
    return response(command, ERROR_MESSAGES.get(error, "failed"), status="error", error=error)


def finalize(conn: sqlite3.Connection, shop: int, state: dict, command: Command, action_id: str | None) -> dict:
    previous = state.get("last_complete")
    if action_id and previous and previous["id"] == action_id:
        return previous["result"]
    pending = state.get("action")
    if not action_id:
        return response(command, "nothing", status="clarify")
    if not pending or pending["id"] != action_id or int(time()) >= pending["until"]:
        if pending and int(time()) >= pending["until"]:
            state.pop("action", None)
            state.pop("draft", None)
        return response(command, "expired", status="error", error="STALE_ACTION")
    kind, params = pending["kind"], pending["params"]
    conn.execute("SAVEPOINT voice_write")
    try:
        if kind == "bill":
            body = BillConfirmation(**params, operation_id=action_id)
            saved = run_once(conn, shop, "confirm_bill", body, lambda: confirm_bill(conn, shop, body))
            state["last_receipt"] = saved
            stocks = [localized_product(conn, shop, line["product_id"], command.locale) for line in saved["items"]]
            result = response(command, "bill_saved", status="saved",
                              card={"kind": "receipt", "receipt": saved, "stocks": stocks},
                              total=scaled_text(saved["total_paise"], 2))
        elif kind == "stock_add":
            body = StockAddition(**params, operation_id=action_id)
            run_once(conn, shop, "add_stock", body, lambda: add_stock(conn, shop, body))
            product = localized_product(conn, shop, body.product_id, command.locale)
            result = response(command, "stock_saved", status="saved", card={"kind": "stock", "products": [product]},
                              **stock_values(product, command.locale))
        elif kind in {"expense", "income"}:
            model, operation = (ExpenseEntry, record_expense) if kind == "expense" else (IncomeEntry, record_income)
            body = model(**params, operation_id=action_id)
            saved = run_once(conn, shop, f"record_{kind}", body, lambda: operation(conn, shop, body))
            result = response(command, "money_saved", status="saved", card={**params, **saved, "kind": kind},
                              total=scaled_text(saved["amount_paise"], 2))
        else:
            body = Operation(operation_id=action_id)
            saved = run_once(conn, shop, "learn_alias", body, lambda: save_alias(conn, shop, params), **params)
            product = localized_product(conn, shop, params["product_id"], command.locale)
            result = response(command, "alias_saved", status="saved", alias=saved["alias"],
                              card={"kind": "aliases", "product": product, "aliases": alias_rows(conn, shop, product["product_id"])})
        conn.execute("RELEASE voice_write")
    except (HTTPException, ValidationError) as exc:
        conn.execute("ROLLBACK TO voice_write")
        conn.execute("RELEASE voice_write")
        state.pop("action", None)
        error = exc.detail if isinstance(exc, HTTPException) else "INVALID_INPUT"
        if error == "PRICE_CHANGED":
            try:
                review = bill_response(conn, shop, state, command)
                return {**review, "message_code": "requote", "message": message("requote", command.locale), "error": error}
            except HTTPException as invalid_quote:
                return business_error(command, invalid_quote.detail)
        return business_error(command, error)
    state.pop("action", None)
    state.pop("draft", None)
    state.pop("choices", None)
    state["last_complete"] = {"id": action_id, "result": result}
    return result


def clear_pending(state: dict) -> None:
    for key in ("action", "draft", "choices"):
        state.pop(key, None)


def interpret(conn: sqlite3.Connection, shop: int, state: dict, command: Command,
              catalogue: Catalogue, *, action_id: str | None = None, selected: int | None = None) -> dict:
    draft_kind = state.get("draft", {}).get("kind")
    if selected is not None:
        choices = state.pop("choices", {})
        item = next((entry for entry in choices.get("items", []) if entry["id"] == selected), None)
        if item is None:
            return response(command, "expired", status="error", error="STALE_CHOICE")
        value = Decimal(choices["quantity"]) if choices["quantity"] is not None else None
        command.intent = choices["intent"]
        command.mentions = [Mention(0, 0, (ProductRef(**item),), value, choices["unit"])]
        command.add_more = choices["more"]
        command.description = choices["description"]
    elif command.intent == "CONFIRM_ACTION":
        pending = state.get("action")
        if not pending and not action_id and draft_kind == "bill":
            return bill_response(conn, shop, state, command)
        return finalize(conn, shop, state, command, action_id)
    elif command.intent == "CANCEL_ACTION":
        clear_pending(state)
        return response(command, "cancelled", status="cancelled")
    else:
        state.pop("choices", None)
    intelligence_prompt = state.pop("intelligence_prompt", None)
    if intelligence_prompt and command.intent == "UNKNOWN" and command.mentions:
        command.intent = intelligence_prompt
    if command.intent in INTELLIGENCE_INTENTS:
        for mention in command.mentions:
            if len(mention.choices) != 1 or mention.quality != "exact":
                return choose(state, command, mention)
        named_query = command.normalized.startswith(("when will ", "how long will "))
        if not command.mentions and (command.intent == "GET_RESTOCK_QUANTITY" or named_query):
            state["intelligence_prompt"] = command.intent
            return ask_product(command, unknown=named_query)
        spoken, card = intelligence_answer(conn, shop, business_today(), command)
        return {**response(command, "help", card=card), "message_code": "intelligence", "message": spoken}
    state.pop("action", None)

    if command.ambiguity:
        code = "payment_conflict" if command.ambiguity == "AMBIGUOUS_PAYMENT" else "invalid_qty"
        return response(command, code, status="clarify", error=command.ambiguity,
                        required="bill_payment" if code == "payment_conflict" and draft_kind == "bill" else "quantity")
    if command.intent in READS:
        return read_answer(conn, shop, command)
    if command.intent in EDIT_INTENTS or (draft_kind == "bill" and command.intent in {"UNKNOWN", "FOLLOW_UP"}):
        return bill_turn(conn, shop, state, command)
    if command.intent == "CHECK_STOCK" or (draft_kind == "stock_query" and command.intent == "UNKNOWN"):
        return stock_query(conn, shop, state, command)
    if command.intent == "ADD_STOCK" or (draft_kind == "stock_add" and command.intent in {"UNKNOWN", "FOLLOW_UP"}):
        if draft_kind != "stock_add":
            state["draft"] = {"kind": "stock_add"}
        return stock_turn(conn, shop, state, command)
    if command.intent in {"RECORD_EXPENSE", "RECORD_INCOME"} or (
        draft_kind in {"expense", "income"} and command.intent in {"UNKNOWN", "FOLLOW_UP"}
    ):
        kind = {"RECORD_EXPENSE": "expense", "RECORD_INCOME": "income"}.get(command.intent, draft_kind)
        if draft_kind != kind:
            state["draft"] = {"kind": kind}
        return money_turn(conn, shop, state, command, kind)
    if command.intent in {"LEARN_ALIAS", "LIST_ALIASES"}:
        if not command.mentions:
            return ask_product(command, unknown=True)
        mention = command.mentions[0]
        if mention.quality != "exact":
            return choose(state, command, mention)
        product_id = mention.choices[0].id
        if command.intent == "LEARN_ALIAS":
            return alias_preview(conn, shop, state, command, product_id, command.description or "", catalogue)
        product = localized_product(conn, shop, product_id, command.locale)
        return response(command, "aliases", card={"kind": "aliases", "product": product, "aliases": alias_rows(conn, shop, product_id)})
    return response(command, "unknown", status="clarify")
