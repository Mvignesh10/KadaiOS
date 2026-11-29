"""Typed and browser speech turns using the existing conversation endpoints."""

from pathlib import Path
from uuid import uuid4

import streamlit as st

from backend_adapter import DemoError
from shell_ui import go
from ui import bill_items, qty, receipt, rupees

_SPEECH = st.components.v2.component(
    "kadaios_browser_speech",
    html="""<div class="panel">
        <div class="recorder">
          <button type="button" data-start>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"
                 stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <rect x="9" y="2.5" width="6" height="12" rx="3"/>
              <path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3.5m-3.5 0h7"/>
            </svg>
          </button>
          <div data-mic-label></div>
        </div>
        <div class="playback"><button type="button" data-play hidden></button>
          <button type="button" data-stop hidden></button></div>
        <div role="status" aria-live="polite"></div>
      </div>""",
    css=Path(__file__).with_name("speech.css").read_text(encoding="utf-8"),
    js=Path(__file__).with_name("speech.js").read_text(encoding="utf-8"),
)


def submit(ui, route, *, display=None, **values):
    path = f"/api/{route}"
    ui.state["voice_request"] = (path, uuid4().hex, ui.language, display, values)
    finish(ui)


def finish(ui):
    path, event_id, language, display, values = ui.state["voice_request"]
    try:
        with st.spinner(ui.t("assist.processing")):
            result = ui.demo.voice(ui.shop, language, path, event_id=event_id, **values)
    except DemoError as exc:
        if exc.status < 500:
            ui.state.pop("voice_request")
        raise
    chat = ui.state.setdefault("chat", [])
    if display:
        chat.append(("user", display))
    chat.append(("assistant", result["message"]))
    del chat[:-24]
    ui.state["voice_reply"] = result
    ui.state.pop("voice_request")
    st.rerun()


def voice_card(ui, reply):
    t = ui.t
    card = reply["card"] or {}
    kind = card.get("kind")
    action = reply["pending_action_id"]
    busy = "voice_request" in ui.state
    if kind == "bill":
        bill_items(ui, card["items"])
        st.metric(t("ops.estimatedTotal"), rupees(card["total_paise"]))
        if card["payment_method"]:
            st.caption(t("ops." + card["payment_method"]))
    if kind == "receipt":
        receipt(ui, card["receipt"])
        ui.state["receipt"] = card["receipt"]["id"]
    if kind == "choices":
        for product in card["products"]:
            if st.button(product["name"], key=f"voice_choice_{product['id']}", disabled=busy):
                submit(ui, "voice/interpret", selected_product_id=product["id"], display=product["name"])
    if kind == "stock":
        ui.table([{t("ops.product"): row["name"], t("ops.available"):
                   f"{qty(row['available_quantity_milli'])} {ui.unit(row['unit'])}"}
                  for row in card.get("products", [])])
    if kind == "aliases":
        ui.table([{t("assist.nickname"): row["alias"]} for row in card["aliases"]])
    if reply["required"] in {"bill_payment", "money_payment"}:
        methods = ("cash", "upi", "credit") if reply["required"] == "bill_payment" else ("cash", "upi")
        for method in methods:
            if st.button(t(f"ops.{method}"), key=f"voice_{method}", disabled=busy):
                submit(ui, "voice/interpret", transcript=method, display=t(f"ops.{method}"))
    if action:
        label = "ops.confirmBill" if kind == "bill" else "ops.confirm"
        if st.button(t(label), key="voice_confirm", type="primary", disabled=busy):
            submit(ui, "voice/confirm", action_id=action)
    if action or reply["status"] == "clarify":
        if st.button(t("ops.cancel"), key="voice_cancel", disabled=busy):
            submit(ui, "voice/cancel", action_id=action)


def microphone(ui, *, on_home=False, reply=None):
    t = ui.t
    speech = _SPEECH(
        key=f"speech_{'home' if on_home else 'assistant'}_{ui.shop}", on_transcript_change=lambda: None,
        data={
            "home": on_home, "listening": t("listening"), "transcribing": t("transcribing"),
            "locale": f"{ui.language}-IN", "reply": reply["message"] if reply else "",
            "replyLocale": reply["locale"] if reply else f"{ui.language}-IN",
            **{field: t("assist." + key) for field, key in (
                ("start", "startMic"), ("finish", "stopMic"), ("starting", "starting"), ("play", "replay"),
                ("stop", "stopVoice"), ("unavailable", "micUnavailable"), ("denied", "denied"),
                ("noSpeech", "noSpeech"), ("languageUnavailable", "languageUnavailable"), ("service", "speechService"),
                ("timeout", "timeout"), ("outputUnavailable", "outputUnavailable"), ("noVoice", "noVoice"),
            )},
        },
    )
    if isinstance(speech.transcript, str) and speech.transcript.strip():
        ui.state["transcript"] = speech.transcript.strip()[:500]
        if on_home:
            go("nav.speak")
            st.rerun()


def assistant(ui):
    t = ui.t
    st.caption(t("guide"))
    for role, message in ui.state.get("chat", []):
        with st.chat_message(role):
            st.text(message)
    reply = ui.state.get("voice_reply")
    if reply:
        voice_card(ui, reply)
    if "voice_request" in ui.state:
        if st.button(t("assist.retry"), type="primary"):
            finish(ui)
        return
    microphone(ui, reply=reply)
    # A transcript only fills the editable field. Sending stays an explicit action.
    input_key = f"command_{ui.shop}"
    if transcript := ui.state.pop("transcript", None):
        st.session_state[input_key] = transcript
    with st.form("assistant_command", clear_on_submit=True):
        command = st.text_input(t("assist.command"), placeholder=t("assist.commandHint"), max_chars=500, key=input_key)
        if st.form_submit_button(t("assist.send"), type="primary") and command.strip():
            submit(ui, "voice/interpret", display=command.strip(), transcript=command.strip(),
                   action_id=reply["pending_action_id"] if reply else None)
    with st.expander(t("help.title")):
        st.caption(t("browser_voice"))
        st.caption(t("assist.privacy"))
