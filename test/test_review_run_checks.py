# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""review_run.py fixes of 18 Dec 2026 (decision H5).

* a zero corridor against barrier dust is no breach ("0 vs 0", DE/LU nuclear);
* the offshore ceiling per region is checked (the 2050 overshoot of
  scen_central_zbe_h35, 9.77 against 6.27 GW, passed the review);
* in a zonal run the zone corridors are checked against their own bounds, and the
  region-pair NTC rows they replace no longer FAIL;
* a Walloon potential row below the standing fleet (ground PV 2025/2030: 200 MW
  against 897 MW) is reported as a data warning, not as a breach by the solve.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pypsa

from scripts.walloon_scripts import review_run as rr


def _levels(rep, word):
    return [r[0] for r in rep.rows if word in r[2]]


def _net():
    n = pypsa.Network()
    for b, loc in [("BEVLG", "BEVLG"), ("BEVLG PEI", "BEVLG"), ("BEWAL", "BEWAL"), ("DE", "DE"),
                   ("EU uranium", "EU")]:
        n.add("Bus", b, location=loc, carrier="AC")
    return n


def test_dust_against_a_zero_cap_passes(tmp_path):
    cols = pd.MultiIndex.from_product([["2040"], ["min", "max"]])
    agg = pd.DataFrame([[0.0, 0.0]], index=pd.MultiIndex.from_tuples([("DE", "nuclear-all")]), columns=cols)
    f = tmp_path / "agg.csv"
    agg.to_csv(f)
    n = _net()
    n.add("Link", "DE nuclear-2040", bus0="EU uranium", bus1="DE", carrier="nuclear", efficiency=0.33,
          p_nom_extendable=True)
    n.links["p_nom_opt"] = 3e-6
    rep = rr.Report()
    rr.check_agg_limits({2040: n}, f, rep)
    assert "FAIL" not in [r[0] for r in rep.rows]


def test_offshore_ceiling_counts_every_bus_of_the_region(tmp_path):
    pot = pd.DataFrame({"bus": ["BEVLG"], "technology": ["offwind"], "parameter": ["p_nom_max"],
                        "value": [6267.0], "unit": ["MW"], "year": [2050]})
    f = tmp_path / "pot.csv"
    pot.to_csv(f, index=False)
    n = _net()
    n.add("Generator", "BEVLG 0 offwind-ac-2040", bus="BEVLG", carrier="offwind-ac", p_nom=2770.0)
    n.add("Generator", "BEVLG PEI 0 offwind-ac-2040", bus="BEVLG PEI", carrier="offwind-ac", p_nom=3500.0)
    n.generators["p_nom_opt"] = n.generators.p_nom
    rep = rr.Report()
    rr.check_offshore_ceilings({2050: n}, f, rep)
    assert _levels(rep, "offshore") == ["PASS"]
    n.generators.loc["BEVLG 0 offwind-ac-2040", "p_nom_opt"] = 6270.0  # the R1 case: 9.77 GW
    rep = rr.Report()
    rr.check_offshore_ceilings({2050: n}, f, rep)
    assert _levels(rep, "offshore") == ["FAIL"]


def test_zone_corridors_are_checked_against_their_own_bounds():
    n = _net()
    n.add("Line", "BEZ BEVLG-BEWAL", bus0="BEVLG", bus1="BEWAL", s_nom=1000.0, s_nom_min=1000.0,
          s_nom_max=3000.0, s_nom_extendable=True, x=1.0)
    n.lines["s_nom_opt"] = 2000.0
    assert rr.is_zonal(n)
    rep = rr.Report()
    rr.check_zone_corridors(n, 2050, rep, "s")
    assert [r[0] for r in rep.rows] == ["PASS"]
    n.lines["s_nom_opt"] = 3500.0
    rep = rr.Report()
    rr.check_zone_corridors(n, 2050, rep, "s")
    assert [r[0] for r in rep.rows] == ["FAIL"]
    n.lines.index = ["1"]
    assert not rr.is_zonal(n)


def test_a_potential_below_the_standing_fleet_is_a_data_warning(tmp_path):
    pot = pd.DataFrame({"bus": ["BEWAL", "BEWAL"], "technology": ["solar", "solar"],
                        "parameter": ["p_nom_max", "p_nom_max"], "value": [200.0, 6500.0],
                        "unit": ["MW", "MW"], "year": [2030, 2040]})
    f = tmp_path / "pot.csv"
    pot.to_csv(f, index=False)

    def net(new_opt, year):
        n = _net()
        n.add("Generator", "BEWAL 0 solar-2020", bus="BEWAL", carrier="solar", p_nom=515.0, build_year=2020)
        n.add("Generator", "BEWAL 0 solar-2025", bus="BEWAL", carrier="solar", p_nom=382.0, build_year=2025)
        n.add("Generator", f"BEWAL 0 solar-{year}", bus="BEWAL", carrier="solar", p_nom_extendable=True,
              build_year=year)
        n.generators["p_nom_opt"] = [515.0, 382.0, new_opt]
        return n

    # 2030: 897 MW stand against a 200 MW row, nothing new -> a data warning, no FAIL
    rep = rr.Report()
    rr.check_potentials({2030: net(0.0, 2030)}, f, rep)
    assert _levels(rep, "solar") == ["WARN"]
    # 2040: a real breach of the fleet cap still FAILs
    rep = rr.Report()
    rr.check_potentials({2040: net(6000.0, 2040)}, f, rep)
    assert _levels(rep, "solar") == ["FAIL"]
    rep = rr.Report()
    rr.check_potentials({2040: net(5000.0, 2040)}, f, rep)
    assert _levels(rep, "solar") == ["PASS"]
