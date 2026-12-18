# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
# SPDX-FileCopyrightText: Open Energy Transition gGmbH
#
# SPDX-License-Identifier: MIT

import logging
from pathlib import Path

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

#: Build year of the new-build seed `<node> nuclear-<SEED_YEAR>` (base year).
SEED_YEAR = 2025

# Carriers treated as nuclear for the availability / must-run bounds.
# Retrofit links keep carrier ``nuclear``; the suffix is only on the name.
NUCLEAR_CARRIER_PREFIX = "nuclear"

# Default must-run margin, in per-unit of nameplate (percentage points).
# p_min_pu = p_max_pu - this. Not a fraction of the capacity factor.
DEFAULT_P_MIN_PU_MARGIN = 0.10


def _nuclear_index(static: pd.DataFrame) -> pd.Index:
    if static.empty or "carrier" not in static.columns:
        return pd.Index([])
    return static.index[static.carrier.str.startswith(NUCLEAR_CARRIER_PREFIX, na=False)]


def _resolve_data_path(spec: str) -> Path:
    path = Path(spec)
    if path.is_file():
        return path
    repo = Path(__file__).resolve().parents[2]
    alt = repo / spec
    if alt.is_file():
        return alt
    raise FileNotFoundError(
        f"nuclear p_max_pu file {spec!r} not found (cwd={Path.cwd()}, repo={repo})"
    )


def load_nuclear_p_max_pu(config: dict | None) -> pd.Series:
    """Country → availability from ``conventional.nuclear.p_max_pu``.

    The CSV is *not* 1.0: BE is 0.883, FR 0.616, GB 0.684, NL 0.901. A scalar
    in config is broadcast as a constant. Missing file → empty series (callers
    fall back to 1.0 per plant).
    """
    spec = ((config or {}).get("conventional") or {}).get("nuclear") or {}
    p_max = spec.get("p_max_pu", 1.0) if isinstance(spec, dict) else 1.0
    if isinstance(p_max, (int, float)):
        return pd.Series(dtype=float)
    try:
        table = pd.read_csv(_resolve_data_path(str(p_max)), index_col=0)
    except FileNotFoundError:
        logger.warning("Nuclear p_max_pu file %s is missing; using 1.0.", p_max)
        return pd.Series(dtype=float)
    series = table.iloc[:, 0].astype(float)
    series.index = series.index.astype(str)
    return series


def inflexible_nuclear_options(config: dict | None) -> dict:
    """``conventional.inflexible_nuclear`` — Walloon overlay, absent upstream."""
    opts = ((config or {}).get("conventional") or {}).get("inflexible_nuclear") or {}
    if not isinstance(opts, dict):
        return {}
    return opts


def _component_countries(n, names: pd.Index, component: str) -> pd.Series:
    """ISO country of each nuclear component via its electricity bus."""
    if component == "Link":
        buses = n.links.loc[names, "bus1"]
    else:
        buses = n.generators.loc[names, "bus"]
    if "country" in n.buses.columns:
        return buses.map(n.buses["country"])
    return pd.Series(index=names, dtype=object)


def _drop_time_varying(n, component: str, names: pd.Index) -> None:
    """Static p_min_pu / p_max_pu only take effect if no time series exists."""
    store = n.links_t if component == "Link" else n.generators_t
    for attr in ("p_max_pu", "p_min_pu"):
        df = getattr(store, attr, None)
        if df is None or df.empty:
            continue
        drop = df.columns.intersection(names)
        if len(drop):
            df.drop(columns=drop, inplace=True)


