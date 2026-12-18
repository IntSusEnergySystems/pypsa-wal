# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

"""Mechanical half of the run review — everything a script can decide on its own.

Implements levels 0-4 (and the cheap parts of 5-6) of
``docs/run-review-checklist.md``: provenance, solver convergence, soft-link
fidelity, accounting identities, and whether the model's own constraints were
respected. Judgement calls — "is 14 GW of Walloon onshore wind plausible?" — stay
with the human and belong in section 11 of the run's ``docs/logs/`` solve log.

The script never solves anything. It reads a results tree and, unless ``--csv-only``
is given, the solved networks. The horizon set is discovered from the tree
(:func:`discover_horizons`), so a 10-year run reviews four and a 5-year run
(``config/config.walloon_5y.yaml``) reviews six; ``--horizons`` overrides it.

Usage::

    python scripts/walloon_scripts/review_run.py results/walloon/scen_demande_haute
    python scripts/walloon_scripts/review_run.py results/walloon/scen_demande_haute --full
    python scripts/walloon_scripts/review_run.py results/walloon/scen_demande_haute --csv-only

``--full`` adds the slow per-bus balance sweep. Exit status is 1 if any check
FAILs, so this can gate a publication step.
"""

from __future__ import annotations

import argparse
import json
import logging
import re
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from scripts.walloon_scripts.set_NTCs import read_ntc_pairs

logger = logging.getLogger(__name__)

#: Fallback only, for a tree that holds neither config snapshots nor networks.
#: Real runs are read with :func:`discover_horizons` — see the note there.
HORIZONS = (2025, 2030, 2040, 2050)
WAL = "BEWAL"
BE_NODES = ("BEWAL", "BEVLG", "BEBRU")

# a corridor counts as congested within 1 % of its limit: the LP leaves AC flows
# at ~99.6 % of the bound, so a tighter tolerance reports zero congested hours
# on lines that are saturated all year
CONGESTION_TOL = 1e-2

# Barrier noise on an interior solution (Crossover 0). Distinct from the per-row
# corridor width in the caps file — that width is *data*, see
# docs/renewable-potentials.md §5.1 and ``allowed_agg_max``.
AGG_SOLVER_NOISE = 0.001


def _corridor_tolerance_series(agg: pd.DataFrame) -> pd.Series:
    """Per-row relative corridor width from the caps file.

    Same contract as ``solve_network.corridor_tolerance``: the width lives in
    the data. A missing column or a blank cell is zero — exact equality.
    """
    if ("tolerance", "rel") in agg.columns:
        column = agg[("tolerance", "rel")]
    elif "tolerance" in agg.columns:
        column = agg["tolerance"]
    else:
        return pd.Series(0.0, index=agg.index)
    return pd.to_numeric(column, errors="coerce").fillna(0.0)


def allowed_agg_max(cap: float, tolerance: float) -> float:
    """Ceiling the solver was allowed: file ``max``, widened by the row's tolerance."""
    return float(cap) * (1.0 + max(0.0, float(tolerance)))

# Level 5.4 plausibility windows. Deliberately wide: these are lie-detectors, not
# calibration targets.
CF_WINDOWS = {
    "onwind": (0.18, 0.32),
    "solar": (0.08, 0.15),
    "solar-hsat": (0.09, 0.17),
    "solar rooftop": (0.07, 0.14),
    "offwind-ac": (0.33, 0.55),
    "offwind-dc": (0.33, 0.55),
    "ror": (0.15, 0.45),
}

# Walloon annual-energy potentials that are written in GWh/an in
# data/walloon/custom_potentials.csv but live as e_sum_max (MWh) in the network.
ANNUAL_ENERGY_CARRIERS = ("biogas", "solid biomass", "solid biomass transported")

# TIMES row(s) each BEWAL load carrier must reproduce, and the tolerance.
#
# `coal for industry` is one PyPSA load for two TIMES carriers because
# PyPSA-Eur has no coke bus.  It reads `coal + coke` at 1:1 — Wallonia imports
# finished coke (`IMPCOACOK` is the only source of `COACOK` in the .vd) and has
# no coke oven, so `prepare_sector_network` does not apply PyPSA-Eur's 1.366
# MWh-coal-per-MWh-coke oven factor to this node.  Before that fix the load ran
# +9.9 / +14.0 / +36.5 / +22.8 % above TIMES, which is that factor and nothing
# else.
SOFTLINK_MAP = {
    "industry electricity": (["electricity"], 0.002),
    "gas for industry": (["methane"], 0.002),
    "naphtha for industry": (["naphtha"], 0.005),
    "solid biomass for industry": (["solid biomass"], 0.005),
    "kerosene for aviation": (
        ["total domestic aviation", "total international aviation"], 0.002),
    "coal for industry": (["coal", "coke"], 0.02),
}

#: BEV charger efficiency, i.e. how the flexible EV load is measured.
#:
#: TIMES `electricity road` is the draw at the charger *input* (see the
#: extraction rule: "Measured at the charger INPUT, not BATELCIN"), while
#: PyPSA's `land transport EV` load sits on the EV battery bus, behind the
#: charger.  The two are only comparable once the flexible branch is grossed
#: back up — which check 2.2 already does and the total-electricity check below
#: has to do as well, or it reports the charger loss as a missing demand
#: (0.50 % of the BEWAL total in 2040, 0.53 % in 2050).
BEV_CHARGE_EFFICIENCY = 0.9

#: BEWAL electricity loads with no TIMES counterpart in the level-2.3 row list.
#:
#: PyPSA-Eur electrifies a configured share of `total agriculture machinery`;
#: TIMES reports that machinery as fuel and its `total agriculture electricity`
#: row does not contain it.  It is a real 0.27 TWh on the Walloon grid — a
#: PyPSA-side assumption, not a transfer error — so it is named and reported
#: rather than quietly widening the tolerance.
UNMATCHED_ELEC_CARRIERS = ("agriculture machinery electric",)


class Report:
    """Collects PASS/WARN/FAIL lines and prints them grouped by level."""

    LEVELS = {"PASS": 0, "INFO": 0, "WARN": 1, "FAIL": 2}

    def __init__(self) -> None:
        self.rows: list[tuple[str, str, str, str]] = []

    def add(self, level: str, section: str, check: str, detail: str = "") -> None:
        self.rows.append((level, section, check, detail))

    def ok(self, s, c, d=""):
        self.add("PASS", s, c, d)

    def info(self, s, c, d=""):
        self.add("INFO", s, c, d)

    def warn(self, s, c, d=""):
        self.add("WARN", s, c, d)

    def fail(self, s, c, d=""):
        self.add("FAIL", s, c, d)

    @property
    def worst(self) -> int:
        return max((self.LEVELS[r[0]] for r in self.rows), default=0)

    def render(self) -> str:
        out = []
        section = None
        for lvl, sec, check, detail in self.rows:
            if sec != section:
                out.append("")
                out.append(f"── {sec} " + "─" * max(4, 76 - len(sec)))
                section = sec
            mark = {"PASS": "  ok  ", "INFO": " info ", "WARN": " WARN ", "FAIL": " FAIL "}[lvl]
            out.append(f"[{mark}] {check}")
            if detail:
                for line in str(detail).rstrip().splitlines():
                    out.append(f"           {line}")
        n = pd.Series([r[0] for r in self.rows]).value_counts()
        out.append("")
        out.append("─" * 80)
        out.append("  ".join(f"{k}: {int(v)}" for k, v in n.items()))
        return "\n".join(out)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def load_energy(n, names) -> float:
    """Annual energy of Load components, tolerating static p_set."""
    w = n.snapshot_weightings.objective
    tot = 0.0
    tvar = n.loads_t.p_set.columns
    for i in names:
        if i in tvar:
            tot += float((n.loads_t.p_set[i] * w).sum())
        else:
            tot += float(n.loads.p_set[i] * w.sum())
    return tot


