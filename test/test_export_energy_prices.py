# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""Energy component of the bill: what is taken out of PyPSA's dual, and how.

docs/electricity-energy-price.md. The import-cap dual is a uniform adder on the
BEWAL price and must come out of it (D4); the zonal price weights the three
Belgian HV nodes by their final withdrawals (D3); heat pumps draw from the LV
bus through ``bus1`` and, like EV charging, are kept out of the standard bills
(D5); TIMES prices are weighted by timeslice flows, which carry the durations
the ``.vd`` does not export.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
import pypsa
import pytest

from scripts.walloon_scripts.export_energy_prices import (
    DIST,
    HANDOVER,
    handover,
    price_bases,
    profile_factors,
    profiles,
    times_end_use,
    times_prices,
    weighted,
)

LV = "BEWAL low voltage"


def _toy(mu: float = -10.0) -> pypsa.Network:
    """Three Belgian HV nodes, one LV bus, BEWAL priced 10 above its neighbours."""
    n = pypsa.Network()
    n.set_snapshots(range(3))
    for b in ("BEWAL", "BEVLG", "BEBRU"):
        n.add("Bus", b, carrier="AC")
        n.add("Load", f"{b} industry electricity HV", bus=b, carrier="industry electricity")
    n.add("Bus", LV, carrier="low voltage")
    n.add("Bus", "BEWAL rural heat", carrier="rural heat")
    n.add("Link", "BEWAL dist", bus0="BEWAL", bus1=LV, carrier=DIST, efficiency=0.95, p_nom=100)
    n.add("Link", "BEWAL dist-reversed", bus0=LV, bus1="BEWAL", carrier=DIST, efficiency=0.95, p_nom=100)
    n.add("Link", "BEWAL rural air heat pump", bus0="BEWAL rural heat", bus1=LV, carrier="rural air heat pump")
    n.add("Load", "BEWAL", bus=LV, carrier="electricity")
    n.add("GlobalConstraint", "import_limit_BEWAL", constant=1.0, sense="<=", type="")
    n.global_constraints.loc["import_limit_BEWAL", "mu"] = mu

    idx = n.snapshots
    n.loads_t["p"] = pd.DataFrame(
        {
            "BEWAL industry electricity HV": [10.0, 10.0, 10.0],
            "BEVLG industry electricity HV": [30.0, 30.0, 30.0],
            "BEBRU industry electricity HV": [10.0, 10.0, 10.0],
            "BEWAL": [5.0, 15.0, 0.0],
        },
        index=idx,
    )
    hp = pd.Series([0.0, 4.0, 6.0], index=idx)  # electricity drawn from LV, MW
    n.links_t["p0"] = pd.DataFrame(
        {"BEWAL dist": [5.0, 19.0, 6.0], "BEWAL dist-reversed": [0.0, 0.0, 0.0],
         "BEWAL rural air heat pump": -3.0 * hp},
        index=idx,
    )
    n.links_t["p1"] = pd.DataFrame(
        {"BEWAL dist": [-4.75, -18.05, -5.7], "BEWAL dist-reversed": [0.0, 0.0, 0.0],
         "BEWAL rural air heat pump": hp},
        index=idx,
    )
    base = pd.Series([50.0, 100.0, 200.0], index=idx)
    n.buses_t["marginal_price"] = pd.DataFrame(
        {"BEWAL": base + 10.0, "BEVLG": base, "BEBRU": base, LV: (base + 10.0) / 0.95,
         "BEWAL rural heat": base},
        index=idx,
    )
    return n


def test_weighted_price_is_energy_weighted():
    p = pd.Series([10.0, 20.0, 30.0])
    w = pd.Series([1.0, 1.0, 1.0])
    assert weighted(p, pd.Series([1.0, 0.0, 1.0]), w) == pytest.approx(20.0)
    assert weighted(p, pd.Series([0.0, 0.0, 3.0]), w) == pytest.approx(30.0)
    assert np.isnan(weighted(p, pd.Series([0.0, 0.0, 0.0]), w))


def test_import_cap_dual_comes_out_of_the_bewal_price():
    n = _toy(mu=-10.0)
    b = price_bases(n)
    mp = n.buses_t.marginal_price
    # BEWAL's 10 EUR/MWh premium is the cap dual: once removed, all three nodes agree.
    pd.testing.assert_series_equal(b["zonal_hv"], mp["BEVLG"], check_names=False)
    pd.testing.assert_series_equal(b["bewal_hv"], mp["BEVLG"], check_names=False)
    pd.testing.assert_series_equal(b["bewal_hv_with_import_cap"], mp["BEWAL"], check_names=False)
    # With the dual left in, BEWAL's weight of it stays in the zonal price.
    w_bewal = (10.0 + np.array([5.0, 19.0, 6.0])) / (50.0 + np.array([5.0, 19.0, 6.0]))
    assert b["zonal_hv_with_import_cap"].values == pytest.approx(mp["BEVLG"].values + 10.0 * w_bewal)


def test_positive_import_cap_dual_is_flagged(caplog):
    with caplog.at_level(logging.WARNING):
        price_bases(_toy(mu=5.0))
    assert "sign convention" in caplog.text


