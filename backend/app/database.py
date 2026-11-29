"""SQLite database connection management and schema initialization."""

from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Iterator

from app.config import DATABASE_PATH
from app.inventory_schema import INVENTORY_SCHEMA
from app.intelligence_schema import INTELLIGENCE_SCHEMA
from app.migrations import migrate_inventory
from app.operations_migration import migrate_operations
from app.sqlite_driver import sqlite3
from app.voice_schema import VOICE_SCHEMA


_request_database: ContextVar[Path | None] = ContextVar("request_database", default=None)


@contextmanager
def database_scope(db_path: Path) -> Iterator[None]:
    """Bind a database to this call context, including its async and worker tasks."""
    token = _request_database.set(db_path)
    try:
        yield
    finally:
        _request_database.reset(token)


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS shops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_name TEXT NOT NULL,
    owner_name TEXT NOT NULL,
    business_category TEXT NOT NULL,
    location TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'ta',
    is_demo INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    unit TEXT NOT NULL DEFAULT 'pcs',
    quantity REAL NOT NULL DEFAULT 0,
    purchase_price REAL NOT NULL DEFAULT 0,
    selling_price REAL NOT NULL DEFAULT 0,
    stock_threshold REAL NOT NULL DEFAULT 5,
    expiry_date TEXT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS daily_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL,
    metric_date TEXT NOT NULL,
    today_sales REAL NOT NULL DEFAULT 0,
    today_expenses REAL NOT NULL DEFAULT 0,
    UNIQUE(shop_id, metric_date),
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    shop_id INTEGER NOT NULL,
    activity_type TEXT NOT NULL,
    title TEXT NOT NULL,
    amount REAL NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (shop_id) REFERENCES shops(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS preferences (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    active_shop_id INTEGER NULL,
    preferred_language TEXT NOT NULL DEFAULT 'ta',
    onboarding_completed INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (active_shop_id) REFERENCES shops(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_name TEXT NOT NULL,
    mobile TEXT NOT NULL UNIQUE CHECK (length(mobile) = 13),
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at INTEGER NOT NULL,
    revoked_at INTEGER
);

CREATE TABLE IF NOT EXISTS business_profiles (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    shop_id INTEGER NOT NULL UNIQUE REFERENCES shops(id) ON DELETE CASCADE,
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS business_preferences (
    shop_id INTEGER PRIMARY KEY REFERENCES business_profiles(shop_id) ON DELETE CASCADE,
    preferred_language TEXT NOT NULL CHECK (preferred_language IN ('ta', 'en', 'ml', 'te', 'kn', 'hi')),
    opens_at TEXT,
    closes_at TEXT,
    neighbourhood_collaboration INTEGER NOT NULL DEFAULT 0 CHECK (neighbourhood_collaboration IN (0, 1))
);
"""


def ensure_parent_dir(db_path: Path) -> None:
    """Ensure the SQLite database parent directory exists."""
    db_path.parent.mkdir(parents=True, exist_ok=True)


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection with row dictionary access."""
    target_path = db_path or _request_database.get() or DATABASE_PATH
    ensure_parent_dir(target_path)
    conn = sqlite3.connect(str(target_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


@contextmanager
def get_db(db_path: Path | None = None) -> Iterator[sqlite3.Connection]:
    """Context manager yielding a SQLite connection and committing on success."""
    conn = get_connection(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path | None = None, *, public_demo: bool = False) -> None:
    """Apply the schema and convert legacy inventory in one transaction."""
    with get_db(db_path) as conn:
        conn.executescript("BEGIN IMMEDIATE;\n" + SCHEMA_SQL + INVENTORY_SCHEMA + VOICE_SCHEMA + INTELLIGENCE_SCHEMA)
        if public_demo and conn.execute(
            "SELECT EXISTS(SELECT 1 FROM users) OR EXISTS(SELECT 1 FROM shops WHERE is_demo IS NOT 1)"
        ).fetchone()[0]:
            raise RuntimeError("Public demo mode requires a demo-only SQLite volume")
        migrate_inventory(conn)
        migrate_operations(conn)
