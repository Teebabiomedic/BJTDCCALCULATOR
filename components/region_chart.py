"""Operating-region chart: VCE on the x axis, IC on the y axis, one line per IB (β·IB).

Skeleton only. It will draw the output characteristics, the load line, the Q-point and the
cutoff / active / saturation areas from a Result.
"""
import streamlit as st


def region_chart(solution=None):
    st.subheader("Operating region chart")
    st.info("Chart coming soon: VCE vs IC with the load line and Q-point.")
