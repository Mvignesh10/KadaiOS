"""Phase 4 views over the existing intelligence API projections."""

import streamlit as st

from assistant_ui import microphone
from shell_ui import cards, go
from ui import metrics, qty, rupees, transaction_table

RISK = {
    "critical": "intel.riskCritical", "restock_soon": "intel.riskRestock", "monitor": "intel.riskMonitor",
    "insufficient_data": "intel.riskInsufficient", "healthy": "intel.riskHealthy",
}
WARNINGS = {
    "near_expiry": "intel.warnExpiry", "unknown_shelf_life": "intel.warnShelfLife",
    "availability_gap": "intel.warnSupply", "changing_sales": "intel.warnChangingSales",
}
EXPIRY = {
    "expired": "attention.expired", "today": "intel.expiresToday", "tomorrow": "intel.expiresTomorrow",
    "three_days": "intel.expiresThree", "seven_days": "intel.expiresSeven",
    "clear": "intel.expiryClear", "unknown": "intel.expiryUnknown",
}
ACTION = {"remove_expired": "intel.removeExpired", "sell_earliest": "intel.sellEarliest"}
TREND = {"up": "intel.trendUp", "down": "intel.trendDown", "flat": "intel.trendFlat",
         "insufficient_data": "intel.shortHistory", "no_baseline": "intel.noBaseline"}


def tips(ui, recommendations):
    t = ui.t
    st.subheader(t("intel.recommendations"))
    if not recommendations:
        st.caption(t("ops.empty"))
    for tip in recommendations:
        st.markdown(f"**{t(tip['message_key'])}**")
        if "name" in tip["evidence"]:
            st.text(ui.name(tip["evidence"]))
        st.caption(t(tip["explanation_key"]))


def home(ui):
    t = ui.t
    with st.container(key="kadaios_voice_home"):
        st.subheader(t("voice.title"), anchor=False)
        st.caption(t("dashboard.voiceInstruction"))
        microphone(ui, on_home=True)
        st.button(t("assist.command"), key="home_type", on_click=go, args=("nav.speak",))
    st.subheader(t("dashboard.tools"), anchor=False)
    cards(t)
    dashboard = ui.api("dashboard")
    metrics(ui, dashboard, {
        "dashboard.sales": "today_sales_paise", "ops.receivedToday": "today_received_paise",
        "dashboard.expenses": "today_expenses_paise", "ops.netFlow": "today_net_flow_paise",
        "ops.outstanding": "outstanding_paise",
    })
    risks = dashboard["intelligence"]
    st.subheader(t("attention.title"))
    st.write(f"{t('intel.riskCritical')} · {risks['critical_count']}  |  {t('intel.riskRestock')} · {risks['restock_count']}")
    st.write(f"{t('intel.nearBatches')} · {risks['near_expiry_count']}  |  {t('intel.expiredBatches')} · {risks['expired_count']}")
    st.subheader(t("dashboard.activity"))
    transaction_table(ui, dashboard["recent_transactions"])
    tips(ui, risks["recommendations"])


def stock_warnings(ui):
    t = ui.t
    data = ui.api("intelligence/stockout")
    ui.table([{
        t("ops.product"): ui.name(row), t("ops.unit"): ui.unit(row["unit"]),
        t("ops.available"): qty(row["available_milli"]), t("intel.dailySales"): qty(row["average_daily_milli"]),
        t("intel.daysLeft"): row["days_remaining"], t("ops.status"): t(RISK[row["risk"]]),
        t("intel.reorderPoint"): qty(row["reorder_point_milli"]), t("intel.buyQuantity"): qty(row["recommended_milli"]),
        t("feature.stockWarnings"): " ".join(t(WARNINGS[warning]) for warning in row["warnings"]),
    } for row in data["products"]])
    assumptions = data["assumptions"]
    st.caption(" · ".join(f"{t(label)} {assumptions[key]}" for label, key in (
        ("intel.delivery", "supplier_days"), ("intel.buffer", "buffer_days"), ("intel.coverage", "coverage_days"),
    )))


def expiry(ui):
    t = ui.t
    data = ui.api("intelligence/expiry")
    summary = data["summary"]
    st.metric(t("intel.costRisk"), rupees(summary["cost_paise"]))
    st.write(f"{t('intel.nearBatches')} · {summary['near_expiry_count']}  |  {t('intel.expiredBatches')} · {summary['expired_count']}")
    ui.table([{
        t("ops.product"): ui.name(row), t("ops.expiry"): row["expiry_date"] or t("ops.noExpiry"),
        t("ops.quantity"): f"{qty(row['quantity_milli'])} {ui.unit(row['unit'])}",
        t("ops.status"): t(EXPIRY[row["state"]]),
        t("intel.costRisk"): rupees(row["cost_paise"]),
        t("intel.unsold"): qty(row["estimated_unsold_milli"]),
        t("intel.recommendations"): t(ACTION[row["action"]]) if row["action"] else "—",
    } for row in data["batches"] if row["action"]])


def smart_tips(ui):
    t = ui.t
    result = ui.api("intelligence/recommendations")
    business = result["business"]
    comparison = business["sales_comparison"]
    st.metric(t("intel.weekSales"), rupees(business["week"]["sales_paise"]))
    st.caption(t(TREND[comparison["state"]]).replace("{{percent}}", str(abs(comparison["change_pct"] or 0))))
    metrics(ui, business["week"], {"intel.received": "received_paise", "intel.paidExpenses": "expense_paise",
                                   "intel.netFlow": "net_flow_paise"})
    ui.table([{t("ops.date"): row["date"], t("dashboard.sales"): rupees(row["sales_paise"])}
              for row in business["daily_sales"]])
    for label, field in (("intel.best", "best_products"), ("intel.slow", "slow_products")):
        st.subheader(t(label))
        ui.table([{t("ops.product"): ui.name(row), t("ops.quantity"):
                   f"{qty(row.get('quantity_milli', row.get('available_milli')))} {ui.unit(row['unit'])}"}
                  for row in business[field][:10]])
    ui.table([{t("ops.category"): t(f"ops.{row['category']}") if row["category"] in
               {"electricity", "rent", "transport", "wholesale", "wages", "packaging", "maintenance", "other"}
               else row["category"], t("intel.paidExpenses"): rupees(row["amount_paise"])}
              for row in business["week"]["expense_categories"]])
    tips(ui, result["recommendations"])
