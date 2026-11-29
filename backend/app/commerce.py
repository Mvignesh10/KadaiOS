"""Bill calculations, atomic sales, money records and their read projections."""

from datetime import date, timedelta
import sqlite3

from fastapi import HTTPException

from app.business_time import business_stamp, business_today
from app.operation_schemas import BillConfirmation, BillDraft, BillItem, ExpenseEntry, IncomeEntry
from app.shop_operations import batches, deduct, digest, now, physical_quantity, product_row, validate_quantity


def bill_number(sale_id: int) -> str:
    return f"KOS-{sale_id:06d}"


def quote_bill_items(conn: sqlite3.Connection, shop: int, items: list[BillItem]) -> dict:
    products = set()
    lines = []
    for item in items:
        product = item.product_id
        if product in products:
            raise HTTPException(422, "AMBIGUOUS_PRODUCT")
        products.add(product)
        row = product_row(conn, shop, product)
        quantity = item.quantity_milli
        validate_quantity(row["unit"], quantity)
        available = sum(batch["quantity_milli"] for batch in batches(conn, shop, product, "sellable"))
        if available < quantity:
            code = "EXPIRED_STOCK" if physical_quantity(conn, shop, product) >= quantity else "INSUFFICIENT_STOCK"
            raise HTTPException(409, code)
        price = row["selling_price_paise"]
        lines.append({
            "product_id": product, "product_name": row["name"], "unit": row["unit"],
            "quantity_milli": quantity, "unit_price_paise": price,
            "line_total_paise": (quantity * price + 500) // 1000,
        })
    total = sum(line["line_total_paise"] for line in lines)
    if not 0 < total <= 9_007_199_254_740_991:
        raise HTTPException(422, "INVALID_AMOUNT")
    return {"items": lines, "total_paise": total}


def preview_bill(conn: sqlite3.Connection, shop: int, draft: BillDraft) -> dict:
    if draft.customer_name and draft.payment_method != "credit":
        raise HTTPException(422, "INVALID_INPUT")
    pricing = quote_bill_items(conn, shop, draft.items)
    contents = {"items": pricing["items"], "payment_method": draft.payment_method, "customer_name": draft.customer_name}
    return {**contents, "quote": digest({"shop": shop, **contents}), "total_paise": pricing["total_paise"]}


