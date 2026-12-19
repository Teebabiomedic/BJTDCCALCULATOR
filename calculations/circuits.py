"""Catalogue of circuits and the inputs each one needs. No interface code, no formulas."""
from dataclasses import dataclass

BIASES = {
    "Fixed Bias": ("Fixed_Bias", ["VCC", "RB", "RC"]),
    "Collector Feedback Bias": ("Collector_Feedback", ["VCC", "RB", "RC"]),
    # Fixed bias plus RE is its own method; its images are named CE_*_Fixed_Bias_Emitter_Resistor.
    "Emitter Bias": ("Fixed_Bias", ["VCC", "RB", "RC"]),
    "Voltage Divider Bias": ("Voltage_Divider", ["VCC", "R1", "R2", "RC"]),
}
POLARITIES = ["NPN", "PNP"]
# Methods where the emitter resistor is not a choice. The others offer both.
FIXED_EMITTER = {"Fixed Bias": False, "Emitter Bias": True}

# name -> (kind, default text). "kind" drives the unit choices and validation.
FIELDS = {
    "VCC": ("voltage", ""), "R1": ("resistance", ""), "R2": ("resistance", ""),
    "RB": ("resistance", ""), "RC": ("resistance", ""), "RE": ("resistance", ""),
    "beta": ("gain", ""), "VBE": ("voltage", "0.7"), "VT": ("thermal", "26"),
}


@dataclass(frozen=True)
class Circuit:
    polarity: str
    bias: str
    emitter_resistor: bool

    @property
    def stem(self) -> str:
        """Image file name without extension, e.g. CE_NPN_Voltage_Divider_Bias."""
        base = f"CE_{self.polarity}_{BIASES[self.bias][0]}"
        if not self.emitter_resistor:
            # "Fixed_Bias" already ends in "Bias".
            return base if base.endswith("_Bias") else base + "_Bias"
        return base + "_Emitter_Resistor"

    @property
    def fields(self) -> list[str]:
        extra = ["RE"] if self.emitter_resistor else []
        names = BIASES[self.bias][1] + extra + ["beta", "VBE"]
        return names if self.stem in NO_AC else names + ["VT"]


def labels_for(polarity):
    """On-screen symbols for the input names."""
    return {"beta": "β", "VT": "VT", "VBE": "VEB" if polarity == "PNP" else "VBE"}


# Circuits whose equation sheet is DC only (no gm / Zin / Av), so VT is not asked for.
NO_AC = {"CE_NPN_Fixed_Bias", "CE_PNP_Fixed_Bias", "CE_NPN_Collector_Feedback_Bias"}


ALL_CIRCUITS = [Circuit(p, b, e) for p in POLARITIES for b in BIASES
                for e in ((FIXED_EMITTER[b],) if b in FIXED_EMITTER else (False, True))]
