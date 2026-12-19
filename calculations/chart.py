"""Numbers for the operating-region chart: DC load line, IB curves and the Q-point.

Pure Python, no interface code. The page only draws what chart_data() returns.
Currents in the returned data are already divided by the axis unit (mA, µA ...), voltages are volts.
"""
import math

from .formatting import si

KNEE = 0.05              # volts: how sharply each IB curve rises out of saturation
MULTIPLES = (0.5, 1.0, 1.5, 2.0)   # curves drawn at these multiples of the calculated IB
EARLY_VOLTAGE = 100.0    # volts, used only when the Early effect is switched on
Y_HEADROOM = 1.12        # the y axis reaches this far above VCC/RC
SAMPLES = 80


def load_line_ic(vce, vcc, rc):
    """IC(VCE) = (VCC − VCE) / RC"""
    return (vcc - vce) / rc


def ib_curve_ic(vce, ib, beta, va=None, vce_q=0.0):
    """IC = β·IB·(1 − e^(−VCE/0.05)), optionally times (1 + VCE/VA).

    With the Early effect on, the tilt is divided by its own value at the Q-point, so the
    1.0·IB curve still passes exactly through the calculated IC.
    """
    ic = beta * ib * (1 - math.exp(-vce / KNEE))
    if va:
        ic *= (1 + vce / va) / (1 + vce_q / va)
    return ic


def axis_scale(top):
    """Pick one unit for the whole current axis. Returns (divisor, prefix), e.g. (1e-3, "m")."""
    for scale, prefix in ((1, ""), (1e-3, "m"), (1e-6, "µ")):
        if top >= scale:
            return scale, prefix
    return 1e-9, "n"


def nice_ticks(top, keep=None, target=6):
    """Round tick values from 0 up to `top`. A tick too close to `keep` is dropped so a label
    for an exact value (VCC, VCC/RC) can sit there without colliding."""
    raw = top / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    ticks = [round(i * step, 10) for i in range(int(top / step + 1e-9) + 1)]
    if keep is not None:
        ticks = [t for t in ticks if abs(t - keep) > 0.07 * top]
        ticks.append(keep)
    return ticks


def chart_data(solution, vcc, rc, beta, pnp=False, va=None):
    """Everything the chart draws, from a solved Result and the inputs (SI units).

    `rc` is the total DC resistance in the collector-emitter loop. For fixed bias that is RC.
    """
    got = {s.symbol: s.value for s in solution.dc}
    vq = abs(got["VCE"])                     # PNP's VCE is negative; the chart shows the magnitude (VEC)
    iq, ib = got["IC"], got["IB"]

    ic_max = vcc / rc                        # saturation intercept of the load line
    scale, prefix = axis_scale(ic_max * Y_HEADROOM)
    top = ic_max * Y_HEADROOM / scale

    curves = []
    if ib > 0:
        for k in MULTIPLES:
            pts = []
            for i in range(SAMPLES + 1):
                v = vcc * (i / SAMPLES) ** 2            # denser near 0 V where the knee is
                pts.append([v, ib_curve_ic(v, k * ib, beta, va, vq) / scale])
            seen = [p for p in pts if p[1] <= top]      # the part inside the chart
            curves.append({
                "label": f"{k:g}·IB", "value": si(k * ib, "A"), "main": k == 1.0,
                "pts": pts, "tag": seen[-1] if seen else None,
            })

    return {
        "region": solution.region,
        "x_label": "VEC" if pnp else "VCE",
        "y_label": f"IC ({prefix}A)",
        "vcc": vcc, "y_top": top,
        "x_ticks": nice_ticks(vcc, keep=vcc),
        "y_ticks": nice_ticks(top, keep=ic_max / scale),
        "x_exact": si(vcc, "V"), "y_exact": si(ic_max, "A"),
        "load": [[0.0, ic_max / scale], [vcc, 0.0]],
        "curves": curves,
        "q": {"x": vq, "y": iq / scale, "vce": si(vq, "V"), "ic": si(iq, "A")},
        # Collector feedback: RC carries IE, so the line is drawn as IC ≈ IE and Q sits about IB below it.
        "load_current": solution.rc_current,
    }