def bus_balance(n, buses) -> pd.Series:
    """Annual energy into a set of buses, by source. Sums to ~0 when consistent."""
    w = n.snapshot_weightings.objective
    out: dict[str, float] = {}

    g = n.generators[n.generators.bus.isin(buses)]
    if len(g):
        s = n.generators_t.p[g.index].mul(w, axis=0).sum().groupby(g.carrier).sum()
        out.update({f"gen:{k}": v for k, v in s.items()})

    su = n.storage_units[n.storage_units.bus.isin(buses)]
    if len(su):
        s = n.storage_units_t.p[su.index].mul(w, axis=0).sum().groupby(su.carrier).sum()
        out.update({f"su:{k}": v for k, v in s.items()})

    st = n.stores[n.stores.bus.isin(buses)]
    if len(st):
        s = -n.stores_t.p[st.index].mul(w, axis=0).sum().groupby(st.carrier).sum()
        out.update({f"store:{k}": -v for k, v in s.items()})

    ld = n.loads[n.loads.bus.isin(buses)]
    if len(ld):
        out["load"] = -load_energy(n, ld.index)

    # every link port, so multi-port links (CHP, DAC, CC) balance too
    for i in range(6):
        col, pcol = f"bus{i}", f"p{i}"
        if col not in n.links.columns or pcol not in n.links_t:
            continue
        lk = n.links[n.links[col].isin(buses)]
        if not len(lk):
            continue
        s = -n.links_t[pcol][lk.index].mul(w, axis=0).sum().groupby(lk.carrier).sum()
        for k, v in s.items():
            out[f"link{i}:{k}"] = out.get(f"link{i}:{k}", 0.0) + v

    for end in ("bus0", "bus1"):
        li = n.lines[n.lines[end].isin(buses)]
        if not len(li):
            continue
        p = n.lines_t.p0 if end == "bus0" else n.lines_t.p1
        s = -p[li.index].mul(w, axis=0).sum().sum()
        out["lines"] = out.get("lines", 0.0) + float(s)

    return pd.Series(out)


def links_to(n, node, carrier=None):
    """Links whose *output* (bus1) sits at `node` — the port capacity is quoted at."""
    l = n.links[n.links.bus1.map(n.buses.location) == node]
    return l if carrier is None else l[l.carrier == carrier]


# --------------------------------------------------------------------------- #
# level 0 — provenance
# --------------------------------------------------------------------------- #

def discover_horizons(run: Path) -> tuple[int, ...]:
    """The planning horizons of *this* run, read from the tree rather than pinned.

    ``config/config.walloon.yaml`` solves ``[2025, 2030, 2040, 2050]``; the
    ``config/config.walloon_5y.yaml`` overlay solves
    ``[2025, 2030, 2035, 2040, 2045, 2050]``. A hardcoded list reviews whichever
    horizons it names and silently skips the rest — a run that looks reviewed and
    is not, which is the failure mode ``docs/run-review-checklist.md`` exists to
    prevent.

    What the run was **configured** to solve wins over what is on disk: every
    per-horizon config snapshot records the full ``scenario.planning_horizons``
    list, so a chain that died after 2030 is still reviewed against all of its
    horizons and the missing ones are reported. Discovering from filenames alone
    would make a stalled run look complete — the 2026-09-07 chain stopped at 2030
    and its tree holds exactly two of everything.

    Falls back to the years present on disk, then to :data:`HORIZONS`.
    """
    for cfg in sorted((run / "configs").glob("config.base_s_adm___*.yaml")):
        try:
            declared = yaml.safe_load(cfg.read_text())["scenario"]["planning_horizons"]
        except (KeyError, TypeError, yaml.YAMLError):
            continue
        if declared:
            return tuple(sorted(int(y) for y in declared))

    years: set[int] = set()
    for sub, pattern in (
        ("configs", "config.base_s_adm___*.yaml"),
        ("networks", "base_s_adm___*.nc"),
    ):
        for p in (run / sub).glob(pattern):
            m = re.search(r"___(\d{4})\.(?:yaml|nc)$", p.name)
            if m:
                years.add(int(m.group(1)))
    return tuple(sorted(years)) or HORIZONS


def check_provenance(run: Path, rep: Report, horizons: tuple[int, ...]) -> dict:
    sec = "0 · provenance"
    meta: dict = {}

    rj = run / "run.json"
    if rj.exists():
        meta = json.loads(rj.read_text())
        rep.info(sec, "run.json", "\n".join(f"{k}: {v}" for k, v in meta.items()
                                            if k in ("upload_id", "git_commit", "git_branch",
                                                     "configfile", "uploaded_at")))
    else:
        rep.info(sec, "run.json absent (local run)")

    rep.info(sec, f"planning horizons this run is reviewed against: {list(horizons)}")
    cfgs = sorted((run / "configs").glob("config.base_s_adm___*.yaml"))
    cfg_years = {
        int(m.group(1))
        for c in cfgs
        if (m := re.search(r"___(\d{4})\.yaml$", c.name))
    }
    if missing := sorted(set(horizons) - cfg_years):
        rep.warn(sec, f"no per-horizon config snapshot for {missing}")
    if cfgs:
        base = cfgs[0].read_text().splitlines()
        for c in cfgs[1:]:
            diff = [l for a, l in zip(base, c.read_text().splitlines()) if a != l]
            odd = [l for l in diff if "planning_horizons" not in l]
            if odd:
                rep.fail(sec, f"{c.name} differs from {cfgs[0].name} beyond planning_horizons",
                         "\n".join(odd[:6]))
        else:
            rep.ok(sec, "all horizon configs identical apart from planning_horizons")

        text = cfgs[0].read_text()
        for key, why in (
            ("heat_stock_age_profile", "inherited heat-pump stock over-ages; HP capacity falls 2025→2030"),
            ("bev_natural_charging_split", "EV three-profile split inactive"),
            ("local_bev_dsm", "Elia natural/local charging weights inactive"),
        ):
            if key not in text:
                rep.warn(sec, f"`{key}` absent from the effective config", why)
        m = re.search(r"resolution_sector:\s*(\S+)", text)
        if m:
            rep.info(sec, f"clustering.temporal.resolution_sector = {m.group(1)}")
        m = re.search(r"times_file:\s*(\S+)", text)
        if m:
            rep.info(sec, f"sector.times_file = {m.group(1)}")
        m = re.search(r"default_cutout:\s*\"?([\w\-]+)", text)
        y_cut = re.search(r"europe-(\d{4})", m.group(1)) if m else None
        m2 = re.search(r"start:\s*\"(\d{4})", text)
        if y_cut and m2:
            if y_cut.group(1) == m2.group(1):
                rep.ok(sec, f"weather year consistent ({m2.group(1)})")
            else:
                rep.fail(sec, "snapshots year != cutout year",
                         f"snapshots {m2.group(1)} vs cutout {y_cut.group(1)}")
    return meta


# --------------------------------------------------------------------------- #
# level 1 — solver
# --------------------------------------------------------------------------- #

def check_solver(run: Path, rep: Report, horizons: tuple[int, ...]) -> None:
    sec = "1 · solve"
    for y in horizons:
        log = run / "logs" / f"base_s_adm___{y}_solver.log"
        if not log.exists():
            rep.fail(sec, f"{y}: solver log missing")
            continue
        txt = log.read_text(errors="ignore")
        m = re.search(r"Optimal objective\s+([-\d.e+]+)", txt)
        if m:
            rep.ok(sec, f"{y}: Optimal objective {float(m.group(1)):.6e}")
        else:
            rep.fail(sec, f"{y}: no 'Optimal objective' in the solver log")
        if re.search(r"^Crossover\s+0", txt, re.M):
            rep.info(sec, f"{y}: Crossover 0 — interior solution; individual values carry "
                          "solver-tolerance noise, do not read 3 significant figures")
        warns = sorted(set(re.findall(r"Warning: Model contains ([\w ]+)", txt)))
        if warns:
            rep.warn(sec, f"{y}: Gurobi conditioning warnings", ", ".join(warns))
        m = re.search(r"Bounds range\s+\[([^\]]+)\]", txt)
        if m:
            rep.info(sec, f"{y}: bounds range [{m.group(1)}]")


