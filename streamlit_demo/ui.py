"""Business forms and read views for the Interactive Web Demo."""

from datetime import datetime
from decimal import Decimal
from typing import get_args
from uuid import uuid4

import streamlit as st

from app.business_time import KOLKATA, business_today
from app.operation_schemas import Category, ExpenseCategory, Unit
from app.shop_operations import CATEGORY_ALIASES, FRACTIONAL_UNITS
from backend_adapter import DemoError


def rupees(paise):
    return "—" if paise is None else f"₹{Decimal(paise) / 100:,.2f}"


def qty(milli):
    return "—" if milli is None else f"{Decimal(milli) / 1000:,.3f}".rstrip("0").rstrip(".")


def scaled(number, scale):
    return int(Decimal(str(number)) * scale)


def local_time(value):
    return datetime.fromisoformat(value).astimezone(KOLKATA).strftime("%d %b %Y %H:%M")


class ShopUI:
    def __init__(self, demo, shop, language, translate, state):
        self.demo, self.shop, self.language, self.t, self.state = demo, shop, language, translate, state

    def api(self, route, *, method="GET", data=None, params=None):
        return self.demo.call(method, f"/api/{route}", shop=self.shop, data=data, params=params)

    def name(self, row):
        return row.get("localized_names", {}).get(self.language, row["name"])

    def unit(self, code):
        return self.t("ops.box" if code == "box" else f"unit.{code}")

    def table(self, rows):
        if rows:
            st.dataframe(rows, hide_index=True)
        else:
            st.caption(self.t("ops.empty"))

    def number(self, key, *, value=0, unit=None, minimum=0, widget_key=None):
        if unit and unit not in FRACTIONAL_UNITS:
            return st.number_input(self.t(key), min_value=int(minimum), max_value=1_000_000,
                                   value=int(value), key=widget_key)
        return st.number_input(self.t(key), min_value=float(minimum), max_value=1_000_000.0,
                               value=float(value), step=0.001 if unit else 0.01,
                               format="%.3f" if unit else "%.2f", key=widget_key)

    def choices(self, key, options, *, index=0, widget_key=None):
        return st.selectbox(self.t(key), options, index=index, key=widget_key,
                            format_func=lambda option: self.t(f"ops.{option}"))

    def stage(self, slot, description, route, data, method="POST"):
        self.state[slot] = (description, route, {**data, "operation_id": uuid4().hex}, method)
        st.rerun()

    def review(self, slot, *, confirm="ops.confirm", on_saved=None):
        description, route, payload, method = self.state[slot]
        st.info(self.t("ops.review"))
        if description:
            st.text(description)
        if st.button(self.t(confirm), type="primary", key=f"confirm_{slot}"):
            result = self.api(route, method=method, data=payload)
            self.state.pop(slot)
            if on_saved:
                on_saved(result)
            self.state["notice"] = "saved"
            st.rerun()
        if st.button(self.t("ops.cancel"), key=f"cancel_{slot}"):
            self.state.pop(slot)
            st.rerun()


def product_picker(ui, inventory, key):
    products = {row["product_id"]: row for row in inventory}
    choice = st.selectbox(ui.t("ops.product"), list(products), key=key,
                          format_func=lambda product: ui.name(products[product]))
    return products[choice]


def product_form(ui, item=None):
    t = ui.t
    product_id = item["product_id"] if item else None
    slot = f"product_{product_id}"
    if slot in ui.state:
        ui.review(slot)
        return
    # Select the unit outside the form so integer/fractional controls update immediately.
    unit = item["unit"] if item else st.selectbox(t("ops.unit"), get_args(Unit), format_func=ui.unit)
    group = item["category"].lower() if item else "grocery"
    categories = get_args(Category)
    group = CATEGORY_ALIASES.get(group, group)
    with st.form(f"{slot}_{unit}"):
        name = st.text_input(t("ops.productName"), value=item["name"] if item else "", max_chars=100)
        category = ui.choices("ops.category", categories, index=categories.index(group) if group in categories else 0)
        purchase = ui.number("ops.buyPrice", value=item["purchase_price_paise"] / 100 if item else 0)
        selling = ui.number("ops.sellPrice", value=item["selling_price_paise"] / 100 if item else 1, minimum=0.01)
        threshold = ui.number("ops.threshold", value=item["low_stock_threshold_milli"] / 1000 if item else 5, unit=unit)
        data = {"name": name, "category": category, "purchase_price_paise": scaled(purchase, 100),
                "selling_price_paise": scaled(selling, 100), "low_stock_threshold_milli": scaled(threshold, 1000)}
        if item:
            data["barcode"] = item["barcode"]
        else:
            opening = ui.number("ops.opening", unit=unit)
            expiry = st.date_input(t("ops.expiryOptional"), value=None)
            data.update(unit=unit, opening_stock_milli=scaled(opening, 1000), expiry_date=expiry.isoformat() if expiry else None)
        if st.form_submit_button(t("ops.review")):
            ui.stage(slot, f"{name} · {rupees(data['selling_price_paise'])}", f"products/{product_id}" if item else "products",
                     data, method="PUT" if item else "POST")


