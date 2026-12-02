#!/usr/bin/env python3
# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Data for the bill dashboard: each model's electricity price, component by component.

Two users, both the average over all Walloon consumers:

* **all uses**: households and services, industry, agriculture, heat pumps, resistive
  heating and EV charging;
* **without EV and heating**: the same without heat pumps, resistive heating and EV charging.

Three sections, every value in €2025 per MWh of the user's consumption:

1. **TIMES**: its HV price (ELCHIG) on each user's timeslice profile, split into the ETS
   cost of the gas plant setting it and the rest (``timeslice_co2``); its grid losses up to
   the connection point; ICEDD's CWaPE 2024 tariffs, surcharges and VAT, weighted by the
   user's tariff classes.
2. **PyPSA**: its Belgian zonal HV price split into the CO₂ caps' parts
   (``price_co2_decomposition.py``), its distribution cost (``export_bill_inputs.py``), the
   other tariffs and taxes as in section 1.
3. **Proposal**: PyPSA's hourly price without its CO₂ parts plus TIMES's CO₂ cost, the
   observed 2025 price, PyPSA's distribution, the rest as in section 1, losses counted once.

Tariff classes: TIMES's end uses carry their sector (RSDELC/COMELC consumers, INDELC00,
AGRELC00, TRAELC00); agriculture and TRAELC00 (public charging, trucks, rail) pay the
services tariffs, an assumption. PyPSA's profiles take TIMES's split of the same end use.

Writes ``<run>/csvs/bill_dashboard_stack.csv``, ``bill_dashboard_mix.csv`` and
``bill_dashboard_checks.csv``, and the dashboard itself, ``<run>/html/bills/bill_dashboard.html``:
the page in ``bill_dashboard_page.html`` with those three tables embedded, one file that any
browser opens (d3 comes from a CDN). The page reads its tables through a small ``dash``
interface (``dash.data``, ``dash.onData``, ``dash.colors``) that the file defines.

Usage::

    python scripts/walloon_scripts/bill_dashboard_data.py RUN --workbook WORKBOOK.xlsx --times-scenario SCENARIO --vd TIMES.vd

after ``export_energy_prices.py``, ``export_bill_inputs.py`` and ``price_co2_decomposition.py``.
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.walloon_scripts.export_bill_inputs import (  # noqa: E402
    ADD_ONS,
    HORIZONS,
    PERIODS,
    _f,
    distribution,
    read_run,
    read_workbook,
)
from scripts.walloon_scripts.export_energy_prices import (  # noqa: E402
    G_CUREX_2025_TO_2021,
    _process_agg,
    times_end_use,
)
from scripts.walloon_scripts.price_co2_decomposition import (  # noqa: E402
    read_vd,
    times_ets_value,
    timeslice_co2,
)

PAGE = Path(__file__).with_name("bill_dashboard_page.html")
D3 = "https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js"
# Belgian day-ahead average 2025, €/MWh (Electricity Maps, grid in review 2025; docs/electricity-energy-price.md D9)
OBSERVED_DAY_AHEAD_2025 = 82.6
CATEGORIES = {"all": "All uses", "std": "Without EV and heating"}
STANDARD_USES = ("households_services", "industry", "agriculture")
SECTOR_OF = {"RSDELC": "RSD", "COMELC": "COM"}
FUEL_TECH = {"RSD": "RSDELC00", "COM": "COMELC00", "IND": "INDELC00", "AGR": "AGRELC00", "TRA": "TRAELC00"}
TARIFF_CLASS = {"RSD": "RSD", "COM": "COM", "IND": "IND", "AGR": "COM", "TRA": "COM"}  # AGR, TRA: assumption
CLASSES = ("RSD", "COM", "IND")
ELECTRICITY = ("ELCHIG", "ELCHIGG", "ELCMED", "ELCLOW")
# PyPSA profile groups and their TIMES counterpart (end use); industry and agriculture map whole
PYPSA_GROUPS = {"households_services": "households_services", "industry_hv": "industry", "industry_lv": "industry",
                "agriculture": "agriculture", "heat_pumps": "heat_pumps", "resistive_heating": "resistive_heating",
                "ev": "ev"}