def apply_nuclear_inflexibility(n, config: dict | None) -> dict:
    """Must-run nuclear: ``p_min_pu = p_max_pu − margin`` on legacy *and* new plant.

    Sector-coupled nuclear is a Link (uranium → electricity). The country
    availability CSV is applied to Generators in ``add_electricity`` and those
    generators are then stripped, so without this hook the solved links have
    ``p_max_pu = 1`` and ``p_min_pu = 0`` (fully flexible, 100 % available).

    ``conventional.inflexible_nuclear.enable: true`` copies the CSV onto every
    nuclear link (and any leftover generator) as ``p_max_pu`` and sets
    ``p_min_pu = max(0, p_max_pu − p_min_pu_margin)``. The margin is in
    percentage points so a plant whose CF is already below 90 % stays feasible.

    ``enable: false`` restores the unconstrained formulation on links
    (``p_max_pu = 1``, ``p_min_pu = 0``). The key absent is a no-op, so
    unmodified PyPSA-Eur is unchanged.

    Returns a summary dict (applied / restored / skipped) for tests.
    """
    opts = inflexible_nuclear_options(config)
    if "enable" not in opts:
        return {"action": "skipped", "links": 0, "generators": 0}

    enabled = bool(opts.get("enable"))
    margin = float(opts.get("p_min_pu_margin", DEFAULT_P_MIN_PU_MARGIN))
    if margin < 0:
        raise ValueError(
            f"conventional.inflexible_nuclear.p_min_pu_margin must be >= 0, got {margin}"
        )

    availability = load_nuclear_p_max_pu(config)
    summary = {
        "action": "applied" if enabled else "restored",
        "margin": margin,
        "links": 0,
        "generators": 0,
        "p_max_pu": {},
        "p_min_pu": {},
    }

    for component in ("Link", "Generator"):
        static = n.links if component == "Link" else n.generators
        names = _nuclear_index(static)
        if names.empty:
            continue
        _drop_time_varying(n, component, names)
        if enabled:
            countries = _component_countries(n, names, component)
            p_max = countries.map(availability).astype(float)
            missing = p_max.isna()
            if missing.any():
                # LU is not in the CSV; keep a 1.0 cap so p_min_pu = 1 − margin.
                logger.info(
                    "Nuclear %s without a CSV availability (%s); using p_max_pu=1.0.",
                    component,
                    ", ".join(sorted(countries[missing].fillna("?").astype(str).unique())),
                )
                p_max = p_max.fillna(1.0)
            p_min = (p_max - margin).clip(lower=0.0, upper=p_max)
            static.loc[names, "p_max_pu"] = p_max
            static.loc[names, "p_min_pu"] = p_min
            summary["p_max_pu"].update(p_max.to_dict())
            summary["p_min_pu"].update(p_min.to_dict())
        else:
            static.loc[names, "p_min_pu"] = 0.0
            if component == "Link":
                # Generators already carry the CSV from add_electricity; only
                # the sector links need restoring to the previous default.
                static.loc[names, "p_max_pu"] = 1.0
        key = "links" if component == "Link" else "generators"
        summary[key] = int(len(names))

    n_comp = summary["links"] + summary["generators"]
    if n_comp:
        logger.info(
            "Nuclear inflexibility %s on %s link(s) and %s generator(s) "
            "(margin=%.2f p.u.).",
            summary["action"],
            summary["links"],
            summary["generators"],
            margin,
        )
    return summary


def add_BEWAL_nuclear(
    n,
    planning_horizon,
    extendable_nuclear_nodes: dict = {2040: ["BEWAL"], 2050: ["BEWAL"]},
):
    """
    Open nuclear new build at the nodes listed for this planning horizon.

    In the base year the seed `<node> nuclear-2025` itself becomes extendable
    (what stands on it, e.g. Flamanville 3, is kept as `p_nom_min`). In a later
    horizon a new link `<node> nuclear-<horizon>` is added, a copy of the seed
    (bus, efficiency, costs, must-run bounds) with that build year; brownfield
    carries it as an ordinary vintage afterwards.

    Parameters
    ----------
    n : pypsa.Network
        The PyPSA network object whose links are being modified.
    planning_horizon : int
        The year to check and update.
    extendable_nuclear_nodes : Dict
        Dict, with planning horizons as keys, passing a list of name of the buses where the nuclear link shall be set to extendable
        (default ``{2040: ["BEWAL"], 2050: ["BEWAL"]}``).
    """

    if planning_horizon not in extendable_nuclear_nodes.keys():
        return
    year = int(planning_horizon)
    seeds = [f"{bus} nuclear-{SEED_YEAR}" for bus in extendable_nuclear_nodes[planning_horizon]]
    link_missing = [link for link in seeds if link not in n.links.index]
    if link_missing != []:
        logger.warning(
            "Requested nuclear link '%s' not found; unable to update costs.", link_missing
        )
    seeds = [link for link in seeds if link in n.links.index]

    if year <= SEED_YEAR:
        # The base year builds on the seed itself (its build year is the base year).
        if seeds:
            n.links.loc[seeds, "p_nom_extendable"] = True
            # What already stands on the seed (Flamanville 3 on `FR nuclear-2025`)
            # is kept: only an expansion is a decision. With p_nom_min = 0 the
            # 2025 solve scrapped Flamanville 3 and booked -1.5 bn EUR/a
            # (scen_central_zbe_h35, run log §10 item 8).
            preset = n.links.loc[seeds, "p_nom"].fillna(0.0)
            floor = n.links.loc[seeds, "p_nom_min"].fillna(0.0)
            n.links.loc[seeds, "p_nom_min"] = np.maximum(floor, preset)
        return

    # Later horizons: one new-build link per horizon, `<node> nuclear-<year>`, a
    # copy of the seed with this horizon's build year. Reopening the seed booked
    # every later reactor as a 2025 vintage (2050: 12.4 GW_e of French EPRs;
    # scen_central_zbe_h35_v2 run log, R2 / H3). The seed stays as brownfield left it.
    for seed in seeds:
        name = seed[: -len(str(SEED_YEAR))] + str(year)
        if name in n.links.index:
            n.links.at[name, "p_nom_extendable"] = True
            continue
        attrs = n.links.loc[seed].dropna().to_dict()
        attrs.update(
            p_nom=0.0,
            p_nom_min=0.0,
            p_nom_opt=0.0,
            p_nom_extendable=True,
            build_year=year,
        )
        n.add("Link", name=name, **attrs)
        logger.info("Nuclear new build at %s in %s: link '%s'.", seed.split(" nuclear-")[0], year, name)


