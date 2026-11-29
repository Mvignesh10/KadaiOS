"""Entrypoint for KadaiOS Interactive Web Demo."""

import streamlit as st

from backend_adapter import ROOT, DemoError, DemoSession
from assistant_ui import assistant, finish, submit, voice_card
from intelligence_ui import expiry, home, smart_tips, stock_warnings
from labels import ERRORS, LANGUAGES, labels
from ui import ShopUI, bills, history, money, stock

BRAND = ROOT / "mobile" / "assets" / "branding"
TITLE = "KadaiOS Interactive Web Demo"


def select_shop(demo, t, key):
    shops = {shop["id"]: shop["shop_name"] for shop in demo.call("GET", "/api/shops")}
    return st.selectbox(t("profile.demoTitle"), list(shops), index=None, key=key,
                        format_func=shops.__getitem__, placeholder=t("onboard.choose"))


def settings(demo, t, shop):
    shop_id = select_shop(demo, t, "switch_shop")
    if st.button(t("settings.switch"), disabled=shop_id is None or shop_id == shop):
        st.session_state.shop_id = shop_id
        st.rerun()
    with st.expander(t("reset")):
        confirmed = st.checkbox(t("reset_prompt"))
        if st.button(t("reset"), disabled=not confirmed):
            fresh = DemoSession()
            demo.close()
            st.session_state.demo = fresh
            st.session_state.shop_ui = {}
            st.session_state.pop("shop_id", None)
            st.session_state["intro_notice"] = True
            st.rerun()


def stock_page(ui):
    if "voice_request" in ui.state:
        if st.button(ui.t("assist.retry")):
            finish(ui)
        return
    reply = ui.state.get("voice_reply")
    if reply and (reply["card"] or {}).get("kind") == "alias":
        st.text(reply["message"])
        voice_card(ui, reply)

    def propose(product_id, alias):
        submit(ui, f"products/{product_id}/aliases", alias=alias)

    stock(ui, propose)


PAGES = {
    "nav.home": home, "tool.bills": bills, "nav.speak": assistant, "tool.stock": stock_page,
    "tool.money": money, "feature.stockWarnings": stock_warnings, "feature.saveProducts": expiry,
    "feature.smartTips": smart_tips, "ops.history": history, "settings.title": None,
}


def main():
    st.set_page_config(page_title=TITLE, page_icon=str(BRAND / "favicon-48.png"), layout="centered")
    st.logo(str(BRAND / "logo-horizontal.png"), icon_image=str(BRAND / "icon-light-256.png"))
    language = st.sidebar.selectbox("Language · மொழி", list(LANGUAGES), format_func=LANGUAGES.__getitem__,
                                    key="language")
    t = labels(language)
    st.title(TITLE)
    st.caption(t("welcome.tagline"))
    if language == "en":
        st.caption(labels("ta")("welcome.tagline"))
    st.info(t("fictional"))

    try:
        if "demo" not in st.session_state:
            st.session_state.demo = DemoSession()
            st.session_state.shop_ui = {}
        demo = st.session_state.demo
        shop = st.session_state.get("shop_id")
        if shop is None:
            if st.session_state.pop("intro_notice", False):
                st.success(t("reset_done"))
            shop = select_shop(demo, t, "first_shop")
            if st.button(t("onboard.open"), type="primary", disabled=shop is None):
                st.session_state.shop_id = shop
                st.rerun()
            return

        profile = demo.call("GET", f"/api/shops/{shop}")
        st.text(profile["shop_name"])
        page = st.selectbox(t("navigation"), list(PAGES), format_func=t, key="page")
        st.header(t(page))
        state = st.session_state.shop_ui.setdefault(shop, {})
        ui = ShopUI(demo, shop, language, t, state)
        if notice := state.pop("notice", None):
            st.success(t(notice))
        if page == "settings.title":
            settings(demo, t, shop)
        else:
            PAGES[page](ui)
    except DemoError as exc:
        st.error(t(ERRORS.get(exc.code, "ops.errInput")))


main()
