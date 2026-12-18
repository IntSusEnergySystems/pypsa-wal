# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT
"""
Prepares brownfield data from previous planning horizon.
"""

import logging

import numpy as np
import pandas as pd
import pypsa
import xarray as xr

from scripts._helpers import (
    configure_logging,
    get_snapshots,
    load_costs,
    sanitize_custom_columns,
    set_scenario_config,
    update_config_from_wildcards,
)
from scripts.add_electricity import flatten, sanitize_carriers
from scripts.prepare_network import set_transmission_limit
from scripts.add_existing_baseyear import add_build_year_to_new_assets

from scripts.walloon_scripts.nuclear_helper import (
    SEED_YEAR,
    add_BEWAL_nuclear,
    apply_nuclear_inflexibility,
    is_new_build,
    restart_options,
    add_nuclear_lto,
    lto_options,
    restart_retired_nuclear,
    retrofit_retired_nuclear,
)
from scripts.walloon_scripts.BEWAL_potentials import update_BEWAL_potentials
from scripts.walloon_scripts.ptes_bounds import apply_ptes_fleet_cap
from scripts.walloon_scripts.sequestration_bounds import (
    apply_sequestration_fleet_cap,
)
from scripts.walloon_scripts.set_NTCs import apply_ntc_floors
from scripts.walloon_scripts import belgian_zones
from scripts.walloon_scripts.network_calibration import (
    apply_transmission_cost_overrides,
    read_transmission_cost_overrides,
)

logger = logging.getLogger(__name__)
idx = pd.IndexSlice

# Nuclear capacity (MW_th) below which a carried `nuclear-2025` option counts as
# solver rounding and restarts from zero. The new-build seeds are 0.031 MW_th.
NUCLEAR_DUST_MW = 1e-3


