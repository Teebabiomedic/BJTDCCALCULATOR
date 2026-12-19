"""Describe each input box: label, unit choices and remembered value."""
from calculations.validation import UNITS


def field_specs(names, fields, labels, saved):
    specs = []
    for name in names:
        kind, default = fields[name]
        units = list(UNITS[kind])
        previous = saved.get(name, {})
        specs.append({
            "name": name,
            "label": labels.get(name, name),
            "units": units,
            "value": previous.get("value", default),
            "unit": previous.get("unit", units[0]),
        })
    return specs
