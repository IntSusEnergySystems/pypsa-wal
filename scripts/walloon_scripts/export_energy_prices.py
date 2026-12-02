#!/usr/bin/env python3
# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Energy component of Walloon electricity bills, from one solved run.

TIMES-WAL builds a bill as energy + network + taxes. Its energy part is the
commodity marginal over 120 timeslices, too coarse to see integration costs.
This script exports PyPSA's replacement for that part only, per horizon
(docs/electricity-energy-price.md):

* the hourly **Belgian zonal HV price**: the three Belgian HV nodal prices,
  weighted each hour by the final withdrawals of each node, after the
  import-cap dual has been taken out of the capped node's price (BEWAL). The
  LV-bus price is not used: it holds the distribution losses and the
  distribution capacity rent, which the network component of the bill already
  carries (docs/network-costs-review-20260928.md §8.2). Intra-Belgian
  congestion and losses vanish in the zonal average;
* weighted by an hourly consumption profile, kept in two separate groups:

  - **user bills**, the standard consumption a user is billed for: households
    and services (appliances, lighting, cooling, data centres, cooking; PyPSA's
    `electricity` load), industry and agriculture (flat in PyPSA, i.e. the
    baseload price), and the volume-weighted total of these;
  - **end uses priced on their own**, which are not part of a standard bill and
    belong to heating or mobility costs: heat pumps, resistive heating, EV
    charging (all road electricity). They enter a user's bill only for users who
    own one, as their own volume times their own price.

What was taken out is reported beside it (distribution losses and rent,
import-cap dual, nodal against zonal), with TIMES's own commodity price for
the same sectors, so each choice can be undone.

Writes

* ``<run>/csvs/electricity_energy_prices.csv``: long table of every basis,
  profile and diagnostic, EUR2025 and EUR2021;
* ``<run>/csvs/electricity_energy_prices_eur2025.csv``: the handover table, one
  row per TIMES period (2035 and 2045 interpolated), ``bill_*`` columns then
  ``enduse_*`` columns, EUR2025/MWh, the unit of ICEDD's bill decomposition;
* ``<run>/csvs/electricity_profile_factors.csv``: the alternative that keeps
  TIMES's price level and transfers only PyPSA's shape, as the ratio and the
  difference between each column's price and the baseload price.

Usage::

    python scripts/walloon_scripts/export_energy_prices.py results/walloon/scen_central
