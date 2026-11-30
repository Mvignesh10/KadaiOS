"""Streamlit entrypoint for the experimental KadaiOS Expo Web export."""

from pathlib import Path
import sys

import streamlit as st

here = Path(__file__).resolve().parent
sys.path[:0] = [
    str(directory) for directory in (here.parent / "backend", here)
    if str(directory) not in sys.path
]

from bridge import Visitor
from kadaios_expo_component import bundle, component

st.set_page_config(page_title="KadaiOS", page_icon="🛍️", layout="wide", initial_sidebar_state="collapsed")
st.html("""
<style>
  [data-testid="stHeader"] { display: none }
  [data-testid="stMainBlockContainer"] { max-width: none; padding: 0 }
  [data-testid="stVerticalBlock"] { gap: 0 }
  iframe[title="kadaios_expo_component.kadaios"] { display: block; width: 100% }
</style>
""")

if not (bundle / "index.html").is_file():
    st.error("The Expo export is missing. See streamlit_expo_experiment/README.md for the build command.")
    st.stop()

batch = component(key="kadaios-expo", reply=st.session_state.get("expo_reply"), default=None)
if isinstance(batch, dict) and batch.get("id") != st.session_state.get("expo_processed"):
    if "expo_visitor" not in st.session_state:
        st.session_state.expo_visitor = Visitor()
    reply = st.session_state.expo_visitor.handle(batch)
    if reply is not None:
        st.session_state.expo_reply = reply
        st.session_state.expo_processed = reply["id"]
        st.rerun()