def add_brownfield(
    n,
    n_p,
    year,
    h2_retrofit=False,
    h2_retrofit_capacity_per_ch4=None,
    capacity_threshold=None,
):
    """
    Add brownfield capacity from previous network.

    Parameters
    ----------
    n : pypsa.Network
        Network to add brownfield to
    n_p : pypsa.Network
        Previous network to get brownfield from
    year : int
        Planning year
    h2_retrofit : bool
        Whether to allow hydrogen pipeline retrofitting
    h2_retrofit_capacity_per_ch4 : float
        Ratio of hydrogen to methane capacity for pipeline retrofitting
    capacity_threshold : float
        Threshold for removing assets with low capacity
    """
    logger.info(f"Preparing brownfield for the year {year}")

    # n_p is still whole here; the loop below prunes it (see built_grid).
    carry_forward_built_grid(n, built_grid(n_p))

    decomissioned_assets = {"Link": None, "Generator": None, "Store": None}
    for c in n_p.iterate_components(["Link", "Generator", "Store"]):
        attr = "e" if c.name == "Store" else "p"

        # first, remove generators, links and stores that track
        # CO2 or global EU values since these are already in n
        n_p.remove(c.name, c.df.index[c.df.lifetime == np.inf])

        # remove assets whose build_year + lifetime <= year
        decomissioned_assets_index = c.df.index[c.df.build_year + c.df.lifetime <= year]
        decomissioned_assets[c.name] = c.df.loc[decomissioned_assets_index]
        n_p.remove(c.name, decomissioned_assets_index)

        # remove assets if their optimized nominal capacity is lower than a threshold
        # since CHP heat Link is proportional to CHP electric Link, make sure threshold is compatible
        chp_heat = c.df.index[
            (c.df[f"{attr}_nom_extendable"] & c.df.index.str.contains("urban central"))
            & c.df.index.str.contains("CHP")
            & c.df.index.str.contains("heat")
        ]

        if not chp_heat.empty:
            threshold_chp_heat = (
                capacity_threshold
                * c.df.efficiency[chp_heat.str.replace("heat", "electric")].values
                * c.df.p_nom_ratio[chp_heat.str.replace("heat", "electric")].values
                / c.df.efficiency[chp_heat].values
            )
            n_p.remove(
                c.name,
                chp_heat[c.df.loc[chp_heat, f"{attr}_nom_opt"] < threshold_chp_heat],
            )

        # Drop extendable assets the previous horizon left below the threshold.
        # Nuclear is exempt: the new-build option is a 0.01 MW seed
        # (`XX nuclear-2025`) that stays at that size until a later horizon
        # is allowed to invest. Removing it leaves only the retrofit, whose
        # p_nom_max is the prolonged plant (~1.03 GW_e), and the 3 GW floor
        # is then clipped down to that headroom.
        below = (
            c.df[f"{attr}_nom_extendable"]
            & ~c.df.index.isin(chp_heat)
            & (c.df[f"{attr}_nom_opt"] < capacity_threshold)
        )
        if c.name == "Link" and "carrier" in c.df.columns:
            # The per-horizon new-build links (`XX nuclear-2040`, H3) are
            # ordinary vintages: unbuilt, they go like any other asset.
            per_horizon = is_new_build(c.df.index).to_numpy() & ~c.df.index.str.endswith(
                f" nuclear-{SEED_YEAR}"
            )
            below &= (c.df.carrier != "nuclear") | per_horizon
        n_p.remove(c.name, c.df.index[below])

        # copy over assets but fix their capacity
        c.df[f"{attr}_nom"] = c.df[f"{attr}_nom_opt"]
        c.df[f"{attr}_nom_extendable"] = False

        n.add(c.name, c.df.index, **c.df)

        # copy time-dependent
        selection = n.component_attrs[c.name].type.str.contains(
            "series"
        ) & n.component_attrs[c.name].status.str.contains("Input")
        for tattr in n.component_attrs[c.name].index[selection]:
            # TODO: Needs to be rewritten to
            n._import_series_from_df(c.pnl[tattr], c.name, tattr)

    # Preserve built nuclear capacity (non-retrofit) from the previous horizon, using previous p_nom_opt
    if "p_nom_min" in n.links.columns:
        prev_nuclear = n_p.links[
            (n_p.links.carrier == "nuclear")
            & n_p.links.index.str.contains(" nuclear-2025")
            & ~n_p.links.index.str.contains("retrofit")
        ]
        keep = n.links.index.intersection(prev_nuclear.index)
        if len(keep):
            # An unbuilt option comes back from the barrier at ~1e-7 MW, not 0.
            # Carried as a lower bound, that dust took the 2030 RHS range of the
            # 2026-09-29 central run down to 4e-7 (3e-5 before): the spread
            # threshold_capacity exists to prevent, which nuclear is exempt from.
            # The 0.03 MW seeds are well above the cut and keep their size.
            prev_opt = prev_nuclear.loc[keep, "p_nom_opt"]
            dust = keep[prev_opt < NUCLEAR_DUST_MW]
            n.links.loc[keep, "p_nom_min"] = prev_opt
            n.links.loc[dust, ["p_nom_min", "p_nom"]] = 0.0

    # deal with gas network
    if h2_retrofit:
        # subtract the already retrofitted from the maximum capacity
        h2_retrofitted_fixed_i = n.links[
            (n.links.carrier == "H2 pipeline retrofitted")
            & (n.links.build_year != year)
        ].index
        h2_retrofitted = n.links[
            (n.links.carrier == "H2 pipeline retrofitted")
            & (n.links.build_year != year)
        ].index

        # pipe capacity always set in prepare_sector_network to todays gas grid capacity * H2_per_CH4
        # and is therefore constant up to this point
        pipe_capacity = n.links.loc[h2_retrofitted, "p_nom_max"]
        # already retrofitted capacity from gas -> H2
        already_retrofitted = (
            n.links.loc[h2_retrofitted_fixed_i, "p_nom"]
            .rename(lambda x: x.split("-2")[0] + f"-{year}")
            .groupby(level=0)
            .sum()
        )
        remaining_capacity = pipe_capacity - already_retrofitted.reindex(
            index=pipe_capacity.index
        ).fillna(0)
        n.links.loc[h2_retrofitted, "p_nom_max"] = remaining_capacity

        # reduce gas network capacity
        gas_pipes_i = n.links[n.links.carrier == "gas pipeline"].index
        if not gas_pipes_i.empty:
            # subtract the already retrofitted from today's gas grid capacity
            pipe_capacity = n.links.loc[gas_pipes_i, "p_nom"]
            fr = "H2 pipeline retrofitted"
            to = "gas pipeline"
            CH4_per_H2 = 1 / h2_retrofit_capacity_per_ch4
            already_retrofitted.index = already_retrofitted.index.str.replace(fr, to)
            remaining_capacity = (
                pipe_capacity
                - CH4_per_H2
                * already_retrofitted.reindex(index=pipe_capacity.index).fillna(0)
            )
            n.links.loc[gas_pipes_i, "p_nom"] = remaining_capacity
            n.links.loc[gas_pipes_i, "p_nom_max"] = remaining_capacity

    return decomissioned_assets


