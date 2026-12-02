# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""PyPSA's energy and distribution components for ICEDD's bill decomposition.

docs/electricity-bills-plan.md §3, §5. The three distribution allocations must
reproduce their definitions: (a) the 2024 class tariff indexed on the system
average €/MWh, (b) constant class revenue shares, (c) cost causation calibrated
on the 2024 tariff of each class, the residential factor also applied to the
add-ons. Residential VAT is recomputed on PyPSA's energy and distribution;
tertiary and industry pay none.
"""

from __future__ import annotations

import pandas as pd
import pytest

from scripts.walloon_scripts.export_bill_inputs import (
    ADD_ONS,
    HORIZONS,
    LV_PROFILES,
    PERIODS,
    SECTORS,
    _table,
    bills,
    distribution,
    interpolate,
)

COMP_COLS = ["Commodité", "Transport (HTVA)", "Distribution (HTVA)", "Soutien vert, CV (HTVA)",
             "Surcharges fédérales", "Surcharges régionales", "Taxes et surcharges non ventilées",
             "TVA livraison incluse", "dont TVA transport", "dont TVA distribution",
             "Delivery cost total du run (TVAC)", "VAROM du run (€2021/GJ, contrôle)",
             "Écart total − VAROM × C6", "Taux de TVA sur l'énergie du secteur"]


def _wbk() -> dict:
    comp = pd.DataFrame(
        [["RSDELC", 28.6, 89.6, 29.6, 53.3, 0.8, 0.0, 8.9, 1.7, 5.4, 210.8, 49.9, 0.0, 0.06],
         ["COMELC", 20.6, 36.4, 29.1, 0.0, 0.0, 11.9, 0.0, None, None, 98.1, 23.2, 0.0, 0.0],
         ["INDELC", 7.3, 6.6, 22.6, 0.0, 0.0, 3.4, 0.0, None, None, 40.0, 9.5, 0.0, 0.0]],
        index=pd.Index(list(SECTORS), name="Secteur"), columns=COMP_COLS)
    shares = pd.DataFrame({"Part ELCHIGG": [0.0, 0.0, 0.7]}, index=list(SECTORS))
    growth = {2025: 1.0, 2030: 0.8, 2040: 1.0, 2050: 1.2}  # residential withdrawals dip, then grow
    volumes = {}
    for y in HORIZONS:
        volumes[(y, "RSD", "withdrawal")] = 5.0 * growth[y]
        volumes[(y, "COM", "withdrawal")] = 6.0 + (y - 2025) / 5
        volumes[(y, "IND", "withdrawal")] = 6.0 + (y - 2025) / 2
    base = {(y, s): {"Shadow price corrigé": 100.0, "Énergie au raccordement retenue": 50.0}
            for y in PERIODS for s in SECTORS}
    return dict(comp=comp, shares=shares, vat_rate=0.06, volumes=volumes, baseline=base)


def _run() -> dict:
    cols = list(HORIZONS)
    profs = list(LV_PROFILES) + ["flat", "lv_net_purchases"]
    p = pd.DataFrame({y: [100.0 + i for i in range(len(profs))] for y in cols}, index=profs)
    v = pd.DataFrame({y: [10.0, 2.0, 0.3, 1.0 + (y - 2025) / 10, 1.0, 0.5 + (y - 2025) / 5, float("nan"), 20.0 + (y - 2025) / 2]
                      for y in cols}, index=profs)
    rent = pd.DataFrame({y: [6.0, 4.0, 4.0, 18.0, 15.0, 5.0] for y in cols}, index=list(LV_PROFILES))
    def s(vals):
        return pd.Series(dict(zip(cols, vals)))

    layers = dict(capacity=s([530, 580, 670, 740]), customer=s([170, 200, 210, 220]),
                  energy=s([190, 230, 270, 400]), pv_hosting=s([0, 25, 90, 110]))
    return dict(p=p, v=v, rent=rent, layers=layers, lv_delivered=v.loc["lv_net_purchases"] * 0.95,
                times_std=pd.Series({y: 70.0 for y in PERIODS}))


def _o(dist, target, method, y):
    return float(dist[(dist.target == target) & (dist.method == method) & (dist.year == y)].O.iloc[0])


def test_index_and_class_share_methods_follow_their_definitions():
    run, wbk = _run(), _wbk()
    dist, R, u, _ = distribution(run, wbk)
    for y in HORIZONS:
        assert _o(dist, "RSD", "a", y) == pytest.approx(89.6 * u[y] / u[2025])
        assert _o(dist, "RSD", "b", y) == pytest.approx(
            89.6 * (R[y] / R[2025]) / (wbk["volumes"][(y, "RSD", "withdrawal")] / wbk["volumes"][(2025, "RSD", "withdrawal")]))
        # industry: only its 30 % on the distribution grid pays, so the class average is 6.6 in 2025
        assert _o(dist, "IND", "a", y) == pytest.approx(6.6 * u[y] / u[2025])


def test_cost_causation_is_calibrated_on_2024_tariffs_and_reused_for_add_ons():
    run, wbk = _run(), _wbk()
    dist, *_ = distribution(run, wbk)
    for s, tariff in (("RSD", 89.6), ("COM", 36.4), ("IND", 6.6)):
        assert _o(dist, s, "c", 2025) == pytest.approx(tariff)
    # a heat pump causes more peak per MWh than the standard profile, so under (c) it pays
    # more distribution per MWh than a residential MWh would under the volumetric tariff (a)
    assert _o(dist, "heat_pumps", "c", 2025) > _o(dist, "heat_pumps", "a", 2025)
    for e in ADD_ONS:
        assert _o(dist, e, "a", 2030) == pytest.approx(_o(dist, "RSD", "a", 2030))


def test_residential_vat_is_recomputed_and_business_pays_none():
    run, wbk = _run(), _wbk()
    dist, *_ = distribution(run, wbk)
    b = bills(run, wbk, dist)

    def comp(user, method, y, c):
        return float(b[(b.user == user) & (b.method == method) & (b.year == y) & (b.component == c)].value.iloc[0])

    M = comp("residential standard client", "c", 2050, "energy (PyPSA)")
    O = comp("residential standard client", "c", 2050, "distribution (PyPSA)")
    assert comp("residential standard client", "c", 2050, "VAT") == pytest.approx(0.06 * (M + O) + (8.9 - 5.4))
    assert comp("tertiary client", "c", 2050, "VAT") == 0.0
    parts = b[(b.user == "residential standard client") & (b.method == "c") & (b.year == 2050) & (b.component != "total")]
    assert parts.value.sum() == pytest.approx(comp("residential standard client", "c", 2050, "total"))
    # TIMES standard client: its own energy with 6 % VAT, plus the run's delivery cost
    t = b[(b.user == "TIMES, residential standard client") & (b.component == "total") & (b.year == 2035)]
    assert float(t.value.iloc[0]) == pytest.approx(1.06 * 70.0 + 210.8)


def test_interpolation_fills_only_missing_periods():
    df = pd.DataFrame({"k": ["x"] * 4, "year": list(HORIZONS), "value": [1.0, 2.0, 4.0, 6.0]})
    out = interpolate(df, ["k"]).set_index("year")
    assert out.at[2035, "value"] == pytest.approx(3.0) and out.at[2035, "interpolated"]
    assert not out.at[2040, "interpolated"]
    full = pd.DataFrame({"k": ["y"] * len(PERIODS), "year": list(PERIODS), "value": [float(v) for v in range(6)]})
    assert not interpolate(full, ["k"]).interpolated.any()


def test_workbook_tables_are_found_by_their_header():
    rows = [["A. something", None, None], ["Secteur", "Commodité", "Transport"], ["RSD", "RSDELC", 1.0], [None, None, None],
            ["Secteur", "Commodité", "Transport (HTVA)"], ["RSD", "RSDELC", 28.6], ["COM", "COMELC", 20.6], [None, None, None]]
    t = _table(rows, "Transport (HTVA)")
    assert list(t.index) == ["RSD", "COM"] and t.at["COM", "Transport (HTVA)"] == 20.6