# --------------------------------------------------------------------------- #
# level 2 — soft link
# --------------------------------------------------------------------------- #

def times_demands(run: Path, scenario: str, year: int) -> pd.Series | None:
    """Locate resources/<prefix>/<scenario>/wallon_demands_<year>.csv for this run."""
    root = Path.cwd()
    cands = list((root / "resources").glob(f"*/{scenario}/wallon_demands_{year}.csv"))
    cands += list((root / "resources").glob(f"{scenario}/wallon_demands_{year}.csv"))
    cands += [run / f"resources/wallon_demands_{year}.csv"]
    for c in cands:
        if c.exists():
            return pd.read_csv(c, index_col=0)["TWh"]
    return None


def check_softlink(nets, run: Path, scenario: str, rep: Report) -> None:
    sec = "2 · TIMES soft link"
    missing = False
    for y, n in nets.items():
        T = times_demands(run, scenario, y)
        if T is None:
            missing = True
            continue
        ld = n.loads[n.loads.bus.map(n.buses.location) == WAL]

        # --- 2.2 EV identity
        eff = 0.9
        flex = ld.index[ld.carrier == "land transport EV"]
        infl = ld.index[ld.carrier == "land transport EV inflexible"]
        grid = (load_energy(n, flex) / eff + load_energy(n, infl)) / 1e6
        ref = float(T.get("electricity road", np.nan))
        if ref and not np.isnan(ref):
            dev = grid / ref - 1
            msg = f"{y}: PyPSA {grid:.3f} TWh vs TIMES {ref:.3f} ({dev:+.2%})"
            if abs(dev) <= 0.001:
                rep.ok(sec, "EV grid draw = TIMES `electricity road` — " + msg)
            elif abs(dev - 0.0556) < 0.004:
                rep.fail(sec, "EV charger loss counted on the flexible branch only — " + msg,
                         "docs/ev-charging-softlink.md §3")
            elif abs(dev - 0.11) < 0.01:
                rep.fail(sec, "EV charger loss double-counted — " + msg,
                         "docs/ev-charging-softlink.md §3.1")
            else:
                rep.warn(sec, "EV grid draw deviates from TIMES — " + msg)

        # --- 2.3 the other transferred carriers
        for carrier, (rows, tol) in SOFTLINK_MAP.items():
            names = ld.index[ld.carrier == carrier]
            if not len(names):
                continue
            have = load_energy(n, names) / 1e6
            want = float(sum(T.get(r, 0.0) for r in rows))
            if want == 0:
                continue
            dev = have / want - 1
            msg = f"{y}: {carrier} {have:.3f} vs TIMES {want:.3f} ({dev:+.2%})"
            (rep.ok if abs(dev) <= tol else rep.warn)(sec, msg)

        # --- total electricity, measured where TIMES measures it
        #
        # Every term is brought to the *grid* side, because that is the side
        # TIMES reports: `electricity road` is metered at the charger input, so
        # the flexible EV load — which PyPSA books behind the charger, on the EV
        # battery bus — is grossed back up by BEV_CHARGE_EFFICIENCY.  Loads with
        # no TIMES row are excluded from the comparison and reported separately,
        # so a real modelling assumption cannot pass as a matched demand.
        elec_rows = ["total electricity residential", "total electricity services",
                     "electricity road", "electricity rail", "electricity",
                     "total agriculture electricity", "residential cooking electricity"]
        want = float(sum(T.get(r, 0.0) for r in elec_rows))
        ebuses = n.buses.index[(n.buses.location == WAL)
                               & n.buses.carrier.isin(["AC", "low voltage", "EV battery"])]
        eloads = n.loads.loc[n.loads.index.intersection(
            n.loads.index[n.loads.bus.isin(ebuses)])]
        flex = eloads.index[eloads.carrier == "land transport EV"]
        unmatched = eloads.index[eloads.carrier.isin(UNMATCHED_ELEC_CARRIERS)]
        matched = eloads.index.difference(unmatched)
        charger_loss = load_energy(n, flex) / 1e6 * (1 / BEV_CHARGE_EFFICIENCY - 1)
        outside = load_energy(n, unmatched) / 1e6
        have = load_energy(n, matched) / 1e6 + charger_loss
        dev = have / want - 1 if want else np.nan
        msg = f"{y}: BEWAL electric load {have:.3f} TWh vs TIMES total {want:.3f} ({dev:+.2%})"
        detail = (f"grid side: +{charger_loss:.3f} TWh of BEV charger loss added back; "
                  f"{outside:.3f} TWh excluded as having no TIMES row "
                  f"({', '.join(UNMATCHED_ELEC_CARRIERS)})")
        (rep.ok if abs(dev) <= 0.005 else rep.warn)(sec, msg, detail)
        if outside:
            rep.info(sec, f"{y}: BEWAL electricity outside the TIMES rows "
                          f"{outside:.3f} TWh ({outside / want:+.2%} of the TIMES total)",
                     ", ".join(UNMATCHED_ELEC_CARRIERS))

    if missing:
        rep.warn(sec, "wallon_demands_<year>.csv not found — soft-link checks skipped",
                 "expected under resources/<prefix>/<scenario>/")

    # --- 2.4 heat-pump capacity trajectory (MW at bus0 = heat, see checklist 4.4)
    caps = {}
    for y, n in nets.items():
        hp = n.links[n.links.carrier.str.contains("heat pump", na=False)]
        hp = hp[(hp.bus0.map(n.buses.location) == WAL) | (hp.bus1.map(n.buses.location) == WAL)]
        caps[y] = hp.p_nom_opt.sum()
    s = pd.Series(caps)
    txt = ", ".join(f"{y}: {v:,.0f}" for y, v in s.items())
    if len(s) > 1 and s.diff().dropna().lt(0).any():
        drops = [f"{a}->{b}" for a, b in zip(s.index[:-1], s.index[1:]) if s[b] < s[a]]
        rep.warn(sec, "BEWAL heat-pump capacity falls across a horizon step (" + ", ".join(drops) + ")",
                 f"MW: {txt}\ncheck existing_capacities.heat_stock_age_profile; under option B' this "
                 "may instead be the pinned peak — read heat delivered, not capacity")
    else:
        rep.ok(sec, f"BEWAL heat-pump capacity non-decreasing (MW: {txt})")

    check_heat_profile_fidelity(run, scenario, rep, sec)


#: A pinned heat group that misses this share of its TIMES profile is not a
#: rounding residual; the mix the soft link exists to transfer did not transfer.
HEAT_FIDELITY_TOL = 0.02


