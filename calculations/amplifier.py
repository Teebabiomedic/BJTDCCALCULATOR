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


def fixed_bias(v, pnp):
    """NPN follows the DC sheet (adds VBC and PD, no small-signal rows).

    PNP still follows the earlier sheet (small-signal rows, no VBC / PD) until its DC sheet arrives.
    """
    vcc, vbe, rb, rc, beta = (v[k] for k in ("VCC", "VBE", "RB", "RC", "beta"))
    be, ce = ("VEB", "VEC") if pnp else ("VBE", "VCE")
    ic_sat = (vcc - V_SAT) / rc

    # The region check, exactly in the order of the sheet.
    cut = vcc <= vbe
    checks = [Check("1. Cutoff", f"VCC ≤ {be} ?", f"{si(vcc, 'V')} ≤ {si(vbe, 'V')}", cut,
                    f"Not enough voltage to turn on the base-emitter diode." if cut else
                    "VCC is above the turn-on voltage, so the base-emitter diode conducts.")]
    if cut:
        ib = ic = ie = 0.0
        ib_test = ic_test = 0.0
        sat = False
        checks += [Check("2. Saturation", "IC(test) ≥ IC(sat) ?", "not reached", None, ""),
                   Check("3. Active", "neither test triggered", "not reached", None, "")]
        region = "Cutoff"
        reason = (f"VCC does not exceed {be}, so no base current flows. "
                  f"All currents are set to 0 A and {ce} = VCC.")
    else:
        ib_test = (vcc - vbe) / rb
        ic_test = beta * ib_test
        sat = ic_sat <= 0 or ic_test >= ic_sat
        checks.append(Check(
            "2. Saturation", "IC(test) ≥ IC(sat) ?",
            f"IB = {si(ib_test, 'A')}, IC(test) = β·IB = {si(ic_test, 'A')}; "
            f"IC(sat) = (VCC − 0.2 V)/RC = {si(max(ic_sat, 0.0), 'A')}", sat,
            "RC limits the maximum current, so the transistor cannot pull more even if IB rises."
            if sat else "RC still allows more collector current than β·IB asks for."))
        checks.append(Check(
            "3. Active", "neither test triggered", f"VCC > {be} and IC(test) < IC(sat)",
            None if sat else True,
            "" if sat else f"The base-emitter junction is forward-biased and the collector keeps "
                           f"voltage headroom above 0.2 V."))
        if sat:
            region = "Saturation"
            reason = (f"IC(test) is at least IC(sat), so RC limits the current. "
                      f"IC is locked at IC(sat) and {ce} = 0.2 V.")
        else:
            region = "Active"
            reason = (f"VCC > {be} and IC(test) < IC(sat): forward-active. "
                      f"IC = β·IB and {ce} = VCC − IC·RC.")
        ib = ib_test

    if region == "Cutoff":
        f_ib = f_ic = f_ie = "0 (cutoff)"
        ic = ie = 0.0
        vout = vcc
        f_out = f"{ce} = VCC"
    elif region == "Saturation":
        ic = max(ic_sat, 0.0)
        vout = min(V_SAT, vcc)
        f_ib = f"IB = (VCC − {be}) / RB"
        f_ic = f"IC = IC(sat) = (VCC − 0.2 V) / RC"
        f_out = f"{ce} = 0.2 V (saturation)"
    else:
        ic = ic_test
        vout = vcc - ic * rc
        f_ib = f"IB = (VCC − {be}) / RB"
        f_ic = "IC = β · IB"
        f_out = f"{ce} = VCC − IC · RC"
    ie = ib + ic
    if region != "Cutoff":
        f_ie = "IE = IB + IC  (= (β + 1)·IB in the active region)"

    # Node voltages, measured from ground.
    if pnp:
        vb = vcc - vbe if ib else 0.0
        nodes = [
            Step("VE", "Emitter voltage", "VE = VCC", vcc, "V"),
            Step("VB", "Base voltage", "VB = VCC − VEB" if ib else "VB = 0 (no current in RB)", vb, "V"),
            Step("VC", "Collector voltage", "VC = VE − VEC", vcc - vout, "V"),
            Step("VEC", "Emitter–collector voltage", f_out, vout, "V"),
            Step("VCE", "Collector–emitter voltage", "VCE = −VEC", -vout, "V"),
        ]
    else:
        vb = vbe if ib else vcc
        nodes = [
            Step("VCE", "Collector-emitter voltage", f_out, vout, "V"),
            Step("VE", "Emitter terminal voltage", "VE = 0 V (tied to ground)", 0.0, "V"),
            Step("VB", "Base terminal voltage",
                 "VB = VE + VBE" if ib else "VB = VCC (no current in RB)", vb, "V"),
            Step("VC", "Collector terminal voltage", "VC = VE + VCE", vout, "V"),
            Step("VBC", "Base-collector voltage", "VBC = VB − VC", vb - vout, "V"),
            Step("PD", "Transistor power", "PD = VCE·IC + VBE·IB", vout * ic + (vbe * ib), "W"),
        ]

    result = Result(region, reason, checks=checks)
    result.dc = [
        Step("IB", "Base current", f_ib, ib, "A"),
        Step("IC", "Collector current", f_ic, ic, "A"),
        Step("IE", "Emitter current", f_ie, ie, "A"),
        Step("IC(sat)", "Saturation current", "IC(sat) = (VCC − 0.2 V) / RC", max(ic_sat, 0.0), "A"),
        *nodes,
    ]
    if pnp and region == "Active":
        vt = v["VT"]
        gm = ic / vt
        r_pi = beta / gm
        result.ac = [
            Step("gm", "Transconductance", "gm = IC / VT", gm, "S"),
            Step("rπ", "Base input resistance", "rπ = β / gm", r_pi, "Ω"),
            Step("Zin", "Input impedance", "Zin = RB ∥ rπ", rb * r_pi / (rb + r_pi), "Ω"),
            Step("Zout", "Output impedance", "Zout = RC", rc, "Ω"),
            Step("Av", "Voltage gain", "Av = −gm · RC", -gm * rc, ""),
        ]
    return result


SOLVERS = {
    "CE_NPN_Fixed_Bias": partial(fixed_bias, pnp=False),
    "CE_PNP_Fixed_Bias": partial(fixed_bias, pnp=True),
}


def solve(stem, values):
    """Return a Result, or None if the circuit's equations are not added yet."""
    solver = SOLVERS.get(stem)
    return solver(values) if solver else None
