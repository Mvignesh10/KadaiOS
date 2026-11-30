"""Keep the component name independent of the Streamlit entrypoint's location."""

from pathlib import Path

from streamlit.components.v1 import declare_component

bundle = Path(__file__).resolve().with_name("frontend")
component = declare_component("kadaios", path=str(bundle))
