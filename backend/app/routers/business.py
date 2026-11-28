"""Read and write only the signed-in user's business and preferences."""

from fastapi import APIRouter, Depends, Response

from app.account_schemas import BusinessLanguage, BusinessPreferences
from app.business import business_preferences, create_profile, profile_or_404, shop_response
from app.database import get_db
from app.schemas import ShopBase, ShopResponse
from app.security import require_user_id

router = APIRouter(prefix="/api/business", tags=["business"])


@router.post("/profile", response_model=ShopResponse, status_code=201)
def create(payload: ShopBase, user_id: int = Depends(require_user_id)) -> ShopResponse:
    with get_db() as conn:
        return create_profile(conn, user_id, payload)


@router.get("/profile", response_model=ShopResponse)
def read_profile(user_id: int = Depends(require_user_id)) -> ShopResponse:
    with get_db() as conn:
        return shop_response(profile_or_404(conn, user_id))


@router.put("/profile", response_model=ShopResponse)
def edit(payload: ShopBase, user_id: int = Depends(require_user_id)) -> ShopResponse:
    with get_db() as conn:
        shop_id = profile_or_404(conn, user_id)["id"]
        conn.execute(
            """UPDATE shops SET owner_name = :owner_name, shop_name = :shop_name,
               business_category = :business_category, location = :location,
               preferred_language = :preferred_language WHERE id = :shop_id""",
            {**payload.model_dump(), "shop_id": shop_id},
        )
        conn.execute(
            "UPDATE business_profiles SET updated_at = datetime('now') WHERE shop_id = ?", (shop_id,),
        )
        conn.execute(
            "UPDATE business_preferences SET preferred_language = ? WHERE shop_id = ?",
            (payload.preferred_language, shop_id),
        )
        return shop_response(profile_or_404(conn, user_id))


@router.get("/preferences", response_model=BusinessPreferences | None)
def read_preferences(user_id: int = Depends(require_user_id)) -> BusinessPreferences | None:
    with get_db() as conn:
        return business_preferences(conn, profile_or_404(conn, user_id)["id"])


@router.put("/preferences", response_model=BusinessPreferences)
def save_preferences(payload: BusinessPreferences, user_id: int = Depends(require_user_id)) -> BusinessPreferences:
    with get_db() as conn:
        shop_id = profile_or_404(conn, user_id)["id"]
        conn.execute(
            """INSERT INTO business_preferences (
               shop_id, preferred_language, opens_at, closes_at, neighbourhood_collaboration
               ) VALUES (:shop_id, :preferred_language, :opens_at, :closes_at, :neighbourhood_collaboration)
               ON CONFLICT(shop_id) DO UPDATE SET preferred_language = excluded.preferred_language,
               opens_at = excluded.opens_at, closes_at = excluded.closes_at,
               neighbourhood_collaboration = excluded.neighbourhood_collaboration""",
            {**payload.model_dump(), "shop_id": shop_id},
        )
        conn.execute("UPDATE shops SET preferred_language = ? WHERE id = ?", (payload.preferred_language, shop_id))
    return payload


@router.patch("/preferences", status_code=204)
def save_language(payload: BusinessLanguage, user_id: int = Depends(require_user_id)) -> Response:
    with get_db() as conn:
        shop_id = profile_or_404(conn, user_id)["id"]
        conn.execute("UPDATE shops SET preferred_language = ? WHERE id = ?", (payload.preferred_language, shop_id))
        conn.execute(
            "UPDATE business_preferences SET preferred_language = ? WHERE shop_id = ?",
            (payload.preferred_language, shop_id),
        )
    return Response(status_code=204)
