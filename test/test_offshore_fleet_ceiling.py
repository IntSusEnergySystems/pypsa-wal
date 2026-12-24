# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""One offshore ceiling per country, all sub-technologies together (R1, Dec 2026).

An ``offwind`` potentials row is a national total from the marine spatial plans
(docs/renewable-potentials.md section 2). It was written on each of offwind-ac,
-dc and -float, and the land-use step subtracts the standing fleet per
sub-technology, so their sum was unbounded: Germany built 115.9 GW in 2050
against a 70 GW ceiling, in the published batch too.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pypsa
import pytest

import scripts.solve_network as sn
from scripts.walloon_scripts.BEWAL_potentials import OFFSHORE_FLEET_MAX, update_BEWAL_potentials

LOAD = 300_000.0


def _potentials(tmp_path, year: int, **ceilings):
    path = tmp_path / "potentials.csv"
    pd.DataFrame(
        [{"bus": b, "technology": "offwind", "parameter": "p_nom_max", "value": v, "unit": "MW", "year": year}
         for b, v in ceilings.items()]
    ).to_csv(path, index=False)
    return path


def _network(standing: dict[str, float], year: int = 2050, bus: str = "DE") -> pypsa.Network:
    """One node with cheap offshore of every type, some standing, and a dear backup."""
    n = pypsa.Network()
    n.set_snapshots(range(2))
    n.add("Carrier", ["AC", "offwind-ac", "offwind-dc", "offwind-float", "OCGT"])
    n.add("Bus", bus, carrier="AC", country=bus[:2], location=bus)
    n.add("Load", "load", bus=bus, p_set=LOAD)
    n.add("Generator", "backup", bus=bus, carrier="OCGT", p_nom_extendable=True, capital_cost=50.0, marginal_cost=100.0)
    for k, tech in enumerate(["offwind-ac", "offwind-dc", "offwind-float"]):
        if standing.get(tech):
            n.add("Generator", f"{bus} 0 {tech}-2040", bus=bus, carrier=tech, p_nom=standing[tech], build_year=2040,
                  lifetime=30)
        n.add("Generator", f"{bus} 0 {tech}-{year}", bus=bus, carrier=tech, p_nom_extendable=True,
              capital_cost=1.0 + 0.1 * k, build_year=year, lifetime=30)
    return n


def _offshore(n) -> float:
    g = n.generators
    return float(g.p_nom_opt[g.carrier.str.startswith("offwind")].sum())


def _solve(n) -> None:
    sn.add_land_use_constraint(n, "2050")
    n.optimize.create_model()
    sn.add_offshore_fleet_ceiling(n)
    status, condition = n.optimize.solve_model(solver_name="highs")
    assert status == "ok", condition


def test_the_row_is_kept_as_a_total_on_the_bus(tmp_path):
    n = _network({})
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, DE=70000))
    assert n.buses.at["DE", OFFSHORE_FLEET_MAX] == 70000.0
    # the per-technology bound stays, so a single technology cannot exceed it either
    new = n.generators.index[n.generators.index.str.endswith("-2050")]
    assert (n.generators.loc[new, "p_nom_max"] == 70000.0).all()


def test_the_three_technologies_share_one_ceiling(tmp_path):
    n = _network({"offwind-ac": 30000.0, "offwind-dc": 20000.0})
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, DE=70000))
    _solve(n)
    assert _offshore(n) == pytest.approx(70000.0, rel=1e-6)


def test_without_the_constraint_the_ceiling_is_exceeded(tmp_path):
    """The bug itself: per-technology bounds alone allow three times the total."""
    n = _network({"offwind-ac": 30000.0, "offwind-dc": 20000.0})
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, DE=70000))
    sn.add_land_use_constraint(n, "2050")
    n.optimize(solver_name="highs")
    assert _offshore(n) == pytest.approx(210000.0, rel=1e-6)


def test_a_fleet_above_its_ceiling_blocks_new_build_but_stays_feasible(tmp_path):
    n = _network({"offwind-ac": 50000.0, "offwind-dc": 40000.0})
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, DE=70000))
    assert sn.offshore_headroom(n)["DE"] == 0.0
    _solve(n)
    assert _offshore(n) == pytest.approx(90000.0, rel=1e-6)


