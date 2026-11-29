"""Shop-scoped forecasts and batch expiry analysis based on recorded sales."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP
import sqlite3

from pydantic import BaseModel, ConfigDict, Field

from app.business_time import KOLKATA, business_stamp
from app.inventory import list_stock
from app.shop_operations import FRACTIONAL_UNITS

MIN_DAYS = 5
OBSERVATION_DAYS = 7
EXPIRY_STATES = ("expired", "today", "tomorrow", "three_days", "seven_days")


class RestockPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    supplier_days: int = Field(default=2, ge=1, le=60)
    buffer_days: int = Field(default=1, ge=0, le=30)
    coverage_days: int = Field(default=7, ge=1, le=60)


def preferences(conn, shop: int) -> RestockPreferences:
    row = conn.execute(
        "SELECT supplier_days, buffer_days, coverage_days FROM restock_preferences WHERE shop_id = ?", (shop,)
    ).fetchone()
    return RestockPreferences(**dict(row)) if row else RestockPreferences()


def rounded(value: Decimal) -> int:
    return int(value.to_integral_value(rounding=ROUND_HALF_UP))


def days_since(today: date, first: str) -> int:
    return max(0, (today - date.fromisoformat(first[:10])).days)


def daily_product_sales(conn, shop: int, first: date, end: date) -> list[sqlite3.Row]:
    return conn.execute(
        """SELECT i.product_id, date(s.occurred_at, '+330 minutes') AS day,
                  SUM(i.quantity_milli) AS quantity, COUNT(DISTINCT s.id) AS bills,
                  SUM(i.line_total_paise) AS revenue
           FROM sales s JOIN sale_items i ON i.sale_id=s.id AND i.shop_id=s.shop_id
           WHERE s.shop_id=? AND s.occurred_at>=? AND s.occurred_at<?
           GROUP BY i.product_id, day""", (shop, business_stamp(first), business_stamp(end)),
    ).fetchall()


class InventoryIntelligence:
    def __init__(self, conn: sqlite3.Connection, shop: int, today: date, inventory=None):
        self.conn, self.shop, self.today = conn, shop, today
        self.inventory = {item.product_id: item for item in (
            list_stock(conn, shop, today) if inventory is None else inventory
        )}
        self.settings = preferences(conn, shop)
        self.history = defaultdict(list)
        for row in daily_product_sales(conn, shop, today - timedelta(days=30), today):
            self.history[row["product_id"]].append(row)
        self.batches = defaultdict(list)
        for row in conn.execute(
            """SELECT * FROM inventory_batches WHERE shop_id=?
               ORDER BY product_id, expiry_date IS NULL, expiry_date, purchase_date, id""", (shop,),
        ):
            self.batches[row["product_id"]].append(row)
        self.movements = defaultdict(list)
        for row in conn.execute(
            """SELECT batch_id, date(occurred_at, '+330 minutes') AS day, SUM(quantity_delta_milli) AS delta
               FROM stock_movements WHERE shop_id=? GROUP BY batch_id, day ORDER BY day""", (shop,),
        ):
            self.movements[row["batch_id"]].append(row)

    def observed_days(self, product: int, limit: int) -> int:
        item = self.inventory[product]
        created = datetime.fromisoformat(item.created_at).replace(tzinfo=timezone.utc).astimezone(KOLKATA).date()
        evidence = [created.isoformat()]
        evidence.extend(row["day"] for row in self.history[product])
        for batch in self.batches[product]:
            moves = self.movements[batch["id"]]
            # For new stock entries, the movement establishes when stock was recorded.
            evidence.append(moves[0]["day"] if moves else batch["purchase_date"])
        return min(limit, days_since(self.today, min(day for day in evidence if day)))

    def supply_gaps(self, product: int, days: int) -> int | None:
        batches = self.batches[product]
        if not batches or any(
            not self.movements[b["id"]] or sum(m["delta"] for m in self.movements[b["id"]]) != b["quantity_milli"]
            for b in batches
        ):
            return None
        gaps = 0
        for offset in range(1, days + 1):
            day = (self.today - timedelta(days=offset)).isoformat()
            available = sum(
                sum(m["delta"] for m in self.movements[b["id"]] if m["day"] <= day)
                for b in batches if not b["expiry_date"] or b["expiry_date"] >= day
            )
            gaps += available <= 0
        return gaps

    def demand(self, product: int) -> tuple[int, Decimal | None]:
        days = self.observed_days(product, OBSERVATION_DAYS)
        first = (self.today - timedelta(days=days)).isoformat()
        sold = sum(row["quantity"] for row in self.history[product] if row["day"] >= first)
        return days, Decimal(sold) / days if days >= MIN_DAYS else None

    def product(self, product_id: int) -> dict:
        item = self.inventory[product_id]
        return {"product_id": product_id, "name": item.name, "localized_names": item.localized_names, "unit": item.unit}

    def forecast(self, product: int) -> dict:
        item = self.inventory[product]
        days, demand = self.demand(product)
        available = item.available_quantity_milli
        gap = self.supply_gaps(product, days)
        settings = self.settings
        lead_buffer = settings.supplier_days + settings.buffer_days
        remaining = Decimal(available) / demand if demand else None
        reorder = demand * lead_buffer if demand is not None else None
        perishability = []
        shelf_lives = [
            (date.fromisoformat(b["expiry_date"]) - date.fromisoformat(b["purchase_date"])).days + 1
            for b in self.batches[product] if b["expiry_date"]
        ]
        horizon = max(lead_buffer, int(remaining) if remaining is not None else 0)
        dated_soon = item.next_expiry_date and days_since(date.fromisoformat(item.next_expiry_date), self.today.isoformat()) <= horizon
        coverage = settings.coverage_days
        if shelf_lives:
            coverage = min(coverage, min(shelf_lives))
            if dated_soon:
                perishability.append("near_expiry")
        elif item.category.casefold() in {"dairy", "bakery", "produce"}:
            coverage = min(coverage, 2)
            perishability.append("unknown_shelf_life")
        if gap:
            perishability.append("availability_gap")
        observed_month = self.observed_days(product, 30)
        if observed_month >= 14:
            week_start = (self.today - timedelta(days=7)).isoformat()
            previous_start = (self.today - timedelta(days=14)).isoformat()
            previous_sales = sum(row["quantity"] for row in self.history[product]
                                 if previous_start <= row["day"] < week_start)
            if previous_sales and abs(demand * 7 - previous_sales) >= Decimal(previous_sales) / 2:
                perishability.append("changing_sales")
        if available == 0 or (remaining is not None and remaining <= settings.supplier_days):
            risk = "critical"
        elif item.is_low_stock or (reorder is not None and available <= reorder and demand):
            risk = "restock_soon"
        elif demand is None:
            risk = "insufficient_data"
        elif perishability:
            risk = "monitor"
        else:
            risk = "healthy"
        order = None
        if demand is not None:
            quantity = max(Decimal(0), demand * (lead_buffer + coverage) - available)
            step = 1 if item.unit in FRACTIONAL_UNITS else 1000
            order = int((quantity / step).to_integral_value(rounding=ROUND_CEILING)) * step
        return {
            **self.product(product), "available_milli": available, "threshold_milli": item.low_stock_threshold_milli,
            "observed_days": days, "average_daily_milli": rounded(demand) if demand is not None else None,
            "observed_days_30": observed_month, "sold_milli_30": sum(row["quantity"] for row in self.history[product]),
            "days_remaining": 0 if not available else float(round(remaining, 2)) if remaining is not None else None,
            "reorder_point_milli": rounded(reorder) if reorder is not None else None,
            "recommended_milli": order, "risk": risk, "warnings": perishability,
            "supply_gap_days": gap, "target_coverage_days": coverage,
        }

    def expiry_batches(self) -> list[dict]:
        results = []
        for product, item in self.inventory.items():
            _, demand = self.demand(product)
            allocated = Decimal(0)
            for batch in self.batches[product]:
                quantity = batch["quantity_milli"]
                if not quantity:
                    continue
                expiry = batch["expiry_date"]
                days = (date.fromisoformat(expiry) - self.today).days if expiry else None
                state = expiry_state(days)
                unsold = None
                if days is not None and days < 0:
                    unsold = quantity
                elif demand is not None and days is not None:
                    sold = min(Decimal(quantity), max(Decimal(0), demand * (days + 1) - allocated))
                    allocated += sold
                    unsold = rounded(quantity - sold)
                cost = batch["purchase_price_paise"]
                results.append({
                    **self.product(product), "batch_id": batch["id"], "quantity_milli": quantity,
                    "purchase_date": batch["purchase_date"], "expiry_date": expiry, "days_until_expiry": days,
                    "state": state, "unit_cost_paise": cost,
                    "cost_paise": (quantity * cost + 500) // 1000 if cost is not None else None,
                    "potential_retail_paise": (quantity * item.selling_price_paise + 500) // 1000 if state != "expired" else None,
                    "estimated_unsold_milli": unsold,
                    "action": "remove_expired" if state == "expired" else "sell_earliest" if state in EXPIRY_STATES else None,
                })
        return sorted(results, key=lambda row: (row["expiry_date"] is None, row["expiry_date"] or "", row["batch_id"]))


def expiry_state(days: int | None) -> str:
    if days is None:
        return "unknown"
    if days < 0:
        return "expired"
    if days <= 1:
        return ("today", "tomorrow")[days]
    if days <= 3:
        return "three_days"
    return "seven_days" if days <= 7 else "clear"


def expiry_summary(batches: list[dict]) -> dict:
    warnings = [row for row in batches if row["state"] in EXPIRY_STATES]
    return {
        "near_expiry_count": sum(row["state"] != "expired" for row in warnings),
        "expired_count": sum(row["state"] == "expired" for row in warnings),
        "cost_paise": sum(row["cost_paise"] or 0 for row in warnings),
        "unknown_cost_count": sum(row["cost_paise"] is None for row in warnings),
    }
