#!/usr/bin/env python3
# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""PyPSA's energy and distribution components for ICEDD's electricity-bill decomposition.

ICEDD's workbook (``Décomposition coût électricité livrée €2025/MWh``) splits TIMES's price of
the electricity delivered to each sector into energy at the connection point, the CWaPE 2024
delivery components and VAT. It marks energy (column M) and distribution (column O) as the
components PyPSA supplies (docs/electricity-bills-plan.md). This script computes them for one
solved run and rebuilds the bills:

* **energy**: the hourly Belgian zonal HV price weighted by each profile, read from
  ``csvs/electricity_energy_prices.csv`` (run ``export_energy_prices.py`` first);
* **distribution**: PyPSA's calibrated distribution revenue requirement, read from
  ``csvs/network_costs_calibrated.csv`` (``network_cost_report.py``), turned into €/MWh three
  ways:

  - (a) the CWaPE 2024 class tariff, indexed on the system-average €/MWh;
  - (b) each class keeps its 2024 share of the revenue;
  - (c) cost causation (recommended): capacity costs by share of the distribution capacity
    rent, customer costs per connection, energy-related costs per MWh, calibrated on the
    2024 class tariffs;
* **the rest** (transport, green certificates, surcharges, taxes, VAT rules): from the
  workbook, unchanged.

Standard bills and end uses are kept apart (heat pumps, resistive heating and EV charging are
not part of the bill a user pays; they are priced as add-ons).

Writes

* ``<run>/csvs/bill_inputs.csv``: per period, the M and O values keyed like the workbook
  (``période|scénario|secteur``) for the three methods, ready for its orange columns;
* ``<run>/csvs/bill_components.csv``: the rebuilt bills, component by component, per user
  type and method, with TIMES's own bill alongside.

Usage::

    python scripts/walloon_scripts/export_bill_inputs.py RUN --workbook WORKBOOK.xlsx --times-scenario SCENARIO

with RUN a results tree (e.g. the 19 Oct central from S3, ``results/_aws_review/20261019_walloon_scen_central``),
WORKBOOK ICEDD's file and SCENARIO its TIMES scenario name (``scen_central_v1_3gw_261019``).
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import yaml

HORIZONS = (2025, 2030, 2040, 2050)
PERIODS = (2025, 2030, 2035, 2040, 2045, 2050)
SECTORS = ("RSD", "COM", "IND")
# Distribution layers of network_cost_report.py: OPEX is 48 % asset-driven, 52 % per
# connection (docs/network-costs-review-20260928.md E2).
OPEX_ASSET_SHARE = 0.48
# Connections on the Walloon distribution grid: 1.95 M EAN in 2024, +1 %/a (CWaPE 0967 §2.3.4).
CONNECTIONS_2024, CONNECTIONS_GROWTH = 1.95e6, 0.01
# ASSUMPTION, to replace with CWaPE's split: share of those connections that are residential.
RESIDENTIAL_CONNECTION_SHARE = 0.85
STANDARD_CLIENT_MWH = 3.5  # the CWaPE reference client of the workbook (3 500 kWh)
# PyPSA profile behind each class's standard consumption, and the end-use add-ons.
CLASS_PROFILE = {"RSD": "households_services", "COM": "households_services", "IND": "industry_lv"}
ADD_ONS = ("heat_pumps", "resistive_heating", "ev")
LV_PROFILES = ("households_services", "industry_lv", "agriculture") + ADD_ONS

log = logging.getLogger(__name__)


def _f(x) -> float:
    """Workbook cell to float; an empty cell is 0 (e.g. no VAT split for COM and IND)."""
    if x is None or x == "" or (isinstance(x, float) and np.isnan(x)):
        return 0.0
    return float(x)


# --------------------------------------------------------------------------- workbook
def _rows(ws):
    return [list(r) for r in ws.iter_rows(values_only=True)]


def _table(rows, first_header: str, col: int = 2) -> pd.DataFrame:
    """The block whose header row has ``first_header`` in column ``col``, until a blank line."""
    for i, r in enumerate(rows):
        if len(r) > col and r[col] == first_header:
            header = r
            body = []
            for rr in rows[i + 1:]:
                if rr[0] in (None, ""):
                    break
                body.append(rr)
            df = pd.DataFrame(body, columns=[h if h is not None else f"col{j}" for j, h in enumerate(header)])
            return df.set_index(header[0])
    raise ValueError(f"table with header {first_header!r} not found")


