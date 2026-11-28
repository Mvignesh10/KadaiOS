"""Shop-scoped inventory actions. Call writes inside an immediate transaction."""

from datetime import date, datetime, timezone
from hashlib import sha256
import json
import sqlite3
from unicodedata import normalize

from fastapi import HTTPException

from app.business_time import business_today, utc_stamp
from app.inventory import list_stock
from app.operation_schemas import Operation, ProductCreate, ProductUpdate, StockAddition, StockAdjustment
from app.schemas import InventoryResponse

FRACTIONAL_UNITS = {"kg", "g", "l", "ml"}
CATEGORY_ALIASES = {
    "groceries": "grocery", "grains": "grocery", "pulses": "grocery",
    "bakery": "snacks", "produce": "vegetables",
}


def now() -> str:
    return utc_stamp(datetime.now(timezone.utc))


def digest(data: dict) -> str:
    return sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def run_once(conn: sqlite3.Connection, shop: int, kind: str, payload: Operation, action, **context) -> dict:
    request_hash = digest({"payload": payload.model_dump(mode="json"), **context})
    previous = conn.execute(
        "SELECT * FROM operation_receipts WHERE shop_id = ? AND operation_id = ?", (shop, payload.operation_id),
    ).fetchone()
    if previous:
        if previous["operation_kind"] != kind or previous["request_hash"] != request_hash:
            raise HTTPException(409, "DUPLICATE_OPERATION")
        return json.loads(previous["result_json"])
    result = action()
    conn.execute(
        "INSERT INTO operation_receipts VALUES (?, ?, ?, ?, ?)",
        (shop, payload.operation_id, kind, request_hash, json.dumps(result, ensure_ascii=False)),
    )
    return result


def product_row(conn: sqlite3.Connection, shop: int, product: int, *, active: bool = True) -> sqlite3.Row:
    row = conn.execute(
        """SELECT i.*, COALESCE(i.display_name, p.name) AS name, p.name AS original_name, p.unit
           FROM shop_inventory i JOIN catalog_products p ON p.id = i.product_id
           WHERE i.shop_id = ? AND i.product_id = ?""", (shop, product),
    ).fetchone()
    if not row:
        raise HTTPException(404, "PRODUCT_NOT_FOUND")
    if active and row["archived_at"]:
        raise HTTPException(409, "PRODUCT_ARCHIVED")
    return row


def normalized(value: str) -> str:
    return normalize("NFKC", " ".join(value.split())).casefold()


def search_products(
    conn: sqlite3.Connection, shop: int, query: str = "", category: str | None = None, status: str | None = None,
) -> list[InventoryResponse]:
    needle = normalized(query)
    aliases: dict[int, list[str]] = {}
    if needle:
        for row in conn.execute(
            """SELECT a.product_id, a.alias FROM product_aliases a
               JOIN shop_inventory i ON i.product_id = a.product_id AND i.shop_id = ?
               WHERE (a.shop_id IS NULL OR a.shop_id = ?) AND (i.display_name IS NULL OR a.shop_id IS NOT NULL)""",
            (shop, shop),
        ):
            aliases.setdefault(row["product_id"], []).append(row["alias"])
    matches = []
    for item in list_stock(conn, shop, business_today()):
        group = item.category.lower()
        if category and CATEGORY_ALIASES.get(group, group) != category:
            continue
        if status and not {
            "low": item.is_low_stock and item.available_quantity_milli > 0,
            "out": item.available_quantity_milli == 0,
            "near": item.is_near_expiry,
            "expired": item.expired_quantity_milli > 0,
        }[status]:
            continue
        if needle and not any(needle in normalized(value) for value in (
            item.name, item.barcode or "", *aliases.get(item.product_id, []),
        )):
            continue
        matches.append(item)
    return matches


def validate_quantity(unit: str, quantity: int) -> None:
    if unit not in FRACTIONAL_UNITS and quantity % 1000:
        raise HTTPException(422, "INVALID_QUANTITY")


def validate_dates(purchase: date, expiry: date | None) -> None:
    if purchase > business_today() or (expiry and expiry < purchase):
        raise HTTPException(422, "INVALID_DATE")


def validate_product_identity(
    conn: sqlite3.Connection, shop: int, payload: ProductUpdate, product_id: int | None = None,
) -> None:
    for item in list_stock(conn, shop, business_today()):
        if item.product_id == product_id:
            continue
        if normalized(payload.name) == normalized(item.name):
            raise HTTPException(409, "AMBIGUOUS_PRODUCT")
        if payload.barcode and item.barcode == payload.barcode:
            raise HTTPException(409, "BARCODE_IN_USE")


