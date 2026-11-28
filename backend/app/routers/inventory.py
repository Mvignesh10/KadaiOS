"""Read-only, shop-scoped stock and batch endpoints."""

from fastapi import APIRouter, Depends, Query

from app.business_time import business_today
from app.database import get_db
from app.inventory import list_stock
from app.routers.shops import resolve_shop_row
from app.schemas import BatchResponse, InventoryResponse
from app.security import optional_user_id

router = APIRouter(prefix="/api/inventory", tags=["inventory"])


@router.get("", response_model=list[InventoryResponse])
def get_inventory(
    shop_id: int | None = Query(default=None, gt=0),
    user_id: int | None = Depends(optional_user_id),
) -> list[InventoryResponse]:
    with get_db() as conn:
        shop = resolve_shop_row(conn, shop_id, user_id)
        return list_stock(conn, shop["id"], business_today())


@router.get("/batches", response_model=list[BatchResponse])
def get_batches(
    shop_id: int | None = Query(default=None, gt=0),
    product_id: int | None = Query(default=None, gt=0),
    user_id: int | None = Depends(optional_user_id),
) -> list[BatchResponse]:
    today = business_today().isoformat()
    with get_db() as conn:
        shop = resolve_shop_row(conn, shop_id, user_id)
        rows = conn.execute(
            """SELECT *, COALESCE(expiry_date < :today, 0) AS is_expired
               FROM inventory_batches WHERE shop_id = :shop
               AND (:product IS NULL OR product_id = :product)
               ORDER BY expiry_date IS NULL, expiry_date, id""",
            {"shop": shop["id"], "product": product_id, "today": today},
        )
        return [BatchResponse.model_validate(dict(row)) for row in rows]