PYPSA_PROFILE = {"all": "final", "std": "bills"}
# component -> (label, chart group); the order is the stacking order
COMPONENTS = {
    "energy_observed": ("Energy, observed 2025 price", "energy"),
    "energy_non_co2": ("Energy without CO₂", "energy"),
    "co2_times": ("CO₂ cost, from TIMES", "co2_main"),
    "co2_eu": ("CO₂: EU cap", "co2_main"),
    "co2_national": ("CO₂: national caps", "co2_national"),
    "co2_storage": ("CO₂: storage limit", "co2_storage"),
    "energy_total": ("Energy at HV, all parts", "subtotal"),
    "losses": ("Grid losses to the connection point", "losses"),
    "transport": ("Transmission", "transport"),
    "distribution": ("Distribution", "distribution"),
    "green_certificates": ("Green certificates", "levies"),
    "federal": ("Federal surcharges", "levies"),
    "regional": ("Regional surcharges", "levies"),
    "other_taxes": ("Other taxes", "levies"),
    "supplier": ("Supplier margin, balancing, CRM levy", "supplier"),
    "vat": ("VAT", "vat"),
    "total": ("Total", "total"),
    "import_cap": ("Import-cap dual, taken out", "info"),
}
TARIFFS = {"transport": "Transport (HTVA)", "distribution": "Distribution (HTVA)",
           "green_certificates": "Soutien vert, CV (HTVA)", "federal": "Surcharges fédérales",
           "regional": "Surcharges régionales", "other_taxes": "Taxes et surcharges non ventilées"}

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------- TIMES
def times_groups(vd: Path, fx: float, periods=PERIODS) -> tuple[pd.DataFrame, dict]:
    """Per period and (sector, end use): TWh, ELCHIG price on its timeslice profile, its CO₂ part
    (ETS cost plus captured-CO₂ storage, ``co2``; the latter also alone, ``co2_capture``), and the
    price at the connection point, €2025/MWh; and TIMES's ETS price, €2025/t.
    """
    agg = _process_agg(vd)

    def key(c, pr):
        if c in SECTOR_OF:
            eu = times_end_use(pr, agg.get(pr, ""))
            return (SECTOR_OF[c], eu) if eu else None
        if pr == "INDELC00":
            return ("IND", "industry")
        if pr == "AGRELC00":
            return ("AGR", "agriculture")
        if pr == "TRAELC00":
            return ("TRA", "ev_road")  # trucks, LCVs, other road charging, and 0.5 TWh of rail
        return None

    d = read_vd(vd, periods, key)
    rows, ets = [], {}
    for pe in sorted({str(p) for p in periods}):
        comp = timeslice_co2(d, pe)
        ets[int(pe)] = times_ets_value(d, pe) * 1000 / fx

        # price at the connection point: the fuel tech's electricity inputs, in their yearly mix, at
        # each timeslice's marginals (a fuel tech can be idle in a slice its end uses still draw
        # on, e.g. home EV charging covered by rooftop PV)
        mixes = {}
        for ft in set(FUEL_TECH.values()):
            vin = {c: sum(v for (f_, c_, p_, _), v in d["ft"].items() if f_ == ft and c_ == c and p_ == pe)
                   for c in ELECTRICITY}
            tot = sum(vin.values())
            mixes[ft] = {c: x / tot for c, x in vin.items() if x} if tot else {"ELCLOW": 1.0}

        def k_ts(ft, ts):
            prices = [(sh, d["marg"].get((c, pe, ts))) for c, sh in mixes[ft].items()]
            return sum(sh * pr for sh, pr in prices) if all(pr is not None for _, pr in prices) else np.nan

        for g in sorted({k for (k, p_, _) in d["w"] if p_ == pe}):
            W = num_p = num_c = num_cc = num_k = W_k = 0.0
            for ts, (P, co2, _, capt) in comp.items():
                w = d["w"].get((g, pe, ts), 0.0)
                if not w:
                    continue
                W, num_p, num_c, num_cc = W + w, num_p + w * P, num_c + w * (co2 + capt), num_cc + w * capt
                k = k_ts(FUEL_TECH[g[0]], ts)
                if not np.isnan(k):
                    num_k, W_k = num_k + w * k, W_k + w
            if not W:
                continue
            rows.append(dict(year=int(pe), sector=g[0], end_use=g[1], twh=W / 3.6, p_hv=num_p / W * 3.6 / fx,
                             co2=num_c / W * 3.6 / fx, co2_capture=num_cc / W * 3.6 / fx,
                             k=num_k / W_k * 3.6 / fx if W_k else np.nan))
    return pd.DataFrame(rows), ets


