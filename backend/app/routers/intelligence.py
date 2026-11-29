"""Read shop intelligence and store explicit shop settings and read marks."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Request
from pydantic import StringConstraints

from app.business_intelligence import Intelligence, business_summary
from app.business_time import business_today
from app.routers.operations import OperationRoute, ShopId, shop_connection
from app.security import token_hash
from app.shop_operations import digest
from app.stock_intelligence import InventoryIntelligence, RestockPreferences, expiry_summary, preferences

router = APIRouter(prefix="/api/intelligence", tags=["intelligence"], route_class=OperationRoute)
NotificationId = Annotated[str, StringConstraints(pattern=r"^[a-z_]+-[a-z0-9]+$", max_length=80)]


@router.get("/stockout")
@router.get("/stockout/{product_id}")
def stockout(request: Request, shop_id: ShopId, product_id: int | None = None):
    with shop_connection(request, shop_id, protected=True) as conn:
        engine = InventoryIntelligence(conn, shop_id, business_today())
        if product_id is not None and product_id not in engine.inventory:
            raise HTTPException(404, "PRODUCT_NOT_FOUND")
        products = [product_id] if product_id is not None else engine.inventory
        return {"date": engine.today, "assumptions": engine.settings, "products": [engine.forecast(pid) for pid in products]}


@router.get("/expiry")
def expiry(request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, protected=True) as conn:
        engine = InventoryIntelligence(conn, shop_id, business_today())
        batches = engine.expiry_batches()
        return {"date": engine.today, "batches": batches, "summary": expiry_summary(batches)}


@router.get("/business-summary")
@router.get("/sales-trends")
def summary(request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, protected=True) as conn:
        return business_summary(InventoryIntelligence(conn, shop_id, business_today()))


@router.get("/recommendations")
def recommendations(request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, protected=True) as conn:
        engine = Intelligence(conn, shop_id, business_today())
        return {"recommendations": engine.recommendations, "business": engine.business, "risks": engine.dashboard()}


def viewer(conn, request, shop_id):
    is_demo = conn.execute("SELECT is_demo FROM shops WHERE id=?", (shop_id,)).fetchone()[0]
    if not is_demo:
        return "owner"
    return token_hash(request.headers["X-KadaiOS-Demo-Session"])


def notification_digest(tip):
    evidence = tip["evidence"]
    # A new risk or changed business values may become unread. Refresh time never changes it.
    return digest({"priority": tip["priority"], "evidence": evidence})


@router.get("/notifications")
def notifications(request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, protected=True) as conn:
        owner = viewer(conn, request, shop_id)
        marks = dict(conn.execute(
            "SELECT notification_id, evidence_hash FROM notification_reads WHERE shop_id=? AND viewer=?",
            (shop_id, owner),
        ).fetchall())
        engine = Intelligence(conn, shop_id, business_today())
        return [{**row, "read": marks.get(row["id"]) == notification_digest(row)} for row in engine.recommendations]


@router.post("/notifications/{notification_id}/read")
def mark_read(notification_id: NotificationId, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        owner = viewer(conn, request, shop_id)
        engine = Intelligence(conn, shop_id, business_today())
        tip = next((row for row in engine.recommendations if row["id"] == notification_id), None)
        if tip is None:
            raise HTTPException(404, "NOTIFICATION_NOT_FOUND")
        conn.execute(
            """INSERT INTO notification_reads VALUES (?, ?, ?, ?)
               ON CONFLICT(shop_id, viewer, notification_id) DO UPDATE SET evidence_hash=excluded.evidence_hash""",
            (shop_id, owner, notification_id, notification_digest(tip)),
        )
        return {"read": True}


@router.get("/preferences", response_model=RestockPreferences)
def get_preferences(request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, protected=True) as conn:
        return preferences(conn, shop_id)


@router.put("/preferences", response_model=RestockPreferences)
def update_preferences(body: RestockPreferences, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        conn.execute(
            """INSERT INTO restock_preferences VALUES (?, ?, ?, ?)
               ON CONFLICT(shop_id) DO UPDATE SET supplier_days=excluded.supplier_days,
               buffer_days=excluded.buffer_days, coverage_days=excluded.coverage_days""",
            (shop_id, body.supplier_days, body.buffer_days, body.coverage_days),
        )
        return body
