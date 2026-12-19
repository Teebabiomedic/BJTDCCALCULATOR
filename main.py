"""BJT Calculator: navigation and result display only. Run: streamlit run main.py"""
import streamlit as st

from calculations import amplifier
from calculations.circuits import BIASES, FIXED_EMITTER, POLARITIES, Circuit, labels_for
from calculations.formatting import si
from calculations.validation import parse_inputs
from components.autoscroll import scroll_to_circuit
from components.mind_map import mind_map
from components.region_chart import region_chart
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
        st.caption("Enter all voltages as positive magnitudes, for example VBE = 0.7.")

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
    region_chart(solution)


def show(solution):
    q = {s.symbol: s for s in solution.dc}
    vq = "VEC" if "VEC" in q else "VCE"
    st.markdown(f"**Q-point:** {vq} = {si(q[vq].value, 'V')}, IC = {si(q['IC'].value, 'A')}")
    table("DC operating point", solution.dc)
    if solution.ac:
        table("Small-signal (AC)", solution.ac)
    region_check(solution)


def region_check(solution):
    st.subheader("Operating region check")
    answers = {True: "Yes", False: "No", None: "Not reached"}
    st.table([{"Test": c.title, "Condition": c.test, "Your values": c.working,
               "Triggered?": answers[c.hit], "Why": c.why} for c in solution.checks])
    banner = st.success if solution.region == "Active" else st.warning
    banner(f"**{solution.region} region.** {solution.reason}")


def table(title, steps):
    st.subheader(title)
    st.table([{"Quantity": f"{s.name} ({s.symbol})", "Value": si(s.value, s.unit),
               "Formula": s.formula} for s in steps])


st.title("BJT Calculator")
choice = mind_map(BIASES, POLARITIES)
if choice and choice["bias"]:
    if not st.session_state.get("circuit_shown"):
        st.session_state.circuit_shown = True
        scroll_to_circuit()          # only when the section first appears
    circuit_section(choice["bias"], choice["polarity"])
else:
    st.session_state.circuit_shown = False
