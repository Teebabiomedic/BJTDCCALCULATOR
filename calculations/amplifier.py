"""Common emitter equations (from the project owner's equation sheets). SI units throughout.

Each solver takes a dict of values and returns a Result. Register it in SOLVERS under
the circuit's image name.
"""
from dataclasses import dataclass, field
from functools import partial

V_SAT = 0.2  # typical |VCE(sat)|, volts


@dataclass(frozen=True)
class Step:
    symbol: str    # e.g. "IB"
    name: str      # e.g. "Base current"
    formula: str   # shown to the user
    value: float   # SI units
    unit: str      # "A", "V", "Ω", "S" or ""


@dataclass
class Result:
    region: str                              # "Active", "Saturation" or "Cutoff"
    reason: str
    dc: list = field(default_factory=list)
    ac: list = field(default_factory=list)   # empty unless the region is Active


def fixed_bias(v, pnp):
    """NPN and PNP share the magnitudes; only the reference node and voltage names differ."""
    vcc, vbe, rb, rc, beta, vt = (v[k] for k in ("VCC", "VBE", "RB", "RC", "beta", "VT"))
    be, ce = ("VEB", "VEC") if pnp else ("VBE", "VCE")
    ib = (vcc - vbe) / rb
    ic_sat = (vcc - V_SAT) / rc

    if ib <= 0:
        region, reason = "Cutoff", f"VCC does not exceed {be}, so no base current flows."
        ib = ic = ie = 0.0
        vout = vcc
        f_ib = f_ic = f_ie = "0 (cutoff)"
        f_out = f"{ce} = VCC"
    else:
        f_ib = f"IB = (VCC − {be}) / RB"
        if ic_sat <= 0 or beta * ib >= ic_sat:
            region = "Saturation"
            reason = "β·IB is at least IC(sat), so RC limits the collector current."
            ic = max(ic_sat, 0.0)
            vout = min(V_SAT, vcc)
            ie = ib + ic
            f_ic = f"IC = IC(sat) = (VCC − {ce}(sat)) / RC"
            f_out = f"{ce} = {ce}(sat) ≈ 0.2 V"
            f_ie = "IE = IB + IC"
        else:
            region = "Active"
            reason = "IB > 0 and β·IB is below IC(sat), so the transistor can amplify."
            ic = beta * ib
            vout = vcc - ic * rc
            ie = (beta + 1) * ib
            f_ic, f_ie = "IC = β · IB", "IE = (β + 1) · IB"
            f_out = f"{ce} = VCC − IC · RC"

    # Node voltages, measured from ground.
    if pnp:
        nodes = [
            Step("VE", "Emitter voltage", "VE = VCC", vcc, "V"),
            Step("VB", "Base voltage", "VB = VCC − VEB" if ib else "VB = 0 (no current in RB)",
                 vcc - vbe if ib else 0.0, "V"),
            Step("VC", "Collector voltage", "VC = VE − VEC", vcc - vout, "V"),
            Step("VEC", "Emitter–collector voltage", f_out, vout, "V"),
            Step("VCE", "Collector–emitter voltage", "VCE = −VEC", -vout, "V"),
        ]
    else:
        nodes = [
            Step("VE", "Emitter voltage", "VE = 0 (grounded)", 0.0, "V"),
            Step("VB", "Base voltage", "VB = VBE" if ib else "VB = VCC (no current in RB)",
                 vbe if ib else vcc, "V"),
            Step("VC", "Collector voltage", "VC = VCE", vout, "V"),
            Step("VCE", "Collector–emitter voltage", f_out, vout, "V"),
        ]

    result = Result(region, reason)
    result.dc = [
        Step("IB", "Base current", f_ib, ib, "A"),
        Step("IC", "Collector current", f_ic, ic, "A"),
        Step("IE", "Emitter current", f_ie, ie, "A"),
        Step("IC(sat)", "Saturation current", "IC(sat) = (VCC − 0.2 V) / RC", max(ic_sat, 0.0), "A"),
        *nodes,
    ]
    if region == "Active":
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