def confirm_bill(conn: sqlite3.Connection, shop: int, payload: BillConfirmation) -> dict:
    quote = preview_bill(conn, shop, payload)
    if quote["quote"] != payload.quote:
        raise HTTPException(409, "PRICE_CHANGED")
    stamp = now()
    lines = quote["items"]
    sale = conn.execute(
        "INSERT INTO sales (shop_id, occurred_at, description, payment_method, customer_name) VALUES (?, ?, ?, ?, ?)",
        (shop, stamp, ", ".join(line["product_name"] for line in lines), payload.payment_method, payload.customer_name),
    ).lastrowid
    for line in lines:
        product = line["product_id"]
        quantity = line["quantity_milli"]
        conn.execute(
            """INSERT INTO sale_items
               (sale_id, shop_id, product_id, quantity_milli, unit_price_paise, product_name, unit)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (sale, shop, product, quantity, line["unit_price_paise"], line["product_name"], line["unit"]),
        )
        deduct(conn, shop, product, quantity, batches(conn, shop, product, "sellable"), "sale", stamp, sale=sale)
    return get_bill(conn, shop, sale)


def get_bill(conn: sqlite3.Connection, shop: int, sale: int) -> dict:
    row = conn.execute(
        """SELECT s.*, b.shop_name FROM sales s JOIN shops b ON s.shop_id = b.id
           WHERE s.id = ? AND s.shop_id = ?""", (sale, shop),
    ).fetchone()
    if not row:
        raise HTTPException(404, "BILL_NOT_FOUND")
    items = [dict(item) for item in conn.execute(
        """SELECT i.product_id, COALESCE(i.product_name, p.name) AS product_name, COALESCE(i.unit, p.unit) AS unit,
                  i.quantity_milli, i.unit_price_paise, i.line_total_paise
           FROM sale_items i JOIN catalog_products p ON p.id = i.product_id
           WHERE i.shop_id = ? AND i.sale_id = ? ORDER BY i.id""", (shop, sale),
    )]
    total = sum(item["line_total_paise"] for item in items)
    method = row["payment_method"]
    return {**dict(row), "bill_number": bill_number(sale), "items": items, "total_paise": total,
            "received_paise": total if method in {"cash", "upi"} else 0,
            "outstanding_paise": total if method == "credit" else 0}


def day_bounds(period: str) -> tuple[str | None, str | None]:
    if period == "all":
        return None, None
    today = business_today()
    return business_stamp(today - timedelta(days=6 if period == "week" else 0)), business_stamp(today + timedelta(days=1))


def list_bills(conn: sqlite3.Connection, shop: int, query: str, period: str, offset: int) -> list[dict]:
    start, end = day_bounds(period)
    rows = conn.execute(
        """SELECT s.id, s.occurred_at, s.description, s.payment_method, s.customer_name, SUM(i.line_total_paise) AS total_paise
           FROM sales s JOIN sale_items i ON i.shop_id = s.shop_id AND i.sale_id = s.id
           WHERE s.shop_id = :shop AND (:start IS NULL OR s.occurred_at >= :start AND s.occurred_at < :end)
             AND (:q = '' OR instr(lower(s.description), :q) OR instr(lower(COALESCE(s.customer_name, '')), :q)
                  OR instr(lower(printf('KOS-%06d', s.id)), :q))
           GROUP BY s.id ORDER BY s.occurred_at DESC, s.id DESC LIMIT 50 OFFSET :offset""",
        {"shop": shop, "start": start, "end": end, "q": query.strip().lower(), "offset": offset},
    )
    return [{**dict(row), "bill_number": bill_number(row["id"])} for row in rows]


def transaction_stamp(day: date) -> str:
    today = business_today()
    if day > today or day.year < 2000:
        raise HTTPException(422, "INVALID_DATE")
    return now() if day == today else business_stamp(day, 12)


def record_expense(conn: sqlite3.Connection, shop: int, entry: ExpenseEntry) -> dict:
    stamp = transaction_stamp(entry.transaction_date)
    expense_id = conn.execute(
        """INSERT INTO expenses (shop_id, occurred_at, amount_paise, category, description, payment_method)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (shop, stamp, entry.amount_paise, entry.category, entry.description or "", entry.payment_method),
    ).lastrowid
    return {"id": expense_id, "kind": "expense", "occurred_at": stamp, "amount_paise": entry.amount_paise}


def record_income(conn: sqlite3.Connection, shop: int, entry: IncomeEntry) -> dict:
    stamp = transaction_stamp(entry.transaction_date)
    income_id = conn.execute(
        """INSERT INTO other_income (shop_id, occurred_at, amount_paise, description, payment_method)
           VALUES (?, ?, ?, ?, ?)""", (shop, stamp, entry.amount_paise, entry.description, entry.payment_method),
    ).lastrowid
    return {"id": income_id, "kind": "income", "occurred_at": stamp, "amount_paise": entry.amount_paise}