"""

from __future__ import annotations

import argparse
import csv
import logging
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa
import yaml

NODE = "BEWAL"
BE = ("BEWAL", "BEVLG", "BEBRU")
HORIZONS = (2025, 2030, 2040, 2050)
TIMES_PERIODS = (2025, 2030, 2035, 2040, 2045, 2050)
# TIMES-WAL's own currency factor, MEUR2025 -> MEUR2021 (G_CUREX, SysSettings.xlsx),
# the one ICEDD's bill decomposition uses (param!C4). TIMES outputs are converted with
# it, not with the HICP factor of config/common_parameters_meta.yaml (1/1.2219).
G_CUREX_2025_TO_2021 = 0.851586824296035
VD_DIRS = (Path("data/walloon"), Path("../TIMES_PyPSA/data"))
DIST = "electricity distribution grid"

# Walloon user types. Loads by (bus level, carrier); links by the carrier that
# draws electricity from the LV bus (heat pumps are reversed: bus1 is the LV bus).
LOADS = {
    "households_services": ("lv", ["electricity"]),
    "industry_hv": ("hv", ["industry electricity"]),
    "industry_lv": ("lv", ["industry electricity"]),
    "agriculture": ("lv", ["agriculture electricity", "agriculture machinery electric"]),
    "ev": ("lv", ["land transport EV inflexible"]),
}
LINKS = {
    "ev": ["BEV charger"],
    "heat_pumps": ["rural air heat pump", "rural ground heat pump", "urban decentral air heat pump"],
    "resistive_heating": ["rural resistive heater", "urban decentral resistive heater"],
    "district_heating": ["urban central air heat pump", "urban central resistive heater"],
}
# Drawn from the LV bus but not a final consumer: the grid itself and the
# behind-the-meter battery (its losses show in the net purchases).
NOT_FINAL = {DIST, "home battery charger"}
# Standard consumption a user is billed for, and the end uses kept apart from it:
# they belong to heating and mobility costs, and enter a bill only for their owners.
BILLS = ("households_services", "industry_hv", "industry_lv", "agriculture")
END_USES = ("heat_pumps", "resistive_heating", "ev")
FINAL = BILLS + END_USES
# Handover columns -> profile behind each.
HANDOVER = {
    "bill_households_services": "households_services",
    "bill_industry_agriculture": "flat",
    "bill_all_users": "bills",
    "enduse_heat_pumps": "heat_pumps",
    "enduse_resistive_heating": "resistive_heating",
    "enduse_ev_charging": "ev",
}
BASELOAD = "bill_industry_agriculture"

log = logging.getLogger(__name__)


def weighted(price: pd.Series, profile: pd.Series, w: pd.Series) -> float:
    """Price seen by a consumption profile: sum(price x energy) / sum(energy)."""
    e = profile * w
    tot = e.sum()
    return float((price * e).sum() / tot) if tot > 0 else np.nan


def _p(n: pypsa.Network, attr: str, names) -> pd.Series:
    names = list(names)
    if not names:
        return pd.Series(0.0, index=n.snapshots)
    return n.links_t[attr][names].sum(axis=1)


def distribution_net_inflow(n: pypsa.Network, node: str) -> pd.Series:
    """HV-side withdrawal of the node's distribution grid, net of LV injection."""
    L = n.links
    fwd = L.index[(L.carrier == DIST) & (L.bus0 == node)]
    rev = L.index[(L.carrier == DIST) & (L.bus0 == f"{node} low voltage")]
    arriving = (n.links_t.p0[rev] * L.loc[rev, "efficiency"]).sum(axis=1) if len(rev) else 0.0
    return _p(n, "p0", fwd) - arriving


def final_withdrawal(n: pypsa.Network, node: str) -> pd.Series:
    """Weight of a node in the zonal price: its HV loads plus what its LV grid buys."""
    hv = n.loads_t.p[n.loads.index[n.loads.bus == node]].sum(axis=1)
    return hv + distribution_net_inflow(n, node).clip(lower=0)


def import_cap_duals(n: pypsa.Network) -> dict[str, float]:
    """EUR/MWh the import cap adds to each capped node's price (>= 0 when binding).

    The cap bounds the node's annual net imports, so its dual shifts that node's
    nodal price uniformly, every hour, relative to its neighbours.
    """
    gc = n.global_constraints
    out = {}
    for b in BE:
        mu = float(gc.mu.get(f"import_limit_{b}", 0.0)) if f"import_limit_{b}" in gc.index else 0.0
        if mu > 1e-6:
            log.warning("import_limit_%s has a positive dual (%.3f): sign convention changed?", b, mu)
        out[b] = -mu
    return out


def price_bases(n: pypsa.Network) -> dict[str, pd.Series]:
    mp = n.buses_t.marginal_price
    wedge = import_cap_duals(n)
    W = {b: final_withdrawal(n, b) for b in BE}
    tot = sum(W.values()).replace(0, np.nan)
    return {
        # recommended: Belgian zonal HV price, policy wedge out
        "zonal_hv": sum((mp[b] - wedge[b]) * W[b] for b in BE) / tot,
        "zonal_hv_with_import_cap": sum(mp[b] * W[b] for b in BE) / tot,
        "bewal_hv": mp[NODE] - wedge[NODE],
        "bewal_hv_with_import_cap": mp[NODE],
        "bewal_lv": mp[f"{NODE} low voltage"],
    }


