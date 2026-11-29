"""Account-owned business records on top of the existing shops table."""

from fastapi import HTTPException

from app.account_schemas import AccountState, AccountUser, BusinessPreferences
from app.schemas import ShopBase, ShopResponse
from app.sqlite_driver import sqlite3


def shop_response(row: sqlite3.Row) -> ShopResponse:
    return ShopResponse.model_validate(dict(row))


def owned_shop(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row | None:
    return conn.execute(
        """SELECT shops.* FROM shops JOIN business_profiles ON shops.id = business_profiles.shop_id
           WHERE business_profiles.user_id = ?""",
        (user_id,),
    ).fetchone()


def profile_or_404(conn: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    row = owned_shop(conn, user_id)
    if row is None:
        raise HTTPException(404, "profile_missing")
    return row


def business_preferences(conn: sqlite3.Connection, shop_id: int) -> BusinessPreferences | None:
    row = conn.execute("SELECT * FROM business_preferences WHERE shop_id = ?", (shop_id,)).fetchone()
    return BusinessPreferences.model_validate(dict(row)) if row else None


def account_state(conn: sqlite3.Connection, user_id: int) -> AccountState:
    user = conn.execute("SELECT id, owner_name FROM users WHERE id = ?", (user_id,)).fetchone()
    row = owned_shop(conn, user_id)
    return AccountState(
        user=AccountUser.model_validate(dict(user)),
        profile=shop_response(row) if row else None,
        preferences=business_preferences(conn, row["id"]) if row else None,
    )


def create_profile(conn: sqlite3.Connection, user_id: int, payload: ShopBase) -> ShopResponse:
    try:
        shop = conn.execute(
            """INSERT INTO shops (owner_name, shop_name, business_category, location, preferred_language)
               VALUES (:owner_name, :shop_name, :business_category, :location, :preferred_language)""",
            payload.model_dump(),
        )
        conn.execute(
            "INSERT INTO business_profiles (user_id, shop_id) VALUES (?, ?)",
            (user_id, shop.lastrowid),
        )
        conn.execute(
            "INSERT INTO activities (shop_id, activity_type, title) VALUES (?, 'profile', 'Business profile created')",
            (shop.lastrowid,),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "profile_exists") from exc
    return shop_response(profile_or_404(conn, user_id))
