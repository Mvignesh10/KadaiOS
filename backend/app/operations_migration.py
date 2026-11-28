"""Add Phase 2 fields without resetting existing shop records."""

import sqlite3


def migrate_operations(conn: sqlite3.Connection) -> None:
    name = "core_business_operations_v1"
    if conn.execute("SELECT 1 FROM initialization_steps WHERE name = ?", (name,)).fetchone():
        return

    for statement in (
        "ALTER TABLE shop_inventory ADD COLUMN display_name TEXT",
        "ALTER TABLE shop_inventory ADD COLUMN category_override TEXT",
        "ALTER TABLE shop_inventory ADD COLUMN barcode_override TEXT",
        "ALTER TABLE shop_inventory ADD COLUMN archived_at TEXT",
        "ALTER TABLE inventory_batches ADD COLUMN purchase_price_paise INTEGER CHECK (purchase_price_paise >= 0)",
        "ALTER TABLE sales ADD COLUMN payment_method TEXT CHECK (payment_method IN ('cash', 'upi', 'credit'))",
        "ALTER TABLE sales ADD COLUMN customer_name TEXT",
        "ALTER TABLE sale_items ADD COLUMN product_name TEXT",
        "ALTER TABLE sale_items ADD COLUMN unit TEXT",
        "ALTER TABLE expenses ADD COLUMN payment_method TEXT CHECK (payment_method IN ('cash', 'upi'))",
        "ALTER TABLE stock_movements ADD COLUMN reason TEXT",
        "ALTER TABLE stock_movements ADD COLUMN previous_quantity_milli INTEGER",
        "ALTER TABLE stock_movements ADD COLUMN updated_quantity_milli INTEGER",
        """UPDATE sale_items SET (product_name, unit) =
               (SELECT name, unit FROM catalog_products WHERE id = sale_items.product_id)""",
        """CREATE TABLE other_income (
               id INTEGER PRIMARY KEY,
               shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
               occurred_at TEXT NOT NULL,
               amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
               description TEXT NOT NULL,
               payment_method TEXT NOT NULL CHECK (payment_method IN ('cash', 'upi'))
           ) STRICT""",
        "CREATE INDEX income_shop_time_idx ON other_income(shop_id, occurred_at)",
        """CREATE TABLE operation_receipts (
               shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
               operation_id TEXT NOT NULL,
               operation_kind TEXT NOT NULL,
               request_hash TEXT NOT NULL,
               result_json TEXT NOT NULL,
               PRIMARY KEY (shop_id, operation_id)
           ) STRICT""",
        """CREATE TABLE demo_sessions (
               token_hash TEXT PRIMARY KEY,
               shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
               expires_at INTEGER NOT NULL
           ) STRICT""",
        "CREATE INDEX demo_sessions_expiration_idx ON demo_sessions(expires_at)",
    ):
        conn.execute(statement)
    conn.execute("INSERT INTO initialization_steps (name) VALUES (?)", (name,))
