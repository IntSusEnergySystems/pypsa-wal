# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Zone-level report of a solved multinodal-Belgium run (``walloon_zones``).

For every solved horizon of a zonal run, and optionally its three-region
reference, writes small CSV files that the regional post-processing does not
produce:

``zone_lines.csv``         every BE corridor: rating, build, loading, hours at limit
``zone_transformers.csv``  EHV/HV transformation per zone: existing, built, loading
``zone_vre.csv``           VRE capacity, generation and curtailment per zone
``zone_hub.csv``           peak and mean hub flow per zone (the load-key share)
``zone_vs_regional.csv``   regional totals of the zonal run against the reference
``zone_summary.csv``       objective, LP-relevant counts, totals per horizon

Usage (light: one network in memory at a time, 2-4 GB)::

    PYTHONPATH=. python scripts/walloon_scripts/zones_report.py \\
        results/walloon/scen_central_zones [--reference results/walloon/scen_central] \\
        [--out results/walloon/scen_central_zones/csvs/zones]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa

logger = logging.getLogger(__name__)

BE = ("BEWAL", "BEVLG", "BEBRU")
VRE = ("onwind", "solar", "solar-hsat", "ror", "offwind-ac", "offwind-dc", "offwind-float")
TRAFO = "EHV-HV transformer"
HUB = "zone hub"
AT_LIMIT = 0.98


def networks(run_dir: Path) -> dict[int, Path]:
    out = {}
    for fn in sorted((run_dir / "networks").glob("base_s_*.nc")):
        year = fn.stem.rsplit("_", 1)[-1]
        if year.isdigit():
            out[int(year)] = fn
    return out


def hours(n) -> pd.Series:
    return n.snapshot_weightings.generators


def line_report(n, year) -> pd.DataFrame:
    loc = n.buses.location
    L = n.lines[(n.lines.bus0.map(loc).isin(BE)) | (n.lines.bus1.map(loc).isin(BE))]
    if L.empty:
        return pd.DataFrame()
    p = n.lines_t.p0[L.index].abs()
    cap = L.s_nom_opt * L.s_max_pu
    load = p / cap.replace(0, np.nan)
    w = hours(n)
    return pd.DataFrame(
        {
            "year": year,
            "bus0": L.bus0,
            "bus1": L.bus1,
            "length_km": L.length.round(1),
            "s_nom": L.s_nom.round(0),
            "s_nom_opt": L.s_nom_opt.round(0),
            "built_mw": (L.s_nom_opt - L.s_nom_min).clip(lower=0).round(0),
            "usable_mw": cap.round(0),
            "max_loading": load.max().round(3),
            "mean_loading": (load.mul(w, axis=0).sum() / w.sum()).round(3),
            "hours_at_limit": (load.ge(AT_LIMIT).mul(w, axis=0)).sum().round(0),
            "energy_twh": (p.mul(w, axis=0).sum() / 1e6).round(3),
        }
    )


def trafo_report(n, year) -> pd.DataFrame:
    """EHV/HV transformation per zone: PyPSA Transformers (current code) or the
    `EHV-HV transformer` links of the first 5-zone run."""
    w = hours(n)
    rows = []
    T = n.transformers[n.transformers.index.str.endswith(" EHV-HV")]
    if not T.empty:
        p = n.transformers_t.p0[T.index]
        for name, t in T.iterrows():
            flow = p[name]
            cap = t.s_nom_opt * t.s_max_pu
            rows.append(
                dict(
                    year=year, zone=t.bus0, existing_mva=round(t.s_nom, 0),
                    carried_mva=round(t.s_nom_min - t.s_nom, 0),
                    built_this_horizon_mva=round(t.s_nom_opt - t.s_nom_min, 0),
                    total_mva=round(t.s_nom_opt, 0), usable_mw=round(cap, 0),
                    peak_down_mw=round(flow.max(), 0), peak_up_mw=round(-flow.min(), 0),
                    hours_at_limit=round(float((flow.abs() >= AT_LIMIT * cap).mul(w).sum()), 0),
                )
            )
        return pd.DataFrame(rows)
    L = n.links[n.links.carrier == TRAFO]
    if L.empty:
        return pd.DataFrame()
    p = n.links_t.p0[L.index]
    for z, grp in L.groupby(L.bus0):
        flow = p[grp.index].sum(axis=1)
        cap = (grp.p_nom_opt * grp.p_max_pu).sum()
        rows.append(
            dict(
                year=year, zone=z, existing_mva=round(grp.loc[~grp.p_nom_extendable & ~grp.index.str.contains(r"-\d{4}$"), "p_nom"].sum(), 0),
                carried_mva=round(grp.loc[~grp.p_nom_extendable & grp.index.str.contains(r"-\d{4}$"), "p_nom"].sum(), 0),
                built_this_horizon_mva=round(grp.loc[grp.p_nom_extendable, "p_nom_opt"].sum(), 0),
                total_mva=round(grp.p_nom_opt.sum(), 0), usable_mw=round(cap, 0),
                peak_down_mw=round(flow.max(), 0), peak_up_mw=round(-flow.min(), 0),
                hours_at_limit=round(float((flow.abs() >= AT_LIMIT * cap).mul(w).sum()), 0) if cap < 5e4 else 0.0,
            )
        )
    return pd.DataFrame(rows)