def _wavg(df: pd.DataFrame, cols, w="twh") -> pd.Series:
    """Volume-weighted means; a missing value drops its row's weight from that mean only."""
    return pd.Series({c: float((df[c] * df[w]).sum() / df.loc[df[c].notna(), w].sum()) for c in cols})


def times_categories(tg: pd.DataFrame) -> pd.DataFrame:
    """TIMES per user, period and tariff class: TWh and the volume-weighted prices."""
    tg = tg.assign(cls=tg.sector.map(TARIFF_CLASS))
    rows = []
    for cat in CATEGORIES:
        sel = tg if cat == "all" else tg[tg.end_use.isin(STANDARD_USES)]
        for (y, cls), g in sel.groupby(["year", "cls"]):
            rows.append(dict(category=cat, year=y, cls=cls, twh=g.twh.sum(),
                             **_wavg(g, ["p_hv", "co2", "co2_capture", "k"])))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------- tariffs
def tariffs(wbk: dict) -> pd.DataFrame:
    """CWaPE 2024 delivery components by class (ICEDD's table B), €2025/MWh, and VAT rules."""
    comp = wbk["comp"]
    rows = {}
    for cls in CLASSES:
        c = comp.loc[cls]
        r = {k: _f(c[col]) for k, col in TARIFFS.items()}
        r["vat_rate"] = wbk["vat_rate"] if _f(c["Taux de TVA sur l'énergie du secteur"]) > 0 else 0.0
        r["vat_delivery"] = _f(c["TVA livraison incluse"])               # VAT on the delivery components
        r["vat_distribution"] = _f(c["dont TVA distribution"])
        rows[cls] = r
    return pd.DataFrame(rows).T


def levies(shares: pd.Series, tar: pd.DataFrame, keys=TARIFFS) -> dict:
    """Class-weighted tariff components (shares by class, summing to 1)."""
    return {k: float(sum(shares.get(c, 0.0) * tar.at[c, k] for c in CLASSES)) for k in keys}


def vat(shares: pd.Series, tar: pd.DataFrame, energy_rsd: float, dist_rsd: float | None) -> float:
    """VAT per MWh of the user: the residential share pays the rate on energy, and either the
    workbook's VAT on the CWaPE components (``dist_rsd`` None) or the rate on its own
    distribution plus the workbook's VAT on the other components.
    """
    s, t = shares.get("RSD", 0.0), tar.loc["RSD"]
    if dist_rsd is None:
        return s * (t.vat_rate * energy_rsd + t.vat_delivery)
    return s * (t.vat_rate * (energy_rsd + dist_rsd) + t.vat_delivery - t.vat_distribution)


# --------------------------------------------------------------------------- PyPSA
def pypsa_class_split(tg: pd.DataFrame) -> pd.DataFrame:
    """Share of each PyPSA profile group in each tariff class, per period, from TIMES's end uses."""
    tg = tg.assign(cls=tg.sector.map(TARIFF_CLASS))
    rows = []
    for y, g in tg.groupby("year"):
        for grp, eu in PYPSA_GROUPS.items():
            if eu == "ev":
                sel = g[g.end_use.isin(["ev_home_work", "ev_road"])]
            else:
                sel = g[g.end_use == eu]
            v = sel.groupby("cls").twh.sum()
            for cls in CLASSES:
                rows.append(dict(year=y, group=grp, cls=cls, share=float(v.get(cls, 0.0) / v.sum()) if v.sum() else 0.0))
    return pd.DataFrame(rows)


def _interp(df: pd.DataFrame, keys: list[str], cols: list[str]) -> pd.DataFrame:
    """Values at every TIMES period, 2035 and 2045 interpolated between the solved horizons."""
    out = []
    for k, g in df.groupby(keys):
        w = g.set_index("year")[cols].reindex(PERIODS).interpolate(method="index", limit_area="inside")
        w["interpolated"] = [y not in HORIZONS for y in PERIODS]
        for col, val in zip(keys, k if isinstance(k, tuple) else (k,)):
            w[col] = val
        out.append(w.reset_index().rename(columns={"index": "year"}))
    return pd.concat(out, ignore_index=True)


