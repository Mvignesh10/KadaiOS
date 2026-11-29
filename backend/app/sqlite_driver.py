"""Use a compatible SQLite driver for the normalized STRICT schema."""

import sqlite3


if sqlite3.sqlite_version_info < (3, 37, 0):
    try:
        import pysqlite3 as sqlite3
    except ImportError as exc:
        raise RuntimeError("KadaiOS requires SQLite 3.37 or later for STRICT tables") from exc