def restock_form(ui, item):
    t = ui.t
    product = item["product_id"]
    slot = f"restock_{product}"
    if slot in ui.state:
        ui.review(slot)
        return
    with st.form(slot):
        quantity = ui.number("ops.quantity", unit=item["unit"], minimum=0.001 if item["unit"] in FRACTIONAL_UNITS else 1, value=1)
        price = ui.number("ops.buyPrice", value=item["purchase_price_paise"] / 100)
        purchased = st.date_input(t("ops.purchaseDate"), value=business_today())
        expiry = st.date_input(t("ops.expiryOptional"), value=None)
        if st.form_submit_button(t("ops.review")):
            ui.stage(slot, f"{ui.name(item)} · {qty(scaled(quantity, 1000))} {ui.unit(item['unit'])}", "inventory/add", {
                "product_id": product, "quantity_milli": scaled(quantity, 1000), "purchase_price_paise": scaled(price, 100),
                "purchase_date": purchased.isoformat(), "expiry_date": expiry.isoformat() if expiry else None,
            })


def stock(ui, on_alias):
    t = ui.t
    inventory = ui.api("inventory/search")
    mode = st.radio(t("ops.products"), ("ops.products", "ops.addProduct"), horizontal=True, format_func=t)
    if mode == "ops.addProduct":
        product_form(ui)
        return
    ui.table([{t("ops.product"): ui.name(row), t("ops.available"): f"{qty(row['available_quantity_milli'])} {ui.unit(row['unit'])}",
               t("ops.sellPrice"): rupees(row["selling_price_paise"])} for row in inventory])
    if not inventory:
        return
    item = product_picker(ui, inventory, "stock_product")
    details = ui.api(f"products/{item['product_id']}")
    tabs = st.tabs([t(key) for key in ("ops.batches", "ops.addStock", "ops.editProduct", "assist.nickname")])
    with tabs[0]:
        ui.table([{t("ops.quantity"): qty(row["quantity_milli"]), t("ops.purchaseDate"): row["purchase_date"],
                   t("ops.expiry"): row["expiry_date"] or t("ops.noExpiry"),
                   t("ops.status"): t("attention.expired") if row["is_expired"] else "—",
                   t("ops.buyPrice"): rupees(row["purchase_price_paise"])} for row in details["batches"]])
    with tabs[1]:
        restock_form(ui, item)
    with tabs[2]:
        product_form(ui, item)
    with tabs[3]:
        product_id = item["product_id"]
        ui.table([{t("assist.nickname"): row["alias"], t("language.title"): row["language"]}
                  for row in ui.api(f"products/{product_id}/aliases")])
        with st.form(f"alias_{product_id}"):
            alias = st.text_input(t("assist.nickname"), max_chars=72)
            if st.form_submit_button(t("assist.teach")):
                on_alias(product_id, alias)


def bill_items(ui, rows):
    t = ui.t
    ui.table([{t("ops.product"): row.get("display_name", row["product_name"]),
               t("ops.quantity"): f"{qty(row['quantity_milli'])} {ui.unit(row['unit'])}",
               t("ops.sellPrice"): rupees(row["unit_price_paise"]), t("ops.lineTotal"): rupees(row["line_total_paise"])}
              for row in rows])


def receipt(ui, bill):
    t = ui.t
    st.subheader(t("ops.receipt"))
    st.text(f"{bill['bill_number']} · {local_time(bill['occurred_at'])}")
    bill_items(ui, bill["items"])
    st.metric(t("ops.total"), rupees(bill["total_paise"]))
    st.caption(f"{t('ops.payment')} · {t('ops.' + bill['payment_method'])}")