def profiles(n: pypsa.Network) -> dict[str, pd.Series]:
    """Hourly electricity drawn by each Walloon user type, MW."""
    lv = f"{NODE} low voltage"
    bus = {"hv": NODE, "lv": lv}
    ld, L = n.loads, n.links
    out = {k: pd.Series(0.0, index=n.snapshots) for k in set(LOADS) | set(LINKS)}
    seen_loads = set()
    for k, (level, carriers) in LOADS.items():
        idx = ld.index[(ld.bus == bus[level]) & ld.carrier.isin(carriers)]
        seen_loads |= set(idx)
        out[k] += n.loads_t.p[idx].sum(axis=1)
    seen_links = set()
    for k, carriers in LINKS.items():
        i0 = L.index[L.carrier.isin(carriers) & (L.bus0 == lv)]
        i1 = L.index[L.carrier.isin(carriers) & (L.bus1 == lv)]
        seen_links |= set(i0) | set(i1)
        out[k] += _p(n, "p0", i0) + _p(n, "p1", i1)
    # Guard: a new electricity consumer on these buses must not drop out silently.
    w = n.snapshot_weightings.generators
    other = ld.index[ld.bus.isin([NODE, lv]) & ~ld.index.isin(list(seen_loads))]
    for i in other:
        log.warning("load %s (%s) not attributed to a user type: %.2f TWh", i, ld.at[i, "carrier"],
                    (n.loads_t.p[i] * w).sum() / 1e6)
    for i in L.index[(L.bus0 == lv) & ~L.carrier.isin(NOT_FINAL) & ~L.index.isin(list(seen_links))]:
        log.warning("link %s (%s) draws from %s but is not attributed", i, L.at[i, "carrier"], lv)
    for i in L.index[(L.bus1 == lv) & ~L.index.isin(list(seen_links))]:
        if (n.links_t.p1[i] * w).sum() > 1e3:  # reversed link withdrawing from the LV bus
            log.warning("link %s (%s) draws from %s but is not attributed", i, L.at[i, "carrier"], lv)
    out["bills"] = sum(out[k] for k in BILLS)
    out["heating"] = out["heat_pumps"] + out["resistive_heating"]
    out["final"] = sum(out[k] for k in FINAL)  # system aggregate, not a bill
    out["lv_net_purchases"] = distribution_net_inflow(n, NODE).clip(lower=0)  # all LV users, after PV and batteries
    out["flat"] = pd.Series(1.0, index=n.snapshots)
    return out


