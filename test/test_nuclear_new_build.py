# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""One nuclear new-build link per horizon (18 Dec 2026, decision H3).

`add_BEWAL_nuclear` used to reopen the seed `<node> nuclear-2025` in every
listed horizon, so every later reactor carried build year 2025 (2050: 12.4 GW_e
of French EPRs, scen_central_zbe_h35_v2 run log R2). A later horizon now gets
its own link `<node> nuclear-<horizon>`; the seed keeps what stands on it.
"""

from __future__ import annotations

import pandas as pd
import pypsa
import pytest

from scripts.add_brownfield import add_brownfield
from scripts.walloon_scripts.nuclear_helper import add_BEWAL_nuclear, add_nuclear_lto, is_new_build

EFF = 0.326
NEW_CC = 905_000.0


def _network(seed_e: float = 1650.0) -> pypsa.Network:
    n = pypsa.Network()
    n.add("Bus", "EU uranium", carrier="uranium")
    n.add("Bus", "FR", carrier="AC")
    n.add("Link", "FR nuclear-1990", bus0="EU uranium", bus1="FR", carrier="nuclear", efficiency=EFF,
          p_nom=20000 / EFF, p_nom_extendable=False, capital_cost=NEW_CC * EFF, build_year=1990,
          lifetime=60.0)
    # the seed as brownfield leaves it in a later horizon: fixed at what stands on it
    n.add("Link", "FR nuclear-2025", bus0="EU uranium", bus1="FR", carrier="nuclear", efficiency=EFF,
          p_nom=seed_e / EFF, p_nom_min=seed_e / EFF, p_nom_extendable=False,
          capital_cost=NEW_CC * EFF, marginal_cost=1.45, build_year=2025, lifetime=50.0,
          p_max_pu=0.616)
    return n


def test_is_new_build():
    names = ["FR nuclear-2025", "FR nuclear-2040", "FR nuclear-1990", "FR nuclear LTO-2030",
             "BEWAL nuclear Tihange 1 restart", "BEWAL nuclear-2050", "FR CCGT-2040"]
    got = is_new_build(names)
    assert got.tolist() == [True, True, False, False, False, True, False]
    assert is_new_build(names, node="FR").tolist() == [True, True, False, False, False, False, False]


def test_a_later_horizon_gets_its_own_new_build_link():
    n = _network()
    add_BEWAL_nuclear(n, 2040, extendable_nuclear_nodes={2040: ["FR"]})
    new = n.links.loc["FR nuclear-2040"]
    seed = n.links.loc["FR nuclear-2025"]
    assert new.p_nom_extendable and new.p_nom == 0.0 and new.p_nom_min == 0.0
    assert new.build_year == 2040
    assert new.bus0 == seed.bus0 and new.bus1 == seed.bus1 and new.carrier == "nuclear"
    assert new.efficiency == seed.efficiency and new.capital_cost == seed.capital_cost
    assert new.marginal_cost == seed.marginal_cost and new.p_max_pu == pytest.approx(0.616)
    # the seed is untouched: Flamanville 3 stays a 2025 vintage, not an option
    assert not seed.p_nom_extendable and seed.p_nom * EFF == pytest.approx(1650.0)


def test_unlisted_horizon_and_repeated_call_change_nothing():
    n = _network()
    add_BEWAL_nuclear(n, 2030, extendable_nuclear_nodes={2040: ["FR"]})
    assert "FR nuclear-2030" not in n.links.index
    add_BEWAL_nuclear(n, 2040, extendable_nuclear_nodes={2040: ["FR"]})
    add_BEWAL_nuclear(n, 2040, extendable_nuclear_nodes={2040: ["FR"]})
    assert (n.links.index == "FR nuclear-2040").sum() == 1


def test_the_base_year_still_builds_on_the_seed():
    n = _network()
    n.links.loc["FR nuclear-2025", "p_nom_min"] = 0.0
    add_BEWAL_nuclear(n, 2025, extendable_nuclear_nodes={2025: ["FR"]})
    assert "FR nuclear-2025" in n.links.index and n.links.at["FR nuclear-2025", "p_nom_extendable"]
    assert n.links.at["FR nuclear-2025", "p_nom_min"] * EFF == pytest.approx(1650.0)
    assert not any(n.links.index.str.match(r"FR nuclear-20[3-9]\d"))


def test_new_build_of_a_later_horizon_never_displaces_the_life_extension():
    n = _network()
    # 2050: an EPR pair built in 2040, now a fixed vintage
    n.add("Link", "FR nuclear-2040", bus0="EU uranium", bus1="FR", carrier="nuclear", efficiency=EFF,
          p_nom=3300 / EFF, p_nom_extendable=False, capital_cost=NEW_CC * EFF, build_year=2040,
          lifetime=50.0)
    costs = pd.DataFrame({"capital_cost": [354_000.0], "lifetime": [10.0]}, index=["nuclear retrofit"])
    (name,) = add_nuclear_lto(n, 2050, costs, {"fleet_mw_e": {"FR": {2050: 40000}}})
    # standing = the 1990 vintage only (20 GW_e); neither the seed nor the 2040 EPRs count
    assert n.links.at[name, "p_nom_max"] * EFF == pytest.approx(40000 - 20000)


def _link(n, name, p_nom_opt, ext=True, year=2040):
    n.add("Link", name, bus0="uranium", bus1="FR", carrier="nuclear", p_nom=0.0, p_nom_opt=p_nom_opt,
          p_nom_extendable=ext, p_nom_max=float("inf"), build_year=year, lifetime=60, efficiency=EFF)


def test_brownfield_drops_an_unbuilt_per_horizon_link_and_carries_a_built_one():
    n, n_p = pypsa.Network(), pypsa.Network()
    for net in (n, n_p):
        net.add("Bus", "FR", carrier="AC")
        net.add("Bus", "uranium", carrier="uranium")
    _link(n_p, "FR nuclear-2025", 0.030675, year=2025)  # the seed: kept whatever its size
    _link(n_p, "FR nuclear-2040", 4.0e-7)  # unbuilt option: dropped
    _link(n_p, "GB nuclear-2040", 3000.0)  # built: an ordinary fixed vintage
    n_p.links.loc["GB nuclear-2040", "bus1"] = "FR"

    add_brownfield(n, n_p, year=2050, capacity_threshold=10)

    assert "FR nuclear-2025" in n.links.index
    assert "FR nuclear-2040" not in n.links.index
    assert n.links.at["GB nuclear-2040", "p_nom"] == pytest.approx(3000.0)
    assert not n.links.at["GB nuclear-2040", "p_nom_extendable"]