def physical_quantity(conn: sqlite3.Connection, shop: int, product: int) -> int:
    return conn.execute(
        "SELECT COALESCE(SUM(quantity_milli), 0) FROM inventory_batches WHERE shop_id = ? AND product_id = ?",
        (shop, product),
    ).fetchone()[0]


def move(
    conn: sqlite3.Connection, shop: int, product: int, batch: int, kind: str, delta: int,
    previous: int, stamp: str, *, sale: int | None = None, reason: str | None = None,
) -> None:
    conn.execute(
        """INSERT INTO stock_movements
           (shop_id, product_id, batch_id, sale_id, occurred_at, kind, quantity_delta_milli, reason,
            previous_quantity_milli, updated_quantity_milli)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (shop, product, batch, sale, stamp, kind, delta, reason, previous, previous + delta),
    )


def add_batch(
    conn: sqlite3.Connection, shop: int, product: int, quantity: int, purchase: date,
    expiry: date | None, price: int | None, kind: str, *, reason: str | None = None,
) -> int:
    previous = physical_quantity(conn, shop, product)
    batch_id = conn.execute(
        """INSERT INTO inventory_batches
           (shop_id, product_id, quantity_milli, purchase_date, expiry_date, purchase_price_paise)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (shop, product, quantity, purchase.isoformat(), expiry.isoformat() if expiry else None, price),
    ).lastrowid
    move(conn, shop, product, batch_id, kind, quantity, previous, now(), reason=reason)
    return batch_id