def horizon_rows(n: pypsa.Network, y: int, fx: float) -> list[dict]:
    w = n.snapshot_weightings.generators
    mp = n.buses_t.marginal_price
    bases = price_bases(n)
    prof = profiles(n)
    rows = []

    def add(kind, basis, profile, value, unit="EUR/MWh", twh=np.nan, note=""):
        rows.append(dict(year=y, kind=kind, basis=basis, profile=profile, value=value, unit=unit,
                         value_eur2021=value * fx if "EUR" in unit else np.nan,
                         TWh=twh, note=note))

    for pk, pr in prof.items():
        twh = (pr * w).sum() / 1e6 if pk != "flat" else np.nan
        for bk, price in bases.items():
            add("price", bk, pk, weighted(price, pr, w), twh=twh)

    # What the LV-bus price adds on top of the HV price, for each LV profile:
    # losses (the HV price grossed up by 1/eta) and the distribution capacity rent
    # (hours where the LV price exceeds that).
    L = n.links
    eta = float(L.loc[(L.carrier == DIST) & (L.bus0 == NODE), "efficiency"].mean())
    hv, lvp = mp[NODE], mp[f"{NODE} low voltage"]
    rent = (lvp - hv / eta).clip(lower=0)
    spread = lvp - hv
    for pk in ("households_services", "industry_lv", "agriculture") + END_USES:
        pr = prof[pk]
        add("removed", "bewal_lv - bewal_hv", pk, weighted(spread, pr, w),
            note="distribution losses + capacity rent")
        add("removed", "distribution capacity rent", pk, weighted(rent, pr, w),
            note=f"max(0, p_LV - p_HV/{eta:.2f}); recovers the distribution annuity in peak hours")
        add("removed", "distribution losses", pk, weighted(spread - rent, pr, w),
            note=f"link efficiency {eta:.2f}")
    wedge = import_cap_duals(n)[NODE]
    add("removed", "import-cap dual (BEWAL)", "any", wedge,
        note="uniform adder on the BEWAL nodal price; ~ BEWAL's weight of it is in zonal_hv_with_import_cap")
    twh = {k: (prof[k] * w).sum() / 1e6 for k in ("bills", "heating", "ev", "final")}
    for k in ("bills", "final"):
        add("removed", "import-cap dual x consumption", k, wedge * twh[k], unit="MEUR/a", twh=twh[k],
            note="what billing the nodal price would charge for the cap")
    add("removed", "bewal_hv - zonal_hv", "bills",
        weighted(bases["bewal_hv"], prof["bills"], w) - weighted(bases["zonal_hv"], prof["bills"], w),
        note="intra-Belgian congestion and losses, import-cap dual already out")

    # Context: policy duals inside every price, and the scarcity tail.
    gc = n.global_constraints
    add("context", "EU CO2 cap dual", "any", -float(gc.mu.get("CO2Limit", np.nan)), unit="EUR/tCO2")
    for b in BE:
        key = f"co2_limit_per_country{b}"
        if key in gc.index:
            add("context", f"national CO2 cap dual {b}", "any", -float(gc.mu[key]), unit="EUR/tCO2")
    z = bases["zonal_hv"]
    add("context", "zonal_hv maximum", "flat", float(z.max()))
    add("context", "zonal_hv hours above 500 EUR/MWh", "flat", float((w * (z > 500)).sum()), unit="h")
    for k in ("bills", "heat_pumps"):
        add("context", "zonal_hv contribution of the part above 500 EUR/MWh", k,
            weighted((z - 500).clip(lower=0), prof[k], w))
    for k in ("bills", "heating", "ev", "final"):
        add("context", "energy cost", k, weighted(z, prof[k], w) * twh[k], unit="MEUR/a", twh=twh[k])
    return rows


def find_vd(run: Path, explicit: Path | None) -> Path | None:
    if explicit:
        return explicit
    cfg = yaml.safe_load((run / "configs" / "config.base_s_adm___2050.yaml").read_text())
    fn = Path(cfg["sector"]["times_file"])
    for cand in [fn] + [d / fn.name for d in VD_DIRS]:
        if cand.exists():
            return cand
    return None


def _process_agg(vd: Path) -> dict[str, str]:
    """TIMES process -> ``Aggregation Level 2`` (TIMES_PyPSA's mapping), if available."""
    for c in (vd.resolve().parent / "mapping_processes.csv", Path("../TIMES_PyPSA/data/mapping_processes.csv")):
        if c.exists():
            m = pd.read_csv(c, usecols=["Technology (Process)", "Aggregation Level 2"])
            return dict(zip(m["Technology (Process)"], m["Aggregation Level 2"].fillna("")))
    log.warning("mapping_processes.csv not found: TIMES end uses classified by process name only")
    return {}


def times_end_use(process: str, agg: str = "") -> str | None:
    """PyPSA profile a consumer of RSDELC/COMELC corresponds to (None: no counterpart)."""
    a = agg.lower()
    if "heat pump" in a or re.match(r"^[RC]H.*ELCHP", process):
        return "heat_pumps"
    if "electric heater" in a or (not a and re.match(r"^[RC]H.*ELC", process)):
        return "resistive_heating"
    if a == "ev charger" or process.startswith("TCHARG"):
        return "ev_home_work"
    if "battery" in a or "boiler" in a:  # behind the meter, heating auxiliaries
        return None
    return "households_services"


