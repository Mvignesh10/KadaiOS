"""Application preferences endpoints (language & active shop)."""

from fastapi import APIRouter, HTTPException, Request, status

from app.database import get_db
from app.schemas import PreferencesResponse, PreferencesUpdate, language_display_name

router = APIRouter(prefix="/api", tags=["preferences"])


def demo_shop_id(conn, preferred_id: int | None) -> int | None:
    row = conn.execute(
        "SELECT id FROM shops WHERE is_demo = 1 ORDER BY id = ? DESC, id LIMIT 1",
        (preferred_id,),
    ).fetchone()
    return row["id"] if row else None


def _fetch_preferences() -> PreferencesResponse:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM preferences WHERE id = 1").fetchone()
        if not row:
            conn.execute(
                """
                INSERT INTO preferences (id, active_shop_id, preferred_language, onboarding_completed)
                VALUES (1, (SELECT id FROM shops ORDER BY id ASC LIMIT 1), 'ta', 0)
                """
            )
            row = conn.execute("SELECT * FROM preferences WHERE id = 1").fetchone()
        active_id = demo_shop_id(conn, row["active_shop_id"])
        demo_preference = conn.execute(
            "SELECT preferred_language FROM demo_shop_preferences WHERE shop_id = ?", (active_id,)
        ).fetchone()

    lang_code = demo_preference["preferred_language"] if demo_preference else row["preferred_language"]
    return PreferencesResponse(
        active_shop_id=active_id,
        preferred_language=lang_code,
        preferred_language_name=language_display_name(lang_code),
        onboarding_completed=bool(row["onboarding_completed"]),
        updated_at=row["updated_at"],
    )


@router.get("/preferences", response_model=PreferencesResponse)
def get_preferences() -> PreferencesResponse:
    """Retrieve stored application preferences."""
    return _fetch_preferences()


@router.put("/preferences", response_model=PreferencesResponse)
def update_preferences(payload: PreferencesUpdate, request: Request) -> PreferencesResponse:
    """Update stored language preference, active shop, or onboarding status."""
    if request.app.state.public_demo:
        raise HTTPException(404, "Not Found")
    with get_db() as conn:
        current = conn.execute("SELECT * FROM preferences WHERE id = 1").fetchone()
        if not current:
            conn.execute(
                """
                INSERT INTO preferences (id, active_shop_id, preferred_language, onboarding_completed)
                VALUES (1, (SELECT id FROM shops ORDER BY id ASC LIMIT 1), 'ta', 0)
                """
            )
            current = conn.execute("SELECT * FROM preferences WHERE id = 1").fetchone()

        next_shop_id = demo_shop_id(conn, current["active_shop_id"])
        if payload.active_shop_id is not None:
            shop_exists = conn.execute(
                "SELECT id FROM shops WHERE id = ? AND is_demo = 1", (payload.active_shop_id,)
            ).fetchone()
            if not shop_exists:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Shop with id {payload.active_shop_id} was not found.",
                )
            next_shop_id = payload.active_shop_id

        demo_preference = conn.execute(
            "SELECT preferred_language FROM demo_shop_preferences WHERE shop_id = ?", (next_shop_id,)
        ).fetchone()
        next_language = payload.preferred_language or (
            demo_preference["preferred_language"] if demo_preference else current["preferred_language"]
        )
        if next_shop_id is not None and payload.preferred_language is not None:
            conn.execute(
                """INSERT INTO demo_shop_preferences VALUES (?, ?)
                   ON CONFLICT(shop_id) DO UPDATE SET preferred_language = excluded.preferred_language""",
                (next_shop_id, next_language),
            )
        next_onboarding = (
            int(payload.onboarding_completed)
            if payload.onboarding_completed is not None
            else current["onboarding_completed"]
        )

        conn.execute(
            """
            UPDATE preferences
            SET active_shop_id = ?,
                preferred_language = ?,
                onboarding_completed = ?,
                updated_at = datetime('now')
            WHERE id = 1
            """,
            (next_shop_id, next_language, next_onboarding),
        )

    return _fetch_preferences()
