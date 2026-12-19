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
        v = dict(VCC=12, VBE=0.7, RB=470e3, RC=2.2e3, beta=100, VT=0.026)
        v.update(change)
        return solve("CE_PNP_Fixed_Bias", v)

    def check(self, result, expected):
        got = {s.symbol: s.value for s in result.dc + result.ac}
        for symbol, value in expected.items():
            self.assertAlmostEqual(got[symbol] / value, 1, places=3, msg=symbol)

    def test_pnp_fixed_bias_active(self):
        r = self.solve_pnp()
        self.assertEqual(r.region, "Active")
        # Worked by hand: IB = 11.3 V / 470 kΩ = 24.043 µA
        self.check(r, {"IB": 24.0426e-6, "IC": 2.40426e-3, "IE": 2.42830e-3, "VEC": 6.71064,
                       "VC": 5.28936, "gm": 0.0924714, "rπ": 1081.42, "Zin": 1078.94,
                       "Av": -203.437})

    def test_pnp_fixed_bias_saturation(self):
        r = self.solve_pnp(RB=100e3)
        self.assertEqual((r.region, r.ac), ("Saturation", []))
        self.check(r, {"IC": 11.8 / 2200, "VEC": 0.2, "IE": 113e-6 + 11.8 / 2200})

    def test_pnp_fixed_bias_cutoff(self):
        r = self.solve_pnp(VCC=0.5)
        self.assertEqual((r.region, r.ac), ("Cutoff", []))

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