def check_heat_profile_fidelity(run: Path, scenario: str, rep: Report, sec: str) -> None:
    """2.5 — did the solve deliver the TIMES heat mix, group by group?

    Option B' pins each group's hourly profile and lets the absorber (the heat
    pump) take whatever the others could not deliver, priced at
    ``profile.penalty``. That design makes the *total* decentral heat close
    exactly whatever happens, so every aggregate check passes even when a group
    was bought out entirely — 2040 delivered 12 % of its pinned decentral
    biomass-boiler heat and the review still read "pass with caveats", because
    the number it looked at was the sum of |gaps| over groups (which the
    absorber makes meaningless) rather than the worst group.
    """
    targets = Path.cwd() / "resources"
    candidates = list(targets.glob(f"*/{scenario}")) + [targets / scenario, run / "resources"]
    targets_dir = next((c for c in candidates if c.is_dir()), None)
    profiles_dir = run / "heating_profiles"
    if targets_dir is None or not profiles_dir.is_dir():
        rep.info(sec, "2.5 heat-profile fidelity not checked",
                 "needs <run>/heating_profiles/ and resources/<prefix>/<scenario>/; "
                 "option B' writes the first only when `sector.times_heat.profile` is on")
        return
    try:
        from scripts.walloon_scripts.check_heat_profile_fidelity import fidelity_frame

        frame = fidelity_frame(run / "networks", profiles_dir, targets_dir)
    except Exception as exc:  # noqa: BLE001 - a diagnostic must not stop the review
        rep.warn(sec, "2.5 heat-profile fidelity could not be computed", str(exc))
        return
    if frame.empty:
        rep.info(sec, "2.5 heat-profile fidelity: no pinned groups found")
        return
    share = (frame["energy gap TWh"].abs() / frame["pinned TWh"].replace(0.0, np.nan))
    frame = frame.assign(share=share)
    residual = frame.groupby(["year", "bus"])["energy gap TWh"].sum().abs().max()
    rep.ok(sec, f"2.5 decentral heat load closes on every (year, bus) "
                f"(largest signed residual {residual:.2e} TWh)")
    # Only shortfalls are findings. The absorber is *supposed* to over-deliver:
    # its surplus is the mirror image of the shortfalls on the same bus, so
    # flagging it too would double-report one substitution.
    short = frame[(frame["energy gap TWh"] < 0) & (frame["share"] > HEAT_FIDELITY_TOL)]
    short = short.sort_values("share", ascending=False)
    if short.empty:
        worst = frame.loc[frame["share"].idxmax()]
        rep.ok(sec, f"2.5 every TIMES heat group within {HEAT_FIDELITY_TOL:.0%} of its "
                    f"profile (worst {worst['group']} {worst['bus']} {worst['year']}: "
                    f"{worst['share']:.2%})")
        return
    detail = "\n".join(
        f"{row['year']} {row['group']} on {row['bus']}: {row['realised TWh']:.4f} of "
        f"{row['pinned TWh']:.4f} TWh_th pinned ({row['share']:.1%} undelivered)"
        for _, row in short.iterrows()
    )
    rep.warn(sec, f"2.5 {len(short)} TIMES heat group(s) delivered less than "
                  f"{1 - HEAT_FIDELITY_TOL:.0%} of their profile "
                  f"({short['energy gap TWh'].abs().sum():.3f} TWh_th in total)",
             detail + "\n"
             "the absorber (heat pump) took the difference, so the heat load still "
             "closes and every aggregate check passes — read this as a mix that did "
             "not transfer, and check whether the fuel it needed existed at all "
             "(BEWAL `e_sum_max`, the EU `biomass limit` shadow price, the country "
             "CO2 cap). The solve log's `report_relaxed_profiles` line says what the "
             "relaxation cost.")


# --------------------------------------------------------------------------- #
# level 3 — accounting identities
# --------------------------------------------------------------------------- #

def check_identities(nets, rep: Report, full: bool) -> None:
    sec = "3 · accounting"
    carriers = ["AC", "low voltage", "EV battery"]
    if full:
        carriers += ["H2", "gas", "solid biomass", "biogas",
                     "rural heat", "urban decentral heat", "urban central heat"]
    for y, n in nets.items():
        for bc in carriers:
            buses = n.buses.index[(n.buses.location == WAL) & (n.buses.carrier == bc)]
            if not len(buses):
                continue
            s = bus_balance(n, buses)
            resid = s.sum() / 1e6
            gross = s[s > 0].sum() / 1e6
            rel = abs(resid) / gross if gross else 0.0
            msg = f"{y} BEWAL '{bc}': residual {resid:+.4f} TWh on {gross:.1f} TWh gross ({rel:.2%})"
            if rel < 1e-3:
                rep.ok(sec, msg)
            elif rel < 5e-3:
                rep.warn(sec, msg)
            else:
                rep.fail(sec, msg, "a link port (bus2/bus3, efficiency2/3) is probably unaccounted")

        # Belgium-wide electricity
        beb = n.buses.index[n.buses.location.isin(BE_NODES)
                            & n.buses.carrier.isin(["AC", "low voltage"])]
        s = bus_balance(n, beb)
        gross = s[s > 0].sum() / 1e6
        rel = abs(s.sum() / 1e6) / gross if gross else 0
        msg = f"{y} Belgium AC+LV: residual {s.sum()/1e6:+.4f} TWh on {gross:.1f} TWh gross ({rel:.2%})"
        (rep.ok if rel < 5e-3 else rep.warn)(sec, msg)

    # annual-energy limits
    for y, n in nets.items():
        for car in ANNUAL_ENERGY_CARRIERS:
            g = n.generators[(n.generators.bus.map(n.buses.location) == WAL)
                             & (n.generators.carrier == car)]
            if not len(g) or "e_sum_max" not in g:
                continue
            used = n.generators_t.p[g.index].mul(
                n.snapshot_weightings.generators, axis=0).sum().sum() / 1e6
            cap = g.e_sum_max.sum() / 1e6
            if not np.isfinite(cap):
                continue
            msg = f"{y} BEWAL {car}: {used:.3f} TWh used of e_sum_max {cap:.3f} TWh"
            if used <= cap * 1.001:
                rep.ok(sec, msg)
            else:
                rep.fail(sec, msg, "annual-energy potential exceeded")


def _annual_twh(n, frame, names) -> float:
    if not len(names):
        return 0.0
    known = names.intersection(frame.columns)
    if not len(known):
        return 0.0
    return float(frame[known].mul(n.snapshot_weightings.generators, axis=0).sum().sum()) / 1e6


def bev_sankey_terms(n, node: str = WAL) -> dict[str, float] | None:
    """
    TWh terms of the energy-Sankey BEV node, reconstructed from the network.

    Inflows the report must draw into BEV: charger delivery (smart) plus the
    inflexible load (natural). Outflows: both EV loads plus V2G energy leaving
    the fleet battery.  The two sides differ by exactly the natural-charging
    volume when that inflow is omitted — the 2026-08-18 BEWAL hole.
    """
    loc = n.buses.location == node
    is_fleet = n.buses.carrier.astype(str).str.lower().str.contains("ev battery", na=False)
    fleet = n.buses.index[loc & is_fleet]
    if not len(fleet):
        return None
    ld = n.loads[n.loads.bus.map(n.buses.location) == node]
    flex = ld.index[ld.carrier == "land transport EV"]
    infl = ld.index[ld.carrier == "land transport EV inflexible"]
    charge = n.links.index[n.links.bus1.isin(fleet)]
    v2g = n.links.index[n.links.bus0.isin(fleet)]
    smart = -_annual_twh(n, n.links_t.p1, charge)
    natural = load_energy(n, infl) / 1e6 if len(infl) else 0.0
    demand = (load_energy(n, flex) if len(flex) else 0.0) / 1e6 + natural
    v2g_out = _annual_twh(n, n.links_t.p0, v2g)
    return {
        "smart": smart,
        "natural": natural,
        "demand": demand,
        "v2g": v2g_out,
        "in": smart + natural,
        "out": demand + v2g_out,
    }


