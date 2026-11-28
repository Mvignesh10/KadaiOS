"""Read-only dashboard projections for the business day and recorded transactions."""

from datetime import date, timedelta
import sqlite3

from app.business import shop_response
from app.business_time import business_stamp, business_today
from app.inventory import compatibility_product, list_stock
from app.schemas import (
    ActivityResponse, DashboardAlert, DashboardEvent, DashboardProduct, DashboardResponse,
    InventoryResponse, TransactionResponse, language_display_name,
)


def dashboard_products(
    conn: sqlite3.Connection, shop_id: int, inventory: list[InventoryResponse],
) -> dict[int, DashboardProduct]:
    products = {
        item.product_id: DashboardProduct(id=item.product_id, name=item.name, unit=item.unit, localized_names={})
        for item in inventory
    }
    for row in conn.execute(
        """SELECT a.product_id, a.language, a.alias FROM product_aliases a
           JOIN shop_inventory i ON i.product_id = a.product_id
           WHERE i.shop_id = ? AND a.shop_id IS NULL ORDER BY a.id""", (shop_id,)
    ):
        products[row["product_id"]].localized_names.setdefault(row["language"], row["alias"])
    return products


def stock_alerts(
    inventory: list[InventoryResponse], products: dict[int, DashboardProduct], today: date,
) -> list[DashboardAlert]:
    alerts = []
    for item in inventory:
        product = products[item.product_id]
        if item.is_low_stock:
            available = item.available_quantity_milli
            alerts.append(DashboardAlert(
                kind="low_stock" if available else "out_of_stock", product=product, quantity_milli=available,
            ))
        if item.is_near_expiry and item.next_expiry_date:
            alerts.append(DashboardAlert(
                kind="near_expiry", product=product,
                days_until_expiry=(date.fromisoformat(item.next_expiry_date) - today).days,
            ))
        if item.expired_quantity_milli:
            alerts.append(DashboardAlert(kind="expired", product=product, quantity_milli=item.expired_quantity_milli))
    return alerts


def recent_events(
    conn: sqlite3.Connection, shop_id: int, transactions: list[TransactionResponse],
    products: dict[int, DashboardProduct],
) -> list[DashboardEvent]:
    events = [DashboardEvent(**entry.model_dump()) for entry in transactions]
    for row in conn.execute(
        """SELECT id, product_id, occurred_at, kind, quantity_delta_milli FROM stock_movements
           WHERE shop_id = ? ORDER BY occurred_at DESC, id DESC LIMIT 8""", (shop_id,)
    ):
        delta = row["quantity_delta_milli"]
        events.append(DashboardEvent(
            id=row["id"], kind="stock_in" if delta > 0 else "stock_out", occurred_at=row["occurred_at"],
            product=products[row["product_id"]], quantity_milli=abs(delta), movement=row["kind"],
        ))
    events.sort(key=lambda event: event.occurred_at, reverse=True)
    return events[:8]


def dashboard_for(conn: sqlite3.Connection, shop: sqlite3.Row) -> DashboardResponse:
    shop_id = shop["id"]
    today = business_today()
    start = business_stamp(today)
    end = business_stamp(today + timedelta(days=1))
    language = shop["preferred_language"]
    if shop["is_demo"]:
        row = conn.execute("SELECT preferred_language FROM demo_shop_preferences WHERE shop_id = ?", (shop_id,)).fetchone()
        if row:
            language = row["preferred_language"]

    sales = conn.execute(
        """SELECT COALESCE(SUM(i.line_total_paise), 0)
           FROM sales s JOIN sale_items i ON s.id = i.sale_id AND s.shop_id = i.shop_id
           WHERE s.shop_id = ? AND s.occurred_at >= ? AND s.occurred_at < ?""", (shop_id, start, end)
    ).fetchone()[0]
    expenses = conn.execute(
        """SELECT COALESCE(SUM(amount_paise), 0) FROM expenses
           WHERE shop_id = ? AND occurred_at >= ? AND occurred_at < ?""", (shop_id, start, end)
    ).fetchone()[0]
    snapshot = conn.execute(
        "SELECT sales_paise, expenses_paise FROM legacy_daily_totals WHERE shop_id = ? AND metric_date = ?",
        (shop_id, today.isoformat()),
    ).fetchone()
    if snapshot:
        sales += snapshot["sales_paise"]
        expenses += snapshot["expenses_paise"]

    entries = conn.execute(
        """SELECT s.id, 'sale' kind, s.description title, s.occurred_at, SUM(i.line_total_paise) amount_paise
           FROM sales s JOIN sale_items i ON s.id = i.sale_id AND s.shop_id = i.shop_id
           WHERE s.shop_id = :shop GROUP BY s.id
           UNION ALL
           SELECT e.id, 'expense', e.description, e.occurred_at, e.amount_paise
           FROM expenses e WHERE e.shop_id = :shop
           ORDER BY occurred_at DESC, kind, id DESC LIMIT 8""", {"shop": shop_id}
    )
    transactions = [TransactionResponse.model_validate(dict(row)) for row in entries]
    activities = [
        ActivityResponse.model_validate(dict(row))
        for row in conn.execute(
            """SELECT id, shop_id, activity_type, title, amount,
                      strftime('%Y-%m-%dT%H:%M:%SZ', created_at) AS created_at
               FROM activities WHERE shop_id = ? ORDER BY id DESC LIMIT 8""", (shop_id,)
        )
    ]
    activities.extend(
        ActivityResponse(
            id=-(entry.id * 2 + int(entry.kind == "expense")), shop_id=shop_id, activity_type=entry.kind,
            title=entry.title, amount=entry.amount_paise / 100, created_at=entry.occurred_at,
        )
        for entry in transactions
    )
    activities.sort(key=lambda entry: entry.created_at, reverse=True)
    inventory = list_stock(conn, shop_id, today)
    low_stock = [compatibility_product(item) for item in inventory if item.is_low_stock]
    products = dashboard_products(conn, shop_id, inventory)

    return DashboardResponse(
        shop=shop_response(shop), shop_name=shop["shop_name"], business_date=today.isoformat(),
        language_code=language, language_name=language_display_name(language),
        today_sales=sales / 100, today_expenses=expenses / 100, today_sales_paise=sales, today_expenses_paise=expenses,
        product_count=len(inventory), available_product_count=sum(item.available_quantity_milli > 0 for item in inventory),
        low_stock_count=len(low_stock), low_stock_alerts=low_stock,
        near_expiry_count=sum(item.is_near_expiry for item in inventory),
        recent_transactions=transactions, recent_activity=activities[:8],
        alerts=stock_alerts(inventory, products, today),
        recent_events=recent_events(conn, shop_id, transactions, products),
    )
