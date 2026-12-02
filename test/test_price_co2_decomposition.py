# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""CO₂ component of prices from the solved network's relations.

docs/electricity-energy-price.md §3.5. A gas plant at the margin passes
η⁻¹ × CO₂ intensity × CO₂ price into the electricity price, and a battery
carries that component to the hour it discharges. The same relations solved
with the full costs must give back the solved prices.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pypsa
import pytest

from scripts.walloon_scripts.price_co2_decomposition import decompose, impute


def _toy(mu_eu: float = 100.0) -> pypsa.Network:
    n = pypsa.Network()
    n.set_snapshots(range(2))
    n.add("Bus", "co2 atmosphere", carrier="co2", location="EU")
    n.add("Bus", "BEWAL gas", carrier="gas", location="BEWAL")
    n.add("Bus", "BEWAL", carrier="AC", location="BEWAL")
    n.add("Bus", "BEWAL battery", carrier="battery", location="BEWAL")
    n.add("Generator", "gas import", bus="BEWAL gas", marginal_cost=30.0, p_nom=1000.0)
    n.add("Link", "CCGT", bus0="BEWAL gas", bus1="BEWAL", bus2="co2 atmosphere",
          efficiency=0.5, efficiency2=0.2, p_nom=100.0)
    n.add("Link", "charger", bus0="BEWAL", bus1="BEWAL battery", efficiency=1.0, p_nom=50.0)
    n.add("Link", "discharger", bus0="BEWAL battery", bus1="BEWAL", efficiency=1.0, p_nom=50.0)
    n.add("Store", "battery", bus="BEWAL battery", e_nom=100.0)
    n.add("GlobalConstraint", "CO2Limit", constant=1.0, sense="<=", type="co2_atmosphere")
    n.global_constraints.loc["CO2Limit", "mu"] = -mu_eu
    for comp, nom in (("links", "p_nom"), ("generators", "p_nom"), ("stores", "e_nom")):
        getattr(n, comp)[f"{nom}_opt"] = getattr(n, comp)[nom]
    idx = n.snapshots
    # hour 0: the CCGT runs inside its bounds and the battery charges;
    # hour 1: the CCGT is off and the battery discharges, the store between its bounds both hours
    n.generators_t["p"] = pd.DataFrame({"gas import": [100.0, 0.0]}, index=idx)
    n.links_t["p0"] = pd.DataFrame({"CCGT": [50.0, 0.0], "charger": [10.0, 0.0], "discharger": [0.0, 10.0]}, index=idx)
    n.stores_t["e"] = pd.DataFrame({"battery": [50.0, 40.0]}, index=idx)
    p_el = (30.0 + 0.2 * mu_eu) / 0.5
    n.buses_t["marginal_price"] = pd.DataFrame(
        {"co2 atmosphere": [-mu_eu] * 2, "BEWAL gas": [30.0, 30.0], "BEWAL": [p_el, p_el],
         "BEWAL battery": [p_el, p_el]}, index=idx)
    return n


def test_marginal_gas_plant_passes_its_co2_cost_and_the_battery_carries_it():
    dec = decompose(_toy(mu_eu=100.0))
    co2 = 0.2 * 100.0 / 0.5
    assert dec["eu_cap"]["BEWAL"].tolist() == pytest.approx([co2, co2])
    assert dec["full"]["BEWAL"].tolist() == pytest.approx(dec["price"]["BEWAL"].tolist())
    assert dec["national_caps"]["BEWAL"].tolist() == pytest.approx([0.0, 0.0])


def test_component_scales_with_the_co2_dual():
    lo, hi = decompose(_toy(mu_eu=50.0)), decompose(_toy(mu_eu=150.0))
    assert hi["eu_cap"].at[1, "BEWAL"] == pytest.approx(3 * lo["eu_cap"].at[1, "BEWAL"])


def test_a_price_no_relation_reaches_is_left_undetermined():
    n = _toy()
    n.stores_t["e"] = pd.DataFrame({"battery": [0.0, 0.0]}, index=n.snapshots)  # empty: no chain
    n.links_t["p0"].loc[:, "discharger"] = 0.0
    dec = decompose(n)
    assert pd.isna(dec["eu_cap"].at[1, "BEWAL"])


def test_unvalidated_hours_take_the_component_of_their_price_decile():
    p = pd.Series(np.arange(1000, dtype=float))
    co2 = 0.5 * p
    hourly = pd.DataFrame({"zonal_price": p, "eu_cap": co2, "national_caps": 0.0, "capture_cap": 0.0,
                           "sequestration": 0.0, "co2_total": co2})
    # only the cheapest decile and the dearer half are rebuilt: a sample biased to dear hours
    m = (p < 100) | (p >= 500)
    hourly["validated"] = m
    est = impute(hourly)
    assert (est.loc[m, "eu_cap"] == co2[m]).all()
    assert est["eu_cap"].mean() == pytest.approx(co2.mean())
    assert co2[m].mean() > 1.1 * co2.mean()
