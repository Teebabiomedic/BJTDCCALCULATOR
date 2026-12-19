"""Schematic image with input boxes on top of it (a small two-way Streamlit component)."""
import base64
import json
from pathlib import Path

import streamlit.components.v1 as st_components

from calculations.circuits import FIELDS
from .input_fields import field_specs

ROOT = Path(__file__).resolve().parent.parent
_overlay = st_components.declare_component("schematic_overlay", path=str(Path(__file__).parent / "overlay"))


def find_image(folder, stem):
    """Match the file name ignoring case and extension (.png/.jpg/.jpeg)."""
    for path in sorted((ROOT / "schematics" / folder).iterdir()):
        if path.stem.lower() == stem.lower() and path.suffix.lower() in (".png", ".jpg", ".jpeg"):
            return path
    return None


def schematic_viewer(folder, stem, names, saved, labels):
    """Show the circuit; return {"values":…, "nonce":…} after Calculate is pressed."""
    image = find_image(folder, stem)
    src = None
    if image:
        mime = "png" if image.suffix.lower() == ".png" else "jpeg"
        src = f"data:image/{mime};base64,{base64.b64encode(image.read_bytes()).decode()}"
    layouts = json.loads((Path(__file__).parent / "layouts.json").read_text())
    return _overlay(
        image=src,
        expected=f"schematics/{folder}/{stem}.png",
        fields=field_specs(names, FIELDS, labels, saved),
        layout=layouts.get(stem, {}),
        key=f"overlay-{stem}",
        default=None,
    )
