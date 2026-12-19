"""Mind-map menu: Calculator -> biasing method -> NPN / PNP. Returns the final choice."""
from pathlib import Path

import streamlit.components.v1 as st_components

_mindmap = st_components.declare_component("bjt_mindmap", path=str(Path(__file__).parent / "mindmap"))


def mind_map(biases, polarities, selected=None):
    """Return {"bias", "polarity", "nonce"} once a polarity node is clicked, else None."""
    return _mindmap(biases=list(biases), polarities=list(polarities), selected=selected,
                    key="mindmap", default=None)