def read_workbook(fn: Path, scenario: str) -> dict:
    wb = openpyxl.load_workbook(fn, data_only=True, read_only=True)
    param = _rows(wb["param"])
    comp = _table(param, "Transport (HTVA)")            # table B, €2025/MWh excl. VAT
    shares = _table(param, "Part ELCHIGG")              # table C, voltage shares
    vat_rate = next(r[2] for r in param if isinstance(r[0], str) and r[0].startswith("Taux de TVA appliqué"))

    vol = _rows(wb["data_volumes"])
    head = {r[0]: r for r in vol[:7]}
    measure, period, scen, sector = head["Grandeur"], head["Période"], head["Scénario"], head["Secteur"]
    body = [r for r in vol[7:] if r[0]]
    volumes = {}
    for j in range(1, len(measure)):
        if scen[j] != scenario:
            continue
        key = (int(period[j]), sector[j], "withdrawal" if measure[j].startswith("Soutirage") else "consumption")
        volumes[key] = sum(float(r[j] or 0) for r in body) / 1e3  # GWh -> TWh
    if not volumes:
        raise ValueError(f"TIMES scenario {scenario!r} not in data_volumes")

    main = wb["ELC_TVA_isolee_EUR2025_MWh"]
    it = main.iter_rows(min_row=4, values_only=True)
    cols = list(next(it))
    df = pd.DataFrame([r for r in it if r[0] == scenario], columns=cols)
    w = df["Soutirage réseau (GWh)"].astype(float)
    num = ["Énergie au raccordement retenue", "Transport (HTVA)", "Distribution (HTVA)", "Soutien vert, CV (HTVA)",
           "Surcharges fédérales", "Surcharges régionales", "Taxes et surcharges non ventilées", "TVA totale",
           "Shadow price corrigé"]
    base = {}
    for (per, sec), g in df.groupby(["Période", "Secteur"]):
        ww = w.loc[g.index]
        base[(int(per), sec)] = {c: float((g[c].astype(float) * ww).sum() / ww.sum()) for c in num}
    return dict(comp=comp, shares=shares, vat_rate=float(vat_rate), volumes=volumes, baseline=base)


# --------------------------------------------------------------------------- PyPSA run
def read_run(run: Path) -> dict:
    e = pd.read_csv(run / "csvs" / "electricity_energy_prices.csv")
    price = e[(e.kind == "price") & (e.basis == "zonal_hv")]
    p = price.pivot_table(index="profile", columns="year", values="value_eur2025")
    v = price.pivot_table(index="profile", columns="year", values="TWh")
    rent = e[(e.kind == "removed") & (e.basis == "distribution capacity rent")].pivot_table(
        index="profile", columns="year", values="value_eur2025")
    missing = set(LV_PROFILES) - set(rent.index)
    if missing:
        raise ValueError(f"no distribution rent for {sorted(missing)}: re-run export_energy_prices.py")
    times_std = e[(e.kind == "times") & (e.basis == "ELCLOW price seen by end use")
                  & (e.profile == "households_services")].set_index("year").value_eur2025

    nc = pd.read_csv(run / "csvs" / "network_costs_calibrated.csv")
    d = nc[nc.network == "electricity_distribution"]

    def layer(lay, item=None, view=None):
        m = d.layer == lay
        if item:
            m &= d["item"].str.startswith(item)
        if view:
            m &= d.view == view
        return d[m].groupby("year").value.sum().reindex(list(HORIZONS)).fillna(0.0)

    L3 = layer("L3", view="regulated")
    layers = dict(
        capacity=layer("L1", view="regulated") + layer("L2", "reinforcement") + OPEX_ASSET_SHARE * L3,
        customer=(1 - OPEX_ASSET_SHARE) * L3 + layer("L4", "smart meters"),
        energy=layer("L4", "losses") + layer("L4", "public service") + layer("L4", "road-use")
        + layer("L4", "other regulated"),
        pv_hosting=layer("L2", "rooftop PV hosting"),
    )
    cfg = yaml.safe_load((run / "configs" / "config.base_s_adm___2050.yaml").read_text())
    eta = cfg["sector"]["transmission_efficiency"]["electricity distribution grid"]["efficiency_static"]
    return dict(p=p, v=v, rent=rent, layers=layers, lv_delivered=v.loc["lv_net_purchases"] * eta,
                times_std=times_std)


