# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""Long-term operation of the existing foreign fleets (17 Dec 2026).

Without it the French floor of 62.9 GW was met in 2030 by rebuilding ~50 GW_e
on the new-build link at EPR cost. `add_nuclear_lto` offers instead an
extendable life-extension tranche sized to what the standing vintages no longer
cover, at the `nuclear retrofit` cost, renewed horizon by horizon against the
fleet of that year.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pypsa
import pytest
import yaml

from scripts.walloon_scripts.nuclear_helper import _held, add_BEWAL_nuclear, add_nuclear_lto, lto_options

ROOT = Path(__file__).resolve().parents[1]
EFF = 0.326
RETRO_CC = 354_000.0  # EUR/MW_e/a
NEW_CC = 905_000.0


def _costs() -> pd.DataFrame:
    return pd.DataFrame(
        {"capital_cost": [RETRO_CC, NEW_CC], "lifetime": [10.0, 60.0]},
        index=["nuclear retrofit", "nuclear"],
    )


def _network(standing_e: dict[str, float], new_build_e: float = 0.0, new_ext: bool = True) -> pypsa.Network:
    """FR with fixed vintages of ``standing_e`` MW_e and the new-build link."""
    n = pypsa.Network()
    n.add("Bus", "EU uranium", carrier="uranium")
    n.add("Bus", "FR", carrier="AC")
    for name, mw_e in standing_e.items():
        n.add("Link", f"FR nuclear-{name}", bus0="EU uranium", bus1="FR", carrier="nuclear",
              efficiency=EFF, p_nom=mw_e / EFF, p_nom_extendable=False, capital_cost=NEW_CC * EFF,
              marginal_cost=4.5, build_year=int(name), lifetime=40.0, p_max_pu=0.616)
    n.add("Link", "FR nuclear-2025", bus0="EU uranium", bus1="FR", carrier="nuclear",
          efficiency=EFF, p_nom=new_build_e / EFF, p_nom_extendable=new_ext,
          capital_cost=NEW_CC * EFF, marginal_cost=4.5, build_year=2025, lifetime=60.0,
          p_max_pu=0.616)
    return n


OPTIONS = {"enable": True, "cost_key": "nuclear retrofit",
           "fleet_mw_e": {"FR": {2030: 62900, 2045: 48000, 2050: 40000}}}


def test_held_values():
    by_year = {2030: 1.0, "2045": 2.0}
    assert _held(by_year, 2025) is None
    assert _held(by_year, 2030) == 1.0
    assert _held(by_year, 2040) == 1.0
    assert _held(by_year, 2050) == 2.0


def test_lto_fills_what_the_standing_fleet_no_longer_covers():
    n = _network({"1995": 6850.0, "2000": 3120.0, "2005": 3120.0})
    (name,) = add_nuclear_lto(n, 2030, _costs(), OPTIONS)
    link = n.links.loc[name]
    assert name == "FR nuclear LTO-2030"
    assert link.carrier == "nuclear" and link.bus1 == "FR" and link.bus0 == "EU uranium"
    assert link.p_nom_extendable and link.p_nom == 0.0
    assert link.p_nom_max * EFF == pytest.approx(62900 - 13090)
    assert link.capital_cost == pytest.approx(RETRO_CC * EFF)
    assert link.lifetime == 10.0 and link.build_year == 2030
    assert link.p_max_pu == pytest.approx(0.616)  # copied from the template


def test_new_build_capacity_never_displaces_the_life_extension():
    # 2050: an EPR pair built in 2040 sits on the (now fixed) new-build link.
    n = _network({}, new_build_e=3300.0, new_ext=False)
    (name,) = add_nuclear_lto(n, 2050, _costs(), OPTIONS)
    assert n.links.at[name, "p_nom_max"] * EFF == pytest.approx(40000)


def test_nothing_before_the_first_year_or_when_the_fleet_stands():
    n = _network({"1990": 70000.0})
    assert add_nuclear_lto(n, 2025, _costs(), OPTIONS) == []
    assert add_nuclear_lto(n, 2030, _costs(), OPTIONS) == []  # 70 GW standing > 62.9
    assert add_nuclear_lto(n, 2030, _costs(), {"fleet_mw_e": {"XX": {2030: 1.0}}}) == []


def test_earlier_tranches_count_as_standing():
    n = _network({"2005": 3120.0})
    add_nuclear_lto(n, 2030, _costs(), OPTIONS)
    # brownfield of the next horizon: the 2030 tranche is fixed at its optimum.
    n.links.loc["FR nuclear LTO-2030", ["p_nom", "p_nom_extendable"]] = [49780.0 / EFF, False]
    (name,) = add_nuclear_lto(n, 2035, _costs(), OPTIONS)
    assert n.links.at[name, "p_nom_max"] * EFF == pytest.approx(62900 - 3120 - 49780)


def test_config_enables_it_and_keeps_french_new_build_out_until_2040():
    cfg = yaml.safe_load((ROOT / "config" / "config.walloon.yaml").read_text())
    opts = lto_options(cfg)
    assert opts and opts["cost_key"] == "nuclear retrofit"
    assert set(opts["fleet_mw_e"]) == {"FR", "GB", "NL"}
    new_build = cfg["electricity"]["extendable_carriers"]["extendable_nuclear_links"]
    assert "FR" not in new_build[2030] and "FR" in new_build[2040]
    five = yaml.safe_load((ROOT / "config" / "config.walloon_5y.yaml").read_text())
    assert "FR" not in five["electricity"]["extendable_carriers"]["extendable_nuclear_links"][2035]
    assert lto_options({"electricity": {"nuclear_lto": {"enable": False}}}) == {}


def test_base_year_tranche_is_fixed_at_its_full_size():
    """2025: the existing fleet is a fact. The tranche is added non-extendable at
    target - standing (scen_central_zbe_h35 had 39.4 GW_e of French nuclear)."""
    n = _network({"1990": 39400.0})
    opts = {"fleet_mw_e": {"FR": {2025: 61400, 2030: 62900}}}
    (name,) = add_nuclear_lto(n, 2025, _costs(), opts, fixed=True)
    link = n.links.loc[name]
    assert not link.p_nom_extendable
    assert link.p_nom * EFF == pytest.approx(61400 - 39400)
    assert link.p_nom_min == link.p_nom == link.p_nom_max
    # carried as standing in 2030 (10-year life): only the rest is offered
    n.links.loc[name, "p_nom_extendable"] = False
    (later,) = add_nuclear_lto(n, 2030, _costs(), opts)
    assert n.links.at[later, "p_nom_max"] * EFF == pytest.approx(62900 - 61400)


def test_standing_capacity_on_the_new_build_link_is_kept():
    """Flamanville 3 sits on `FR nuclear-2025`; opening it for new build must not
    let the solve scrap it (it booked -1.5 bn EUR/a in 2025)."""
    n = _network({}, new_build_e=1630.0, new_ext=False)
    add_BEWAL_nuclear(n, 2025, extendable_nuclear_nodes={2025: ["FR"]})
    link = n.links.loc["FR nuclear-2025"]
    assert link.p_nom_extendable
    assert link.p_nom_min == pytest.approx(1630.0 / EFF)


def test_config_base_year_fleet_and_future_plants():
    cfg = yaml.safe_load((ROOT / "config" / "config.walloon.yaml").read_text())
    assert lto_options(cfg)["fleet_mw_e"]["FR"][2025] == 61270
    assert "nuclear" in cfg["existing_capacities"]["drop_future_plants"]
