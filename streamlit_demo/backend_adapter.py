"""In-process public-demo API bound to a single visitor's temporary SQLite file."""

import asyncio
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.database import database_scope, get_db, init_db
from app.main import create_app
from app.seed import seed_database

_PUBLIC_API = create_app(public_demo=True)


class DemoError(Exception):
    def __init__(self, code: str, status: int):
        super().__init__(code)
        self.code = code
        self.status = status


class DemoSession:
    """Own only a filename, token cache and conversation IDs between reruns."""

    def __init__(self):
        self.directory = TemporaryDirectory(prefix="kadaios-streamlit-")
        self.path = Path(self.directory.name) / "demo.sqlite3"
        self.tokens: dict[int, str] = {}
        self.conversations: dict[int, str] = {}
        try:
            # HTTPX's ASGI transport leaves lifespan to its caller. Initialize this
            # file once with the same schema and seed functions as the API lifespan.
            init_db(self.path, public_demo=True)
            with get_db(self.path) as conn:
                seed_database(conn)
        except Exception:
            self.close()
            raise

    def close(self):
        self.directory.cleanup()

    def call(self, method, route, *, shop=None, data=None, params=None):
        query = dict(params or {})
        headers = {}
        if shop is not None:
            query["shop_id"] = shop
            headers["X-KadaiOS-Demo-Session"] = self.token(shop)
        result = self._request(method, route, data, query, headers)
        if shop is not None and result.status_code == 401 and result.json().get("detail") == "DEMO_SESSION_REQUIRED":
            self.tokens.pop(shop, None)
            self.conversations.pop(shop, None)
            headers["X-KadaiOS-Demo-Session"] = self.token(shop)
            result = self._request(method, route, data, query, headers)
        if result.is_error:
            detail = result.json().get("detail")
            raise DemoError(detail if isinstance(detail, str) else "INVALID_INPUT", result.status_code)
        return result.json() if result.content else None

    def token(self, shop):
        if shop not in self.tokens:
            self.tokens[shop] = self.call("POST", "/api/demo/session", data={"shop_id": shop})["token"]
        return self.tokens[shop]

    def voice(self, shop, language, route, *, event_id, **values):
        if shop not in self.conversations:
            self.conversations[shop] = uuid4().hex
        body = {"conversation_id": self.conversations[shop], "event_id": event_id,
                "locale": f"{language}-IN", **values}
        return self.call("POST", route, shop=shop, data=body)

    def _request(self, method, route, data, query, headers):
        async def send():
            transport = httpx.ASGITransport(app=_PUBLIC_API, raise_app_exceptions=False)
            async with httpx.AsyncClient(transport=transport, base_url="http://kadaios.demo") as client:
                return await client.request(method, route, json=data, params=query, headers=headers)

        with database_scope(self.path):
            result = asyncio.run(send())
        if result.status_code >= 500:
            raise DemoError("TRANSACTION_FAILED", result.status_code)
        return result
