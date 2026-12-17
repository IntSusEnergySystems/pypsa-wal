# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""Renewable build-rate limit: per step, or cumulative since the base year.

scen_central_zbe_h35 (17 Dec 2026, run log R4): on the 5-year grid Wallonia
used 3.5 of its 6.6 GW solar allowance in 2035, and myopic foresight lost the
rest, so 2040 had 6.6 GW where the 10-year chain had 13.2. ``growth_mode:
cumulative`` bounds the build since the base year instead.
"""

from __future__ import annotations

import pandas as pd
import pytest

from scripts.solve_network import res_growth_allowance

RATE = 658.5  # BEWAL solar-all, MW/a


def _config(tmp_path, mode: str, horizons=(2025, 2030, 2035, 2040, 2050)) -> dict:
    rates = tmp_path / "rates.csv"
    rates.write_text(
        "# test\nnode,carrier,record_annual_MW,record_year,best_5yr_mean_MW,mean_2020_2024_MW,source\n"
        f"BEWAL,solar-all,{RATE},2023,0,0,x\nBEWAL,onwind,250.9,2022,0,0,x\n"
    )
    return {
        "scenario": {"planning_horizons": list(horizons)},
        "solving": {"agg_p_nom_limits": {"growth_multiplier": 2.0, "build_rates_file": str(rates),
                                         "growth_mode": mode}},
    }


def test_per_step_counts_the_gap_to_the_previous_horizon(tmp_path):
    cfg = _config(tmp_path, "per_step")
    assert res_growth_allowance(cfg, 2025) is None  # base year: pinned by the CSV
    a = res_growth_allowance(cfg, 2040)
    assert a[("BEWAL", "solar-all")] == pytest.approx(2 * RATE * 5)


def test_cumulative_carries_unused_allowance_forward(tmp_path):
    cfg = _config(tmp_path, "cumulative")
    built = pd.Series({("BEWAL", "solar-all"): 3453.0}).rename_axis(["country", "carrier"])
    a = res_growth_allowance(cfg, 2040, built=built)
    # 15 years since 2025, minus what 2030 and 2035 built
    assert a[("BEWAL", "solar-all")] == pytest.approx(2 * RATE * 15 - 3453.0)
    assert a[("BEWAL", "onwind")] == pytest.approx(2 * 250.9 * 15)


def test_cumulative_never_negative_and_equal_on_the_first_step(tmp_path):
    cfg = _config(tmp_path, "cumulative")
    built = pd.Series({("BEWAL", "solar-all"): 1e6}).rename_axis(["country", "carrier"])
    assert res_growth_allowance(cfg, 2040, built=built)[("BEWAL", "solar-all")] == 0.0
    per_step = res_growth_allowance(_config(tmp_path, "per_step"), 2030)
    assert res_growth_allowance(cfg, 2030, built=None).equals(per_step)
