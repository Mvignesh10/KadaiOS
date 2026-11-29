"""Application configuration for the KadaiOS backend."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "data"
DATABASE_PATH = Path(
    os.getenv("KADAIOS_DB_PATH", str(DEFAULT_DATA_DIR / "kadaios.db"))
)
PUBLIC_DEMO = os.getenv("KADAIOS_PUBLIC_DEMO", "0") == "1"

ALLOWED_LANGUAGES = {
    "ta": "Tamil",
    "en": "English",
    "ml": "Malayalam",
    "te": "Telugu",
    "kn": "Kannada",
    "hi": "Hindi",
}

DEFAULT_LANGUAGE = "ta"

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "KADAIOS_CORS_ORIGINS",
        "" if PUBLIC_DEMO else ",".join(
            f"http://{host}:{port}" for host in ("localhost", "127.0.0.1")
            for port in (3000, 3001, 3002, 8081, 19006)
        ),
    ).split(",")
    if origin.strip()
]
