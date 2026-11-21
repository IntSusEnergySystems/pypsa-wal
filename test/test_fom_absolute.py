# SPDX-License-Identifier: MIT
"""An absolute FOM in the master CSV reaches custom_costs.csv as %/year.

process_cost_data reads FOM as a percentage of the investment. ICEDD's commit
940fd473 (19 Oct 2026) gives the nuclear retrofit FOM as 183 EUR2025/kW_e/year
(cabinet mail of 16/10/2026); without a conversion `--write` copied 183 into the
`%/year` cell, a 183 %/a FOM.
"""

from __future__ import annotations

import pandas as pd
import pytest

from scripts import build_common_parameters as bcp


def _target(tech, param, value, unit):
    return bcp.Target(
        key=(tech, param),
        values={2030: value, 2040: value},
        anchors={2030: value},
        unit=unit,
        origin="Revue de littérature",
        year_rule="hold",
    )


def test_absolute_fom_becomes_share_of_investment():
    patch = bcp.Patch(path=bcp.COSTS_FILE)
    targets = {
        ("nuclear retrofit", "investment"): _target("nuclear retrofit", "investment", 1200, "EUR2025/kW_e"),
        ("nuclear retrofit", "FOM"): _target("nuclear retrofit", "FOM", 183, "EUR2025/kW_e/year"),
        ("nuclear", "FOM"): _target("nuclear", "FOM", 1.9063, "%/year"),
    }
    out = bcp.fom_as_percent(targets, patch)
    assert patch.ok
    fom = out[("nuclear retrofit", "FOM")]
    assert fom.unit == "%/year"
    assert fom.values == {2030: pytest.approx(15.25), 2040: pytest.approx(15.25)}
    assert out[("nuclear", "FOM")] is targets[("nuclear", "FOM")]


def test_absolute_fom_without_matching_investment_is_an_error():
    patch = bcp.Patch(path=bcp.COSTS_FILE)
    targets = {
        ("x", "investment"): _target("x", "investment", 1200, "EUR2020/kW_e"),
        ("x", "FOM"): _target("x", "FOM", 183, "EUR2025/kW_e/year"),
    }
    out = bcp.fom_as_percent(targets, patch)
    assert not patch.ok
    assert ("x", "FOM") not in out


def test_custom_costs_holds_the_converted_retrofit_fom():
    costs = pd.read_csv(bcp.COSTS_FILE)
    row = costs[(costs.technology == "nuclear retrofit") & (costs.parameter == "FOM")]
    assert len(row) == 1
    assert row.unit.iloc[0] == "%/year"
    assert float(row.value.iloc[0]) == pytest.approx(183 / 1200 * 100)
