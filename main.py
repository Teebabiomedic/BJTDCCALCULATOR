"""BJT Calculator: navigation and result display only. Run: streamlit run main.py"""
import streamlit as st

from calculations import amplifier
from calculations.circuits import BIASES, FIXED_EMITTER, POLARITIES, Circuit, labels_for
from calculations.formatting import si
from calculations.validation import parse_inputs
from components.mind_map import mind_map
from components.region_chart import region_chart
from components.schematic_viewer import schematic_viewer

st.set_page_config(page_title="BJT Calculator", layout="centered")
st.session_state.setdefault("page", "home")


def go(page):
    st.session_state.page = page


def pick_bias(name):
    st.session_state.bias = name
    go("polarity")


def pick_polarity(name):
    st.session_state.polarity = name
    go("circuit")


def header(title, back):
    st.button("← Back", on_click=go, args=(back,))
    st.title(title)


def home():
    st.title("BJT Calculator")
    choice = mind_map(BIASES, POLARITIES, st.session_state.get("bias"))
    if choice:
        st.session_state.bias, st.session_state.polarity = choice["bias"], choice["polarity"]
        go("circuit")
        st.rerun()
    st.button("Use plain menu instead", on_click=go, args=("bias",), type="tertiary")


def bias_page():
    header("Biasing method", "home")  # plain-menu fallback
    for name in BIASES:
        st.button(name, on_click=pick_bias, args=(name,), use_container_width=True)


def polarity_page():
    header(st.session_state.bias, "bias")
    for name in POLARITIES:
        st.button(name, on_click=pick_polarity, args=(name,), use_container_width=True)


def circuit_page():
    bias, polarity = st.session_state.bias, st.session_state.polarity
    header(f"{polarity} {bias}", "home")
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
    banner = st.success if solution.region == "Active" else st.warning
    banner(f"**{solution.region} region.** {solution.reason}")
    q = {s.symbol: s for s in solution.dc}
    vq = "VEC" if "VEC" in q else "VCE"
    st.markdown(f"**Q-point:** {vq} = {si(q[vq].value, 'V')}, IC = {si(q['IC'].value, 'A')}")
    table("DC operating point", solution.dc)
    if solution.ac:
        table("Small-signal (AC)", solution.ac)
    else:
        st.info("Gain and impedances are only shown in the active region.")


def table(title, steps):
    st.subheader(title)
    st.table([{"Quantity": f"{s.name} ({s.symbol})", "Value": si(s.value, s.unit),
               "Formula": s.formula} for s in steps])


{
    "home": home,
    "bias": bias_page,
    "polarity": polarity_page,
    "circuit": circuit_page,
}[st.session_state.page]()
