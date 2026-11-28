"""Product inventory read endpoints."""

from fastapi import APIRouter, Depends, Query

from app.business_time import business_today
from app.database import get_db
from app.inventory import compatibility_product, list_stock
from app.routers.shops import resolve_shop_row
from app.security import optional_user_id
from app.schemas import ProductResponse

router = APIRouter(prefix="/api", tags=["products"])


@router.get("/products", response_model=list[ProductResponse])
def list_products(
    shop_id: int | None = Query(default=None, gt=0, description="Filter products by shop ID"),
    user_id: int | None = Depends(optional_user_id),
) -> list[ProductResponse]:
    """Return product inventory, optionally filtered to a specific shop."""
    with get_db() as conn:
        scope = resolve_shop_row(conn, shop_id, user_id)["id"] if shop_id is not None or user_id is not None else None
        return [compatibility_product(item) for item in list_stock(conn, scope, business_today())]


@router.get("/shops/{shop_id}/products", response_model=list[ProductResponse])
def list_shop_products(shop_id: int, user_id: int | None = Depends(optional_user_id)) -> list[ProductResponse]:
    """Return product inventory for a specific shop."""
    return list_products(shop_id=shop_id, user_id=user_id)
