"""Aggregate completed transactions and prioritize shop-specific advice."""

from collections import defaultdict
from datetime import date, timedelta

from app.business_time import business_stamp
from app.shop_operations import now
from app.stock_intelligence import (
    EXPIRY_STATES, InventoryIntelligence, expiry_summary,
)


def sales_by_day(conn, shop, first, end):
    return conn.execute(
        """SELECT date(s.occurred_at, '+330 minutes') AS day, COUNT(DISTINCT s.id) AS bills,
                  SUM(i.line_total_paise) AS revenue,
                  SUM(CASE WHEN s.payment_method='cash' THEN i.line_total_paise ELSE 0 END) AS cash,
                  SUM(CASE WHEN s.payment_method='upi' THEN i.line_total_paise ELSE 0 END) AS upi,
                  SUM(CASE WHEN s.payment_method='credit' THEN i.line_total_paise ELSE 0 END) AS credit
           FROM sales s JOIN sale_items i ON i.sale_id=s.id AND i.shop_id=s.shop_id
           WHERE s.shop_id=? AND s.occurred_at>=? AND s.occurred_at<?
           GROUP BY day""", (shop, business_stamp(first), business_stamp(end)),
    ).fetchall()


def trend(current, previous, comparable):
    if not comparable:
        return {"state": "insufficient_data", "change_pct": None}
    if not previous:
        return {"state": "no_baseline", "change_pct": None}
    return {"state": "up" if current > previous else "down" if current < previous else "flat",
            "change_pct": round((current - previous) * 100 / previous, 1)}


def business_summary(engine: InventoryIntelligence) -> dict:
    conn, shop, today = engine.conn, engine.shop, engine.today
    start = today - timedelta(days=30)
    end = today + timedelta(days=1)
    rows = sales_by_day(conn, shop, start, end)
    sales = {row["day"]: row for row in rows}
    money_rows = conn.execute(
        """SELECT date(occurred_at, '+330 minutes') AS day, category, payment_method, SUM(amount_paise) AS amount
           FROM expenses WHERE shop_id=? AND occurred_at>=? AND occurred_at<? GROUP BY day, category, payment_method
           UNION ALL
           SELECT date(occurred_at, '+330 minutes'), NULL, payment_method, SUM(amount_paise)
           FROM other_income WHERE shop_id=? AND occurred_at>=? AND occurred_at<? GROUP BY 1, payment_method""",
        (shop, business_stamp(start), business_stamp(end), shop, business_stamp(start), business_stamp(end)),
    ).fetchall()
    finance = defaultdict(list)
    for row in money_rows:
        finance[row["day"]].append(row)

    def period(first, last):
        revenue = bills = cash = upi = other = expense = credit = 0
        expense_categories = defaultdict(int)
        for offset in range((last - first).days):
            day = (first + timedelta(days=offset)).isoformat()
            sale = sales.get(day)
            if sale:
                revenue += sale["revenue"]
                bills += sale["bills"]
                cash += sale["cash"]
                upi += sale["upi"]
                credit += sale["credit"]
            for record in finance[day]:
                amount = record["amount"]
                if record["category"] is None:
                    other += amount
                    cash += amount if record["payment_method"] == "cash" else 0
                    upi += amount if record["payment_method"] == "upi" else 0
                else:
                    expense += amount
                    expense_categories[record["category"].casefold()] += amount
        return {
            "sales_paise": revenue, "bill_count": bills,
            "average_bill_paise": (2 * revenue + bills) // (2 * bills) if bills else None,
            "cash_paise": cash, "upi_paise": upi, "other_income_paise": other, "expense_paise": expense,
            "credit_paise": credit, "received_paise": cash + upi, "net_flow_paise": cash + upi - expense,
            "expense_categories": [{"category": name, "amount_paise": amount}
                                   for name, amount in sorted(expense_categories.items(), key=lambda pair: (-pair[1], pair[0]))],
        }

    week, prior = today - timedelta(days=7), today - timedelta(days=14)
    earliest = conn.execute(
        """SELECT MIN(occurred_at) FROM (
             SELECT MIN(occurred_at) AS occurred_at FROM sales WHERE shop_id=?
             UNION ALL SELECT MIN(occurred_at) FROM expenses WHERE shop_id=?
             UNION ALL SELECT MIN(occurred_at) FROM other_income WHERE shop_id=?
           )""", (shop, shop, shop),
    ).fetchone()[0]
    observed = 0
    if earliest:
        day = conn.execute("SELECT date(?, '+330 minutes')", (earliest,)).fetchone()[0]
        observed = min(30, max(0, (today - date.fromisoformat(day)).days))
    current, previous = period(week, today), period(prior, week)
    outstanding = conn.execute(
        """SELECT COALESCE(SUM(i.line_total_paise),0) FROM sales s
           JOIN sale_items i ON i.sale_id=s.id AND i.shop_id=s.shop_id
           WHERE s.shop_id=? AND s.payment_method='credit' AND s.occurred_at<?""", (shop, business_stamp(end)),
    ).fetchone()[0]
    ranked, slow, categories = [], [], defaultdict(int)
    for product, item in engine.inventory.items():
        recent = [row for row in engine.history[product] if row["day"] >= week.isoformat()]
        if recent:
            revenue = sum(row["revenue"] for row in recent)
            categories[item.category] += revenue
            ranked.append({**engine.product(product), "sales_paise": revenue,
                           "quantity_milli": sum(row["quantity"] for row in recent),
                           "bill_count": sum(row["bills"] for row in recent), "selling_days": len(recent)})
        if (item.available_quantity_milli and engine.observed_days(product, 14) == 14
                and not any(row["day"] >= prior.isoformat() for row in engine.history[product])
                and engine.supply_gaps(product, 14) == 0):
            slow.append({**engine.product(product), "available_milli": item.available_quantity_milli})
    ranked.sort(key=lambda row: (-row["sales_paise"], -row["bill_count"], row["product_id"]))
    return {
        "business_date": today.isoformat(), "observed_days": observed, "today": period(today, end),
        "week": current, "previous_week": previous, "month": period(start, today),
        "sales_comparison": trend(current["sales_paise"], previous["sales_paise"], observed >= 14),
        "expense_comparison": trend(current["expense_paise"], previous["expense_paise"], observed >= 14),
        "outstanding_paise": outstanding, "best_products": ranked,
        "fast_products": [row for row in ranked if row["selling_days"] >= 3],
        "slow_products": slow,
        "sales_categories": [{"category": key, "sales_paise": value}
                             for key, value in sorted(categories.items(), key=lambda pair: (-pair[1], pair[0]))],
        "daily_sales": [{"date": (week + timedelta(days=i)).isoformat(),
                         "sales_paise": sales[(week + timedelta(days=i)).isoformat()]["revenue"]
                         if (week + timedelta(days=i)).isoformat() in sales else 0} for i in range(7)],
    }