def test_profiles_count_reversed_heat_pumps_and_flag_unknown_loads(caplog):
    n = _toy()
    n.add("Load", "BEWAL data centres", bus=LV, carrier="data centres")
    n.loads_t["p"]["BEWAL data centres"] = 1.0
    with caplog.at_level(logging.WARNING):
        pr = profiles(n)
    assert pr["heat_pumps"].tolist() == [0.0, 4.0, 6.0]
    assert pr["households_services"].tolist() == [5.0, 15.0, 0.0]
    assert pr["industry_hv"].tolist() == [10.0, 10.0, 10.0]
    # heat pumps are an end use of their own, never part of the standard bills
    assert pr["bills"].tolist() == [15.0, 25.0, 10.0]
    assert pr["final"].tolist() == [15.0, 29.0, 16.0]
    assert "BEWAL data centres" in caplog.text


def _long() -> pd.DataFrame:
    rows = []
    for y, v in {2025: 80.0, 2030: 100.0, 2040: 80.0, 2050: 120.0}.items():
        for prof in set(HANDOVER.values()):
            val = v * (1.5 if prof == "heat_pumps" else 1.0)
            rows.append(dict(year=y, kind="price", basis="zonal_hv", profile=prof, value_eur2025=val))
    return pd.DataFrame(rows)


def test_handover_separates_bills_from_end_uses_and_interpolates():
    wide = handover(_long())
    cols = list(wide.columns.drop("interpolated"))
    assert all(c.startswith(("bill_", "enduse_")) for c in cols)
    assert max(i for i, c in enumerate(cols) if c.startswith("bill_")) < min(
        i for i, c in enumerate(cols) if c.startswith("enduse_"))
    assert wide.loc[[2035, 2045], "interpolated"].all()
    assert not wide.loc[[2025, 2030, 2040, 2050], "interpolated"].any()
    assert wide.at[2035, "enduse_heat_pumps"] == pytest.approx(135.0)
    assert wide.at[2045, "bill_industry_agriculture"] == pytest.approx(100.0)
    f = profile_factors(wide)
    hp = f[f.column == "enduse_heat_pumps"].set_index("period")
    assert hp.factor.tolist() == pytest.approx([1.5] * 6)
    assert hp.at[2050, "adder_eur2025"] == pytest.approx(60.0)


@pytest.mark.parametrize(
    ("process", "agg", "group"),
    [
        ("RH4FELCHPN4", "Residential urban decentral Heat pump", "heat_pumps"),
        ("CHCOELCHP201", "Commercial Heat pump", "heat_pumps"),
        ("RH4FELCN1", "Residential rural electric heater", "resistive_heating"),
        ("RH4FELCN1", "", "resistive_heating"),  # no mapping file: by name
        ("TCHARGHOMN01", "EV charger", "ev_home_work"),
        ("TCHARGWRKN01", "", "ev_home_work"),
        ("RSDLIONBATS01", "residential battery storage", None),
        ("ROELELC101", "residential other", "households_services"),
        ("COSEELC101", "Commercial data centres", "households_services"),
        ("RCOKELC101", "residential cooking", "households_services"),
    ],
)
def test_times_consumers_grouped_like_pypsa_profiles(process, agg, group):
    assert times_end_use(process, agg) == group


def test_times_prices_weight_timeslices_by_flow(tmp_path):
    vd = tmp_path / "toy.vd"
    lines = [
        "*  GDX2VEDAversion- 2005-10-07",
        '"EQ_CombalM","ELCHIG","-","2030","RW","-","S01Q01","-",10',
        '"EQ_CombalM","ELCHIG","-","2030","RW","-","S01Q02","-",20',
        '"EQ_CombalM","ELCLOW","-","2030","RW","-","S01Q01","-",11',
        '"EQ_CombalM","ELCLOW","-","2030","RW","-","S01Q02","-",22',
        # flat agriculture load: S01Q01 lasts three times as long as S01Q02
        '"VAR_FIn","ELCLOW","AGRELC00","2030","RW","2030","S01Q01","-",3',
        '"VAR_FIn","ELCLOW","AGRELC00","2030","RW","2030","S01Q02","-",1',
        '"VAR_FIn","ELCLOW","RSDELC00","2030","RW","2030","S01Q01","-",1',
        '"VAR_FIn","ELCLOW","RSDELC00","2030","RW","2030","S01Q02","-",1',
        # a heat pump drawing only in the dear slice
        '"VAR_FIn","RSDELC","RH4FELCHPN4","2030","RW","2030","S01Q02","-",2',
    ]
    vd.write_text("\n".join(lines) + "\n", encoding="latin-1")
    t = pd.DataFrame(times_prices(vd))
    t = t[t.year == 2030].set_index(["basis", "profile"]).value_eur2021
    assert t["RSDELC00 delivery level", "residential"] == pytest.approx(3.6 * (11 + 22) / 2)
    assert t["AGRELC00 delivery level", "agriculture"] == pytest.approx(3.6 * (3 * 11 + 22) / 4)
    assert t["ELCHIG (generation level)", "flat"] == pytest.approx(3.6 * (3 * 10 + 20) / 4)
    assert t["ELCLOW price seen by end use", "heat_pumps"] == pytest.approx(3.6 * 22)
    assert t["ELCLOW price seen by end use", "flat"] == pytest.approx(3.6 * (3 * 11 + 22) / 4)