def is_new_build(names, node: str | None = None) -> pd.Series:
    """True for the new-build links `<node> nuclear-<year>` with year >= SEED_YEAR.

    The seed and the per-horizon links of `add_BEWAL_nuclear`; not the plant-data
    vintages (`FR nuclear-1990`), nor the LTO, retrofit or restart links.
    """
    names = pd.Index(names)
    year = names.str.extract(r" nuclear-(\d{4})$")[0].astype(float)
    out = year.ge(SEED_YEAR).fillna(False).to_numpy()
    if node is not None:
        out &= names.str.startswith(f"{node} nuclear-")
    return pd.Series(out, index=names)


def retrofit_retired_nuclear(
        n,
        decomissioned_nuclear,
        planning_horizon,
        costs,
        extendable_nuclear_nodes = ["BEWAL", "BEVLG"],
        retrofit_nuclear_once: bool = False,
        MILP = False):
    """
    Provide the option to a given set of nuclear links that are being decomissioned to be retrofitted
    and remain in the system.

    Parameters
    ----------
    n : pypsa.Network
        The PyPSA network object where retrofit nuclear links are being added.
    decomissioned_nuclear : pypsa.Network
        A PyPSA network object that contains only links of generators that are
        being decommissioned in the considered planning horizon.
    planning_horizon : int
        Will become the new build_year of the retrofitted plant.
    extendable_nuclear_nodes : list
        list ofs name of the buses where the nuclear link shall be made
        available for retrofitting (default ``["BEWAL"]``).
    MILP : bool
        True will only allow retrofitting the entire block or nothing at all
        Turning the problem essentially into a MILP.
    """
    if planning_horizon < 2040:
        logger.info(
            "Skipping nuclear retrofit: planning horizon %s is before the retrofit window.",
            planning_horizon,
        )
        return

    decomissioned_nuclear = decomissioned_nuclear.query("bus1 in @extendable_nuclear_nodes")
    if retrofit_nuclear_once:
        decomissioned_nuclear = decomissioned_nuclear[
            ~decomissioned_nuclear.index.str.contains("retrofit")
        ]
    retrofit_nuclear = decomissioned_nuclear.copy()
    retrofit_nuclear.index = retrofit_nuclear.index.astype(str) + " retrofit"
    retrofit_nuclear["p_nom_max"] = (
        retrofit_nuclear[["p_nom", "p_nom_opt"]]
        .apply(pd.to_numeric, errors="coerce")
        .max(axis=1)
        .fillna(0.0)
    )
    if MILP:
        retrofit_nuclear["p_nom_mod"] = retrofit_nuclear["p_nom_max"]
    retrofit_nuclear[["p_nom_opt", "p_nom", "p_nom_min"]] = 0.1
    retrofit_nuclear["p_nom_extendable"] = True
    retrofit_nuclear["build_year"] = planning_horizon

    # insert retrofit lifetime + capital cost here (take from costs_processed.csv, ideally represented as a separate technology "nuclear retrofit"?
    # in that case, add a new input argument costs. Otherwise, hardcode below
    lifetime_nuclear_retro = costs.loc["nuclear retrofit"].loc["lifetime"]
    capital_cost_nuclear_retro = costs.loc["nuclear retrofit"].loc["capital_cost"]
    retrofit_nuclear["lifetime"] = lifetime_nuclear_retro
    retrofit_nuclear["capital_cost"] = (capital_cost_nuclear_retro * retrofit_nuclear["efficiency"])

    logger.info(
        f"Adding the option to retrofit the following nuclear plants: {decomissioned_nuclear.index} "
        f"to increase their lifetime by {lifetime_nuclear_retro} years. "
        f"Assuming an annualized cost of capital of {capital_cost_nuclear_retro}."
    )

    for name, row in retrofit_nuclear.iterrows():
        attrs = row.dropna().to_dict()
        n.add("Link", name=name, **attrs)