# --------------------------------------------------------------------------- build
def build(run_dir: Path, wbk: dict, vd: Path) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    fx = G_CUREX_2025_TO_2021
    tar = tariffs(wbk)
    tg, ets = times_groups(vd, fx)
    tc = times_categories(tg)
    split = pypsa_class_split(tg)
    run = read_run(run_dir)
    dist, R, _, _ = distribution(run, wbk)
    co2 = pd.read_csv(run_dir / "csvs" / "price_co2_components.csv")
    e = pd.read_csv(run_dir / "csvs" / "electricity_energy_prices.csv")
    cap = e[(e.kind == "removed") & (e.basis == "import-cap dual (BEWAL)")].set_index("year").value_eur2025
    p, v = run["p"], run["v"]

    stack, mix, checks = [], [], []
    times_co2 = {}  # (user, period) -> TIMES's CO₂ cost behind its price, for the proposal

    def put(section, cat, y, comp, value, status, note="", **extra):
        label, group = COMPONENTS[comp]
        stack.append(dict(id=f"{section}|{cat}|{y}|{comp}", section=section, category=cat, year=int(y), component=comp,
                          label=label, group=group, value=value, status=status, note=note, **extra))

    # ---- 1. TIMES
    for (cat, y), g in tc.groupby(["category", "year"]):
        V = g.twh.sum()
        sh = g.set_index("cls").twh / V
        tot = _wavg(g, ["p_hv", "co2", "co2_capture", "k"])
        times_co2[(cat, int(y))] = tot.co2
        k_rsd = float(g.set_index("cls").k.get("RSD", np.nan))
        for cls in CLASSES:
            mix.append(dict(id=f"TIMES|{cat}|{y}|{cls}", model="TIMES", category=cat, year=int(y), tariff_class=cls,
                            twh=float(g.set_index("cls").twh.get(cls, 0.0)), share=float(sh.get(cls, 0.0))))
        ident = y != 2025
        co2_note = ("ETS cost of the gas plant setting the price, plus the storage of the CO₂ it captures "
                    f"({tot.co2_capture:.1f} €/MWh); 0 where no gas plant matches, so a lower bound"
                    if ident else "not identified: no 2025 timeslice price matches a gas plant's cost")
        put("TIMES", cat, y, "energy_non_co2", tot.p_hv - tot.co2, "estimated",
            "HV price (ELCHIG) on the user's timeslice profile, minus the CO₂ part")
        put("TIMES", cat, y, "co2_times", tot.co2, "estimated", co2_note)
        put("TIMES", cat, y, "energy_total", tot.p_hv, "model", "ELCHIG marginal on the user's timeslice profile")
        put("TIMES", cat, y, "losses", tot.k - tot.p_hv, "model",
            "price difference from HV to the connection point in TIMES (losses; less where rooftop PV flows "
            "upward); the CWaPE distribution tariff pays for losses too")
        lv = levies(sh, tar)
        for k_, val in lv.items():
            put("TIMES", cat, y, k_, val, "assumption", "CWaPE 2024 tariff by class, held constant (ICEDD workbook)")
        put("TIMES", cat, y, "vat", vat(sh, tar, k_rsd, None), "derived",
            "6 % on the residential share's energy, plus the workbook's VAT on its delivery components")
        total = tot.k + sum(lv.values()) + vat(sh, tar, k_rsd, None)
        put("TIMES", cat, y, "total", total, "derived", "", twh=V, bn_eur=V * total / 1e3)

    # TIMES check: each sector rebuilt with all its end uses, against ICEDD's sector average
    for (y, sec), g in tg[tg.sector.isin(CLASSES)].groupby(["year", "sector"]):
        kk = float(_wavg(g, ["k"]).k)
        one = pd.Series({sec: 1.0})
        rebuilt = kk + sum(levies(one, tar).values()) + vat(one, tar, kk, None)
        ref = wbk["baseline"][(int(y), sec)]["Shadow price corrigé"]
        checks.append(dict(id=f"times_vs_workbook|{sec}|{y}", kind="TIMES rebuilt against ICEDD's workbook",
                           item=sec, year=int(y), value=rebuilt, reference=ref,
                           note="same CWaPE tariffs; the gap is the energy: the workbook weights it by grid "
                                "withdrawals, this page by consumption, which includes rooftop self-consumption "
                                "(TIMES charges home EVs from rooftop PV)"))

    # ---- 2. PyPSA, solved horizons first
    rows = []
    for cat, prof in PYPSA_PROFILE.items():
        cc = co2[co2.profile == prof].set_index("year")
        groups = [g for g, eu in PYPSA_GROUPS.items() if cat == "all" or eu in STANDARD_USES]
        for y in HORIZONS:
            sp = split[split.year == y].pivot(index="group", columns="cls", values="share")
            vol = {g: float(v.at[g, y]) for g in groups}
            V = sum(vol.values())
            v_cls = {c: sum(vol[g] * sp.at[g, c] for g in groups) for c in CLASSES}
            sh = pd.Series({c: v_cls[c] / V for c in CLASSES})
            price = {g: float(p.at["flat" if g.startswith("industry") or g == "agriculture" else g, y]) for g in groups}
            m_rsd = sum(vol[g] * sp.at[g, "RSD"] * price[g] for g in groups) / v_cls["RSD"]
            # distribution: the add-ons pay their cost-causation share (method c); the
            # standard uses pay the rest; for all uses together no allocation is needed
            o = {(t, m): float(dist[(dist.year == y) & (dist.target == t) & (dist.method == m)].O.iloc[0])
                 for t in ("RSD",) + ADD_ONS for m in "abc"}
            v_add = {"heat_pumps": float(v.at["heat_pumps", y]), "resistive_heating": float(v.at["resistive_heating", y]),
                     "ev": float(v.at["ev", y])}
            V_std = sum(float(v.at[g, y]) for g, eu in PYPSA_GROUPS.items() if eu in STANDARD_USES)
            V_all = V_std + sum(v_add.values())
            o_std = (R[y] - sum(v_add[a] * o[(a, "c")] for a in ADD_ONS)) / V_std
            O = R[y] / V_all if cat == "all" else o_std
            # residential part's distribution, for its VAT: standard uses at the RSD rate, add-ons at theirs
            rsd_parts = {g: vol[g] * sp.at[g, "RSD"] for g in groups}
            o_rsd = sum(w * (o[("RSD", "c")] if g == "households_services" else o.get((g, "c"), o[("RSD", "c")]))
                        for g, w in rsd_parts.items()) / v_cls["RSD"]
            r = cc.loc[y]
            rows.append(dict(category=cat, year=y, twh=V, zonal=r.zonal_price, eu=r.eu_cap, national=r.national_caps,
                             storage=r.sequestration + r.capture_cap, t_per_mwh=r.marginal_t_per_mwh,
                             validated=r.validated_energy_share, simple=r.co2_total_share_extrapolated,
                             distribution=O, add_on_dist=sum(v_add[a] * o[(a, "c")] for a in ADD_ONS) / sum(v_add.values()),
                             o_rsd=o_rsd,
                             m_rsd=m_rsd, flat=float(p.at["flat", y]), import_cap=float(cap.get(y, 0.0)),
                             **{f"share_{c}": sh[c] for c in CLASSES}, **{f"twh_{c}": v_cls[c] for c in CLASSES}))
    py = _interp(pd.DataFrame(rows), ["category"], [c for c in rows[0] if c not in ("category", "year")])

    for _, r in py.iterrows():
        cat, y, interp = r.category, int(r.year), bool(r.interpolated)
        sh = pd.Series({c: r[f"share_{c}"] for c in CLASSES})
        st = (lambda s: "interpolated" if interp else s)  # noqa: E731
        for c in CLASSES:
            mix.append(dict(id=f"PyPSA|{cat}|{y}|{c}", model="PyPSA", category=cat, year=y, tariff_class=c,
                            twh=r[f"twh_{c}"], share=r[f"share_{c}"]))
        cov = ("interpolated between the solved years" if interp else
               f"CO₂ split rebuilt directly in {r.validated:.0%} of the energy, the rest by price decile")
        non_co2 = r.zonal - r.eu - r.national - r.storage
        put("PyPSA", cat, y, "energy_non_co2", non_co2, st("estimated"), "Belgian zonal HV price minus its CO₂ parts")
        put("PyPSA", cat, y, "co2_eu", r.eu, st("estimated"), cov)
        put("PyPSA", cat, y, "co2_national", r.national, st("estimated"), cov)
        put("PyPSA", cat, y, "energy_total", r.zonal, st("model"),
            "Belgian zonal HV price on the user's hourly profile, import-cap dual out")
        put("PyPSA", cat, y, "co2_storage", r.storage, st("estimated"),
            cov + ("; 15–28 €/MWh on the flat profile, depending on two price deciles with no rebuilt hours"
                   if y == 2050 else ""))
        lv = levies(sh, tar, [k for k in TARIFFS if k != "distribution"])
        for k_, val in lv.items():
            put("PyPSA", cat, y, k_, val, st("assumption"), "CWaPE 2024 tariff by class, held constant (ICEDD workbook)")
        put("PyPSA", cat, y, "distribution", r.distribution, st("model" if cat == "all" else "estimated"),
            "PyPSA's distribution cost over all consumption, no allocation needed" if cat == "all" else
            "PyPSA's distribution cost minus what heat pumps, resistive heating and EV charging cause "
            f"(cost causation, method c: {r.add_on_dist:.0f} €/MWh on their consumption)")
        tax = vat(sh, tar, r.m_rsd, r.o_rsd)
        put("PyPSA", cat, y, "vat", tax, st("derived"), "6 % on the residential share's energy and distribution, "
            "plus the workbook's VAT on its other delivery components")
        put("PyPSA", cat, y, "import_cap", r.import_cap, st("model"), "BEWAL import-cap dual: not a cost, kept out")
        total = r.zonal + sum(lv.values()) + r.distribution + tax
        put("PyPSA", cat, y, "total", total, st("derived"), "", twh=r.twh, bn_eur=r.twh * total / 1e3)

        # ---- 3. Proposal
        if y == 2025:
            energy = OBSERVED_DAY_AHEAD_2025 * r.zonal / r.flat
            put("Proposal", cat, y, "energy_observed", energy, "observed",
                "Belgian day-ahead average 2025 (Electricity Maps), times PyPSA's profile factor for this user")
            put("Proposal", cat, y, "energy_total", energy, "observed", "as above")
        else:
            # PyPSA has no 2035 or 2045 run: there the whole proposal is interpolated between the
            # solved years, CO₂ included, rather than mixed with TIMES's own CO₂ of that year
            co2_t = (float(np.interp(y, HORIZONS, [times_co2[(cat, h)] for h in HORIZONS])) if interp
                     else times_co2[(cat, y)])
            energy = non_co2 + co2_t
            put("Proposal", cat, y, "energy_non_co2", non_co2, st("estimated"),
                "PyPSA's price without any of its CO₂ parts (EU cap, national caps, CO₂ storage limit)")
            put("Proposal", cat, y, "co2_times", co2_t, st("estimated"),
                "interpolated between the solved years" if interp else
                "TIMES's CO₂ cost for this user, as in section 1")
            put("Proposal", cat, y, "energy_total", energy, st("estimated"), "sum of the two parts above")
        for k_, val in lv.items():
            put("Proposal", cat, y, k_, val, "assumption", "CWaPE 2024 tariff by class, held constant")
        put("Proposal", cat, y, "distribution", r.distribution, st("model" if cat == "all" else "estimated"),
            "PyPSA, as in section 2; it pays for the losses, so none on the energy")
        put("Proposal", cat, y, "supplier", np.nan, "gap", "in neither model: to take from CWaPE's price observatory")
        tax = vat(sh, tar, r.m_rsd * energy / r.zonal, r.o_rsd)
        put("Proposal", cat, y, "vat", tax, "derived", "recomputed on the proposal's energy and distribution")
        total = energy + sum(lv.values()) + r.distribution + tax
        put("Proposal", cat, y, "total", total, "derived", "without the supplier margin", twh=r.twh,
            bn_eur=r.twh * total / 1e3)
        if not interp:
            checks.append(dict(id=f"co2_coverage|{cat}|{y}", kind="PyPSA CO₂ split: energy rebuilt directly",
                               item=cat, year=y, value=r.validated, reference=np.nan,
                               note="share of the user's energy in hours whose three Belgian prices the "
                                    "decomposition rebuilds within 1 €/MWh"))
            checks.append(dict(id=f"co2_simple|{cat}|{y}", kind="PyPSA CO₂ total: price-decile fill vs plain scaling",
                               item=cat, year=y, value=r.eu + r.national + r.storage, reference=r.simple,
                               note="reference: the rebuilt hours' CO₂ share scaled to the year"))
    for y, val in ets.items():
        checks.append(dict(id=f"times_ets|{y}", kind="TIMES ETS price, €2025/t", item="ETS", year=y, value=val,
                           reference=np.nan, note="ETSCO2N marginal; 2050 net of the net-zero bound's dual"))
    return pd.DataFrame(stack), pd.DataFrame(mix), pd.DataFrame(checks)

