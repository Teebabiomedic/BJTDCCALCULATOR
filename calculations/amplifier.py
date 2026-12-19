"""Common emitter equations (from the project owner's equation sheets). SI units throughout.

Each solver takes a dict of values and returns a Result. Register it in SOLVERS under
the circuit's image name.
"""
from dataclasses import dataclass, field
from functools import partial

from .formatting import si

V_SAT = 0.2  # typical |VCE(sat)|, volts


@dataclass(frozen=True)
class Step:
    symbol: str    # e.g. "IB"
    name: str      # e.g. "Base current"
    formula: str   # shown to the user
    value: float   # SI units
    unit: str      # "A", "V", "Ω", "S" or ""


@dataclass(frozen=True)
class Check:
    title: str       # "1. Cutoff"
    test: str        # the question asked
    working: str     # the numbers plugged in
    hit: object      # True, False, or None when the test was never reached
    why: str


@dataclass
class Result:
    region: str                              # "Active", "Saturation" or "Cutoff"
    reason: str
    dc: list = field(default_factory=list)
    ac: list = field(default_factory=list)   # only for circuits whose sheet has small-signal rows
    checks: list = field(default_factory=list)
    rc_current: str = "IC"                   # the current that flows through RC: "IE" for collector feedback


def dc_bias(v, pnp, feedback=False):
    """DC sheet for fixed bias and collector feedback bias, NPN and PNP (no small-signal rows).

    The PNP circuit has its emitter at ground and its supply rail at −VCC. VCC and VEB are entered as
    positive magnitudes, so for PNP the terminal voltages VCE, VB and VC come out negative, as on the sheet.
    Every current and the magnitudes |VCE| (= VEC), VEB and PD are the same as for NPN.

    Collector feedback: RB runs from the collector to the base, so RC carries IE = IB + IC and
    IB = (VCC − VBE) / (RB + (β + 1)·RC). With VBE above 0.2 V this circuit can never reach saturation
    (VCE = VBE + IB·RB stays above VBE), but the sheet's checks are kept so the page reads the same.
    """
    vcc, vbe, rb, rc, beta = (v[k] for k in ("VCC", "VBE", "RB", "RC", "beta"))
    be, ce = ("VEB", "VEC") if pnp else ("VBE", "VCE")
    VCC = "|VCC|" if pnp else "VCC"      # how the supply is written in the formulas
    rb_term = "(RB + (β + 1)·RC)" if feedback else "RB"
    i_rc = "IE" if feedback else "IC"    # the current RC carries
    ic_sat = (vcc - V_SAT) / rc

    # The region check, exactly in the order of the sheet.
    cut = vcc <= vbe
    checks = [Check("1. Cutoff", f"{VCC} ≤ {be} ?", f"{si(vcc, 'V')} ≤ {si(vbe, 'V')}", cut,
                    f"Not enough voltage to turn on the base-emitter diode." if cut else
                    f"{VCC} is above the turn-on voltage, so the base-emitter diode conducts.")]
    if cut:
        ib = ic = ie = 0.0
        ib_test = ic_test = 0.0
        sat = False
        checks += [Check("2. Saturation", "IC(test) ≥ IC(sat) ?", "not reached", None, ""),
                   Check("3. Active", "neither test triggered", "not reached", None, "")]
        region = "Cutoff"
        reason = (f"{VCC} does not exceed {be}, so no base current flows. "
                  f"All currents are set to 0 A and {ce} = {VCC}.")
    else:
        ib_test = (vcc - vbe) / (rb + (beta + 1) * rc if feedback else rb)
        ic_test = beta * ib_test
        sat = ic_sat <= 0 or ic_test >= ic_sat
        checks.append(Check(
            "2. Saturation", "IC(test) ≥ IC(sat) ?",
            f"IB = {si(ib_test, 'A')}, IC(test) = β·IB = {si(ic_test, 'A')}; "
            f"IC(sat) = ({VCC} − 0.2 V)/RC = {si(max(ic_sat, 0.0), 'A')}", sat,
            "RC limits the maximum current, so the transistor cannot pull more even if IB rises."
            if sat else "RC still allows more collector current than β·IB asks for."))
        checks.append(Check(
            "3. Active", "neither test triggered", f"{VCC} > {be} and IC(test) < IC(sat)",
            None if sat else True,
            "" if sat else f"The base-emitter junction is forward-biased and the collector keeps "
                           f"voltage headroom above 0.2 V."))
        if sat:
            region = "Saturation"
            reason = (f"IC(test) is at least IC(sat), so RC limits the current. "
                      f"IC is locked at IC(sat) and {ce} = 0.2 V.")
        else:
            region = "Active"
            reason = (f"{VCC} > {be} and IC(test) < IC(sat): forward-active. "
                      f"IC = β·IB and {ce} = {VCC} − {i_rc}·RC.")
        ib = ib_test

    if region == "Cutoff":
        f_ib = f_ic = f_ie = "0 (cutoff)"
        ic = ie = 0.0
        vout = vcc                                   # |VCE|, the magnitude
        f_out = "VCE = −VCC  (VEC = |VCC|)" if pnp else "VCE = VCC"
    elif region == "Saturation":
        ic = max(ic_sat, 0.0)
        vout = min(V_SAT, vcc)
        f_ib = f"IB = ({VCC} − {be}) / {rb_term}"
        f_ic = f"IC = IC(sat) = ({VCC} − 0.2 V) / RC"
        f_out = "VCE = −0.2 V  (VEC = 0.2 V, saturation)" if pnp else "VCE = 0.2 V (saturation)"
    else:
        ic = ic_test
        vout = vcc - (ic + ib if feedback else ic) * rc
        f_ib = f"IB = ({VCC} − {be}) / {rb_term}"
        f_ic = "IC = β · IB"
        if pnp:
            f_out = f"VCE = −VCC + {i_rc} · RC  (or VEC = |VCC| − {i_rc} · RC)"
        else:
            f_out = f"VCE = VCC − {i_rc} · RC" + ("  (or VCE = VBE + IB · RB)" if feedback else "")
    ie = ib + ic
    if region != "Cutoff":
        f_ie = "IE = IB + IC  (= (β + 1)·IB in the active region)"

    # Node voltages, measured from ground (the emitter is tied to ground in both circuits).
    s = -1 if pnp else 1                             # PNP: the supply rail is −VCC, so these go negative
    vce = s * vout
    vb = s * (vbe if ib else vcc)
    if pnp:
        f_vb = "VB = VE − VEB" if ib else "VB = −VCC (no current in RB)"
        f_pd = "PD = |VCE|·IC + VEB·IB"
    else:
        f_vb = "VB = VE + VBE" if ib else "VB = VCC (no current in RB)"
        f_pd = "PD = VCE·IC + VBE·IB"
    nodes = [
        Step("VCE", "Collector-emitter voltage", f_out, vce, "V"),
        Step("VE", "Emitter terminal voltage", "VE = 0 V (tied to ground)", 0.0, "V"),
        Step("VB", "Base terminal voltage", f_vb, vb, "V"),
        Step("VC", "Collector terminal voltage", "VC = VE + VCE", vce, "V"),
        Step("VBC", "Base-collector voltage", "VBC = VB − VC", vb - vce, "V"),
        Step("PD", "Transistor power", f_pd, vout * ic + (vbe * ib), "W"),
    ]

    result = Result(region, reason, checks=checks, rc_current=i_rc)
    result.dc = [
        Step("IB", "Base current", f_ib, ib, "A"),
        Step("IC", "Collector current", f_ic, ic, "A"),
        Step("IE", "Emitter current (also the current through RC)" if feedback else "Emitter current",
             f_ie, ie, "A"),
        Step("IC(sat)", "Saturation current", f"IC(sat) = ({VCC} − 0.2 V) / RC", max(ic_sat, 0.0), "A"),
        *nodes,
    ]
    return result


SOLVERS = {
    "CE_NPN_Fixed_Bias": partial(dc_bias, pnp=False),
    "CE_PNP_Fixed_Bias": partial(dc_bias, pnp=True),
    "CE_NPN_Collector_Feedback_Bias": partial(dc_bias, pnp=False, feedback=True),
}


def solve(stem, values):
    """Return a Result, or None if the circuit's equations are not added yet."""
    solver = SOLVERS.get(stem)
    return solver(values) if solver else None
