"""Read-only dashboard projections for the business day and recorded transactions."""

from datetime import date
import sqlite3

from app.business import shop_response
from app.business_time import business_today
from app.business_intelligence import Intelligence
from app.commerce import money_summary, transaction_history
from app.inventory import compatibility_product, list_stock
from app.schemas import (
    ActivityResponse, DashboardAlert, DashboardEvent, DashboardProduct, DashboardResponse,
    InventoryResponse, TransactionResponse, language_display_name,
)


def dashboard_products(inventory: list[InventoryResponse]) -> dict[int, DashboardProduct]:
    return {
        item.product_id: DashboardProduct(id=item.product_id, name=item.name, unit=item.unit,
                                         localized_names=item.localized_names)
        for item in inventory
    }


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
        """SELECT m.id, m.product_id, m.occurred_at, m.kind, m.quantity_delta_milli,
                  COALESCE(i.display_name, p.name) AS name, p.unit
           FROM stock_movements m JOIN shop_inventory i ON i.shop_id = m.shop_id AND i.product_id = m.product_id
           JOIN catalog_products p ON p.id = i.product_id
           WHERE m.shop_id = ? ORDER BY m.occurred_at DESC, m.id DESC LIMIT 8""", (shop_id,)
    ):
        delta = row["quantity_delta_milli"]
        product = products.get(row["product_id"]) or DashboardProduct(
            id=row["product_id"], name=row["name"], unit=row["unit"], localized_names={},
        )
        events.append(DashboardEvent(
            id=row["id"], kind="stock_in" if delta > 0 else "stock_out", occurred_at=row["occurred_at"],
            product=product, quantity_milli=abs(delta), movement=row["kind"],
        ))
    events.sort(key=lambda event: event.occurred_at, reverse=True)
    return events[:8]


def dashboard_for(conn: sqlite3.Connection, shop: sqlite3.Row) -> DashboardResponse:
    shop_id = shop["id"]
    today = business_today()
    language = shop["preferred_language"]
    if shop["is_demo"]:
        row = conn.execute("SELECT preferred_language FROM demo_shop_preferences WHERE shop_id = ?", (shop_id,)).fetchone()
        if row:
            language = row["preferred_language"]

    money = money_summary(conn, shop_id, today)
    sales, expenses = money["sales_paise"], money["spent_paise"]
    entries = transaction_history(conn, shop_id, financial_only=True)[:8]
    transactions = [TransactionResponse.model_validate(entry) for entry in entries]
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
            id=-(entry.id * 3 + ("sale", "expense", "income").index(entry.kind)), shop_id=shop_id, activity_type=entry.kind,
            title=entry.title, amount=entry.amount_paise / 100, created_at=entry.occurred_at,
        )
        for entry in transactions
    )
    activities.sort(key=lambda entry: entry.created_at, reverse=True)
    inventory = list_stock(conn, shop_id, today)
    low_stock = [compatibility_product(item) for item in inventory if item.is_low_stock]
    products = dashboard_products(inventory)

    return DashboardResponse(
        shop=shop_response(shop), shop_name=shop["shop_name"], business_date=today.isoformat(),
        language_code=language, language_name=language_display_name(language),
        today_sales=sales / 100, today_expenses=expenses / 100, today_sales_paise=sales, today_expenses_paise=expenses,
        today_received_paise=money["received_paise"], outstanding_paise=money["outstanding_paise"],
        today_net_flow_paise=money["net_flow_paise"], today_bill_count=money["bill_count"],
        product_count=len(inventory), available_product_count=sum(item.available_quantity_milli > 0 for item in inventory),
        low_stock_count=len(low_stock), low_stock_alerts=low_stock,
        out_of_stock_count=sum(item.available_quantity_milli == 0 for item in inventory),
        near_expiry_count=sum(item.is_near_expiry for item in inventory),
        recent_transactions=transactions, recent_activity=activities[:8],
        alerts=stock_alerts(inventory, products, today),
        recent_events=recent_events(conn, shop_id, transactions, products),
        intelligence=Intelligence(conn, shop_id, today, inventory).dashboard(),
    )