# --------------------------------------------------------------------------- page
# What the page expects from its host: theme tokens (light and dark), eight series colours,
# and ``dash.data``/``dash.onData`` over the embedded tables.
_TOKENS = """
:root { color-scheme: light;
  --font-anthropic-sans: system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-anthropic-serif: Georgia, "Times New Roman", serif;
  --color-fg: #1d2129; --color-fg-muted: #5d6573; --color-bg: #ffffff; --color-panel: #f6f7f9;
  --color-border-line: #e2e5ea; --color-ok: #1a7f37; --color-warn: #9a6700; --color-bad: #c9372c;
  --c1: #3266a8; --c2: #b8473b; --c3: #e08b3a; --c4: #8a63b5; --c5: #5f8f2a; --c6: #2f9696; --c7: #d1a128; --c8: #8b93a1;
  --cds-chart-muted: #c3c8d1; --cds-chart-grid: #eceef2; --cds-chart-axis: #b7bcc6; --cds-chart-reference: #8b93a1;
  --cds-surface-popover: #ffffff; --cds-border: #d9dde3; --cds-shadow-popover: 0 4px 16px rgba(20, 24, 31, .12);
  --cds-text-secondary: #5d6573;
  --cds-font-size-caption: 12px; --cds-font-size-body: 14px; --cds-font-size-heading: 17px; --cds-font-size-title: 28px;
  --cds-font-weight-medium: 600; --cds-radius: 8px; --cds-dur-slow: .3s;
  --cds-gap-xs: 4px; --cds-gap-sm: 8px; --cds-gap-md: 16px; --cds-gap-lg: 24px; --cds-gap-xl: 36px;
  --cds-pad-xs: 4px; --cds-pad-sm: 8px; --cds-pad-md: 12px; --cds-pad-lg: 18px; --cds-pad-xl: 28px; }
@media (prefers-color-scheme: dark) { :root { color-scheme: dark;
  --color-fg: #e6e8ec; --color-fg-muted: #a2a9b5; --color-bg: #15181d; --color-panel: #1c2027;
  --color-border-line: #2e343d; --color-ok: #4fc06c; --color-warn: #d6a43a; --color-bad: #f0645a;
  --c1: #6a9be0; --c2: #e07a6d; --c3: #f0a764; --c4: #b195dc; --c5: #93c25a; --c6: #5cc4c4; --c7: #e8c25a; --c8: #a5adbb;
  --cds-chart-muted: #4a515c; --cds-chart-grid: #262b33; --cds-chart-axis: #4a515c; --cds-chart-reference: #a5adbb;
  --cds-surface-popover: #222731; --cds-border: #353c47; --cds-shadow-popover: 0 4px 16px rgba(0, 0, 0, .5);
  --cds-text-secondary: #a2a9b5; } }
body { margin: 0; background: var(--color-bg); color: var(--color-fg); font-family: var(--font-anthropic-sans);
  font-size: var(--cds-font-size-body); }
#dash-root { box-sizing: border-box; max-width: 1200px; margin: 0 auto;
  padding: var(--cds-pad-xl) clamp(16px, 4vw, 48px); }
.dash-skeleton { background: var(--color-panel); border-radius: var(--cds-radius); }
"""
_SHIM = """
window.dash = (() => {
  const data = JSON.parse(document.getElementById('dash-data').textContent);
  const fns = [];
  let timer = null;
  window.addEventListener('resize', () => { clearTimeout(timer); timer = setTimeout(() => fns.forEach((f) => f()), 150); });
  const none = () => {};
  return {
    colors: [1, 2, 3, 4, 5, 6, 7, 8].map((i) => `var(--c${i})`),
    data: (id) => (id in data ? { status: 'ok', data: data[id].rows, columns: data[id].columns, refreshing: false, meta: [] }
      : { status: 'missing', data: [], columns: [], refreshing: false, meta: [] }),
    onData: (fn) => { fns.push(fn); fn(); },
    calc: none, loader: none, refresh: none, setLink: none, setParams: none, resetParams: none, params: () => ({}),
  };
})();
"""