def times_prices(vd: Path) -> list[dict]:
    """TIMES's own energy price: commodity marginal weighted by each fuel tech's flow.

    Weighting by the timeslice flows (``VAR_FIn``) carries the timeslice
    durations, which the ``.vd`` does not export. Fuel techs draw ELCLOW
    (residential, transport, agriculture), ELCLOW + ELCMED (services) and
    ELCHIGG + ELCMED (industry), so their prices include TIMES's grid losses;
    ELCHIG is the generation level, the one comparable with a PyPSA HV price.
    TRAELC00 (trucks, rail, other road charging) carries no ``Cost_Act`` mark-up.

    AGRELC00 and TRAELC00 are flat loads (constant within each season, same
    shape), so their timeslice shares stand in for the durations: they give
    TIMES's time-average price. The consumers of the sectoral commodities
    (RSDELC, COMELC) are grouped like PyPSA's profiles (``times_end_use``) and
    priced at the ELCLOW marginal; all road electricity is home and work
    charging plus TRAELC00 (trucks, LCVs, and 0.5 TWh of rail).
    """
    fts = {"RSDELC00": "residential", "COMELC00": "services", "INDELC00": "industry", "AGRELC00": "agriculture",
           "TRAELC00": "transport"}
    grid = {"EVTRANS_H-H": ("ELCHIG", "ELCHIGG"), "EVTRANS_H-M": ("ELCHIGG", "ELCMED"),
            "EVTRANS_M-L": ("ELCMED", "ELCLOW")}
    elc = {"ELCHIG", "ELCHIGG", "ELCMED", "ELCLOW"}
    agg = _process_agg(vd)
    periods = {str(p) for p in TIMES_PERIODS}
    marg, fin, fout, hig = {}, defaultdict(float), defaultdict(float), defaultdict(float)
    use = defaultdict(float)  # (end use, period, timeslice) -> PJ of RSDELC/COMELC
    with open(vd, encoding="latin-1") as f:
        for line in f:
            if not line.startswith('"'):
                continue
            a = line[1:line.index('"', 1)]
            if a not in ("EQ_CombalM", "VAR_FIn", "VAR_FOut"):
                continue
            r = next(csv.reader([line]))
            c, p, per, ts, v = r[1], r[2], r[3], r[6], float(r[8])
            if per not in periods:
                continue
            if a == "VAR_FIn" and c in ("RSDELC", "COMELC"):
                g = times_end_use(p, agg.get(p, ""))
                if g:
                    use[(g, per, ts)] += v
                continue
            if c not in elc:
                continue
            if a == "EQ_CombalM":
                marg[(c, per, ts)] = v
            elif a == "VAR_FIn":
                if c == "ELCHIG":
                    hig[(per, ts)] += v
                if p in fts or p in grid:
                    fin[(p, c, per, ts)] += v
            elif p in grid:
                fout[(p, c, per)] += v
    rows = []
    for per in sorted(periods):
        def wavg(items):
            num = den = 0.0
            for (c, ts), v in items:
                m = marg.get((c, per, ts))
                if m is not None:
                    num, den = num + m * v, den + v
            return (num / den * 3.6, den / 3.6) if den else (np.nan, 0.0)

        price, twh = wavg(((("ELCHIG", ts), v) for (pe, ts), v in hig.items() if pe == per))
        rows.append(dict(year=int(per), kind="times", basis="ELCHIG (generation level)", profile="all ELCHIG use",
                         value_eur2021=price, TWh=twh, unit="EUR/MWh"))
        flat = [(ts, v) for (pp, c, pe, ts), v in fin.items() if pp == "AGRELC00" and pe == per]
        price, _ = wavg(((("ELCHIG", ts), v) for ts, v in flat))
        rows.append(dict(year=int(per), kind="times", basis="ELCHIG (generation level)", profile="flat",
                         value_eur2021=price, unit="EUR/MWh", note="time average, AGRELC00 shares as durations"))
        groups = {g: [(ts, v) for (gg, pe, ts), v in use.items() if gg == g and pe == per]
                  for g in ("households_services", "heat_pumps", "resistive_heating", "ev_home_work")}
        groups["ev_all_road"] = groups["ev_home_work"] + [
            (ts, v) for (pp, c, pe, ts), v in fin.items() if pp == "TRAELC00" and pe == per]
        groups["flat"] = flat
        for g, items in groups.items():
            price, twh = wavg(((("ELCLOW", ts), v) for ts, v in items))
            rows.append(dict(year=int(per), kind="times", basis="ELCLOW price seen by end use", profile=g,
                             value_eur2021=price, TWh=twh if g != "flat" else np.nan, unit="EUR/MWh",
                             note="flat = AGRELC00, TIMES's time average"))
        for p, sector in fts.items():
            price, twh = wavg((((c, ts), v) for (pp, c, pe, ts), v in fin.items() if pp == p and pe == per))
            rows.append(dict(year=int(per), kind="times", basis=f"{p} delivery level", profile=sector,
                             value_eur2021=price, TWh=twh, unit="EUR/MWh"))
        for p, (cin, cout) in grid.items():
            i = sum(v for (pp, c, pe, ts), v in fin.items() if pp == p and c == cin and pe == per)
            o = fout.get((p, cout, per), 0.0)
            rows.append(dict(year=int(per), kind="times", basis=f"{p} efficiency", profile="",
                             value_eur2021=o / i if i else np.nan, unit="-"))
    return rows


