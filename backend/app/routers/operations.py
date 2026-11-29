"""HTTP adapters for the reusable core business services."""

from contextlib import contextmanager
import logging
import secrets
from time import time
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

from app.commerce import confirm_bill, get_bill, list_bills, money_summary, preview_bill, record_expense, record_income, transaction_history
from app.database import get_db
from app.operation_schemas import (
    BillConfirmation, BillDraft, Category, ExpenseEntry, IncomeEntry, Operation, ProductCreate, ProductUpdate,
    ShopSelection, StockAddition, StockAdjustment,
)
from app.routers.shops import resolve_shop_row
from app.security import check_request_origin, session_user_id, token_hash
from app.shop_operations import (
    add_stock, adjust_stock, archive_product, create_product, inventory_movements, product_details,
    run_once, search_products, update_product,
)
from app.sqlite_driver import sqlite3

DEMO_SESSION_SECONDS = 24 * 60 * 60
logger = logging.getLogger(__name__)


class OperationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except RequestValidationError as exc:
                fields = {str(part) for error in exc.errors() for part in error["loc"]}
                code = "INVALID_INPUT"
                for suffix, specific in (
                    ("_milli", "INVALID_QUANTITY"), ("price_paise", "INVALID_PRICE"),
                    ("amount_paise", "INVALID_AMOUNT"), ("_date", "INVALID_DATE"),
                ):
                    if any(field.endswith(suffix) for field in fields):
                        code = specific
                        break
                raise HTTPException(422, code) from exc
            except sqlite3.Error as exc:
                logger.exception("Business operation failed")
                raise HTTPException(503, "TRANSACTION_FAILED") from exc
        return handle


router = APIRouter(prefix="/api", tags=["operations"], route_class=OperationRoute)
ShopId = Annotated[int, Query(gt=0)]
Period = Literal["all", "today", "week"]
HistoryType = Literal["all", "sale", "expense", "income", "inventory"]


@contextmanager
def shop_connection(request: Request, shop_id: int, *, write: bool = False, protected: bool = False):
    if write or protected:
        check_request_origin(request)
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        actor = session_user_id(conn, request)
        try:
            shop = resolve_shop_row(conn, shop_id, actor)
        except HTTPException as exc:
            raise HTTPException(404, "UNAUTHORIZED") from exc
        if (write or protected) and shop["is_demo"]:
            demo_token = request.headers.get("X-KadaiOS-Demo-Session")
            if not demo_token or not conn.execute(
                "SELECT 1 FROM demo_sessions WHERE token_hash = ? AND shop_id = ? AND expires_at > ?",
                (token_hash(demo_token), shop_id, int(time())),
            ).fetchone():
                raise HTTPException(401, "DEMO_SESSION_REQUIRED")
        yield conn


@router.post("/demo/session")
def demo_session(payload: ShopSelection, request: Request):
    check_request_origin(request)
    raw = secrets.token_urlsafe(32)
    with get_db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        if not conn.execute("SELECT 1 FROM shops WHERE id = ? AND is_demo = 1", (payload.shop_id,)).fetchone():
            raise HTTPException(404, "UNAUTHORIZED")
        current = int(time())
        conn.execute("DELETE FROM demo_sessions WHERE expires_at <= ?", (current,))
        conn.execute("INSERT INTO demo_sessions VALUES (?, ?, ?)",
                     (token_hash(raw), payload.shop_id, current + DEMO_SESSION_SECONDS))
    return {"token": raw}


@router.get("/inventory/search")
def products(
    request: Request, shop_id: ShopId,
    q: Annotated[str, Query(max_length=100)] = "", category: Category | None = None,
    status: Literal["low", "out", "near", "expired"] | None = None,
):
    with shop_connection(request, shop_id) as conn:
        return search_products(conn, shop_id, q, category, status)


@router.post("/products", status_code=201)
def product_create(payload: ProductCreate, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "create_product", payload, lambda: create_product(conn, shop_id, payload))


@router.get("/products/{product_id}")
def product_get(product_id: int, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id) as conn:
        return product_details(conn, shop_id, product_id)


@router.put("/products/{product_id}")
def product_edit(product_id: int, payload: ProductUpdate, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "edit_product", payload, lambda: update_product(conn, shop_id, product_id, payload),
                        product_id=product_id)


@router.post("/products/{product_id}/archive")
def product_archive(product_id: int, payload: Operation, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "archive_product", payload, lambda: archive_product(conn, shop_id, product_id),
                        product_id=product_id)


@router.get("/inventory/movements")
def movements(request: Request, shop_id: ShopId, product_id: int | None = None):
    with shop_connection(request, shop_id) as conn:
        if product_id is not None:
            return product_details(conn, shop_id, product_id)["movements"]
        return inventory_movements(conn, shop_id)


@router.post("/inventory/add")
def receive_stock(payload: StockAddition, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "add_stock", payload, lambda: add_stock(conn, shop_id, payload))


@router.post("/inventory/adjust")
def correct_stock(payload: StockAdjustment, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "adjust_stock", payload, lambda: adjust_stock(conn, shop_id, payload))


@router.post("/sales/preview")
def quote_sale(payload: BillDraft, request: Request, shop_id: ShopId):
    if request.app.state.public_demo:
        payload = payload.model_copy(update={"customer_name": None})
    with shop_connection(request, shop_id, protected=True) as conn:
        return preview_bill(conn, shop_id, payload)


@router.post("/sales/confirm", status_code=201)
def complete_sale(payload: BillConfirmation, request: Request, shop_id: ShopId):
    if request.app.state.public_demo:
        payload = payload.model_copy(update={"customer_name": None})
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "confirm_bill", payload, lambda: confirm_bill(conn, shop_id, payload))


@router.get("/sales")
def sales(
    request: Request, shop_id: ShopId, period: Period = "all",
    q: Annotated[str, Query(max_length=100)] = "", offset: Annotated[int, Query(ge=0)] = 0,
):
    with shop_connection(request, shop_id) as conn:
        return list_bills(conn, shop_id, q, period, offset)


@router.get("/sales/{sale_id}")
def sale(sale_id: int, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id) as conn:
        return get_bill(conn, shop_id, sale_id)


@router.post("/expenses", status_code=201)
def expense(payload: ExpenseEntry, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "record_expense", payload, lambda: record_expense(conn, shop_id, payload))


@router.post("/income", status_code=201)
def income(payload: IncomeEntry, request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id, write=True) as conn:
        return run_once(conn, shop_id, "record_income", payload, lambda: record_income(conn, shop_id, payload))


@router.get("/expenses")
@router.get("/income")
def money_records(request: Request, shop_id: ShopId, period: Period = "all",
                  offset: Annotated[int, Query(ge=0)] = 0):
    kind = "expense" if request.url.path.endswith("/expenses") else "income"
    with shop_connection(request, shop_id) as conn:
        return transaction_history(conn, shop_id, kind, period, offset)


@router.get("/transactions")
def transactions(request: Request, shop_id: ShopId, kind: HistoryType = "all",
                 period: Period = "all", offset: Annotated[int, Query(ge=0)] = 0,
                 product_id: Annotated[int | None, Query(gt=0)] = None):
    with shop_connection(request, shop_id) as conn:
        return transaction_history(conn, shop_id, kind, period, offset, product_id=product_id)


@router.get("/money/summary")
def money(request: Request, shop_id: ShopId):
    with shop_connection(request, shop_id) as conn:
        return {**money_summary(conn, shop_id), "recent": transaction_history(conn, shop_id, financial_only=True)[:8]}