def _energy_graph_imbalances(run: Path, nets: dict):
    """Recompute the pypsa2html energy graph for BEWAL; None if unavailable."""
    from pypsa2html.datafiles import load_taxonomy
    from pypsa2html.extract.flows import energy_flows
    from pypsa2html.indicators import (
        _close_energy_graph,
        _graph,
        flows_from_long,
        graph_imbalances,
    )
    from pypsa2html.nodes import NodeResolver, build_node_set, detect_locations

    class _Nets:
        def __init__(self, data):
            self._data = data

        @property
        def horizons(self):
            return sorted(self._data)

        def __contains__(self, h):
            return h in self._data

        def __getitem__(self, h):
            return self._data[h]

    n0 = nets[min(nets)]
    detected = detect_locations(n0)
    resources = Path(str(run.resolve()).replace("/results/", "/resources/"))
    ctx = SimpleNamespace(
        taxonomy=load_taxonomy(),
        nodes=build_node_set(
            detected, include=detected, labels={}, focus=WAL,
            aggregate_code="ALL", aggregate_label="All",
        ),
        networks=_Nets(nets),
        results_dir=run,
        resources_dir=resources if resources.exists() else run,
        year_columns=[str(y) for y in sorted(nets)],
        horizons=sorted(nets),
        _files={},
        config=SimpleNamespace(
            model=SimpleNamespace(flow_threshold=0.0, clusters="adm", base_year=None),
            raw={},
        ),
    )
    ctx.resolver = lambda horizon, _n=nets: NodeResolver(_n[horizon], "location")
    ctx.is_aggregate = lambda node: node == "ALL"
    ctx.is_study_wide = lambda node: node == "ALL"
    ctx.members_of = lambda node: None
    ctx.locations_for = lambda node: None if node == "ALL" else [node]
    ctx.read_csv = lambda *a, **k: None
    ctx.cost = lambda *a, default=float("nan"), **k: default
    ctx.horizon_weights = lambda: pd.Series(1.0, index=sorted(nets))

    def component_index(horizon, component, node, *, bus_attr=None):
        resolver = ctx.resolver(horizon)
        locations = ctx.locations_for(node)
        static = getattr(nets[horizon], component)
        if locations is None:
            return static.index
        if component == "links" and bus_attr is None and resolver.strategy == "location":
            assigned = resolver.first_real_link_nodes()
            return static.index[assigned.isin(locations)]
        return resolver.select_locations(component, locations, bus_attr=bus_attr)

    ctx.component_index = component_index
    energy = energy_flows(ctx, WAL)
    values = flows_from_long(energy, ctx.year_columns)
    flows = _graph(
        values, ctx.taxonomy.processes_energy, ctx.taxonomy.rename_map(),
        what="energy flows",
    )
    flows = _close_energy_graph(ctx, WAL, flows)
    return graph_imbalances(flows, ctx.taxonomy)


def check_sankey_nodes(nets, run: Path, rep: Report) -> None:
    """Energy-Sankey transformation nodes must balance (level 3)."""
    sec = "3 · Sankey node balance"
    for y, n in nets.items():
        terms = bev_sankey_terms(n)
        if terms is None:
            continue
        split = (
            f"smart {terms['smart']:.3f} + natural {terms['natural']:.3f} TWh in; "
            f"EV demand {terms['demand']:.3f} + V2G {terms['v2g']:.3f} TWh out"
        )
        gap = terms["out"] - terms["in"]
        msg = f"{y} BEWAL BEV node: {split}; gap {gap:+.3f} TWh"
        if abs(gap) < 0.05:
            rep.ok(sec, msg)
        elif abs(gap) < 0.2:
            rep.warn(sec, msg)
        else:
            rep.fail(
                sec, msg,
                "inflows must be Smart charging (BEV charger) plus Natural charging "
                "(land transport EV inflexible). A hole equal to the natural volume "
                "means that inflow is missing from the Sankey — the EV-battery bus "
                "can still close. See docs/run-review-checklist.md level 3.",
            )

    try:
        imb = _energy_graph_imbalances(run, nets)
    except ImportError:
        rep.info(sec, "pypsa2html not installed — energy-graph node balance skipped")
        return
    except Exception as exc:
        logger.warning("pypsa2html energy graph failed: %s", exc, exc_info=True)
        rep.warn(sec, f"pypsa2html energy graph not recomputed ({type(exc).__name__}: {exc})")
        return

    if imb is None or imb.empty:
        rep.ok(sec, "pypsa2html energy graph: every primary/secondary/final node balances")
        return
    # Storage-class nodes have no trade residual to hide a hole behind; a gap
    # here is the BEV-style mapping bug. Other holes (biomass prod on a
    # regional node, DAC, DH) currently WARN so they stay visible without
    # drowning the check that just bit us.
    storage = {"bev_se", "batt_se", "tes_se"}
    for row in imb.itertuples(index=False):
        msg = (
            f"{row.year} {row.node}: in {row.incoming:.3f} out {row.outgoing:.3f} "
            f"gap {row.gap:+.3f} TWh"
        )
        if row.node in storage:
            detail = (
                "a transformation node in the energy Sankey must conserve energy. "
                "For bev_se, the missing inflow is Natural charging."
            )
            rep.fail(sec, msg, detail)
        else:
            rep.warn(sec, msg, "open the energy Sankey and check this node")


# --------------------------------------------------------------------------- #
# level 4 — constraints
# --------------------------------------------------------------------------- #

REN_AGG = {"offwind-ac": "offwind-all", "offwind-dc": "offwind-all",
           "offwind-float": "offwind-all", "offwind": "offwind-all",
           "solar": "solar-all", "solar-utility": "solar-all",
           "solar-hsat": "solar-all", "solar rooftop": "solar-all",
           "nuclear": "nuclear-all", "nuclear (SMR)": "nuclear-all"}
LINK_AGG = {"nuclear-all", "CCGT", "CCGT CC", "CCGT-all"}


def check_agg_limits(nets, agg_file: Path, rep: Report) -> None:
    sec = "4.1 · aggregate capacity limits"
    if not agg_file or not agg_file.exists():
        rep.warn(sec, f"limits file not found ({agg_file}) — skipped")
        return
    agg = pd.read_csv(agg_file, index_col=[0, 1], header=[0, 1])
    tols = _corridor_tolerance_series(agg)
    n_wide = int((tols > 0).sum())
    rep.info(sec, f"file: {agg_file}"
             + (f" ({n_wide} rows with a corridor tolerance)" if n_wide else ""))

    # a 10x-out-of-line value in a row is almost always a typo
    for (region, car), row in agg.iterrows():
        vals = pd.to_numeric(row.xs("min", level=1), errors="coerce").dropna()
        if len(vals) < 3:
            continue
        med = vals[vals > 0].median()
        if not med or np.isnan(med):
            continue
        odd = vals[vals > 8 * med]
        for yr, v in odd.items():
            rep.warn(sec, f"suspicious value in the limits file: {region}/{car} {yr} min = {v:,.0f}",
                     f"other years median {med:,.0f} — verify this is not a decimal typo")

    for y, n in nets.items():
        g = n.generators.copy()
        g["node"] = g.bus.map(n.buses.location)
        g["cg"] = g.carrier.replace(REN_AGG)
        l = n.links.copy()
        l["node"] = l.bus1.map(n.buses.location)
        l["cg"] = l.carrier.replace(REN_AGG)

        for (region, car) in agg.index:
            if (str(y), "max") not in agg.columns:
                continue
            cap = pd.to_numeric(pd.Series([agg.loc[(region, car), (str(y), "max")]]),
                                errors="coerce").iloc[0]
            if not np.isfinite(cap):
                continue
            nodes = list(BE_NODES) if region == "BE" else [region]
            if car in LINK_AGG:
                s = l[l.node.isin(nodes) & (l.cg == car)]
                if not len(s):
                    continue
                tot = float((s.p_nom_opt * s.efficiency).sum())
                ext = float((s[s.p_nom_extendable].p_nom_opt
                             * s[s.p_nom_extendable].efficiency).sum())
                unit = "MW_e"
            else:
                s = g[g.node.isin(nodes) & (g.cg == car)]
                if not len(s):
                    continue
                tot = float(s.p_nom_opt.sum())
                ext = float(s[s.p_nom_extendable].p_nom_opt.sum())
                unit = "MW"
            tol = float(tols.reindex([(region, car)]).fillna(0.0).iloc[0])
            allowed = allowed_agg_max(cap, tol)
            extra = (f", +{100 * tol:.2f}% corridor → {allowed:,.0f}" if tol > 0 else "")
            msg = (f"{y} {region}/{car}: total {tot:,.0f} {unit} vs max {cap:,.0f} "
                   f"(extendable tranche {ext:,.0f}{extra})")
            # + 1 MW: a zero cap against barrier dust (DE/LU nuclear "0 vs 0") is no breach
            if tot <= allowed * (1.0 + AGG_SOLVER_NOISE) + 1.0:
                rep.ok(sec, msg)
            elif abs(ext - cap) < max(1.0, 0.001 * cap):
                rep.fail(sec, "cap bound the EXTENDABLE tranche only — " + msg,
                         "add_CCL_constraints does not subtract existing capacity from the "
                         "generator `max` RHS, so a myopic cap resets every horizon "
                         "(docs/run-review-checklist.md §4.1)")
            else:
                rep.fail(sec, "aggregate max exceeded — " + msg)