# --------------------------------------------------------------------------- distribution
def distribution(run: dict, wbk: dict) -> tuple[pd.DataFrame, pd.Series, pd.Series, pd.DataFrame]:
    """O, €2025/MWh excl. VAT, per class (RSD standard client, COM, IND) and add-on, method a/b/c."""
    lay, v, rent = run["layers"], run["v"], run["rent"]
    R = lay["capacity"] + lay["customer"] + lay["energy"]
    u = R / run["lv_delivered"]
    o0 = wbk["comp"]["Distribution (HTVA)"].map(_f)                        # CWaPE 2024 by class
    sh = wbk["shares"]
    dist_share = {s: 1.0 - _f(sh.at[s, "Part ELCHIGG"]) for s in SECTORS}  # share of the class on the DSO grid
    vol = {(y, s): wbk["volumes"][(y, s, "withdrawal")] * dist_share[s] for y in HORIZONS for s in SECTORS}

    rent_mwh = rent.loc[list(LV_PROFILES)] * v.loc[list(LV_PROFILES)]      # rent-weighted energy
    peak = rent_mwh / rent_mwh.sum()
    energy = v.loc[list(LV_PROFILES)] / v.loc[list(LV_PROFILES)].sum()
    conn = pd.Series({y: CONNECTIONS_2024 * (1 + CONNECTIONS_GROWTH) ** (y - 2024) for y in HORIZONS})

    def cap_en(prof, y):  # €/MWh of the profile's own capacity and energy-related costs
        return (lay["capacity"][y] * peak.at[prof, y] + lay["energy"][y] * energy.at[prof, y]) / v.at[prof, y]

    raw = {}
    for y in HORIZONS:
        raw[("RSD", y)] = cap_en("households_services", y) + lay["customer"][y] * 1e6 / conn[y] / STANDARD_CLIENT_MWH
        raw[("COM", y)] = cap_en("households_services", y) + (
            lay["customer"][y] * (1 - RESIDENTIAL_CONNECTION_SHARE) / vol[(y, "COM")])
        raw[("IND", y)] = cap_en("industry_lv", y)
        for e in ADD_ONS:
            raw[(e, y)] = cap_en(e, y)
    # calibration on the 2024 class tariffs (per MWh on the distribution grid)
    k = {s: (o0[s] / dist_share[s]) / raw[(s, 2025)] for s in SECTORS}
    rows = []
    for y in HORIZONS:
        for s in SECTORS:
            o_dist = {"a": o0[s] / dist_share[s] * u[y] / u[2025],
                      "b": o0[s] / dist_share[s] * (R[y] / R[2025]) / (vol[(y, s)] / vol[(2025, s)]),
                      "c": k[s] * raw[(s, y)]}
            for m, val in o_dist.items():
                rows.append(dict(year=y, target=s, method=m, O=val * dist_share[s]))
        for e in ADD_ONS:  # add-ons of a residential client
            rows.append(dict(year=y, target=e, method="a", O=o0["RSD"] * u[y] / u[2025]))
            rows.append(dict(year=y, target=e, method="b", O=o0["RSD"] * (R[y] / R[2025]) / (vol[(y, "RSD")] / vol[(2025, "RSD")])))
            rows.append(dict(year=y, target=e, method="c", O=k["RSD"] * raw[(e, y)]))
    out = pd.DataFrame(rows)
    log.info("cost-causation calibration factors (2024 tariff / model, per DSO-grid MWh): %s",
             {s: round(x, 3) for s, x in k.items()})
    return out, R, u, peak


