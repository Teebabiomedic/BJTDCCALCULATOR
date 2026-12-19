"""Results display: Q-point tiles, DC table, region check cards (custom component for the animated borders)."""
from pathlib import Path

import streamlit.components.v1 as st_components

from calculations.formatting import si

_results = st_components.declare_component("bjt_results", path=str(Path(__file__).parent / "results"))


def _rows(steps):
    return [{"sym": s.symbol, "name": s.name, "formula": s.formula, "value": si(s.value, s.unit)} for s in steps]


def results_view(solution):
    q = {s.symbol: s for s in solution.dc}
    vname = "VEC" if "VEC" in q else "VCE"
    _results(
        region=solution.region, reason=solution.reason,
        ic=si(q["IC"].value, "A"), vname=vname, v=si(q[vname].value, "V"),
        dc=_rows(solution.dc), ac=_rows(solution.ac),
        checks=[{"title": c.title, "test": c.test, "working": c.working, "hit": c.hit, "why": c.why}
                for c in solution.checks],
        key="results", default=None,
    )