_NO_D3 = """
if (!window.d3) {
  const p = document.createElement('p');
  p.textContent = 'This page draws its charts with d3, loaded from cdn.jsdelivr.net: open it with an internet connection.';
  p.style.cssText = 'color: var(--color-bad); font-weight: 600;';
  document.getElementById('dash-root').prepend(p);
}
"""


def run_label(run_dir: Path, vd: Path) -> str:
    """One line naming the PyPSA run (``run.json`` when there is one) and the TIMES run."""
    meta = run_dir / "run.json"
    m = json.loads(meta.read_text()) if meta.exists() else {}
    name = m.get("upload_id") or run_dir.name
    commit = f", commit {m['git_commit'][:8]}" if m.get("git_commit") else ""
    return f"PyPSA run {name}{commit}; TIMES run {vd.stem}."


def page(label: str) -> str:
    """The dashboard page, without its tables, the run named in its header."""
    return PAGE.read_text(encoding="utf-8").replace("@@RUN_LABEL@@", label)


def standalone_html(body: str, tables: dict[str, pd.DataFrame], title: str) -> str:
    """One self-contained file: the page, its tables as the dashboard would load them (CSV
    cells as text), and a ``dash`` stand-in."""
    data = {k: {"columns": list(df.columns), "rows": df.to_dict("records")} for k, df in tables.items()}
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return (f'<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">\n<title>{title}</title>\n'
            f"<style>{_TOKENS}</style>\n<script src=\"{D3}\"></script>\n"
            f'<script type="application/json" id="dash-data">{payload}</script>\n'
            f"<script>{_SHIM}</script>\n</head>\n<body>\n<div id=\"dash-root\">\n{body}\n</div>\n"
            f"<script>{_NO_D3}</script>\n</body>\n</html>\n")


