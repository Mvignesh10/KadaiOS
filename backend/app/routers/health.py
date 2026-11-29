"""Health check endpoints."""

from fastapi import APIRouter, Request

from app.database import get_db
from app.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
@router.get("/api/health", response_model=HealthResponse)
def health_check(request: Request) -> HealthResponse:
    """Verify API availability and SQLite database connectivity."""
    with get_db() as conn:
        shops_count = conn.execute("SELECT COUNT(*) FROM shops WHERE is_demo = 1").fetchone()[0]
        products_count = conn.execute(
            "SELECT COUNT(*) FROM shop_inventory JOIN shops ON shops.id = shop_inventory.shop_id WHERE shops.is_demo = 1"
        ).fetchone()[0]

    return HealthResponse(
        status="ok",
        database="connected",
        shops_count=shops_count,
        products_count=products_count,
        public_demo=request.app.state.public_demo,
    )
