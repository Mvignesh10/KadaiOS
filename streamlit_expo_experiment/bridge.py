"""Run approved KadaiOS requests against a visitor's own seeded database."""

import asyncio
from collections import OrderedDict
from hashlib import sha256
import json
import logging
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Lock

import httpx

from app.database import database_scope
from app.main import create_app

logger = logging.getLogger(__name__)
api = create_app(public_demo=False)
target = "https://kadaios.invalid"
transport = httpx.ASGITransport(app=api, raise_app_exceptions=False)
id_pattern = re.compile(r"[0-9a-f]{32}")
number = r"[1-9][0-9]{0,18}"

allowed_paths = {
    "GET": re.compile(
        rf"/(?:health|api/(?:health|auth/me|business/(?:profile|preferences)|"
        rf"shops(?:/{number}(?:/products|/dashboard)?)?|dashboard(?:/summary)?|"
        rf"products(?:/{number}(?:/aliases)?)?|preferences|"
        rf"inventory(?:/batches|/search|/movements)?|sales(?:/{number})?|"
        rf"income|expenses|transactions|money/summary|voice/capabilities|"
        rf"intelligence/(?:stockout(?:/{number})?|expiry|business-summary|sales-trends|"
        rf"recommendations|notifications|preferences)))"
    ),
    "POST": re.compile(
        rf"/api/(?:auth/(?:register|login|logout)|business/profile|demo/session|"
        rf"products(?:/{number}/(?:archive|aliases))?|inventory/(?:add|adjust)|"
        rf"sales/(?:preview|confirm)|income|expenses|voice/(?:interpret|confirm|cancel)|"
        rf"intelligence/notifications/[a-z_]+-[a-z0-9]+/read)"
    ),
    "PUT": re.compile(rf"/api/(?:business/(?:profile|preferences)|products/{number}|(?:intelligence/)?preferences)"),
    "PATCH": re.compile(r"/api/business/preferences"),
    "DELETE": re.compile(rf"/api/products/{number}/aliases/{number}"),
}
max_body_bytes = 32_768
max_response_bytes = 524_288
max_batch_size = 20
max_requests = 8_192
replay_window = 32


def error_reply(request_id, status, detail):
    return {
        "id": request_id, "status": status, "contentType": "application/json",
        "body": json.dumps({"detail": detail}),
    }


def target_path(url, method):
    if not isinstance(url, str) or len(url) > 2048 or method not in allowed_paths:
        return None
    path, _, query = url.partition("?")
    if not allowed_paths[method].fullmatch(path) or "#" in query or not query.isascii():
        return None
    if any(ord(char) <= 32 or ord(char) == 127 for char in query):
        return None
    return url


class Visitor:
    def __init__(self):
        self.directory = TemporaryDirectory(prefix="kadaios-expo-experiment-")
        self.database = Path(self.directory.name) / "visitor.sqlite3"
        self.cookie = None
        self.seen = {}
        self.replies = OrderedDict()
        self.lock = Lock()
        with database_scope(self.database):
            asyncio.run(self.seed())

    @staticmethod
    async def seed():
        async with api.router.lifespan_context(api):
            pass

    def handle(self, batch):
        if not isinstance(batch, dict) or not id_pattern.fullmatch(str(batch.get("id", ""))):
            return None
        requests = batch.get("requests")
        if not isinstance(requests, list) or not 1 <= len(requests) <= max_batch_size:
            return {"id": batch["id"], "responses": []}
        with self.lock, database_scope(self.database):
            return {"id": batch["id"], "responses": asyncio.run(self.handle_all(requests))}

    async def handle_all(self, requests):
        async with httpx.AsyncClient(transport=transport, base_url=target, trust_env=False) as client:
            return [await self.handle_one(client, request) for request in requests]

    async def handle_one(self, client, request):
        if not isinstance(request, dict):
            return error_reply(None, 400, "invalid_bridge_request")
        request_id = request.get("id")
        if not isinstance(request_id, str) or not id_pattern.fullmatch(request_id):
            return error_reply(None, 400, "invalid_bridge_request_id")

        method = request.get("method")
        url = target_path(request.get("url"), method) if isinstance(method, str) else None
        if url is None:
            return error_reply(request_id, 403, "bridge_route_not_allowed")
        body = request.get("body")
        demo = request.get("demoSession")
        credentials = request.get("credentials")
        if (
            not isinstance(body, str) or len(body.encode("utf-8", errors="replace")) > max_body_bytes
            or not isinstance(demo, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{0,100}", demo)
            or credentials not in ("include", "same-origin", "omit")
            or (method in ("GET", "DELETE") and body)
        ):
            return error_reply(request_id, 400, "invalid_bridge_request")
        fingerprint = sha256(json.dumps([method, url, body, demo, credentials]).encode()).digest()
        if request_id in self.seen:
            if self.seen[request_id] != fingerprint:
                return error_reply(request_id, 409, "bridge_request_id_reused")
            return self.replies.get(request_id) or error_reply(request_id, 409, "bridge_reply_expired")
        if len(self.seen) >= max_requests:
            return error_reply(request_id, 429, "bridge_session_limit")
        self.seen[request_id] = fingerprint

        headers = {"Origin": target, "Sec-Fetch-Site": "same-origin"}
        if body:
            headers["Content-Type"] = "application/json"
        if demo:
            headers["X-KadaiOS-Demo-Session"] = demo
        if self.cookie and credentials != "omit":
            headers["Cookie"] = self.cookie

        try:
            client.cookies.clear()
            response = await client.request(method, url, content=body.encode(), headers=headers)
            if credentials != "omit" and "set-cookie" in response.headers:
                value = response.cookies.get("kadaios_session")
                self.cookie = f"kadaios_session={value}" if value else None
            if len(response.content) > max_response_bytes:
                reply = error_reply(request_id, 502, "bridge_response_too_large")
            else:
                reply = {
                    "id": request_id, "status": response.status_code,
                    "contentType": response.headers.get("content-type", ""),
                    "body": response.text,
                }
        except (httpx.HTTPError, UnicodeError):
            logger.warning("KadaiOS bridge request failed", exc_info=False)
            reply = error_reply(request_id, 502, "bridge_request_failed")
        self.replies[request_id] = reply
        if len(self.replies) > replay_window:
            self.replies.popitem(last=False)
        return reply
