"""Run: python -m unittest discover tests"""
import json
import math
import unittest

from calculations.amplifier import solve
from calculations.chart import (EARLY_VOLTAGE, KNEE, axis_scale, chart_data, ib_curve_ic,
                                load_line_ic, nice_ticks)

BASE = dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100)
CASES = {"Active": {}, "Saturation": {"RB": 100e3}, "Cutoff": {"VCC": 0.5}}


def data_for(region, pnp=False, va=None):
    v = {**BASE, **CASES[region]}
    r = solve("CE_PNP_Fixed_Bias" if pnp else "CE_NPN_Fixed_Bias", v)
    assert r.region == region
    return chart_data(r, v["VCC"], v["RC"], v["beta"], pnp, va), v


class LoadLine(unittest.TestCase):
    def test_intercepts(self):
        self.assertAlmostEqual(load_line_ic(0, 12, 2.2e3), 12 / 2.2e3)
        self.assertEqual(load_line_ic(12, 12, 2.2e3), 0)

    def test_data_endpoints(self):
        d, _ = data_for("Active")
        (x0, y0), (x1, y1) = d["load"]
        self.assertEqual((x0, x1, y1), (0.0, 12, 0.0))
        self.assertAlmostEqual(y0, 12 / 2.2)          # axis is in mA


class Curves(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(ib_curve_ic(0, 24e-6, 100), 0)
        self.assertAlmostEqual(ib_curve_ic(KNEE, 24e-6, 100) / 2.4e-3, 1 - math.exp(-1))
        self.assertAlmostEqual(ib_curve_ic(10, 24e-6, 100), 2.4e-3, places=9)   # flat when active

    def test_early_tilt_keeps_q_on_main_curve(self):
        flat = ib_curve_ic(10, 24e-6, 100)
        self.assertGreater(ib_curve_ic(10, 24e-6, 100, EARLY_VOLTAGE), flat * 0.999)
        self.assertAlmostEqual(ib_curve_ic(6.7, 24e-6, 100, EARLY_VOLTAGE, vce_q=6.7),
                               ib_curve_ic(6.7, 24e-6, 100))
        self.assertGreater(ib_curve_ic(12, 24e-6, 100, EARLY_VOLTAGE, vce_q=6.7),
                           ib_curve_ic(6.7, 24e-6, 100, EARLY_VOLTAGE, vce_q=6.7))

    def test_four_curves_around_ib(self):
        d, _ = data_for("Active")
        self.assertEqual([c["label"] for c in d["curves"]], ["0.5·IB", "1·IB", "1.5·IB", "2·IB"])
        self.assertEqual([c["main"] for c in d["curves"]], [False, True, False, False])
        ends = [c["pts"][-1][1] for c in d["curves"]]            # mA, flat region
        for end, k in zip(ends, (0.5, 1, 1.5, 2)):
            self.assertAlmostEqual(end, k * 2.40426, places=3)

    def test_no_curves_in_cutoff(self):
        d, _ = data_for("Cutoff")
        self.assertEqual(d["curves"], [])


class QPoint(unittest.TestCase):
    def test_q_is_on_the_load_line_in_every_region(self):
        for region in CASES:
            for pnp in (False, True):
                d, v = data_for(region, pnp)
                scale = 1e-3
                self.assertAlmostEqual(d["q"]["y"] * scale,
                                       max(load_line_ic(d["q"]["x"], v["VCC"], v["RC"]), 0.0),
                                       places=9, msg=f"{region} pnp={pnp}")

    def test_q_positions(self):
        d, _ = data_for("Active")
        self.assertAlmostEqual(d["q"]["x"], 6.71064, places=4)
        self.assertAlmostEqual(d["q"]["y"], 2.40426, places=4)
        d, _ = data_for("Saturation")
        self.assertEqual(d["q"]["x"], 0.2)                       # top-left of the load line
        self.assertAlmostEqual(d["q"]["y"], 11.8 / 2.2, places=6)
        d, v = data_for("Cutoff")
        self.assertEqual((d["q"]["x"], d["q"]["y"]), (v["VCC"], 0.0))   # bottom-right

    def test_q_lies_on_main_curve_in_active(self):
        for va in (None, EARLY_VOLTAGE):
            d, _ = data_for("Active", va=va)
            main = next(c for c in d["curves"] if c["main"])
            ic_at_q = ib_curve_ic(d["q"]["x"], 24.0426e-6, 100, va, d["q"]["x"]) * 1e3
            self.assertAlmostEqual(ic_at_q, d["q"]["y"], places=3)
            self.assertTrue(main["pts"])

    def test_collector_feedback_q_sits_one_ib_below_the_line(self):
        # RC carries IE = IC + IB, so the Q-point is IB under the IC ≈ IE line.
        r = solve("CE_NPN_Collector_Feedback_Bias", BASE)
        d = chart_data(r, BASE["VCC"], BASE["RC"], BASE["beta"])
        self.assertEqual(d["load_current"], "IE")
        ib = {s.symbol: s.value for s in r.dc}["IB"]
        on_line = load_line_ic(d["q"]["x"], BASE["VCC"], BASE["RC"])
        self.assertAlmostEqual(on_line - d["q"]["y"] * 1e-3, ib, places=12)
        self.assertEqual(data_for("Active")[0]["load_current"], "IC")

    def test_pnp_uses_magnitudes(self):
        d, _ = data_for("Active", pnp=True)
        self.assertEqual(d["x_label"], "VEC")
        self.assertAlmostEqual(d["q"]["x"], 6.71064, places=4)


class Axes(unittest.TestCase):
    def test_axis_unit(self):
        self.assertEqual(axis_scale(6.1e-3), (1e-3, "m"))
        self.assertEqual(axis_scale(80e-6), (1e-6, "µ"))
        self.assertEqual(axis_scale(2.0), (1, ""))

    def test_ticks(self):
        self.assertEqual(nice_ticks(12), [0, 2, 4, 6, 8, 10, 12])
        ticks = nice_ticks(10.5, keep=10.5)
        self.assertIn(10.5, ticks)
        self.assertNotIn(10, ticks)           # would collide with the exact VCC label
        self.assertEqual(ticks[0], 0)

    def test_data_survives_json(self):
        # Streamlit sends the data to the page as JSON: no NaN or infinity allowed.
        for region in CASES:
            for va in (None, EARLY_VOLTAGE):
                d, _ = data_for(region, va=va)
                json.loads(json.dumps(d), parse_constant=lambda c: self.fail(c))

    def test_labels(self):
        d, _ = data_for("Active")
        self.assertEqual((d["x_exact"], d["y_exact"]), ("12 V", "5.455 mA"))
        self.assertEqual(d["y_label"], "IC (mA)")


if __name__ == "__main__":
    unittest.main()
