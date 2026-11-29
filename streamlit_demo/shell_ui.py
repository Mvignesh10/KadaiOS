"""KadaiOS navigation and dashboard shortcuts."""

from pathlib import Path

import streamlit as st

TABS = (
    ("nav.home", "nav.home", "home"),
    ("tool.bills", "nav.bills", "receipt_long"),
    ("nav.speak", "nav.speak", "mic"),
    ("tool.stock", "nav.stock", "inventory_2"),
    ("nav.more", "nav.more", "more_horiz"),
)
TOOLS = (
    ("tool.bills", "receipt_long"),
    ("tool.stock", "inventory_2"),
    ("tool.money", "account_balance_wallet"),
    ("feature.stockWarnings", "warning"),
    ("feature.saveProducts", "event_available"),
    ("feature.smartTips", "trending_up"),
)
MORE_PAGES = {page for page, _ in TOOLS[2:]} | {"ops.history", "settings.title"}


def go(page):
    st.session_state.page = page


def styles():
    st.html(Path(__file__).with_name("shell.css"))


def navigation(t, page):
    selected = "nav.more" if page in MORE_PAGES else page
    with st.container(key="kadaios_nav"):
        for column, (destination, label, icon) in zip(st.columns(5, gap="xsmall"), TABS, strict=True):
            column.button(t(label), key=f"tab_{destination}", icon=f":material/{icon}:",
                          type="primary" if selected == destination else "secondary",
                          width="stretch", on_click=go, args=(destination,))


def shortcut(column, t, page, icon, key):
    column.button(t(page), key=key, icon=f":material/{icon}:", width="stretch",
                  on_click=go, args=(page,))


def cards(t):
    with st.container(key="kadaios_tools"):
        for index in range(0, len(TOOLS), 2):
            row = TOOLS[index:index + 2]
            for column, (page, icon) in zip(st.columns(2, gap="small"), row, strict=True):
                shortcut(column, t, page, icon, f"card_{page}")


def more(ui):
    with st.container(key="kadaios_more"):
        for page, icon in (*TOOLS[2:], ("ops.history", "history"), ("settings.title", "settings")):
            shortcut(st, ui.t, page, icon, f"more_{page}")