def built_grid(n_p):
    """Transmission capacity the previous horizon ended with.

    Returns ``{"lines": s_nom_opt, "dc": p_nom_opt}`` for every AC line and DC
    link of the solved previous network.

    Read it **before** :func:`add_brownfield` prunes ``n_p``. That loop removes
    every Link with an infinite lifetime, and DC links are not vintaged, so
    they all go. Until 2026-10-06 the second :func:`carry_forward_built_grid`
    call in ``main`` (after ``set_transmission_limit``) read the pruned
    network, found no DC link, and left every DC floor at today's grid: the
    BEWAL-DE HVDC built to 2 000 MW in 2040 restarted 2050 at 1 000 MW, and
    FR-GB went 1 400 -> 1 000 -> 1 400 MW across 2030 / 2040 / 2050. AC lines
    were unaffected (the pruning loop does not touch them).
    """
    dc = n_p.links.index[n_p.links.carrier == "DC"]
    return {
        "lines": n_p.lines.s_nom_opt.copy(),
        "dc": n_p.links.loc[dc, "p_nom_opt"].copy(),
    }


def carry_forward_built_grid(n, built):
    """Make the previous horizon's optimised grid the floor for this one.

    ``built`` is :func:`built_grid` of the previous network, or that network
    itself (only safe before :func:`add_brownfield` has pruned it).

    Transmission is not vintaged, so a corridor is carried forward by raising
    its lower bound rather than by copying an asset. The maximum guards against
    the caller having already set a higher floor, and against a previous
    optimum that came back below today's grid.

    The floor is then clipped to the NTC ceiling. Two things can push it above:
    a previous optimum on a corridor whose cap has since been lowered, and
    `set_transmission_limit`, which rebuilds `s_nom_min` from the conductor type
    (`n.lines.type` is non-empty here) and so does not know about the derating
    `apply_ntc_limits` wrote into `s_nom` / `s_nom_max`. PyPSA only warns about
    the resulting inverted bounds; Gurobi returns `infeasible_or_unbounded`.

    The carried capacity also becomes the branch's *existing* capacity
    (``s_nom`` / ``p_nom``). PyPSA charges an extendable branch
    ``capital_cost * (s_nom_opt - s_nom)`` in the objective, so with ``s_nom``
    left at today's grid every horizon paid again for what the earlier ones had
    built: a constant offset for AC lines, whose floor held, but for DC links,
    whose floor was lost (see :func:`built_grid`), a real penalty on keeping
    them. Sunk transmission is now free in the objective, like every other
    brownfield asset; the reported costs (``capital_cost * p_nom_opt``) do not
    change. This is the convention `apply_ntc_floors` already uses for the
    committed Boucle du Hainaut.
    """
    if not isinstance(built, dict):
        built = built_grid(built)

    prev_lines = built["lines"].reindex(n.lines.index).fillna(0.0)
    s_max = n.lines.s_nom_max.fillna(np.inf)
    floor_lines = np.maximum(n.lines.s_nom_min.fillna(0.0), prev_lines)
    n.lines["s_nom_min"] = np.minimum(floor_lines, s_max)
    n.lines["s_nom"] = np.maximum(n.lines.s_nom, np.minimum(prev_lines, s_max))

    dc_i = n.links.index[n.links.carrier == "DC"]
    prev_links = built["dc"].reindex(dc_i).fillna(0.0)
    p_max = n.links.loc[dc_i, "p_nom_max"].fillna(np.inf)
    floor_links = np.maximum(
        n.links.loc[dc_i, "p_nom_min"].fillna(0.0), prev_links
    )
    n.links.loc[dc_i, "p_nom_min"] = np.minimum(floor_links, p_max)
    n.links.loc[dc_i, "p_nom"] = np.maximum(
        n.links.loc[dc_i, "p_nom"], np.minimum(prev_links, p_max)
    )