def vre_report(n, year) -> pd.DataFrame:
    loc = n.buses.location
    g = n.generators[n.generators.carrier.isin(VRE) & n.generators.bus.map(loc).isin(BE)]
    if g.empty:
        return pd.DataFrame()
    w = hours(n)
    avail = n.generators_t.p_max_pu.reindex(columns=g.index).fillna(1.0).mul(g.p_nom_opt, axis=1)
    disp = n.generators_t.p[g.index]
    zone = g.bus.str.replace(" HV", "", regex=False)
    df = pd.DataFrame(
        {
            "zone": zone,
            "region": g.bus.map(loc),
            "carrier": g.carrier.replace({"solar-hsat": "solar"}),
            "p_nom_opt": g.p_nom_opt,
            "new_mw": np.where(g.p_nom_extendable, g.p_nom_opt, 0.0),
            "gen_twh": disp.mul(w, axis=0).sum() / 1e6,
            "curt_twh": (avail - disp).clip(lower=0).mul(w, axis=0).sum() / 1e6,
        }
    )
    out = df.groupby(["region", "zone", "carrier"]).sum(numeric_only=True).round(3).reset_index()
    out.insert(0, "year", year)
    out["curt_share"] = (out.curt_twh / (out.gen_twh + out.curt_twh).replace(0, np.nan)).round(4)
    return out


def hub_report(n, year) -> pd.DataFrame:
    H = n.links[n.links.carrier == HUB]
    if H.empty:
        return pd.DataFrame()
    p = n.links_t.p0[H.index]
    w = hours(n)
    return pd.DataFrame(
        {
            "year": year,
            "region": H.bus0,
            "zone": H.bus1.str.replace(" HV", "", regex=False),
            "key": (H.p_nom / H.groupby("bus0").p_nom.transform("sum")).round(4),
            "peak_to_zone_mw": p.max().round(0),
            "peak_from_zone_mw": (-p.min()).round(0),
            "net_twh": (p.mul(w, axis=0).sum() / 1e6).round(3),
        }
    )


def regional_totals(n) -> pd.Series:
    loc = n.buses.location
    w = hours(n)
    out = {}
    g = n.generators[n.generators.bus.map(loc).isin(BE)]
    for (r, c), grp in g.groupby([g.bus.map(loc), g.carrier]):
        if c in VRE:
            out[(r, f"{c} capacity MW")] = grp.p_nom_opt.sum()
            out[(r, f"{c} generation TWh")] = n.generators_t.p[grp.index].mul(w, axis=0).sum().sum() / 1e6
    lk = n.links[n.links.bus1.map(loc).isin(BE)]
    for (r, c), grp in lk.groupby([lk.bus1.map(loc), lk.carrier]):
        if c in ("CCGT", "OCGT", "nuclear", "H2 turbine", "urban central gas CHP", "urban central solid biomass CHP"):
            out[(r, f"{c} output TWh")] = -n.links_t.p1[grp.index].mul(w, axis=0).sum().sum() / 1e6
            out[(r, f"{c} capacity MW_in")] = grp.p_nom_opt.sum()
    el = n.links[(n.links.carrier == "H2 Electrolysis") & n.links.bus0.map(loc).isin(BE)]
    for r, grp in el.groupby(el.bus0.map(loc)):
        out[(r, "H2 Electrolysis capacity MW_el")] = grp.p_nom_opt.sum()
    s = pd.Series(out)
    s.index = pd.MultiIndex.from_tuples(s.index, names=["region", "item"])
    return s


def main():
    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--reference", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    out = args.out or args.run_dir / "csvs" / "zones"
    out.mkdir(parents=True, exist_ok=True)

    tables = {k: [] for k in ("lines", "transformers", "vre", "hub")}
    compare, summary = [], []
    ref = networks(args.reference) if args.reference else {}
    for year, fn in networks(args.run_dir).items():
        logger.info("reading %s", fn)
        n = pypsa.Network(fn)
        tables["lines"].append(line_report(n, year))
        tables["transformers"].append(trafo_report(n, year))
        tables["vre"].append(vre_report(n, year))
        tables["hub"].append(hub_report(n, year))
        tot = regional_totals(n)
        summary.append(
            dict(
                year=year,
                objective=n.objective,
                buses=len(n.buses),
                lines=len(n.lines),
                links=len(n.links),
                generators=len(n.generators),
                be_line_build_mw=float((n.lines.s_nom_opt - n.lines.s_nom_min).clip(lower=0)[n.lines.index.str.startswith("BEZ ")].sum()),
            )
        )
        del n
        if year in ref:
            r = pypsa.Network(ref[year])
            rt = regional_totals(r)
            summary[-1]["reference_objective"] = r.objective
            del r
            cmp = pd.concat([tot, rt], axis=1, keys=["zonal", "regional"]).fillna(0.0)
            cmp["delta"] = cmp.zonal - cmp.regional
            cmp["year"] = year
            compare.append(cmp.reset_index())
    for k, frames in tables.items():
        frames = [f for f in frames if not f.empty]
        if frames:
            pd.concat(frames).to_csv(out / f"zone_{k}.csv", index=k == "lines")
    if compare:
        pd.concat(compare).round(3).to_csv(out / "zone_vs_regional.csv", index=False)
    s = pd.DataFrame(summary)
    if "reference_objective" in s:
        s["objective_delta_pct"] = (100 * (s.objective / s.reference_objective - 1)).round(3)
    s.to_csv(out / "zone_summary.csv", index=False)
    logger.info("written to %s:\n%s", out, s.to_string())


if __name__ == "__main__":
    main()
