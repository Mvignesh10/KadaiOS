"""Additional settings and acknowledgement state for derived intelligence."""

INTELLIGENCE_SCHEMA = """
CREATE TABLE IF NOT EXISTS restock_preferences (
    shop_id INTEGER PRIMARY KEY REFERENCES shops(id) ON DELETE CASCADE,
    supplier_days INTEGER NOT NULL CHECK (supplier_days BETWEEN 1 AND 60),
    buffer_days INTEGER NOT NULL CHECK (buffer_days BETWEEN 0 AND 30),
    coverage_days INTEGER NOT NULL CHECK (coverage_days BETWEEN 1 AND 60)
) STRICT;

CREATE TABLE IF NOT EXISTS notification_reads (
    shop_id INTEGER NOT NULL REFERENCES shops(id) ON DELETE CASCADE,
    viewer TEXT NOT NULL,
    notification_id TEXT NOT NULL,
    evidence_hash TEXT NOT NULL,
    PRIMARY KEY (shop_id, viewer, notification_id)
) STRICT;
"""