def check_potentials(nets, pot_file: Path, rep: Report) -> None:
    sec = "4.2 · Walloon potentials"
    if not pot_file or not pot_file.exists():
        rep.warn(sec, f"{pot_file} not found — skipped")
        return
    pot = pd.read_csv(pot_file)
    pot = pot[pot.bus == WAL]
    for _, r in pot[pot.parameter == "p_nom_max"].iterrows():
        y = int(r.year)
        if y not in nets:
            continue
        n = nets[y]
        g = n.generators[(n.generators.bus.map(n.buses.location) == WAL)
                         & (n.generators.carrier == r.technology)]
        if not len(g):
            continue
        tot, ext = float(g.p_nom_opt.sum()), float(g[g.p_nom_extendable].p_nom_opt.sum())
        cap = float(r.value)
        msg = f"{y} BEWAL {r.technology}: total {tot:,.0f} MW vs p_nom_max {cap:,.0f} (extendable {ext:,.0f})"
        # The row is a fleet cap (the land-use constraint subtracts what stands).
        # A cap below the standing fleet is a data question, not a breach by the
        # solve: nothing new can be built (BEWAL ground PV 2025/2030: 200 MW
        # against 897 MW standing, 18 Dec 2026).
        ext_g = g[g.p_nom_extendable]
        standing = float(g[~g.p_nom_extendable].p_nom_opt.sum() + ext_g.p_nom_min.fillna(0.0).sum())
        new = float((ext_g.p_nom_opt - ext_g.p_nom_min.fillna(0.0)).clip(lower=0.0).sum())
        if standing > cap * 1.001 and new <= 1.0:
            rep.warn(sec, "potential below the standing fleet — " + msg,
                     f"{standing:,.0f} MW stand, so no new build is possible this horizon; "
                     f"check the p_nom_max row of {pot_file.name}")
        elif tot <= cap * 1.001:
            rep.ok(sec, msg)
        elif abs(ext - cap) < max(1.0, 0.001 * cap):
            rep.fail(sec, "potential bound the extendable vintage only — " + msg,
                     "per-vintage p_nom_max lets the cap reset at every myopic horizon")
        else:
            rep.fail(sec, "Walloon potential exceeded — " + msg)

    for _, r in pot[(pot.parameter == "p_nom_min") & (pot.technology == "CCGT")].iterrows():
        y = int(r.year)
        if y not in nets:
            continue
        n = nets[y]
        s = links_to(nets[y], WAL, "CCGT")
        if not len(s):
            continue
        ext = float((s[s.p_nom_extendable].p_nom_opt * s[s.p_nom_extendable].efficiency).sum())
        tot = float((s.p_nom_opt * s.efficiency).sum())
        floor = float(r.value)
        msg = f"{y} BEWAL CCGT: total {tot:,.0f} MW_e (extendable {ext:,.0f}) vs p_nom_min {floor:,.0f}"
        if abs(ext - floor) < max(1.0, 0.01 * floor):
            rep.warn(sec, "CCGT floor re-imposed on the new vintage — " + msg,
                     "a floor meant for the total adds `floor` MW_e of NEW capacity at every horizon")
        else:
            rep.ok(sec, msg)


def _border_branches(n, code_a: str, code_b: str):
    """AC lines and DC links between two locations, matched either way round."""
    def sides(df):
        left = df.bus0.map(n.buses.location).fillna(df.bus0)
        right = df.bus1.map(n.buses.location).fillna(df.bus1)
        a, b = left.eq(code_a) | left.str.startswith(code_a), right.eq(code_b) | right.str.startswith(code_b)
        c, d = left.eq(code_b) | left.str.startswith(code_b), right.eq(code_a) | right.str.startswith(code_a)
        return df[(a & b) | (c & d)]

    lines = sides(n.lines)
    links = sides(n.links[n.links.carrier.eq("DC")]) if not n.links.empty else n.links.iloc[0:0]
    return lines, links


def _forward_links(links):
    """Drop the mirrored half of each DC interconnector.

    `prepare_sector_network` duplicates every DC link with a `-reversed` twin of
    the same `p_nom`, so summing the frame counts each corridor twice.
    """
    if links.empty:
        return links
    if "reversed" in links:
        return links[~links["reversed"].fillna(False).astype(bool)]
    return links[~links.index.str.contains("reversed")]


def _usable_capacity(n, lines, links) -> tuple[float, float]:
    """(usable MW, nominal MW) of a corridor, honouring the AC N-1 derating."""
    dc = float(_forward_links(links).p_nom_opt.sum())
    usable = float((lines.s_nom_opt * lines.s_max_pu).sum()) + dc
    nominal = float(lines.s_nom_opt.sum()) + dc
    return usable, nominal


def _congestion(n, lines, links) -> tuple[float, float]:
    """(share of hours at the limit, congestion rent in MEUR) of a corridor."""
    w = n.snapshot_weightings.objective
    total = float(w.sum())
    if total == 0:
        return 0.0, 0.0

    prices = n.buses_t.marginal_price
    at_cap = pd.Series(False, index=n.snapshots)
    rent = 0.0

    def _rent(bus0, bus1, flow):
        if prices.empty or bus0 not in prices or bus1 not in prices:
            return 0.0
        return float(((prices[bus1] - prices[bus0]).abs() * flow.abs() * w).sum() / 1e6)

    if not lines.empty:
        s_max_pu = n.get_switchable_as_dense("Line", "s_max_pu")
        for name in lines.index:
            if name not in n.lines_t.p0:
                continue
            flow = n.lines_t.p0[name]
            cap = s_max_pu[name] * n.lines.at[name, "s_nom_opt"]
            at_cap |= (cap > 0) & (flow.abs() >= cap * (1 - CONGESTION_TOL))
            rent += _rent(lines.at[name, "bus0"], lines.at[name, "bus1"], flow)

    for name in _forward_links(links).index:
        if name not in n.links_t.p0:
            continue
        flow = n.links_t.p0[name]
        cap = float(links.at[name, "p_nom_opt"])
        at_cap |= (cap > 0) & (flow.abs() >= cap * (1 - CONGESTION_TOL))
        rent += _rent(links.at[name, "bus0"], links.at[name, "bus1"], flow)

    return float(w[at_cap].sum()) / total, rent