def bills(ui):
    t = ui.t
    if "receipt" in ui.state:
        with st.expander(t("ops.receipt"), expanded=True):
            receipt(ui, ui.api(f"sales/{ui.state['receipt']}"))
            if st.button(t("common.close"), key="close_receipt"):
                ui.state.pop("receipt")
                st.rerun()
    mode = st.radio(t("nav.bills"), ("billing.create", "ops.billHistory"), horizontal=True, format_func=t)
    if mode == "ops.billHistory":
        history(ui, bills_only=True)
        return
    products = ui.api("inventory/search")
    if not products:
        st.info(t("ops.empty"))
        return
    cart = ui.state.setdefault("cart", {})
    if "bill_review" in ui.state:
        preview = ui.state["bill_preview"]
        bill_items(ui, preview["items"])
        st.metric(t("ops.total"), rupees(preview["total_paise"]))
        st.caption(t("ops." + preview["payment_method"]))

        def saved(result):
            ui.state["receipt"] = result["id"]
            cart.clear()

        ui.review("bill_review", confirm="ops.confirmBill", on_saved=saved)
        return
    item = product_picker(ui, products, "bill_product")
    pid, unit = item["product_id"], item["unit"]
    amount = ui.number("ops.quantity", value=cart.get(pid, 1000) / 1000, unit=unit, widget_key=f"bill_qty_{pid}")
    if st.button(t("cart_update")):
        if amount <= 0:
            st.error(t("ops.errQty"))
        elif pid not in cart and len(cart) >= 100:
            st.error(t("ops.errInput"))
        else:
            cart[pid] = scaled(amount, 1000)
    names = {row["product_id"]: row for row in products}
    for product, quantity in list(cart.items()):
        row = names.get(product)
        if row:
            st.text(f"{ui.name(row)} · {qty(quantity)} {ui.unit(row['unit'])}")
        if st.button(t("ops.remove"), key=f"cart_remove_{product}"):
            cart.pop(product)
            st.rerun()
    payment = ui.choices("ops.payment", ("cash", "upi", "credit"))
    if payment == "upi":
        st.caption(t("ops.upiNote"))
    if st.button(t("ops.billPreview"), type="primary", disabled=not cart):
        body = {"items": [{"product_id": product, "quantity_milli": quantity} for product, quantity in cart.items()],
                "payment_method": payment}
        preview = ui.api("sales/preview", method="POST", data=body)
        ui.state["bill_preview"] = preview
        ui.stage("bill_review", None, "sales/confirm", {**body, "quote": preview["quote"]})


def money(ui):
    t = ui.t
    summary = ui.api("money/summary")
    metrics(ui, summary, {"ops.receivedToday": "received_paise", "ops.spentToday": "spent_paise",
                          "ops.netFlow": "net_flow_paise", "ops.outstanding": "outstanding_paise"})
    if "money_review" in ui.state:
        ui.review("money_review")
        return
    mode = st.radio(t("ops.type"), ("ops.recordExpense", "ops.recordIncome"), horizontal=True, format_func=t)
    expense = mode == "ops.recordExpense"
    with st.form("money_entry"):
        amount = ui.number("ops.amount", minimum=0.01, value=1)
        payment = ui.choices("ops.payment", ("cash", "upi"), widget_key="money_payment")
        day = st.date_input(t("ops.date"), value=business_today())
        category = ui.choices("ops.category", get_args(ExpenseCategory)) if expense else None
        if st.form_submit_button(t("ops.review")):
            body = {"amount_paise": scaled(amount, 100), "payment_method": payment, "transaction_date": day.isoformat()}
            if expense:
                body["category"] = category
            else:
                body["description"] = t("ops.income")
            ui.stage("money_review", f"{t(mode)} · {rupees(body['amount_paise'])} · {t('ops.' + payment)}",
                     "expenses" if expense else "income", body)


def metrics(ui, data, fields):
    # Two columns keep the most important business numbers readable on a phone.
    columns = st.columns(2)
    for index, (label, field) in enumerate(fields.items()):
        columns[index % 2].metric(ui.t(label), rupees(data[field]))


def transaction_table(ui, rows):
    t = ui.t
    types = {"sale": "activity.sale", "expense": "activity.expense", "income": "ops.income", "inventory": "ops.inventory"}
    ui.table([{t("ops.date"): local_time(row["occurred_at"]), t("ops.type"): t(types[row["kind"]]),
               t("ops.description"): row["title"],
               t("ops.amount"): rupees(row["amount_paise"]) if row["amount_paise"] is not None else
               f"{qty(row['quantity_milli'])} {ui.unit(row['unit'])}"}
              for row in rows])


def history(ui, bills_only=False):
    t = ui.t
    period = st.selectbox(t("ops.period"), ("all", "today", "week"), format_func=lambda key: t(f"ops.{key}"))
    kind = "sale" if bills_only else st.selectbox(
        t("ops.type"), ("all", "sale", "expense", "income", "inventory"),
        format_func=lambda key: t({"sale": "activity.sale", "expense": "activity.expense"}.get(key, f"ops.{key}")),
    )
    page = st.number_input(t("page_number"), min_value=1, step=1, key=f"history_{bills_only}_{period}_{kind}")
    rows = ui.api("transactions", params={"kind": kind, "period": period, "offset": (page - 1) * 50})
    transaction_table(ui, rows)
    sales = [row["id"] for row in rows if row["kind"] == "sale"]
    if sales:
        choices = {row["id"]: row for row in rows if row["kind"] == "sale"}
        sid = st.selectbox(t("ops.receipt"), sales, index=None,
                           format_func=lambda sale: f"{local_time(choices[sale]['occurred_at'])} · {rupees(choices[sale]['amount_paise'])} · #{sale}")
        if sid is not None:
            receipt(ui, ui.api(f"sales/{sid}"))