def handover(long: pd.DataFrame) -> pd.DataFrame:
    """Recommended basis, user bills then end uses, TIMES periods, EUR2025/MWh."""
    sel = long[(long.kind == "price") & (long.basis == "zonal_hv")]
    wide = pd.DataFrame({col: sel[sel.profile == prof].set_index("year").value_eur2025
                         for col, prof in HANDOVER.items()})
    wide = wide.reindex(TIMES_PERIODS)
    wide.insert(0, "interpolated", wide.isna().all(axis=1))
    wide.iloc[:, 1:] = wide.iloc[:, 1:].interpolate(method="index", limit_area="inside")
    wide.index.name = "period"
    return wide


def profile_factors(wide: pd.DataFrame) -> pd.DataFrame:
    """Each column's price relative to the baseload price, from the handover table."""
    base = wide[BASELOAD]
    rows = []
    for col in wide.columns.drop(["interpolated", BASELOAD]):
        for per, v in wide[col].items():
            rows.append(dict(period=per, interpolated=wide.at[per, "interpolated"], column=col,
                             factor=v / base[per], adder_eur2025=v - base[per]))
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--vd", type=Path, default=None, help="TIMES .vd (default: the run's sector.times_file)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for name in ("pypsa", "linopy", "pyomo", "xarray"):
        logging.getLogger(name).setLevel(logging.ERROR)
    fx = G_CUREX_2025_TO_2021

    rows = []
    for y in HORIZONS:
        fn = args.run / "networks" / f"base_s_adm___{y}.nc"
        if not fn.exists():
            log.warning("missing %s", fn)
            continue
        rows += horizon_rows(pypsa.Network(fn), y, fx)
    vd = find_vd(args.run, args.vd)
    if vd is None:
        log.warning("TIMES .vd not found: no TIMES comparison rows")
    else:
        log.info("TIMES comparison from %s", vd)
        for r in times_prices(vd):
            r["value"] = r["value_eur2021"] / fx if "EUR" in r["unit"] else r["value_eur2021"]
            rows.append(r)
    long = pd.DataFrame(rows)
    long = long.rename(columns={"value": "value_eur2025"})
    out = args.run / "csvs"
    out.mkdir(exist_ok=True)
    long.to_csv(out / "electricity_energy_prices.csv", index=False)
    wide = handover(long)
    wide.round(2).to_csv(out / "electricity_energy_prices_eur2025.csv")
    profile_factors(wide).round(4).to_csv(out / "electricity_profile_factors.csv", index=False)

    pd.set_option("display.width", 200)
    print("\nRecommended energy component, Belgian zonal HV price, EUR2025/MWh:")
    print(wide.round(1).to_string())
    pv = long[(long.kind == "price") & (long.profile == "bills")].pivot(index="basis", columns="year", values="value_eur2025")
    print("\nStandard bills, all users (households & services, industry, agriculture), by price basis, EUR2025/MWh:")
    print(pv.round(1).to_string())
    print(f"\nwrote electricity_energy_prices.csv, electricity_energy_prices_eur2025.csv and "
          f"electricity_profile_factors.csv in {out}")


if __name__ == "__main__":
    main()