def check_ntc(nets, ntc_dir: Path, rep: Report) -> None:
    """NTCs are ceilings on *usable* capacity, so check they are not exceeded.

    They used to be written straight into `s_nom`, which the AC N-1 derating
    then cut to 70 %, so the check demanded equality and reported the shortfall.
    `set_NTCs.apply_ntc_limits` now caps `s_nom_max` at `NTC / s_max_pu`
    instead: the corridor may come out anywhere up to the NTC, and only
    exceeding it is a defect. The build-out fraction and the congestion are
    reported so an undersized ceiling is still visible.
    """
    sec = "4.3 · interconnection / NTC"
    iso = {"DE": "DEU", "FR": "FRA", "GB": "GBR", "LU": "LUX", "NL": "NLD"}
    for y, n in nets.items():
        f = ntc_dir / f"ntc_{y}.csv"
        if not f.exists():
            rep.warn(sec, f"{f.name} missing — skipped")
            continue
        pairs = read_ntc_pairs(f)

        for c, code in iso.items():
            pair = tuple(sorted(["BEL", code]))
            if pair not in pairs.index:
                continue
            want = float(pairs[pair])
            if want == 0:
                continue

            lines, links = _border_branches(n, "BE", c)
            if lines.empty and links.empty:
                rep.warn(sec, f"{y} BE-{c}: no branches found in the network")
                continue
            usable, nominal = _usable_capacity(n, lines, links)
            hours, rent = _congestion(n, lines, links)

            msg = (f"{y} BE-{c}: cap {want:,.0f} MW | usable {usable:,.0f} "
                   f"({usable / want:.0%}) | nominal {nominal:,.0f} | "
                   f"at limit {hours:.0%} of hours | rent {rent:,.0f} MEUR")
            if usable > want * 1.02:
                rep.fail(sec, "usable capacity exceeds the NTC cap — " + msg,
                         "apply_ntc_limits sets s_nom_max = NTC / s_max_pu; a breach "
                         "means something rewrote s_nom_max after it ran")
            else:
                rep.ok(sec, msg)

        # Zonal runs (walloon_zones): the zone corridors replace the region-pair
        # NTC rows by design, so those caps do not apply; each corridor is checked
        # against its own bounds instead.
        zonal = is_zonal(n)
        if zonal:
            check_zone_corridors(n, y, rep, sec)

        # internal Belgian corridors: capped in the same file, or left to
        # lines.max_extension if no row exists
        for a, b in (("BEWAL", "BEVLG"), ("BEWAL", "BEBRU"), ("BEBRU", "BEVLG")):
            lines, links = _border_branches(n, a, b)
            if lines.empty and links.empty:
                continue
            usable, nominal = _usable_capacity(n, lines, links)
            hours, rent = _congestion(n, lines, links)
            pair = tuple(sorted([a, b]))
            want = float(pairs[pair]) if pair in pairs.index else float("nan")
            cap = f"cap {want:,.0f} MW" if want == want else "no cap row"
            msg = (f"{y} {a}-{b}: {cap} | usable {usable:,.0f} | "
                   f"at limit {hours:.0%} of hours | rent {rent:,.0f} MEUR")
            if zonal:
                msg = msg.replace(cap, cap + " (region-pair cap, not applied in the zonal grid)")
            if want == want and usable > want * 1.02 and not zonal:
                rep.fail(sec, "usable capacity exceeds the cap — " + msg)
            elif hours > 0.5:
                rep.warn(sec, "internal corridor saturated over half the year — " + msg,
                         "raise its row in data/walloon/ntc_<year>.csv if the "
                         "reinforcement is credible")
            else:
                rep.ok(sec, msg)


def is_zonal(n) -> bool:
    """A multinodal-Belgium network (walloon_zones): it has `BEZ ` zone corridors."""
    return bool(n.lines.index.str.startswith("BEZ ").any())


def check_zone_corridors(n, y, rep: Report, sec: str) -> None:
    """Zone corridors (`BEZ`, `BEZHV`) within their own bounds."""
    z = n.lines[n.lines.index.str.startswith(("BEZ ", "BEZHV "))]
    if z.empty:
        return
    over = z[z.s_nom_opt > z.s_nom_max.fillna(np.inf) * (1 + AGG_SOLVER_NOISE) + 1.0]
    under = z[z.s_nom_opt < z.s_nom_min.fillna(0.0) * (1 - AGG_SOLVER_NOISE) - 1.0]
    msg = (f"{y} zone corridors: {len(z)}, built {float((z.s_nom_opt - z.s_nom).clip(lower=0).sum()) / 1e3:.2f} GVA, "
           f"{int(z.s_nom_extendable.sum())} extendable")
    if len(over) or len(under):
        rep.fail(sec, "zone corridor outside its bounds — " + msg,
                 f"above s_nom_max: {list(over.index[:5])}; below s_nom_min: {list(under.index[:5])}")
    else:
        rep.ok(sec, msg)


def check_offshore_ceilings(nets, pot_file: Path, rep: Report) -> None:
    """Offshore wind per region / country against the `offwind` p_nom_max rows.

    Missing from earlier versions: scen_central_zbe_h35 built 9.77 GW of Belgian
    offshore in 2050 against a 6.27 GW ceiling and the review passed it (R1 there).
    The ceiling covers every vintage and every bus of the region (the island too).
    """
    sec = "4.2b · offshore ceilings"
    if not pot_file or not pot_file.exists():
        rep.warn(sec, f"{pot_file} not found — skipped")
        return
    pot = pd.read_csv(pot_file)
    pot = pot[(pot.technology == "offwind") & (pot.parameter == "p_nom_max")]
    for _, r in pot.iterrows():
        y = int(r.year)
        if y not in nets:
            continue
        n = nets[y]
        g = n.generators[n.generators.carrier.str.startswith("offwind")
                         & (n.generators.bus.map(n.buses.location) == r.bus)]
        tot, cap = float(g.p_nom_opt.sum()), float(r.value)
        msg = f"{y} {r.bus} offshore: {tot:,.0f} MW vs ceiling {cap:,.0f}"
        if tot <= cap * (1 + AGG_SOLVER_NOISE) + 1.0:
            rep.ok(sec, msg)
        else:
            rep.fail(sec, "offshore ceiling exceeded — " + msg)


def check_import_cap(nets, rep: Report) -> None:
    """Level 4.3b — the BEWAL electricity import cap (item 6a).

    Recomputes what the constraint measures rather than trusting it. Two
    quantities, AC lines plus both legs of every cross-region DC pair, counted
    as they *arrive* (line losses are booked half at each end, DC through
    ``efficiency``): the **annual net balance** (imports - exports; what the
    cap bounds since 2026-10-13, ``measure: net_annual``) and the older
    **hourly positive part** of the net inflow (``measure: hourly_positive``).
    The cap is exceeded only if the net balance is above it, which holds for
    both measures; the one that sits on the cap is reported as binding.
    Intra-Belgian flows count — TIMES-WAL's boundary is Wallonia, so
    electricity from Flanders is an import.
    """
    sec = "4.3b · electricity import cap (item 6a)"
    reported = False
    for y, n in nets.items():
        gc = n.global_constraints
        rows = gc[gc.index.str.startswith("import_limit_")] if len(gc) else gc.iloc[0:0]
        w = n.snapshot_weightings.generators
        loc = n.buses.location
        for name in rows.index:
            reported = True
            node = name[len("import_limit_"):]
            cap = float(rows.at[name, "constant"]) / 1e6
            mu = float(rows.at[name, "mu"]) if "mu" in rows.columns else float("nan")

            flows = []
            lines = n.lines
            l0, l1 = lines.bus0.map(loc), lines.bus1.map(loc)
            cross = lines[(l0 == node) ^ (l1 == node)]
            for name_l in cross.index:
                # -p1 is what reaches bus1, -p0 what reaches bus0: both are
                # already net of the half-loss PyPSA books at that end.
                arriving = (-n.lines_t.p1[name_l]) if l1[name_l] == node else (-n.lines_t.p0[name_l])
                flows.append(arriving)
            links = n.links
            k0, k1 = links.bus0.map(loc), links.bus1.map(loc)
            crossk = links[((k0 == node) ^ (k1 == node)) & links.carrier.isin(["DC"])]
            for name_k in crossk.index:
                arriving = (-n.links_t.p1[name_k]) if k1[name_k] == node else (-n.links_t.p0[name_k])
                flows.append(arriving)
            if not flows:
                rep.warn(sec, f"{y} {node}: cap {cap:.2f} TWh but no cross-region branch found")
                continue
            net = pd.concat(flows, axis=1).sum(axis=1)
            one_way = float(net.clip(lower=0).mul(w).sum()) / 1e6
            balance = float(net.mul(w).sum()) / 1e6
            msg = (f"{y} {node}: annual net balance {balance:+.2f} TWh vs cap {cap:.2f} "
                   f"| hourly-positive inflow {one_way:.2f} TWh | mu {mu:,.2f} EUR/MWh")
            if balance > cap * 1.001:
                rep.fail(sec, "import cap exceeded — " + msg)
            elif balance > cap * 0.999:
                rep.ok(sec, "binding (net balance) — " + msg)
            elif one_way > cap * 0.999:
                rep.ok(sec, "binding (hourly-positive measure) — " + msg)
            else:
                rep.ok(sec, msg)
    if not reported:
        rep.info(sec, "no `import_limit_*` GlobalConstraint — item 6a was off in this run")