def recommendations(engine, forecasts, batches, business):
    results = []
    stamp = now()

    def add(category, priority, action, evidence, *, issue=None):
        results.append({
            "id": f"{category}-{issue or evidence.get('product_id', 'shop')}",
            "shop_id": engine.shop, "category": category, "priority": priority, "action": action,
            "message_key": f"intel.tip.{category}", "explanation_key": f"intel.why.{category}",
            "evidence": evidence, "generated_at": stamp,
        })

    for batch in batches:
        if batch["state"] in EXPIRY_STATES:
            expired = batch["state"] == "expired"
            add("expired" if expired else "expiry", 1 if expired else 3 if batch["days_until_expiry"] <= 3 else 6,
                batch["action"], batch, issue=batch["batch_id"])
    for forecast in forecasts:
        risk = forecast["risk"]
        if risk in {"critical", "restock_soon"}:
            add("stockout" if risk == "critical" else "restock", 2 if risk == "critical" else 4, "review_purchase", forecast)
    weekly = business["week"]
    if weekly["net_flow_paise"] < 0:
        add("money_flow", 5, "review_money", weekly)
    if business["outstanding_paise"]:
        add("credit", 7, "review_money", {"amount_paise": business["outstanding_paise"]})
    if weekly["expense_categories"]:
        add("expenses", 7, "review_money", {**weekly["expense_categories"][0], **business["expense_comparison"]})
    for product in business["slow_products"][:3]:
        add("slow", 8, "review_purchase", product)
    for product in business["fast_products"][:3]:
        if not any(row["evidence"].get("product_id") == product["product_id"]
                   and row["category"] in {"stockout", "restock"} for row in results):
            add("fast", 8, "review_purchase", product)
    if business["sales_comparison"]["state"] == "up":
        add("growth", 8, "review_sales", business["sales_comparison"])
    if business["observed_days"] < 14:
        add("insufficient", 9, "review_sales", {"observed_days": business["observed_days"]})
    return sorted(results, key=lambda tip: (tip["priority"], tip["id"]))


class Intelligence:
    def __init__(self, conn, shop, today, inventory=None):
        self.inventory = InventoryIntelligence(conn, shop, today, inventory)
        self.forecasts = sorted(
            (self.inventory.forecast(product) for product in self.inventory.inventory),
            key=lambda row: (("critical", "restock_soon", "monitor", "insufficient_data", "healthy").index(row["risk"]),
                             row["days_remaining"] if row["days_remaining"] is not None else float("inf"), row["product_id"]),
        )
        self.batches = self.inventory.expiry_batches()
        self.business = business_summary(self.inventory)
        self.recommendations = recommendations(self.inventory, self.forecasts, self.batches, self.business)

    def dashboard(self):
        return {
            "critical_count": sum(row["risk"] == "critical" for row in self.forecasts),
            "restock_count": sum(row["risk"] == "restock_soon" for row in self.forecasts),
            **expiry_summary(self.batches),
            "recommendations": self.recommendations[:5],
            "notification_count": len(self.recommendations),
        }