def disable_grid_expansion_if_limit_hit(n):
    """
    Check if transmission expansion limit is already reached; then turn off.

    In particular, this function checks if the total transmission
    capital cost or volume implied by s_nom_min and p_nom_min are
    numerically close to the respective global limit set in
    n.global_constraints. If so, the nominal capacities are set to the
    minimum and extendable is turned off; the corresponding global
    constraint is then dropped.
    """
    types = {"expansion_cost": "capital_cost", "volume_expansion": "length"}
    for limit_type in types:
        glcs = n.global_constraints.query(f"type == 'transmission_{limit_type}_limit'")

        for name, glc in glcs.iterrows():
            total_expansion = (
                (
                    n.lines.query("s_nom_extendable")
                    .eval(f"s_nom_min * {types[limit_type]}")
                    .sum()
                )
                + (
                    n.links.query("carrier == 'DC' and p_nom_extendable")
                    .eval(f"p_nom_min * {types[limit_type]}")
                    .sum()
                )
            ).sum()

            # Allow small numerical differences
            if np.abs(glc.constant - total_expansion) / glc.constant < 1e-6:
                logger.info(
                    f"Transmission expansion {limit_type} is already reached, disabling expansion and limit"
                )
                extendable_acs = n.lines.query("s_nom_extendable").index
                n.lines.loc[extendable_acs, "s_nom_extendable"] = False
                n.lines.loc[extendable_acs, "s_nom"] = n.lines.loc[
                    extendable_acs, "s_nom_min"
                ]

                extendable_dcs = n.links.query(
                    "carrier == 'DC' and p_nom_extendable"
                ).index
                n.links.loc[extendable_dcs, "p_nom_extendable"] = False
                n.links.loc[extendable_dcs, "p_nom"] = n.links.loc[
                    extendable_dcs, "p_nom_min"
                ]

                n.global_constraints.drop(name, inplace=True)


def adjust_renewable_profiles(n, input_profiles, params, year):
    """
    Adjusts renewable profiles according to the renewable technology specified,
    using the latest year below or equal to the selected year.
    """

    # temporal clustering
    dr = get_snapshots(params["snapshots"], params["drop_leap_day"])
    snapshotmaps = (
        pd.Series(dr, index=dr).where(lambda x: x.isin(n.snapshots), pd.NA).ffill()
    )

    for carrier in params["carriers"]:
        if carrier == "hydro":
            continue

        with xr.open_dataset(getattr(input_profiles, "profile_" + carrier)) as ds:
            if ds.indexes["bus"].empty or "year" not in ds.indexes:
                continue

            ds = ds.stack(bus_bin=["bus", "bin"])

            closest_year = max(
                (y for y in ds.year.values if y <= year), default=min(ds.year.values)
            )

            p_max_pu = ds["profile"].sel(year=closest_year).to_pandas()
            p_max_pu.columns = p_max_pu.columns.map(flatten) + f" {carrier}"

            # temporal_clustering
            p_max_pu = p_max_pu.groupby(snapshotmaps).mean()

            # replace renewable time series
            n.generators_t.p_max_pu.loc[:, p_max_pu.columns] = p_max_pu


