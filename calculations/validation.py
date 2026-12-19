"""Turn the typed text into SI numbers (V, ohm), rejecting impossible values."""
import math

from .circuits import FIELDS

UNITS = {
    "voltage": {"V": 1.0, "mV": 1e-3},
    "resistance": {"kΩ": 1e3, "Ω": 1.0, "MΩ": 1e6},
    "gain": {"": 1.0},
    "thermal": {"mV": 1e-3},
}


def parse_inputs(names, raw, labels=None):
    """raw = {name: {"value": str, "unit": str}} -> (values, errors)."""
    values, errors = {}, []
    for name in names:
        label = (labels or {}).get(name, name)
        entry = raw.get(name) or {}
        text = str(entry.get("value", "")).strip()
        units = UNITS[FIELDS[name][0]]
        unit = entry.get("unit", next(iter(units)))
        if not text:
            errors.append(f"{label} is missing.")
            continue
        try:
            number = float(text)
        except ValueError:
            errors.append(f"{label}: '{text}' is not a number.")
            continue
        if unit not in units:
            errors.append(f"{label}: unknown unit '{unit}'.")
        elif not math.isfinite(number) or number <= 0:
            hint = " Enter magnitudes; PNP polarity is handled by the app." if number < 0 else ""
            errors.append(f"{label} must be greater than zero.{hint}")
        else:
            values[name] = number * units[unit]
    return values, errors
