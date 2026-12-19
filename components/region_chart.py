"""Operating-region chart: DC load line, IB curves and the Q-point, drawn from a Result.

The numbers come from calculations/chart.py; the drawing is components/chart/index.html.
"""
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as st_components

from calculations.chart import EARLY_VOLTAGE, chart_data

_chart = st_components.declare_component("bjt_chart", path=str(Path(__file__).parent / "chart"))


def region_chart(solution=None, values=None, pnp=False):
    st.subheader("Operating region chart")
    if solution is None or values is None:
        st.info("Enter the circuit values to see VCE vs IC with the load line and Q-point.")
        return
    early = st.checkbox(f"Show the Early effect (VA = {EARLY_VOLTAGE:g} V)", key="chart_early",
                        help="Tilts the IB curves slightly upward in the active region.")
    data = chart_data(solution, values["VCC"], values["RC"], values["beta"], pnp,
                      va=EARLY_VOLTAGE if early else None)
    _chart(data=data, key="chart", default=None)