def update_heat_pump_efficiency(n: pypsa.Network, n_p: pypsa.Network, year: int):
    """
    Update the efficiency of heat pumps from previous years to current year
    (e.g. 2030 heat pumps receive 2040 heat pump COPs in 2030).

    Parameters
    ----------
    n : pypsa.Network
        The original network.
    n_p : pypsa.Network
        The network with the updated parameters.
    year : int
        The year for which the efficiency is being updated.

    Returns
    -------
    None
        This function updates the efficiency in place and does not return a value.
    """

    # get names of heat pumps in previous iteration that cannot be replaced by direct utilisation in this iteration
    heat_pump_idx_previous_iteration = n_p.links.index[
        n_p.links.index.str.contains("heat pump")
        & n_p.links.index.str[:-4].isin(
            n.links_t.efficiency.columns.str.rstrip(  # sources that can be directly used are no longer represented by heat pumps in the dynamic efficiency dataframe
                str(year)
            )
        )
    ]
    # construct names of same-technology heat pumps in the current iteration
    corresponding_idx_this_iteration = heat_pump_idx_previous_iteration.str[:-4] + str(
        year
    )
    # update efficiency of heat pumps in previous iteration in-place to efficiency in this iteration
    n_p.links_t["efficiency"].loc[:, heat_pump_idx_previous_iteration] = (
        n.links_t["efficiency"].loc[:, corresponding_idx_this_iteration].values
    )

    # Change efficiency2 for heat pumps that use an explicitly modelled heat source
    previous_iteration_columns = heat_pump_idx_previous_iteration.intersection(
        n_p.links_t["efficiency2"].columns
    )
    current_iteration_columns = corresponding_idx_this_iteration.intersection(
        n.links_t["efficiency2"].columns
    )
    n_p.links_t["efficiency2"].loc[:, previous_iteration_columns] = (
        n.links_t["efficiency2"].loc[:, current_iteration_columns].values
    )


def update_dynamic_ptes_capacity(
    n: pypsa.Network, n_p: pypsa.Network, year: int
) -> None:
    """
    Updates dynamic pit storage capacity based on district heating temperature changes.

    Parameters
    ----------
    n : pypsa.Network
        Original network.
    n_p : pypsa.Network
        Network with updated parameters.
    year : int
        Target year for capacity update.

    Returns
    -------
    None
        Updates capacity in-place.
    """
    # pit storages in previous iteration
    dynamic_ptes_idx_previous_iteration = n_p.stores.index[
        n_p.stores.index.str.contains("water pits")
    ]
    # construct names of same-technology dynamic pit storage in the current iteration
    corresponding_idx_this_iteration = dynamic_ptes_idx_previous_iteration.str[
        :-4
    ] + str(year)
    # update pit storage capacity in previous iteration in-place to capacity in this iteration
    n_p.stores_t.e_max_pu[dynamic_ptes_idx_previous_iteration] = n.stores_t.e_max_pu[
        corresponding_idx_this_iteration
    ].values