# --------------------------------------------------------------------------- bills
def bills(run: dict, wbk: dict, dist: pd.DataFrame) -> pd.DataFrame:
    comp = wbk["comp"]
    rows = []
    users = {  # user type -> (class whose tariffs it pays, energy profile, distribution target)
        "residential standard client": ("RSD", "households_services", "RSD"),
        "tertiary client": ("COM", "households_services", "COM"),
        "industry (70 % HV, 30 % MV)": ("IND", "flat", "IND"),
        "add-on: heat pump (residential)": ("RSD", "heat_pumps", "heat_pumps"),
        "add-on: resistive heating (residential)": ("RSD", "resistive_heating", "resistive_heating"),
        "add-on: EV charging (residential)": ("RSD", "ev", "ev"),
    }
    for y in HORIZONS:
        for user, (cls, prof, target) in users.items():
            c = comp.loc[cls].drop(labels=["Commodité"], errors="ignore").map(_f)
            vat = wbk["vat_rate"] if c["Taux de TVA sur l'énergie du secteur"] > 0 else 0.0
            vat_kept = c["TVA livraison incluse"] - c["dont TVA distribution"]
            M = float(run["p"].at[prof, y])
            for m in ("a", "b", "c"):
                O = float(dist[(dist.year == y) & (dist.target == target) & (dist.method == m)].O.iloc[0])
                parts = {"energy (PyPSA)": M, "distribution (PyPSA)": O,
                         "transport": c["Transport (HTVA)"], "green certificates": c["Soutien vert, CV (HTVA)"],
                         "federal surcharges": c["Surcharges fédérales"], "regional surcharges": c["Surcharges régionales"],
                         "other taxes": c["Taxes et surcharges non ventilées"], "VAT": vat * (M + O) + vat_kept}
                parts["total"] = sum(parts.values())
                for k_, val in parts.items():
                    rows.append(dict(year=y, user=user, method=m, component=k_, value=val))
    # TIMES's own figures for comparison, every TIMES period: the sector average of the
    # workbook and the standard client (TIMES's ELCLOW price on the non-heating profile)
    for y in PERIODS:
        for s in SECTORS:
            b = wbk["baseline"][(y, s)]
            rows.append(dict(year=y, user=f"TIMES workbook, {s} sector average", method="times",
                             component="total", value=b["Shadow price corrigé"]))
            rows.append(dict(year=y, user=f"TIMES workbook, {s} sector average", method="times",
                             component="energy (TIMES, incl. losses)", value=b["Énergie au raccordement retenue"]))
        m_t = float(run["times_std"].get(y, np.nan))
        rows.append(dict(year=y, user="TIMES, residential standard client", method="times",
                         component="energy (TIMES, incl. losses)", value=m_t))
        rows.append(dict(year=y, user="TIMES, residential standard client", method="times", component="total",
                         value=(1 + wbk["vat_rate"]) * m_t + _f(comp.at["RSD", "Delivery cost total du run (TVAC)"])))
    return pd.DataFrame(rows)


def interpolate(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Linear interpolation of 2035 and 2045 between the solved horizons, flagged."""
    out = []
    for k, g in df.groupby(keys):
        raw = g.set_index("year").value.reindex(PERIODS)
        s = raw.interpolate(method="index", limit_area="inside")
        for y, val in s.items():
            out.append(dict(zip(keys, k if isinstance(k, tuple) else (k,)), year=y, value=val,
                            interpolated=bool(pd.isna(raw[y]) and not pd.isna(val))))
    return pd.DataFrame(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--workbook", type=Path, required=True, help="ICEDD's decomposition workbook (.xlsx)")
    ap.add_argument("--times-scenario", required=True, help="TIMES scenario name in the workbook, e.g. scen_central_v1_3gw_261019")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    wbk = read_workbook(args.workbook, args.times_scenario)
    run = read_run(args.run)
    dist, R, u, peak = distribution(run, wbk)
    b = bills(run, wbk, dist)

    # workbook-keyed inputs for the orange columns: standard consumption of each sector
    inputs = []
    for y in HORIZONS:
        for s in SECTORS:
            prof = "flat" if s == "IND" else CLASS_PROFILE[s]
            inputs.append(dict(target=s, item="M energy", year=y, value=float(run["p"].at[prof, y])))
            for m in ("a", "b", "c"):
                inputs.append(dict(target=s, item=f"O distribution ({m})", year=y,
                                   value=float(dist[(dist.year == y) & (dist.target == s) & (dist.method == m)].O.iloc[0])))
    inputs = interpolate(pd.DataFrame(inputs), ["target", "item"])
    inputs.insert(0, "key", inputs.year.astype(str) + "|" + args.times_scenario + "|" + inputs.target)
    out = args.run / "csvs"
    inputs.to_csv(out / "bill_inputs.csv", index=False)
    comp = interpolate(b, ["user", "method", "component"])
    comp.to_csv(out / "bill_components.csv", index=False)

    pd.set_option("display.width", 220, "display.max_rows", 200)
    print("\nDistribution revenue requirement (M€2025/a) and system average (€/MWh delivered):")
    print(pd.DataFrame({"R": R, "€/MWh": u}).round(1).T.to_string())
    print("\nShare of the distribution capacity rent (peak responsibility):")
    print(peak.round(3).to_string())
    tot = comp[comp.component == "total"].pivot_table(index=["user", "method"], columns="year", values="value")
    print("\nBills, €2025/MWh (residential incl. VAT), 2035 and 2045 interpolated:")
    print(tot.round(1).to_string())
    print(f"\nwrote {out / 'bill_inputs.csv'} and {out / 'bill_components.csv'}")


if __name__ == "__main__":
    main()
