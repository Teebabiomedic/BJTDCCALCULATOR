"""Run: python -m unittest discover tests"""
import unittest

from calculations.amplifier import solve
from calculations.circuits import ALL_CIRCUITS
from calculations.validation import parse_inputs


class Basics(unittest.TestCase):
    def test_twelve_unique_circuits(self):
        self.assertEqual(len({c.stem for c in ALL_CIRCUITS}), 12)

    def test_image_names(self):
        names = ["Fixed_Bias", "Fixed_Bias_Emitter_Resistor", "Collector_Feedback_Bias",
                 "Collector_Feedback_Emitter_Resistor", "Voltage_Divider_Bias",
                 "Voltage_Divider_Emitter_Resistor"]
        wanted = {f"CE_{p}_{n}" for p in ("NPN", "PNP") for n in names}
        self.assertEqual({c.stem for c in ALL_CIRCUITS}, wanted)

    def test_unit_conversion(self):
        values, errors = parse_inputs(["RB"], {"RB": {"value": "470", "unit": "kΩ"}})
        self.assertEqual((values["RB"], errors), (470_000, []))

    def test_bad_inputs(self):
        for text in ("", "abc", "0", "-5", "nan", "inf"):
            _, errors = parse_inputs(["RC"], {"RC": {"value": text, "unit": "kΩ"}})
            self.assertEqual(len(errors), 1, text)

    def solve_pnp(self, **change):
        v = dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100)
        v.update(change)
        return solve("CE_PNP_Fixed_Bias", v)

    def check(self, result, expected):
        got = {s.symbol: s.value for s in result.dc + result.ac}
        for symbol, value in expected.items():
            self.assertAlmostEqual(got[symbol] / value, 1, places=3, msg=symbol)

    def test_pnp_fixed_bias_active(self):
        r = self.solve_pnp()
        self.assertEqual((r.region, r.ac), ("Active", []))
        # Worked by hand: IB = (12 − 0.7) V / 470 kΩ = 24.043 µA, VCE = −12 V + 2.404 mA · 2.2 kΩ
        pd = 6.71064 * 2.40426e-3 + 0.7 * 24.0426e-6
        self.check(r, {"IB": 24.0426e-6, "IC": 2.40426e-3, "IE": 2.42830e-3, "IC(sat)": 11.8 / 2200,
                       "VCE": -6.71064, "VB": -0.7, "VC": -6.71064, "VBC": 6.01064, "PD": pd})
        self.assertEqual({s.symbol: s.value for s in r.dc}["VE"], 0.0)
        self.assertEqual([c.hit for c in r.checks], [False, False, True])

    def test_pnp_fixed_bias_saturation(self):
        r = self.solve_pnp(RB=100e3)
        self.assertEqual((r.region, r.ac), ("Saturation", []))
        self.assertEqual([c.hit for c in r.checks], [False, True, None])
        self.check(r, {"IC": 11.8 / 2200, "VCE": -0.2, "VC": -0.2, "VB": -0.7, "VBC": -0.5,
                       "IE": 113e-6 + 11.8 / 2200})

    def test_pnp_fixed_bias_cutoff(self):
        r = self.solve_pnp(VCC=0.5)
        self.assertEqual((r.region, r.ac), ("Cutoff", []))
        self.assertEqual([c.hit for c in r.checks], [True, None, None])
        got = {s.symbol: s.value for s in r.dc}
        self.assertEqual((got["IB"], got["IC"], got["IE"], got["VBC"]), (0.0, 0.0, 0.0, 0.0))
        self.assertEqual((got["VCE"], got["VC"], got["VB"]), (-0.5, -0.5, -0.5))   # all sit at the −VCC rail

    def test_pnp_matches_npn_in_magnitude(self):
        for change in ({}, {"RB": 100e3}, {"VCC": 0.5}):
            npn = solve("CE_NPN_Fixed_Bias",
                        {**dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100), **change})
            pnp = self.solve_pnp(**change)
            self.assertEqual(npn.region, pnp.region)
            a, b = ({s.symbol: s.value for s in r.dc} for r in (npn, pnp))
            for symbol in ("IB", "IC", "IE", "IC(sat)", "PD"):
                self.assertAlmostEqual(a[symbol], b[symbol], places=12, msg=symbol)
            for symbol in ("VCE", "VB", "VC", "VBC"):
                self.assertAlmostEqual(a[symbol], -b[symbol], places=12, msg=symbol)

    CF = "CE_NPN_Collector_Feedback_Bias"

    def solve_cf(self, **change):
        return solve(self.CF, {**dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100), **change})

    def test_collector_feedback_active(self):
        r = self.solve_cf()
        self.assertEqual((r.region, r.ac, r.rc_current), ("Active", [], "IE"))
        # Worked by hand: IB = 11.3 V / (470 kΩ + 101 · 2.2 kΩ) = 16.325 µA, IE = 101 · IB, VCE = 12 − IE · RC
        self.check(r, {"IB": 16.3248e-6, "IC": 1.63248e-3, "IE": 1.64880e-3, "IC(sat)": 11.8 / 2200,
                       "VCE": 8.37264, "VB": 0.7, "VC": 8.37264, "VBC": -7.67264, "PD": 0.0136796})
        got = {s.symbol: s.value for s in r.dc}
        self.assertEqual(got["VE"], 0.0)
        # The sheet's second formula for VCE must give the same answer.
        self.assertAlmostEqual(got["VCE"], 0.7 + got["IB"] * 470e3, places=9)
        self.assertEqual([c.hit for c in r.checks], [False, False, True])

    def test_collector_feedback_cutoff(self):
        r = self.solve_cf(VCC=0.5)
        self.assertEqual((r.region, [c.hit for c in r.checks]), ("Cutoff", [True, None, None]))
        got = {s.symbol: s.value for s in r.dc}
        self.assertEqual((got["IB"], got["IC"], got["IE"], got["VBC"]), (0.0, 0.0, 0.0, 0.0))
        self.assertEqual((got["VCE"], got["VC"], got["VB"]), (0.5, 0.5, 0.5))

    def test_collector_feedback_cannot_saturate_with_a_real_vbe(self):
        # VCE = VBE + IB·RB never drops below VBE, so no RB, RC or β gets it to 0.2 V.
        for rb in (1, 1e3, 1e5):
            for beta in (20, 100, 1000):
                self.assertEqual(self.solve_cf(RB=rb, beta=beta).region, "Active", (rb, beta))
        # The sheet's saturation branch still works if VBE is entered below 0.2 V.
        r = self.solve_cf(VBE=0.1, RB=1, beta=1000)
        self.assertEqual(r.region, "Saturation")
        self.assertEqual({s.symbol: s.value for s in r.dc}["VCE"], 0.2)

    def test_collector_feedback_has_no_vt_input(self):
        cf = next(c for c in ALL_CIRCUITS if c.stem == self.CF)
        self.assertEqual(cf.fields, ["VCC", "RB", "RC", "beta", "VBE"])

    def test_pnp_has_no_vt_input(self):
        pnp = next(c for c in ALL_CIRCUITS if c.stem == "CE_PNP_Fixed_Bias")
        self.assertNotIn("VT", pnp.fields)

    def test_npn_fixed_bias(self):
        v = dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100)
        r = solve("CE_NPN_Fixed_Bias", v)
        self.assertEqual((r.region, r.ac), ("Active", []))
        pd = 6.71064 * 2.40426e-3 + 0.7 * 24.0426e-6
        self.check(r, {"IB": 24.0426e-6, "IC": 2.40426e-3, "IE": 2.42830e-3, "VCE": 6.71064,
                       "VB": 0.7, "VC": 6.71064, "VBC": 0.7 - 6.71064, "PD": pd})
        self.assertEqual([c.hit for c in r.checks], [False, False, True])

    def test_npn_saturation_and_cutoff(self):
        v = dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100)
        sat = solve("CE_NPN_Fixed_Bias", {**v, "RB": 100e3})
        self.assertEqual(sat.region, "Saturation")
        self.assertEqual([c.hit for c in sat.checks], [False, True, None])
        self.check(sat, {"IC": 11.8 / 2200, "VCE": 0.2, "VBC": 0.5})
        cut = solve("CE_NPN_Fixed_Bias", {**v, "VCC": 0.5})
        self.assertEqual(cut.region, "Cutoff")
        self.assertEqual([c.hit for c in cut.checks], [True, None, None])
        self.check(cut, {"VCE": 0.5})
        self.assertEqual({s.symbol: s.value for s in cut.dc}["IC"], 0.0)

    def test_npn_has_no_vt_input(self):
        npn = next(c for c in ALL_CIRCUITS if c.stem == "CE_NPN_Fixed_Bias")
        self.assertNotIn("VT", npn.fields)

if __name__ == "__main__":
    unittest.main()