if __name__ == "__main__":
    if "snakemake" not in globals():
        from scripts._helpers import mock_snakemake

        snakemake = mock_snakemake(
            "add_brownfield",
            clusters="39",
            opts="",
            sector_opts="",
            planning_horizons=2050,
        )

    configure_logging(snakemake)  # pylint: disable=E0606
    set_scenario_config(snakemake)

    update_config_from_wildcards(snakemake.config, snakemake.wildcards)

    logger.info(f"Preparing brownfield from the file {snakemake.input.network_p}")

    year = int(snakemake.wildcards.planning_horizons)

    n = pypsa.Network(snakemake.input.network)

    adjust_renewable_profiles(n, snakemake.input, snakemake.params, year)

    add_build_year_to_new_assets(n, year)

    n_p = pypsa.Network(snakemake.input.network_p)
    # Before add_brownfield prunes n_p of its DC links (see built_grid).
    previous_grid = built_grid(n_p)

    update_heat_pump_efficiency(n, n_p, year)

    if snakemake.params.tes and snakemake.params.dynamic_ptes_capacity:
        update_dynamic_ptes_capacity(n, n_p, year)

    decomissioned_assets = add_brownfield(
        n,
        n_p,
        year,
        h2_retrofit=snakemake.params.H2_retrofit,
        h2_retrofit_capacity_per_ch4=snakemake.params.H2_retrofit_capacity_per_CH4,
        capacity_threshold=snakemake.params.threshold_capacity,
    )

    n.meta = dict(snakemake.config, **dict(wildcards=dict(snakemake.wildcards)))

    sanitize_custom_columns(n)
    sanitize_carriers(n, snakemake.config)

    planning_horizon = int(snakemake.wildcards.planning_horizons)

    add_BEWAL_nuclear(
        n=n,
        planning_horizon=planning_horizon,
        extendable_nuclear_nodes=(
            snakemake.config["electricity"]["extendable_carriers"]
            .get("extendable_nuclear_links", {})
        ),
    )

    decomissioned_nuclear = (
        decomissioned_assets["Link"].query("carrier == 'nuclear'")
    )

    costs = load_costs(snakemake.input.costs)
    retrofit_retired_nuclear(
        n,
        decomissioned_nuclear,
        int(snakemake.wildcards.planning_horizons),
        costs = costs,
        retrofit_nuclear_once=snakemake.config["electricity"].get("retrofit_nuclear_once", False),
        MILP = False,
    )
    restart_retired_nuclear(
        n,
        planning_horizon,
        snakemake.config["scenario"]["planning_horizons"],
        costs=costs,
        plants=restart_options(snakemake.config),
    )
    # Long-term operation of the existing foreign fleets at life-extension cost,
    # instead of rebuilding them on the new-build link (17 Dec 2026).
    add_nuclear_lto(n, planning_horizon, costs, lto_options(snakemake.config))
    apply_nuclear_inflexibility(n, snakemake.config)

    # Lever A (docs/co2-sequestration.md S5.2): the CO2StoP ceiling
    # prepare_sector_network wrote applies to this horizon's Store, and
    # brownfield has just added the earlier vintages on the same bus. Without
    # this, DE reached 2.64x its own annual ceiling by 2050. Must run BEFORE
    # update_BEWAL_potentials, whose documented Belgian override (0 t) does
    # the same arithmetic for BEWAL/BEVLG/BEBRU and has to have the last word.
    apply_sequestration_fleet_cap(n)

    update_BEWAL_potentials(
        n=n,
        planning_horizons=int(snakemake.wildcards.planning_horizons),
        walloon_potentials=snakemake.input.get("walloon_potentials"),
    )

    # Item 16 is a ceiling on the standing fleet, not on each vintage: the
    # ceiling prepare_sector_network wrote applies to this horizon's Store,
    # and brownfield has just added the earlier ones (B9).
    _ptes_cfg = (
        ((snakemake.config.get("sector") or {}).get("district_heating") or {}).get(
            "ptes"
        )
        or {}
    )
    apply_ptes_fleet_cap(n, _ptes_cfg.get("e_nom_max_weeks"))

    kind = snakemake.params.transmission_limit[planning_horizon][0]
    factor = snakemake.params.transmission_limit[planning_horizon][1:]
    costs_h = load_costs(snakemake.input.costs)
    set_transmission_limit(n, kind, factor, costs_h)
    # set_transmission_limit has just re-costed every line and DC link from the
    # generic unit costs: re-apply the per-corridor project costs. Only the
    # idempotent `investment` rows; `capital_cost_factor` rows were applied once
    # when each vintage was created (prepare_sector_network) and would compound.
    apply_transmission_cost_overrides(
        n,
        costs_h,
        read_transmission_cost_overrides(
            snakemake.input.get("transmission_cost_overrides") or None
        ),
        parameters=("investment",),
    )

    # set_transmission_limit rewrites s_nom_min/p_nom_min from today's grid,
    # undoing the carry-forward add_brownfield established above. Re-apply it,
    # or every horizon would be free to tear down what the last one built.
    # From the snapshot taken before add_brownfield pruned n_p: the pruned
    # network has no DC links left (see built_grid).
    carry_forward_built_grid(n, previous_grid)

    # Committed NTC floor (Boucle du Hainaut). Must follow the clip above:
    # carry_forward caps s_nom_min at s_nom_max, then the floor raises both
    # if the 2035 ceiling was still 3.6 GW.
    floors = getattr(snakemake.input, "ntc_floors", None)
    if floors:
        apply_ntc_floors(n, floors, planning_horizon)

    if factor != "opt" and float(factor) == 1.0:
        disable_grid_expansion_if_limit_hit(n)

    if belgian_zones.enabled(snakemake.config):
        # Multinodal Belgium, phase 2 for this horizon's new regional assets
        # (the earlier vintages arrived zonal from n_p). After set_transmission_limit,
        # which re-costed the zone lines, so the committed-grid factor applies once.
        _zcfg = belgian_zones.zones_config(snakemake.config)
        belgian_zones.carry_forward_transformers(n, n_p)
        belgian_zones.place_regional_assets(
            n,
            belgian_zones.load_zone_data(belgian_zones.zone_files(snakemake.input, _zcfg)),
            _zcfg,
            planning_horizon,
        )

    n.export_to_netcdf(snakemake.output[0])