def money_summary(conn: sqlite3.Connection, shop: int, today: date | None = None) -> dict:
    today = today or business_today()
    start, end = business_stamp(today), business_stamp(today + timedelta(days=1))
    params = {"shop": shop, "start": start, "end": end}
    totals = conn.execute(
        """SELECT
             COUNT(DISTINCT CASE WHEN s.occurred_at >= :start AND s.occurred_at < :end THEN s.id END) AS bill_count,
             COALESCE(SUM(CASE WHEN s.occurred_at >= :start AND s.occurred_at < :end THEN i.line_total_paise END), 0) AS sales,
             COALESCE(SUM(CASE WHEN s.occurred_at >= :start AND s.occurred_at < :end AND s.payment_method = 'cash'
                               THEN i.line_total_paise END), 0) AS cash,
             COALESCE(SUM(CASE WHEN s.occurred_at >= :start AND s.occurred_at < :end AND s.payment_method = 'upi'
                               THEN i.line_total_paise END), 0) AS upi,
             COALESCE(SUM(CASE WHEN s.payment_method = 'credit' THEN i.line_total_paise END), 0) AS outstanding
           FROM sales s JOIN sale_items i ON i.shop_id = s.shop_id AND i.sale_id = s.id WHERE s.shop_id = :shop""",
        params,
    ).fetchone()
    income = conn.execute(
        """SELECT COALESCE(SUM(amount_paise), 0) AS total,
                  COALESCE(SUM(CASE WHEN payment_method = 'cash' THEN amount_paise END), 0) AS cash
           FROM other_income WHERE shop_id = :shop AND occurred_at >= :start AND occurred_at < :end""",
        params,
    ).fetchone()
    expense = conn.execute(
        """SELECT COALESCE(SUM(amount_paise), 0) AS total,
                  COALESCE(SUM(CASE WHEN payment_method = 'cash' THEN amount_paise END), 0) AS cash
           FROM expenses WHERE shop_id = :shop AND occurred_at >= :start AND occurred_at < :end""",
        params,
    ).fetchone()
    legacy = conn.execute(
        "SELECT sales_paise, expenses_paise FROM legacy_daily_totals WHERE shop_id = ? AND metric_date = ?",
        (shop, today.isoformat()),
    ).fetchone()
    received = totals["cash"] + totals["upi"] + income["total"]
    return {
        "business_date": today.isoformat(),
        "bill_count": totals["bill_count"],
        "sales_paise": totals["sales"] + (legacy["sales_paise"] if legacy else 0),
        "received_paise": received,
        "spent_paise": expense["total"] + (legacy["expenses_paise"] if legacy else 0),
        "outstanding_paise": totals["outstanding"],
        "other_income_paise": income["total"],
        "cash_receipts_paise": totals["cash"] + income["cash"],
        "upi_receipts_paise": totals["upi"] + income["total"] - income["cash"],
        "net_cash_paise": totals["cash"] + income["cash"] - expense["cash"],
        "net_flow_paise": received - expense["total"],
    }


def transaction_history(
    conn: sqlite3.Connection, shop: int, kind: str = "all", period: str = "all", offset: int = 0,
    *, financial_only: bool = False, product_id: int | None = None,
) -> list[dict]:
    start, end = day_bounds(period)
    entries = conn.execute(
        """WITH entries AS (
               SELECT s.id, 'sale' kind, s.occurred_at, s.description title, s.payment_method,
                      SUM(i.line_total_paise) amount_paise, NULL quantity_milli, NULL unit, NULL subtype
               FROM sales s JOIN sale_items i ON i.shop_id = s.shop_id AND i.sale_id = s.id
               WHERE s.shop_id = :shop AND (:product IS NULL OR EXISTS (
                   SELECT 1 FROM sale_items match WHERE match.shop_id = s.shop_id
                     AND match.sale_id = s.id AND match.product_id = :product
               )) GROUP BY s.id
               UNION ALL
               SELECT id, 'expense', occurred_at, description, payment_method, amount_paise, NULL, NULL, category
               FROM expenses WHERE shop_id = :shop
               UNION ALL
               SELECT id, 'income', occurred_at, description, payment_method, amount_paise, NULL, NULL, NULL
               FROM other_income WHERE shop_id = :shop
               UNION ALL
               SELECT m.id, 'inventory', m.occurred_at, COALESCE(i.display_name, p.name), NULL,
                      NULL, m.quantity_delta_milli, p.unit, COALESCE(m.reason, m.kind)
               FROM stock_movements m JOIN shop_inventory i ON i.shop_id = m.shop_id AND i.product_id = m.product_id
               JOIN catalog_products p ON p.id = m.product_id
               WHERE m.shop_id = :shop AND NOT :financial_only
           )
           SELECT * FROM entries WHERE (:kind = 'all' OR kind = :kind)
               AND (:product IS NULL OR kind = 'sale')
               AND (:start IS NULL OR occurred_at >= :start AND occurred_at < :end)
           ORDER BY occurred_at DESC, kind, id DESC LIMIT 50 OFFSET :offset""",
        {"shop": shop, "kind": kind, "start": start, "end": end, "offset": offset,
         "financial_only": financial_only, "product": product_id},
    )
    return [dict(row) for row in entries]