def check_co2(nets, rep: Report) -> None:
    sec = "4.4 · CO2"
    for y, n in nets.items():
        gc = n.global_constraints
        if not len(gc):
            continue
        glob = gc.loc["CO2Limit"] if "CO2Limit" in gc.index else None
        per = gc[gc.index.str.startswith("co2_limit_per_country")]
        if glob is not None and len(per):
            s = per.constant.sum()
            if abs(s - glob.constant) / max(abs(glob.constant), 1) < 1e-4:
                rep.warn(sec, f"{y}: per-country caps sum EXACTLY to the global CO2Limit "
                              f"({s/1e6:,.1f} Mt) — both bind, so the effective carbon price is "
                              "the SUM of the two duals")
            mu_w = float(per.loc["co2_limit_per_countryBEWAL", "mu"]) if \
                "co2_limit_per_countryBEWAL" in per.index else np.nan
            eff = abs(float(glob.mu)) + abs(mu_w)
            rep.info(sec, f"{y}: effective BEWAL CO2 price = |{float(glob.mu):.1f}| + "
                          f"|{mu_w:.1f}| = {eff:.0f} EUR/t")
        for name in ("co2_sequestration_limit", "biomass limit", "unsustainable biomass limit",
                     "lv_limit"):
            if name in gc.index:
                r = gc.loc[name]
                binding = abs(float(r.mu)) > 1e-6
                rep.info(sec, f"{y}: {name} {r.sense} {float(r.constant):,.3e} "
                              f"mu={float(r.mu):,.2f} {'(BINDING)' if binding else ''}")


# --------------------------------------------------------------------------- #
# level 5/6 — cheap plausibility
# --------------------------------------------------------------------------- #

def check_plausibility(nets, rep: Report) -> None:
    sec = "5 · plausibility (BEWAL)"
    for y, n in nets.items():
        w = n.snapshot_weightings.generators
        g = n.generators[n.generators.bus.map(n.buses.location) == WAL]
        for car, (lo, hi) in CF_WINDOWS.items():
            s = g[g.carrier == car]
            cap = float(s.p_nom_opt.sum())
            if cap < 1.0:
                continue
            e = float(n.generators_t.p[s.index].mul(w, axis=0).sum().sum())
            cf = e / (cap * float(w.sum()))
            msg = f"{y} {car}: {cap:,.0f} MW, {e/1e6:.2f} TWh, CF {cf:.1%}"
            (rep.ok if lo <= cf <= hi else rep.warn)(sec, msg + f" (expected {lo:.0%}-{hi:.0%})")

        # heat-pump effective COP
        hp = n.links[n.links.carrier.str.contains("heat pump", na=False)]
        hp = hp[(hp.bus0.map(n.buses.location) == WAL) | (hp.bus1.map(n.buses.location) == WAL)]
        if len(hp):
            p0 = float(n.links_t.p0[hp.index].mul(n.snapshot_weightings.objective, axis=0).sum().sum())
            p1 = float(n.links_t.p1[hp.index].mul(n.snapshot_weightings.objective, axis=0).sum().sum())
            heat, elec = max(-p0, -p1), max(p0, p1)
            if elec > 0:
                cop = heat / elec
                msg = f"{y} BEWAL heat pumps: effective COP {cop:.2f} ({heat/1e6:.2f} TWh_th / {elec/1e6:.2f} TWh_e)"
                (rep.ok if 2.0 <= cop <= 4.5 else rep.warn)(sec, msg)

    # build rates
    sec2 = "5.2 · build rates (BEWAL)"
    steps = {2030: 5, 2040: 10, 2050: 10}
    prev = {2030: 2025, 2040: 2030, 2050: 2040}
    for car, limit in (("onwind", 300.0), ("solar", 400.0), ("solar-hsat", 400.0),
                       ("solar rooftop", 400.0)):
        caps = {}
        for y, n in nets.items():
            g = n.generators[(n.generators.bus.map(n.buses.location) == WAL)
                             & (n.generators.carrier == car)]
            caps[y] = float(g.p_nom_opt.sum())
        for y, dt in steps.items():
            if y not in caps or prev[y] not in caps:
                continue
            rate = (caps[y] - caps[prev[y]]) / dt
            if rate > limit:
                rep.warn(sec2, f"{car} {prev[y]}→{y}: +{rate:,.0f} MW/yr "
                               f"({caps[prev[y]]:,.0f} → {caps[y]:,.0f} MW)",
                         f"historical Walloon additions are well below {limit:,.0f} MW/yr")
    # zero-capital-cost degenerate capacities
    sec3 = "5.5 · degenerate (zero-capital-cost) capacities"
    y = max(nets)
    n = nets[y]
    l = n.links[(n.links.bus1.map(n.buses.location) == WAL)
                & (n.links.capital_cost.abs() < 1e-9)
                & (n.links.p_nom_opt > 50)]
    if len(l):
        s = l.groupby("carrier").p_nom_opt.sum().sort_values(ascending=False)
        rep.warn(sec3, f"{y}: capacities with capital_cost = 0 — not a result, do not plot",
                 s.round(0).to_string())


# --------------------------------------------------------------------------- #

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path, help="results/<prefix>/<scenario>")
    ap.add_argument("--full", action="store_true", help="add the slow per-bus balance sweep")
    ap.add_argument("--csv-only", action="store_true", help="skip everything needing the .nc files")
    ap.add_argument("--agg-limits", type=Path, default=None)
    ap.add_argument("--potentials", type=Path,
                    default=Path("data/walloon/custom_potentials.csv"))
    ap.add_argument("--ntc-dir", type=Path, default=Path("data/walloon"))
    ap.add_argument("--scenario", default=None)
    ap.add_argument("--horizons", type=int, nargs="+", default=None,
                    help="override the horizons discovered from the results tree")
    args = ap.parse_args(argv)

    logging.basicConfig(level=logging.WARNING)
    run = args.run
    if not run.exists():
        print(f"no such results tree: {run}", file=sys.stderr)
        return 2
    scenario = args.scenario or run.name

    rep = Report()
    horizons = tuple(args.horizons) if args.horizons else discover_horizons(run)
    check_provenance(run, rep, horizons)
    check_solver(run, rep, horizons)

    if not args.csv_only:
        import pypsa  # imported late so --csv-only works without a solver env

        nets = {}
        for y in horizons:
            p = run / "networks" / f"base_s_adm___{y}.nc"
            if p.exists():
                nets[y] = pypsa.Network(str(p))
            else:
                rep.fail("0 · provenance", f"solved network missing: {p.name}")
        if nets:
            check_softlink(nets, run, scenario, rep)
            check_identities(nets, rep, args.full)
            check_sankey_nodes(nets, run, rep)
            agg = args.agg_limits
            if agg is None:
                cfg = next((run / "configs").glob("config.*_*.yaml"), None)
                m = re.search(r"file:\s*(data/walloon/agg_p_nom_minmax_\S+\.csv)",
                              cfg.read_text()) if cfg else None
                agg = Path(m.group(1)) if m else None
            check_agg_limits(nets, agg, rep)
            check_potentials(nets, args.potentials, rep)
            check_offshore_ceilings(nets, args.potentials, rep)
            check_ntc(nets, args.ntc_dir, rep)
            check_import_cap(nets, rep)
            check_co2(nets, rep)
            check_plausibility(nets, rep)

    print(rep.render())
    print("\nJudgement calls (levels 5-8) stay with you — see docs/run-review-checklist.md")
    return 1 if rep.worst >= 2 else 0


if __name__ == "__main__":
    sys.exit(main())