def test_every_bus_of_the_location_counts(tmp_path):
    """Zonal Belgium: coast zone and energy island share the Flemish ceiling."""
    n = _network({}, bus="BEVLG")
    for b in ("BEVLG_KUS", "BEVLG PEI"):
        n.add("Bus", b, carrier="AC", country="BE", location="BEVLG")
        n.add("Link", f"{b} tie", bus0=b, bus1="BEVLG", p_nom=1e6)
    n.add("Generator", "BEVLG PEI 0 offwind-ac-2040", bus="BEVLG PEI", carrier="offwind-ac", p_nom=3500.0,
          build_year=2040, lifetime=30)
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, BEVLG=6267))
    n.generators.loc["BEVLG 0 offwind-ac-2050", "bus"] = "BEVLG_KUS"
    assert sn.offshore_headroom(n)["BEVLG"] == pytest.approx(2767.0)
    _solve(n)
    assert _offshore(n) == pytest.approx(6267.0, rel=1e-6)


def test_no_row_no_constraint():
    n = _network({})
    n.generators.loc[n.generators.p_nom_extendable, "p_nom_max"] = 1000.0
    n.optimize.create_model()
    sn.add_offshore_fleet_ceiling(n)
    assert not [c for c in n.model.constraints if c.startswith("offshore_fleet_max")]


def test_the_column_survives_the_netcdf_round_trip(tmp_path):
    """add_brownfield writes the network, solve_network reads it back."""
    n = _network({})
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, DE=70000))
    n.add("Bus", "FR", carrier="AC", country="FR", location="FR")
    n.export_to_netcdf(tmp_path / "n.nc")
    m = pypsa.Network(tmp_path / "n.nc")
    assert m.buses.at["DE", OFFSHORE_FLEET_MAX] == 70000.0
    assert not np.isfinite(float(m.buses.at["FR", OFFSHORE_FLEET_MAX]))
    assert sn.offshore_headroom(m).to_dict() == {"DE": 70000.0}


def test_a_floor_never_exceeds_the_fleet_headroom(tmp_path):
    """A national target above what the ceiling leaves is clipped, not infeasible."""
    caps = tmp_path / "caps.csv"
    pd.DataFrame(
        [[90000.0, np.nan]],
        index=pd.MultiIndex.from_tuples([("DE", "offwind-all")], names=["country", "carrier"]),
        columns=pd.MultiIndex.from_tuples([("2050", "min"), ("2050", "max")]),
    ).to_csv(caps)
    config = {
        "scenario": {"planning_horizons": [2025, 2050]},
        "solving": {"agg_p_nom_limits": {
            "file": str(caps), "agg_offwind": True, "agg_solar": False, "agg_nuclear": True, "agg_ccgt": False,
            "include_existing": True, "growth_multiplier": None, "build_rates_file": None}},
    }
    n = _network({"offwind-ac": 30000.0})
    n.add("Bus", "DE uranium", carrier="uranium", country="DE", location="DE")
    n.add("Link", "DE nuclear", bus0="DE uranium", bus1="DE", carrier="nuclear", efficiency=0.33, p_nom_extendable=True,
          p_nom_max=10.0, capital_cost=1.0)
    update_BEWAL_potentials(n, 2050, _potentials(tmp_path, 2050, DE=70000))
    sn.add_land_use_constraint(n, "2050")
    previous = getattr(sn, "foresight", None)
    sn.foresight = "myopic"
    try:
        n.optimize.create_model()
        sn.add_CCL_constraints(n, config, "2050")
        sn.add_offshore_fleet_ceiling(n)
    finally:
        sn.foresight = previous
    rhs = n.model.constraints["agg_p_nom_min"].rhs.to_series()
    assert float(rhs.iloc[0]) == pytest.approx(40000.0)  # 70 GW - 30 standing, not 90 - 30
    status, condition = n.optimize.solve_model(solver_name="highs")
    assert status == "ok", condition
    assert _offshore(n) == pytest.approx(70000.0, rel=1e-6)