def restart_options(config: dict | None) -> dict:
    """``electricity.nuclear_restart.plants`` when enabled, else ``{}``."""
    opts = ((config or {}).get("electricity") or {}).get("nuclear_restart") or {}
    if not opts.get("enable"):
        return {}
    return opts.get("plants") or {}


def restart_retired_nuclear(n, planning_horizon, planning_horizons, costs, plants: dict) -> list:
    """Offer the restart of a reactor that has already left the network.

    `retrofit_retired_nuclear` only extends a plant in the step where it
    retires. A reactor shut down earlier (Tihange 1, 2025) has no link left by
    the time a restart is decided, so this adds one: an extendable ``nuclear``
    link at ``node``, capped at ``p_nom_e`` MW_e, offered **once**, in the first
    planning horizon at or after ``from_year``. It is priced with the cost row
    ``cost_key`` (default ``nuclear retrofit``, i.e. the Tihange 3 extension:
    capital cost and lifetime). When that lifetime runs out, the restarted unit
    is an ordinary retiring link and `retrofit_retired_nuclear` offers its
    renewal, as for Tihange 3 (``retrofit_nuclear_once: false``).

    Uranium bus, efficiency and marginal cost are copied from a nuclear link
    already at ``node`` (the ``<node> nuclear-2025`` new-build option when it
    exists). The 4 GW scenario family uses it (2026-10-10).

    Returns the names of the links added.
    """
    added = []
    horizons = sorted(int(y) for y in planning_horizons)
    for label, spec in (plants or {}).items():
        node = spec["node"]
        from_year = int(spec["from_year"])
        eligible = [y for y in horizons if y >= from_year]
        if not eligible or int(planning_horizon) != eligible[0]:
            continue
        nuclear = n.links.loc[(n.links.carrier == "nuclear") & (n.links.bus1 == node)]
        if nuclear.empty:
            raise ValueError(
                f"Nuclear restart '{label}': no nuclear link at {node} to copy "
                "the uranium bus and efficiency from."
            )
        seed = f"{node} nuclear-2025"
        template = nuclear.loc[seed] if seed in nuclear.index else nuclear.iloc[-1]
        cost_key = spec.get("cost_key", "nuclear retrofit")
        lifetime = float(costs.at[cost_key, "lifetime"])
        capital_cost = float(costs.at[cost_key, "capital_cost"])
        efficiency = float(template["efficiency"])
        name = spec.get("link_name") or f"{node} nuclear {label} restart"
        attrs = template.dropna().to_dict()
        attrs.update(
            p_nom=0.0,
            p_nom_min=0.0,
            p_nom_opt=0.0,
            p_nom_max=float(spec["p_nom_e"]) / efficiency,
            p_nom_extendable=True,
            build_year=int(planning_horizon),
            lifetime=lifetime,
            capital_cost=capital_cost * efficiency,
        )
        n.add("Link", name=name, **attrs)
        added.append(name)
        logger.info(
            "Offering the restart of %s at %s in %s: up to %.0f MW_e, %s cost "
            "(%.0f EUR/MW_e/a, %.0f years).",
            label, node, planning_horizon, float(spec["p_nom_e"]), cost_key,
            capital_cost, lifetime,
        )
    return added


def lto_options(config: dict | None) -> dict:
    """``electricity.nuclear_lto`` when enabled, else ``{}``."""
    opts = ((config or {}).get("electricity") or {}).get("nuclear_lto") or {}
    return opts if opts.get("enable") else {}


def _held(by_year: dict, year: int) -> float | None:
    """Value of the latest key <= ``year`` (held between keys), ``None`` before the first."""
    keys = sorted(int(k) for k in by_year)
    past = [k for k in keys if k <= int(year)]
    if not past:
        return None
    value = by_year.get(past[-1], by_year.get(str(past[-1])))
    return None if value is None else float(value)


