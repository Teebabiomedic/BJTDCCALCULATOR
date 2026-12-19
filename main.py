"""BJT Calculator: navigation and result display only. Run: streamlit run main.py"""
import streamlit as st

from calculations import amplifier
from calculations.circuits import BIASES, FIXED_EMITTER, POLARITIES, Circuit, labels_for
from calculations.validation import parse_inputs
from components.autoscroll import scroll_to_circuit
from components.mind_map import mind_map
from components.region_chart import region_chart
from components.results_view import results_view
from components.schematic_viewer import schematic_viewer

st.set_page_config(page_title="BJT Calculator", layout="centered")


def circuit_section(bias, polarity):
    """Everything below the mind map: schematic with inputs, results, chart."""
    st.markdown('<div id="circuit-anchor"></div>', unsafe_allow_html=True)
    st.divider()
    st.header(f"{polarity} {bias}")
    if bias in FIXED_EMITTER:
        emitter = FIXED_EMITTER[bias]
    else:
        emitter = st.radio("Emitter resistor (RE)", ["Without", "With"], horizontal=True) == "With"
    circuit = Circuit(polarity, bias, emitter)
    if polarity == "PNP":
        st.caption("The supply rail is −VCC. Enter VCC and VEB as positive numbers, for example VEB = 0.7.")

    saved = st.session_state.setdefault("inputs", {})
    labels = labels_for(polarity)
    result = schematic_viewer("amplifier", circuit.stem, circuit.fields,
                              saved.get(circuit.stem, {}), labels)
    if not result:
        region_chart()
        return
    saved[circuit.stem] = result["values"]
    values, errors = parse_inputs(circuit.fields, result["values"], labels)
    if errors:
        st.error("\n".join(f"- {e}" for e in errors))
        region_chart()
        return
    try:
        solution = amplifier.solve(circuit.stem, values)
    except (ArithmeticError, ValueError) as exc:
        st.error(f"Could not calculate: {exc}")
        return
    if solution is None:
        st.info("Inputs accepted. The equations for this circuit have not been added yet.")
        region_chart()
        return
    show(solution)
    region_chart(solution, values, polarity == "PNP")


def show(solution):
    results_view(solution)


st.title("BJT Calculator")
choice = mind_map(BIASES, POLARITIES)
if choice and choice["bias"]:
    if not st.session_state.get("circuit_shown"):
        st.session_state.circuit_shown = True
        scroll_to_circuit()          # only when the section first appears
    circuit_section(choice["bias"], choice["polarity"])
else:
    st.session_state.circuit_shown = False
