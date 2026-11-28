"""One-time projection of Step 6 records into the new integer-valued tables."""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
import sqlite3

from app.business_time import utc_stamp


def scaled(value: float, factor: int) -> int:
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Legacy inventory or money has an invalid negative or non-finite value")
    return int((amount * factor).to_integral_value(rounding=ROUND_HALF_UP))


def migrate_inventory(conn: sqlite3.Connection) -> None:
    step = "inventory_v1"
    if conn.execute("SELECT 1 FROM initialization_steps WHERE name = ?", (step,)).fetchone():
        return

    for row in conn.execute("SELECT * FROM products ORDER BY id"):
        product_id, shop_id = row["id"], row["shop_id"]
        quantity = scaled(row["quantity"], 1000)
        conn.execute(
            "INSERT INTO catalog_products (id, name, category, unit, created_at) VALUES (?, ?, ?, ?, ?)",
            (product_id, row["name"], row["category"], row["unit"], row["created_at"]),
        )
        conn.execute(
            "INSERT INTO shop_inventory VALUES (?, ?, ?, ?, ?, ?)",
            (shop_id, product_id, scaled(row["purchase_price"], 100), scaled(row["selling_price"], 100),
             scaled(row["stock_threshold"], 1000), row["created_at"]),
        )
        created = datetime.fromisoformat(row["created_at"]).replace(tzinfo=timezone.utc)
        expiry = row["expiry_date"]
        # Old records had no receipt date. Use a snapshot date consistent with the saved expiry.
        purchase = min(created.date().isoformat(), expiry) if expiry else created.date().isoformat()
        batch = conn.execute(
            """INSERT INTO inventory_batches (shop_id, product_id, quantity_milli, purchase_date, expiry_date)
               VALUES (?, ?, ?, ?, ?)""",
            (shop_id, product_id, quantity, purchase, expiry),
        )
        if quantity:
            conn.execute(
                """INSERT INTO stock_movements
                   (shop_id, product_id, batch_id, occurred_at, kind, quantity_delta_milli)
                   VALUES (?, ?, ?, ?, 'opening', ?)""",
                (shop_id, product_id, batch.lastrowid, utc_stamp(created), quantity),
            )

    conn.executemany(
        "INSERT INTO legacy_daily_totals VALUES (?, ?, ?, ?)",
        ((row["shop_id"], row["metric_date"], scaled(row["today_sales"], 100), scaled(row["today_expenses"], 100))
         for row in conn.execute("SELECT * FROM daily_metrics")),
    )
    conn.execute("INSERT INTO initialization_steps(name) VALUES (?)", (step,))