def add_nuclear_lto(n, planning_horizon, costs, options: dict, fixed: bool = False) -> list:
    """Long-term operation of the existing fleet of a node, at life-extension cost.

    Without it, a reactor of the plant data retires at its data lifetime (38 to
    41 years for the French fleet) and a national-plan floor on ``nuclear-all``
    can only be met on the ``<node> nuclear-2025`` new-build link: in 2030 the
    model rebuilt ~50 GW_e of French reactors at EPR cost and with a new-build
    lifetime (17 Dec 2026, 45 bn EUR/a of the 2030 objective), although no EPR2
    is expected before 2038 and the plans keep the existing fleet running.

    For each node of ``options["fleet_mw_e"]`` (MW_e of the existing fleet the
    plans keep in service, per year, held between years; it counts the reactors
    the plant data carries as existing, e.g. Hinkley Point C, but never the
    ``<node> nuclear-2025`` new-build link), this adds one
    extendable ``nuclear`` link ``<node> nuclear LTO-<year>`` sized to what the
    standing vintages and earlier LTO tranches no longer cover:

        p_nom_max x eff = fleet_mw_e(year) - sum(p_nom x eff of the fixed nuclear links at node)

    priced with the cost row ``options["cost_key"]`` (default ``nuclear retrofit``,
    the Tihange 3 extension: capital cost and lifetime). When a tranche's lifetime
    runs out, the next horizon offers the renewal again, against the fleet of that
    year, so a fleet that shrinks in the plans can shrink in the model. The
    ``nuclear-all`` corridor still decides how much is kept; new build beyond the
    existing fleet stays on the new-build link, opened per horizon by
    ``extendable_nuclear_links``. Carrier ``nuclear``, so the corridor, the
    must-run bounds and the reports treat it like any reactor.

    ``fixed=True`` (the base year, add_existing_baseyear) adds the tranche at its
    full size as a non-extendable link: in 2025 the existing fleet is a fact, not
    a decision, and no corridor pins it (scen_central_zbe_h35 had 39.4 GW_e of
    French nuclear in 2025 instead of about 63). It is carried like any vintage
    and counts as standing in the next horizons until its lifetime ends.

    Returns the names of the links added.
    """
    added = []
    fleets = (options or {}).get("fleet_mw_e") or {}
    cost_key = (options or {}).get("cost_key", "nuclear retrofit")
    lifetime = float(costs.at[cost_key, "lifetime"])
    capital_cost = float(costs.at[cost_key, "capital_cost"])
    for node, by_year in fleets.items():
        target = _held(by_year or {}, planning_horizon)
        if target is None:
            continue
        nuclear = n.links.loc[(n.links.carrier == "nuclear") & (n.links.bus1 == node)]
        if nuclear.empty:
            logger.warning("Nuclear LTO at %s: no nuclear link to copy from; skipped.", node)
            continue
        seed = f"{node} nuclear-{SEED_YEAR}"
        # The new-build links (the seed and the per-horizon ones) are not part of
        # the existing fleet, built or not: counting them would let an EPR
        # displace the life extension it adds to.
        standing = nuclear.loc[~nuclear.p_nom_extendable.astype(bool) & ~is_new_build(nuclear.index).to_numpy()]
        standing_e = float((standing.p_nom * standing.efficiency).sum())
        room_e = max(target - standing_e, 0.0)
        template = nuclear.loc[seed] if seed in nuclear.index else nuclear.iloc[-1]
        efficiency = float(template["efficiency"])
        name = f"{node} nuclear LTO-{int(planning_horizon)}"
        if room_e <= 0.0 or name in n.links.index:
            logger.info("Nuclear LTO at %s in %s: fleet %.0f MW_e already standing (%.0f MW_e).",
                        node, planning_horizon, target, standing_e)
            continue
        attrs = template.dropna().to_dict()
        size = room_e / efficiency
        attrs.update(
            p_nom=size if fixed else 0.0,
            p_nom_min=size if fixed else 0.0,
            p_nom_opt=size if fixed else 0.0,
            p_nom_max=size,
            p_nom_extendable=not fixed,
            build_year=int(planning_horizon),
            lifetime=lifetime,
            capital_cost=capital_cost * efficiency,
        )
        n.add("Link", name=name, **attrs)
        added.append(name)
        logger.info(
            "Nuclear LTO at %s in %s: up to %.0f MW_e (fleet %.0f - standing %.0f), %s cost "
            "(%.0f EUR/MW_e/a, %.0f years).",
            node, planning_horizon, room_e, target, standing_e, cost_key, capital_cost, lifetime,
        )
    return added
