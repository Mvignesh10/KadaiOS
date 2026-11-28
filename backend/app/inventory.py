"""Inventory reads derive physical and sellable quantities from batches."""

from datetime import date, timedelta
import sqlite3

from app.schemas import InventoryResponse, ProductResponse

NEAR_EXPIRY_DAYS = 3


def list_stock(
    conn: sqlite3.Connection, shop_id: int | None, today: date, *, include_archived: bool = False,
) -> list[InventoryResponse]:
    # A missing shop scope is used only for the public demo catalogue.
    rows = conn.execute(
        """SELECT i.*, COALESCE(i.display_name, p.name) AS name,
                  COALESCE(i.category_override, p.category) AS category, p.unit,
                  CASE WHEN i.barcode_override = '' THEN NULL ELSE COALESCE(i.barcode_override, p.barcode) END AS barcode,
                  p.created_at,
                  COALESCE(SUM(b.quantity_milli), 0) AS quantity_milli,
                  COALESCE(SUM(CASE WHEN b.expiry_date IS NULL OR b.expiry_date >= :today
                      THEN b.quantity_milli ELSE 0 END), 0) AS available_quantity_milli,
                  COALESCE(SUM(CASE WHEN b.expiry_date < :today THEN b.quantity_milli ELSE 0 END), 0)
                      AS expired_quantity_milli,
                  MIN(CASE WHEN b.quantity_milli > 0 AND b.expiry_date >= :today
                      THEN b.expiry_date END) AS next_expiry_date
           FROM shop_inventory i
           JOIN catalog_products p ON p.id = i.product_id
           JOIN shops s ON s.id = i.shop_id
           LEFT JOIN inventory_batches b ON b.shop_id = i.shop_id AND b.product_id = i.product_id
           WHERE (i.shop_id = :shop OR (:shop IS NULL AND s.is_demo = 1))
               AND (:include_archived OR i.archived_at IS NULL)
           GROUP BY i.shop_id, i.product_id
           ORDER BY i.shop_id, name COLLATE NOCASE, p.id""",
        {"shop": shop_id, "today": today.isoformat(), "include_archived": include_archived},
    )
    near_through = (today + timedelta(days=NEAR_EXPIRY_DAYS)).isoformat()
    inventory = [
        InventoryResponse(
            **dict(row),
            is_low_stock=row["available_quantity_milli"] <= row["low_stock_threshold_milli"],
            is_near_expiry=row["next_expiry_date"] is not None and row["next_expiry_date"] <= near_through,
        )
        for row in rows
    ]
    if shop_id is None:
        return inventory
    items = {item.product_id: item for item in inventory}
    for row in conn.execute(
        """SELECT a.product_id, a.language, a.alias
           FROM product_aliases a JOIN shop_inventory i ON i.product_id = a.product_id
           WHERE i.shop_id = ? AND (a.shop_id IS NULL OR a.shop_id = ?)
             AND (i.display_name IS NULL OR a.shop_id IS NOT NULL)
           ORDER BY a.shop_id IS NULL, a.id""", (shop_id, shop_id),
    ):
        if row["product_id"] in items:
            items[row["product_id"]].localized_names.setdefault(row["language"], row["alias"])
    return inventory


def compatibility_product(stock: InventoryResponse) -> ProductResponse:
    """Keep the Step 6 product payload for the current mobile dashboard."""
    return ProductResponse(
        id=stock.product_id, shop_id=stock.shop_id, name=stock.name, category=stock.category, unit=stock.unit,
        quantity=stock.quantity_milli / 1000, purchase_price=stock.purchase_price_paise / 100,
        selling_price=stock.selling_price_paise / 100, stock_threshold=stock.low_stock_threshold_milli / 1000,
        expiry_date=stock.next_expiry_date, is_low_stock=stock.is_low_stock,
    )
