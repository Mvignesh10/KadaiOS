"""Shop profile, business creation, and dashboard aggregation endpoints."""

import sqlite3
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.business import create_profile, owned_shop, shop_response
from app.dashboard import dashboard_for
from app.database import get_db
from app.security import optional_user_id, require_user_id
from app.schemas import DashboardResponse, ShopCreate, ShopResponse

router = APIRouter(prefix="/api", tags=["shops"])


def resolve_shop_row(conn: sqlite3.Connection, shop_id: int | None, user_id: int | None) -> sqlite3.Row:
    if shop_id is not None:
        row = conn.execute(
            """SELECT shops.* FROM shops LEFT JOIN business_profiles ON shops.id = business_profiles.shop_id
               WHERE shops.id = ? AND (shops.is_demo = 1 OR business_profiles.user_id = ?)""",
            (shop_id, user_id),
        ).fetchone()
    elif user_id is not None:
        row = owned_shop(conn, user_id)
    else:
        row = conn.execute(
            """SELECT * FROM shops WHERE is_demo = 1
               ORDER BY id = (SELECT active_shop_id FROM preferences WHERE id = 1) DESC, id LIMIT 1""",
        ).fetchone()
    if not row:
        raise HTTPException(404, "shop_not_found")
    return row


@router.get("/shops", response_model=list[ShopResponse])
def list_shops(user_id: int | None = Depends(optional_user_id)) -> list[ShopResponse]:
    with get_db() as conn:
        if user_id is not None:
            shop = owned_shop(conn, user_id)
            return [shop_response(shop)] if shop else []
        return [shop_response(row) for row in conn.execute("SELECT * FROM shops WHERE is_demo = 1 ORDER BY id")]


@router.get("/shops/{shop_id}", response_model=ShopResponse)
def get_shop(shop_id: int, user_id: int | None = Depends(optional_user_id)) -> ShopResponse:
    with get_db() as conn:
        return shop_response(resolve_shop_row(conn, shop_id, user_id))


@router.post("/shops", response_model=ShopResponse, status_code=status.HTTP_201_CREATED)
def create_shop(payload: ShopCreate, user_id: int = Depends(require_user_id)) -> ShopResponse:
    """Compatibility route for account-owned profile creation."""
    with get_db() as conn:
        return create_profile(conn, user_id, payload)


@router.get("/dashboard", response_model=DashboardResponse)
@router.get("/dashboard/summary", response_model=DashboardResponse)
def get_active_dashboard(
    shop_id: Optional[int] = Query(default=None, gt=0, description="Optional shop ID override"),
    user_id: int | None = Depends(optional_user_id),
) -> DashboardResponse:
    """Return dashboard metrics, low-stock alerts, and recent activity for a shop."""
    with get_db() as conn:
        conn.execute("BEGIN")
        return dashboard_for(conn, resolve_shop_row(conn, shop_id, user_id))


@router.get("/shops/{shop_id}/dashboard", response_model=DashboardResponse)
def get_shop_dashboard(shop_id: int, user_id: int | None = Depends(optional_user_id)) -> DashboardResponse:
    """Return dashboard metrics, low-stock alerts, and recent activity for the given shop."""
    return get_active_dashboard(shop_id, user_id)