def create_product(conn: sqlite3.Connection, shop: int, payload: ProductCreate) -> dict:
    validate_product_identity(conn, shop, payload)
    validate_quantity(payload.unit, payload.low_stock_threshold_milli)
    validate_quantity(payload.unit, payload.opening_stock_milli)
    today = business_today()
    validate_dates(today, payload.expiry_date)
    if payload.expiry_date and not payload.opening_stock_milli:
        raise HTTPException(422, "INVALID_QUANTITY")
    product_id = conn.execute(
        "INSERT INTO catalog_products (name, category, unit) VALUES (?, ?, ?)",
        (payload.name, payload.category, payload.unit),
    ).lastrowid
    conn.execute(
        """INSERT INTO shop_inventory (shop_id, product_id, purchase_price_paise,
                   selling_price_paise, low_stock_threshold_milli, barcode_override)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (shop, product_id, payload.purchase_price_paise, payload.selling_price_paise,
         payload.low_stock_threshold_milli, payload.barcode),
    )
    if payload.opening_stock_milli:
        add_batch(conn, shop, product_id, payload.opening_stock_milli, today, payload.expiry_date,
                  payload.purchase_price_paise, "opening")
    return {"product_id": product_id}


def update_product(conn: sqlite3.Connection, shop: int, product: int, payload: ProductUpdate) -> dict:
    row = product_row(conn, shop, product)
    validate_product_identity(conn, shop, payload, product)
    validate_quantity(row["unit"], payload.low_stock_threshold_milli)
    conn.execute(
        """UPDATE shop_inventory SET display_name = ?, category_override = ?, barcode_override = ?,
                   purchase_price_paise = ?, selling_price_paise = ?, low_stock_threshold_milli = ?, updated_at = ?
           WHERE shop_id = ? AND product_id = ?""", (
            None if payload.name == row["original_name"] else payload.name, payload.category, payload.barcode or "",
            payload.purchase_price_paise, payload.selling_price_paise, payload.low_stock_threshold_milli,
            now(), shop, product,
        ),
    )
    return {"product_id": product}


def archive_product(conn: sqlite3.Connection, shop: int, product: int) -> dict:
    row = product_row(conn, shop, product, active=False)
    if physical_quantity(conn, shop, product):
        raise HTTPException(409, "ARCHIVE_HAS_STOCK")
    if not row["archived_at"]:
        stamp = now()
        conn.execute("UPDATE shop_inventory SET archived_at = ?, updated_at = ? WHERE shop_id = ? AND product_id = ?",
                     (stamp, stamp, shop, product))
    return {"product_id": product}


def add_stock(conn: sqlite3.Connection, shop: int, payload: StockAddition) -> dict:
    row = product_row(conn, shop, payload.product_id)
    validate_quantity(row["unit"], payload.quantity_milli)
    validate_dates(payload.purchase_date, payload.expiry_date)
    batch = add_batch(conn, shop, payload.product_id, payload.quantity_milli, payload.purchase_date,
                      payload.expiry_date, payload.purchase_price_paise, "purchase")
    if payload.purchase_price_paise is not None:
        conn.execute(
            "UPDATE shop_inventory SET purchase_price_paise = ?, updated_at = ? WHERE shop_id = ? AND product_id = ?",
            (payload.purchase_price_paise, now(), shop, payload.product_id),
        )
    return {"product_id": payload.product_id, "batch_id": batch}


def batches(conn: sqlite3.Connection, shop: int, product: int, condition: str) -> list[sqlite3.Row]:
    # Conditions are selected from fixed SQL fragments; user data is bound separately.
    expiry_condition = {
        "sellable": "AND (expiry_date IS NULL OR expiry_date >= :today)",
        "expired": "AND expiry_date < :today",
        "physical": "",
    }[condition]
    return conn.execute(
        f"""SELECT * FROM inventory_batches WHERE shop_id = :shop AND product_id = :product
              AND quantity_milli > 0 {expiry_condition}
            ORDER BY expiry_date IS NULL, expiry_date, purchase_date, id""",
        {"shop": shop, "product": product, "today": business_today().isoformat()},
    ).fetchall()


def deduct(
    conn: sqlite3.Connection, shop: int, product: int, quantity: int, rows: list[sqlite3.Row],
    kind: str, stamp: str, *, sale: int | None = None, reason: str | None = None,
) -> None:
    if sum(row["quantity_milli"] for row in rows) < quantity:
        raise HTTPException(409, "INSUFFICIENT_STOCK")
    previous = physical_quantity(conn, shop, product)
    for row in rows:
        consumed = min(quantity, row["quantity_milli"])
        conn.execute("UPDATE inventory_batches SET quantity_milli = quantity_milli - ? WHERE id = ?",
                     (consumed, row["id"]))
        move(conn, shop, product, row["id"], kind, -consumed, previous, stamp, sale=sale, reason=reason)
        previous -= consumed
        quantity -= consumed
        if not quantity:
            break


def adjust_stock(conn: sqlite3.Connection, shop: int, payload: StockAdjustment) -> dict:
    product = payload.product_id
    row = product_row(conn, shop, product)
    validate_quantity(row["unit"], payload.quantity_milli)
    before = physical_quantity(conn, shop, product)
    delta = payload.quantity_milli - before if payload.mode == "set" else -payload.quantity_milli
    if not delta or (delta > 0 and payload.reason not in {"recount", "other"}):
        raise HTTPException(422, "INVALID_QUANTITY")
    if delta > 0:
        add_batch(conn, shop, product, delta, business_today(), None, None, "adjustment", reason=payload.reason)
    else:
        rows = batches(conn, shop, product, "expired" if payload.reason == "expired" else "physical")
        deduct(conn, shop, product, -delta, rows, "adjustment", now(), reason=payload.reason)
    return {"product_id": product, "previous_quantity_milli": before, "updated_quantity_milli": before + delta}


def inventory_movements(conn: sqlite3.Connection, shop: int, product: int | None = None) -> list[dict]:
    return [dict(row) for row in conn.execute(
        """SELECT m.*, COALESCE(i.display_name, p.name) AS product_name, p.unit
           FROM stock_movements m JOIN shop_inventory i ON i.shop_id = m.shop_id AND i.product_id = m.product_id
           JOIN catalog_products p ON p.id = i.product_id
           WHERE m.shop_id = :shop AND (:product IS NULL OR m.product_id = :product)
           ORDER BY m.occurred_at DESC, m.id DESC LIMIT 100""", {"shop": shop, "product": product},
    )]


def product_details(conn: sqlite3.Connection, shop: int, product: int) -> dict:
    product_row(conn, shop, product, active=False)
    item = next(item for item in list_stock(conn, shop, business_today(), include_archived=True)
                if item.product_id == product)
    inventory_batches = conn.execute(
        """SELECT *, COALESCE(expiry_date < ?, 0) AS is_expired FROM inventory_batches
           WHERE shop_id = ? AND product_id = ? ORDER BY quantity_milli = 0, expiry_date IS NULL, expiry_date, id""",
        (business_today().isoformat(), shop, product),
    )
    return {"product": item.model_dump(), "batches": [dict(row) for row in inventory_batches],
            "movements": inventory_movements(conn, shop, product)}
