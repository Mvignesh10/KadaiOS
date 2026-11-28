"""Normalized, integer-valued inventory and commerce tables."""

INVENTORY_SCHEMA = """
CREATE TABLE IF NOT EXISTS initialization_steps (
    name TEXT PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;

CREATE TABLE IF NOT EXISTS catalog_products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
    unit TEXT NOT NULL CHECK (length(trim(unit)) > 0),
    barcode TEXT UNIQUE CHECK (barcode IS NULL OR length(trim(barcode)) > 0),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
) STRICT;

CREATE TABLE IF NOT EXISTS shop_inventory (
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES catalog_products(id),
    purchase_price_paise INTEGER NOT NULL CHECK (purchase_price_paise >= 0),
    selling_price_paise INTEGER NOT NULL CHECK (selling_price_paise >= 0),
    low_stock_threshold_milli INTEGER NOT NULL CHECK (low_stock_threshold_milli >= 0),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    PRIMARY KEY (shop_id, product_id)
) STRICT;

CREATE TABLE IF NOT EXISTS inventory_batches (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity_milli INTEGER NOT NULL CHECK (quantity_milli >= 0),
    purchase_date TEXT NOT NULL CHECK (date(purchase_date, '+0 days') IS purchase_date),
    expiry_date TEXT CHECK (expiry_date IS NULL OR
        (date(expiry_date, '+0 days') IS expiry_date AND expiry_date >= purchase_date)),
    UNIQUE (id, shop_id, product_id),
    FOREIGN KEY (shop_id, product_id) REFERENCES shop_inventory(shop_id, product_id) ON DELETE CASCADE
) STRICT;
CREATE INDEX IF NOT EXISTS batch_stock_idx ON inventory_batches(shop_id, product_id, expiry_date);

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    occurred_at TEXT NOT NULL CHECK (strftime('%Y-%m-%dT%H:%M:%SZ', occurred_at) IS occurred_at),
    description TEXT NOT NULL,
    UNIQUE (id, shop_id)
) STRICT;
CREATE INDEX IF NOT EXISTS sales_shop_time_idx ON sales(shop_id, occurred_at);

CREATE TABLE IF NOT EXISTS sale_items (
    id INTEGER PRIMARY KEY,
    sale_id INTEGER NOT NULL,
    shop_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity_milli INTEGER NOT NULL CHECK (quantity_milli > 0),
    unit_price_paise INTEGER NOT NULL CHECK (unit_price_paise >= 0),
    line_total_paise INTEGER GENERATED ALWAYS AS ((quantity_milli * unit_price_paise + 500) / 1000) STORED
        CHECK (typeof(quantity_milli * unit_price_paise + 500) = 'integer'),
    FOREIGN KEY (sale_id, shop_id) REFERENCES sales(id, shop_id) ON DELETE CASCADE,
    FOREIGN KEY (shop_id, product_id) REFERENCES shop_inventory(shop_id, product_id)
) STRICT;
CREATE INDEX IF NOT EXISTS sale_items_sale_idx ON sale_items(sale_id, shop_id);

CREATE TABLE IF NOT EXISTS expenses (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    occurred_at TEXT NOT NULL CHECK (strftime('%Y-%m-%dT%H:%M:%SZ', occurred_at) IS occurred_at),
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    category TEXT NOT NULL,
    description TEXT NOT NULL
) STRICT;
CREATE INDEX IF NOT EXISTS expenses_shop_time_idx ON expenses(shop_id, occurred_at);

CREATE TABLE IF NOT EXISTS stock_movements (
    id INTEGER PRIMARY KEY,
    shop_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    batch_id INTEGER NOT NULL,
    sale_id INTEGER,
    occurred_at TEXT NOT NULL CHECK (strftime('%Y-%m-%dT%H:%M:%SZ', occurred_at) IS occurred_at),
    kind TEXT NOT NULL CHECK (kind IN ('opening', 'purchase', 'sale', 'adjustment')),
    quantity_delta_milli INTEGER NOT NULL CHECK (
        (kind IN ('opening', 'purchase') AND quantity_delta_milli > 0) OR
        (kind = 'sale' AND quantity_delta_milli < 0) OR
        (kind = 'adjustment' AND quantity_delta_milli <> 0)),
    CHECK ((kind = 'sale') = (sale_id IS NOT NULL)),
    FOREIGN KEY (batch_id, shop_id, product_id) REFERENCES inventory_batches(id, shop_id, product_id),
    FOREIGN KEY (sale_id, shop_id) REFERENCES sales(id, shop_id)
) STRICT;
CREATE INDEX IF NOT EXISTS movements_batch_idx ON stock_movements(batch_id);
CREATE INDEX IF NOT EXISTS movements_sale_idx ON stock_movements(sale_id, shop_id);
CREATE INDEX IF NOT EXISTS movements_shop_time_idx ON stock_movements(shop_id, occurred_at DESC, id DESC);

CREATE TABLE IF NOT EXISTS product_aliases (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES catalog_products(id) ON DELETE CASCADE,
    shop_id INTEGER REFERENCES shops(id) ON DELETE CASCADE,
    language TEXT NOT NULL CHECK (language IN ('ta', 'en', 'ml', 'te', 'kn', 'hi')),
    alias TEXT NOT NULL CHECK (length(trim(alias)) > 0),
    normalized_alias TEXT NOT NULL CHECK (length(trim(normalized_alias)) > 0),
    FOREIGN KEY (shop_id, product_id) REFERENCES shop_inventory(shop_id, product_id) ON DELETE CASCADE
) STRICT;
CREATE UNIQUE INDEX IF NOT EXISTS shared_alias_idx
    ON product_aliases(language, normalized_alias, product_id) WHERE shop_id IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS shop_alias_idx
    ON product_aliases(shop_id, language, normalized_alias) WHERE shop_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS demo_shop_preferences (
    shop_id INTEGER PRIMARY KEY REFERENCES shops(id) ON DELETE CASCADE,
    preferred_language TEXT NOT NULL CHECK (preferred_language IN ('ta', 'en', 'ml', 'te', 'kn', 'hi'))
) STRICT;

CREATE TABLE IF NOT EXISTS legacy_daily_totals (
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    metric_date TEXT NOT NULL CHECK (date(metric_date, '+0 days') IS metric_date),
    sales_paise INTEGER NOT NULL CHECK (sales_paise >= 0),
    expenses_paise INTEGER NOT NULL CHECK (expenses_paise >= 0),
    PRIMARY KEY (shop_id, metric_date)
) STRICT;
CREATE INDEX IF NOT EXISTS session_user_idx ON sessions(user_id);
CREATE INDEX IF NOT EXISTS activities_shop_idx ON activities(shop_id, id DESC);
"""