def write_dashboard(run_dir: Path, vd: Path) -> Path:
    """``<run>/html/bills/bill_dashboard.html`` from the tables already written to ``<run>/csvs``."""
    tables = {k: pd.read_csv(run_dir / "csvs" / f"bill_dashboard_{k}.csv", dtype=str, keep_default_na=False)
              for k in ("stack", "mix", "checks")}
    out = run_dir / "html" / "bills" / "bill_dashboard.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    label = run_label(run_dir, vd)
    out.write_text(standalone_html(page(label), tables, f"Walloon electricity bill stack, {run_dir.name}"),
                   encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--workbook", type=Path, required=True)
    ap.add_argument("--times-scenario", required=True)
    ap.add_argument("--vd", type=Path, required=True)
    ap.add_argument("--no-html", action="store_true", help="write the tables only, not html/bills/bill_dashboard.html")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    wbk = read_workbook(args.workbook, args.times_scenario)
    stack, mix, checks = build(args.run, wbk, args.vd)
    out = args.run / "csvs"
    for name, df in (("stack", stack), ("mix", mix), ("checks", checks)):
        df.to_csv(out / f"bill_dashboard_{name}.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250, "display.max_rows", 300)
    tot = stack[stack.component == "total"].pivot_table(index=["section", "category"], columns="year", values="value")
    print(tot.round(1).to_string())
    print(f"\nwrote {out}/bill_dashboard_{{stack,mix,checks}}.csv")
    if not args.no_html:
        print(f"wrote {write_dashboard(args.run, args.vd)}")


if __name__ == "__main__":
    main()
