# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT
"""
Adds existing power and heat generation capacities for initial planning
horizon.
"""

import logging
import re
from types import SimpleNamespace

import country_converter as coco
import numpy as np
import pandas as pd
import powerplantmatching as pm
import pypsa
import xarray as xr

from scripts.walloon_scripts.nuclear_helper import (
    add_BEWAL_nuclear,
    add_nuclear_lto,
    apply_nuclear_inflexibility,
    lto_options,
)
from scripts.walloon_scripts.BEWAL_potentials import update_BEWAL_potentials
from scripts.walloon_scripts.baseyear_pv_split import apply_baseyear_pv_split

from scripts._helpers import (
    configure_logging,
    load_costs,
    sanitize_custom_columns,
    set_scenario_config,
    update_config_from_wildcards,
)
from scripts.add_electricity import sanitize_carriers
from scripts.build_energy_totals import cartesian
from scripts.definitions.heat_system import HeatSystem
from scripts.prepare_sector_network import cluster_heat_buses, define_spatial
from scripts.walloon_scripts import belgian_zones


logger = logging.getLogger(__name__)
cc = coco.CountryConverter()
idx = pd.IndexSlice
spatial = SimpleNamespace()


def biomass_fuel_buses(spatial: SimpleNamespace, nodes: pd.Index) -> np.ndarray:
    """The solid-biomass bus each node's brownfield boilers burn from.

    One bus per node under ``biomass_spatial``, the single ``EU solid biomass``
    bus without it — which is what ``spatial.biomass.df`` already carries, and
    the same wiring the brownfield biomass CHP uses.

    Until 2026-09-07 this was ``spatial.biomass.nodes[0]``: the first biomass bus
    of the *whole model*, alphabetically ``BEBRU solid biomass``.  Every
    brownfield biomass boiler in every region therefore drew its fuel from
    Brussels.  In the 2026-09-06 run that put **24.6 TWh of 97.1** on another
    region's bus in 2030 — 4.48 TWh of it BEWAL's pre-2025 fleet, more than
    twice the 2.0 TWh Walloon import cap it was bypassing, against a Brussels
    resource of 0.6 TWh.  No regional biomass potential can bind while a
    boiler can eat somebody else's, and the ``solid biomass transported``
    generator on the receiving bus carries no ``e_sum_max`` of its own, so the
    fuel was in effect free and unlimited.
    """
    buses = spatial.biomass.df["nodes"].reindex(nodes)
    if buses.isna().any():
        # Loud here rather than a bare KeyError 40 minutes into a prepare.
        missing = list(buses.index[buses.isna()])
        raise KeyError(
            f"No biomass bus for {missing}: `spatial` was built from the AC buses, "
            "so a heat bus whose `location` is not an AC bus name cannot be wired."
        )
    return buses.values


def add_build_year_to_new_assets(n: pypsa.Network, baseyear: int) -> None:
    """
    Add build year to new assets in the network.

    Parameters
    ----------
    n : pypsa.Network
        Network to modify
    baseyear : int
        Year in which optimized assets are built
    """
    # Give assets with lifetimes and no build year the build year baseyear
    for c in n.components[["Link", "Generator", "Store"]]:
        if c.static.empty:
            continue
        assets = c.static.index[
            (c.static.lifetime != np.inf) & (c.static.build_year == 0)
        ]
        c.static.loc[assets, "build_year"] = baseyear

        # add -baseyear to name
        rename = pd.Series(c.static.index, c.static.index)
        rename[assets] += f"-{str(baseyear)}"
        c.static.rename(index=rename, inplace=True)

        # rename time-dependent
        selection = n.component_attrs[c.name].type.str.contains(
            "series"
        ) & n.component_attrs[c.name].status.str.contains("Input")
        for attr in n.component_attrs[c.name].index[selection]:
            c.dynamic[attr] = c.dynamic[attr].rename(columns=rename)


def add_existing_renewables(
    n: pypsa.Network,
    costs: pd.DataFrame,
    df_agg: pd.DataFrame,
    countries: list[str],
    renewable_carriers: list[str],
) -> None:
    """
    Add existing renewable capacities to conventional power plant data.

    Parameters
    ----------
    df_agg : pd.DataFrame
        DataFrame containing conventional power plant data
    costs : pd.DataFrame
        Technology cost data with 'lifetime' column indexed by technology
    n : pypsa.Network
        Network containing topology and generator data
    countries : list
        List of country codes to consider
    renewable_carriers: list
        List of renewable carriers in the network

    Returns
    -------
    None
        Modifies df_agg in-place
    """
    tech_map = {"solar": "PV", "onwind": "Onshore", "offwind-ac": "Offshore"}

    irena = pm.data.IRENASTAT().powerplant.convert_country_to_alpha2()
    irena = irena.query("Country in @countries")
    irena = irena.groupby(["Technology", "Country", "Year"]).Capacity.sum()

    irena = irena.unstack().reset_index()

    for carrier, tech in tech_map.items():
        if carrier not in renewable_carriers:
            continue
        df = (
            irena[irena.Technology.str.contains(tech)]
            .drop(columns=["Technology"])
            .set_index("Country")
        )
        df.columns = df.columns.astype(int)

        # calculate yearly differences
        df.insert(loc=0, value=0.0, column="1999")
        df = df.diff(axis=1).drop("1999", axis=1).clip(lower=0)

        # distribute capacities among generators potential (p_nom_max)
        gen_i = n.generators.query("carrier == @carrier").index
        carrier_gens = n.generators.loc[gen_i]
        res_capacities = []
        for country, group in carrier_gens.groupby(
            carrier_gens.bus.map(n.buses.country)
        ):
            fraction = group.p_nom_max / group.p_nom_max.sum()
            res_capacities.append(cartesian(df.loc[country], fraction))
        res_capacities = pd.concat(res_capacities, axis=1).T

        for year in res_capacities.columns:
            for gen in res_capacities.index:
                bus_bin = re.sub(f" {carrier}.*", "", gen)
                bus, bin_id = bus_bin.rsplit(" ", maxsplit=1)
                name = f"{bus_bin} {carrier}-{year}"
                capacity = res_capacities.loc[gen, year]
                if capacity > 0.0:
                    cost_key = carrier.split("-", maxsplit=1)[0]
                    df_agg.at[name, "Fueltype"] = carrier
                    df_agg.at[name, "Capacity"] = capacity
                    df_agg.at[name, "DateIn"] = year
                    df_agg.at[name, "lifetime"] = costs.at[cost_key, "lifetime"]
                    df_agg.at[name, "DateOut"] = (
                        year + costs.at[cost_key, "lifetime"] - 1
                    )
                    df_agg.at[name, "bus"] = bus
                    df_agg.at[name, "resource_class"] = bin_id

    df_agg["resource_class"] = df_agg["resource_class"].fillna(0)


def _keep_existing_capacity(
    capacity: pd.Series, generator: str, capacity_threshold: float
) -> pd.Series:
    """Drop sub-threshold bins. Keep the nuclear new-build seed.

    ``data/custom_powerplants.csv`` has a 0.01 MW ``New`` nuclear row per node.
    That row is the investment option ``add_BEWAL_nuclear`` later marks
    extendable (``p_nom_max`` stays infinite). ``threshold_capacity`` (10 MW)
    exists to drop numerical dust; applied to this seed it removes the only
    unbounded nuclear tranche, and the 2050 floor of 3 GW cannot be met.
    """
    if generator == "nuclear":
        return capacity[capacity > 0]
    return capacity[capacity > capacity_threshold]


def add_power_capacities_installed_before_baseyear(
    n: pypsa.Network,
    costs: pd.DataFrame,
    grouping_years: list[int],
    baseyear: int,
    powerplants_file: str,
    countries: list[str],
    capacity_threshold: float,
    lifetime_values: dict[str, float],
    renewable_carriers: list[str],
    agg_limits_file: str | None = None,
    reconcile_baseyear_forced_build: bool = False,
    reconcile_standing_fleet: bool = False,
    fill_lifetime: dict[str, float] | None = None,
    drop_future_fueltypes: list[str] | None = None,
) -> None:
    """
    Add power generation capacities installed before base year.

    Parameters
    ----------
    n : pypsa.Network
        Network to modify
    costs : pd.DataFrame
        Technology costs
    grouping_years : list
        Intervals to group existing capacities
    baseyear : int
        Base year for analysis
    powerplants_file : str
        Path to powerplants CSV file
    countries : list
        List of countries to consider
    capacity_threshold : float
        Minimum capacity threshold
    lifetime_values : dict
        Default values for missing data
    renewable_carriers: list
        List of renewable carriers in the network
    fill_lifetime : dict, optional
        Lifetime (years) per fuel type used to estimate a missing ``DateOut``
        instead of ``costs.lifetime`` — ``existing_capacities.fill_lifetime``.
        Keeps the closing dates of existing plants independent of the economic
        lifetime of new build (2026-10-10: new nuclear 40 -> 60 years would
        otherwise keep 64 foreign reactors without a closing date 20 years
        longer).
    """
    logger.debug(f"Adding power capacities installed before {baseyear}")

    df_agg = pd.read_csv(powerplants_file, index_col=0)

    rename_fuel = {
        "Hard Coal": "coal",
        "Lignite": "lignite",
        "Nuclear": "nuclear",
        "Oil": "oil",
        "OCGT": "OCGT",
        "CCGT": "CCGT",
        "Bioenergy": "urban central solid biomass CHP",
    }

    # Replace Fueltype "Natural Gas" with the respective technology (OCGT or CCGT)
    df_agg.loc[df_agg["Fueltype"] == "Natural Gas", "Fueltype"] = df_agg.loc[
        df_agg["Fueltype"] == "Natural Gas", "Technology"
    ]

    fueltype_to_drop = [
        "Hydro",
        "Wind",
        "Solar",
        "Geothermal",
        "Waste",
        "Other",
        "CCGT, Thermal",
        "Battery",
        "Heat Storage",
    ]

    technology_to_drop = ["Pv", "Storage Technologies"]

    # drop unused fueltypes and technologies
    df_agg.drop(df_agg.index[df_agg.Fueltype.isin(fueltype_to_drop)], inplace=True)
    df_agg.drop(df_agg.index[df_agg.Technology.isin(technology_to_drop)], inplace=True)
    df_agg.Fueltype = df_agg.Fueltype.map(rename_fuel)
    
    # Fill missing DateIn
    df_agg["DateIn"] = df_agg.groupby("Fueltype")["DateIn"].transform(
        lambda x: x.fillna(x.mean() // 1)
    )
    df_agg.dropna(subset="DateIn", inplace=True)

    # Estimate missing DateOut
    fill = df_agg.Fueltype.map(costs.lifetime)
    if fill_lifetime:
        fill = df_agg.Fueltype.map(pd.Series(fill_lifetime, dtype=float)).combine_first(fill)
    df_agg["DateOut"] = df_agg.DateOut.combine_first(df_agg.DateIn + fill.fillna(30))

    # Plants commissioned after the base year are not existing capacity. The
    # grouping years reach 2050, so a planned unit (Hinkley Point C, DateIn
    # 2030) otherwise runs as a fixed asset from 2025 on: GB had 8.7 GW_e of
    # nuclear in 2025 instead of about 5.9 (scen_central_zbe_h35 run log §10
    # item 8). Later horizons get it through the corridors, the life-extension
    # tranches or the new-build link.
    if drop_future_fueltypes:
        future = df_agg.index[
            (df_agg.DateIn > baseyear)
            & df_agg.Fueltype.str.lower().isin([f.lower() for f in drop_future_fueltypes])
        ]
        if len(future):
            logger.info(
                "Base year %s: %d planned plants of %s left out (%.0f MW): %s",
                baseyear,
                len(future),
                sorted(set(df_agg.loc[future, "Fueltype"])),
                df_agg.loc[future, "Capacity"].sum(),
                list(df_agg.loc[future, "Name"]) if "Name" in df_agg else list(future),
            )
            df_agg.drop(future, inplace=True)

    # include renewables in df_agg
    add_existing_renewables(
        df_agg=df_agg,
        costs=costs,
        n=n,
        countries=countries,
        renewable_carriers=renewable_carriers,
    )
    if reconcile_baseyear_forced_build and agg_limits_file:
        from scripts.walloon_scripts.baseyear_forced_build import (
            reconcile_baseyear_forced_build as _reconcile,
        )

        _reconcile(
            df_agg,
            agg_limits_file,
            int(baseyear),
            grouping_years,
            scale_standing=reconcile_standing_fleet,
        )
    # drop assets which are already phased out / decommissioned
    phased_out = df_agg[df_agg["DateOut"] < baseyear].index
    df_agg.drop(phased_out, inplace=True)

    newer_assets = (df_agg.DateIn > max(grouping_years)).sum()
    if newer_assets:
        logger.warning(
            f"There are {newer_assets} assets with build year "
            f"after last power grouping year {max(grouping_years)}. "
            "These assets are dropped and not considered."
            "Consider to redefine the grouping years to keep them."
        )
        to_drop = df_agg[df_agg.DateIn > max(grouping_years)].index
        df_agg.drop(to_drop, inplace=True)

    df_agg["grouping_year"] = np.take(
        grouping_years, np.digitize(df_agg.DateIn, grouping_years, right=True)
    )

    # calculate (adjusted) remaining lifetime before phase-out (+1 because assuming
    # phase out date at the end of the year)
    df_agg["lifetime"] = df_agg.DateOut - df_agg["grouping_year"] + 1

    df = df_agg.pivot_table(
        index=["grouping_year", "Fueltype", "resource_class"],
        columns="bus",
        values="Capacity",
        aggfunc="sum",
    )

    lifetime = df_agg.pivot_table(
        index=["grouping_year", "Fueltype", "resource_class"],
        columns="bus",
        values="lifetime",
        aggfunc="mean",  # currently taken mean for clustering lifetimes
    )

    carrier = {
        "OCGT": "gas",
        "CCGT": "gas",
        "coal": "coal",
        "oil": "oil",
        "lignite": "lignite",
        "nuclear": "uranium",
        "urban central solid biomass CHP": "biomass",
    }

    for grouping_year, generator, resource_class in df.index:
        # capacity is the capacity in MW at each node for this
        capacity = df.loc[grouping_year, generator, resource_class]
        capacity = capacity[~capacity.isna()]
        capacity = _keep_existing_capacity(capacity, generator, capacity_threshold)
        suffix = "-ac" if generator == "offwind" else ""
        name_suffix = f" {generator}{suffix}-{grouping_year}"
        asset_i = capacity.index + name_suffix
        if generator in ["solar", "onwind", "offwind-ac"]:
            asset_i = capacity.index + " " + resource_class + name_suffix
            name_suffix = " " + resource_class + name_suffix
            cost_key = generator.split("-")[0]
            # to consider electricity grid connection costs or a split between
            # solar utility and rooftop as well, rather take cost assumptions
            # from existing network than from the cost database
            capital_cost = n.generators.loc[
                n.generators.carrier == generator + suffix, "capital_cost"
            ].mean()
            marginal_cost = n.generators.loc[
                n.generators.carrier == generator + suffix, "marginal_cost"
            ].mean()
            # check if assets are already in network (e.g. for 2020)
            already_build = n.generators.index.intersection(asset_i)
            new_build = asset_i.difference(n.generators.index)

            # this is for the year 2020
            if not already_build.empty:
                n.generators.loc[already_build, "p_nom"] = n.generators.loc[
                    already_build, "p_nom_min"
                ] = capacity.loc[already_build.str.replace(name_suffix, "")].values
            new_capacity = capacity.loc[new_build.str.replace(name_suffix, "")]

            name_suffix_by = f" {resource_class} {generator}{suffix}-{baseyear}"
            p_max_pu = n.generators_t.p_max_pu[capacity.index + name_suffix_by]

            if not new_build.empty:
                n.add(
                    "Generator",
                    new_capacity.index,
                    suffix=name_suffix,
                    bus=new_capacity.index,
                    carrier=generator,
                    p_nom=new_capacity,
                    marginal_cost=marginal_cost,
                    capital_cost=capital_cost,
                    efficiency=costs.at[cost_key, "efficiency"],
                    p_max_pu=p_max_pu.rename(columns=n.generators.bus),
                    build_year=grouping_year,
                    lifetime=costs.at[cost_key, "lifetime"],
                )

        else:
            bus0 = vars(spatial)[carrier[generator]].nodes
            if "EU" not in vars(spatial)[carrier[generator]].locations:
                bus0 = bus0.intersection(capacity.index + " " + carrier[generator])

            # check for missing bus
            missing_bus = pd.Index(bus0).difference(n.buses.index)
            if not missing_bus.empty:
                logger.info(f"add buses {bus0}")
                n.add(
                    "Bus",
                    bus0,
                    carrier=generator,
                    location=vars(spatial)[carrier[generator]].locations,
                    unit="MWh_el",
                )

            already_build = n.links.index.intersection(asset_i)
            new_build = asset_i.difference(n.links.index)
            lifetime_assets = lifetime.loc[
                grouping_year, generator, resource_class
            ].dropna()

            # this is for the year 2020
            if not already_build.empty:
                n.links.loc[already_build, "p_nom_min"] = capacity.loc[
                    already_build.str.replace(name_suffix, "")
                ].values

            if not new_build.empty:
                new_capacity = capacity.loc[new_build.str.replace(name_suffix, "")]

                if generator != "urban central solid biomass CHP":
                    n.add(
                        "Link",
                        new_capacity.index,
                        suffix=name_suffix,
                        bus0=bus0,
                        bus1=new_capacity.index,
                        bus2="co2 atmosphere",
                        carrier=generator,
                        marginal_cost=costs.at[generator, "efficiency"]
                        * costs.at[generator, "VOM"],  # NB: VOM is per MWel
                        capital_cost=costs.at[generator, "efficiency"]
                        * costs.at[
                            generator, "capital_cost"
                        ],  # NB: fixed cost is per MWel
                        p_nom=new_capacity / costs.at[generator, "efficiency"],
                        efficiency=costs.at[generator, "efficiency"],
                        efficiency2=costs.at[carrier[generator], "CO2 intensity"],
                        build_year=grouping_year,
                        lifetime=lifetime_assets.loc[new_capacity.index],
                    )
                else:
                    key = "central solid biomass CHP"
                    central_heat = n.buses.query(
                        "carrier == 'urban central heat'"
                    ).location.unique()
                    heat_buses = new_capacity.index.map(
                        lambda i: i + " urban central heat" if i in central_heat else ""
                    )

                    n.add(
                        "Link",
                        new_capacity.index,
                        suffix=name_suffix,
                        bus0=spatial.biomass.df.loc[new_capacity.index]["nodes"].values,
                        bus1=new_capacity.index,
                        bus2=heat_buses,
                        carrier=generator,
                        p_nom=new_capacity / costs.at[key, "efficiency"],
                        capital_cost=costs.at[key, "capital_cost"]
                        * costs.at[key, "efficiency"],
                        marginal_cost=costs.at[key, "VOM"],
                        efficiency=costs.at[key, "efficiency"],
                        build_year=grouping_year,
                        efficiency2=costs.at[key, "efficiency-heat"],
                        lifetime=lifetime_assets.loc[new_capacity.index],
                    )
        # check if existing capacities are larger than technical potential
        existing_large = n.generators[
            n.generators["p_nom_min"] > n.generators["p_nom_max"]
        ].index
        if len(existing_large):
            logger.warning(
                f"Existing capacities larger than technical potential for {existing_large},\
                           adjust technical potential to existing capacities"
            )
            n.generators.loc[existing_large, "p_nom_max"] = n.generators.loc[
                existing_large, "p_nom_min"
            ]
        # check if existing link capacities are larger than technical potential
        link_existing_large = n.links[n.links["p_nom_min"] > n.links["p_nom_max"]].index
        if len(link_existing_large):
            logger.warning(
                "Existing link capacities larger than technical potential for "
                f"{link_existing_large}, adjust technical potential to existing capacities",
            )
            n.links.loc[link_existing_large, "p_nom_max"] = n.links.loc[
                link_existing_large, "p_nom_min"
            ]


def get_efficiency(
    heat_system: HeatSystem,
    carrier: str,
    nodes: pd.Index,
    efficiencies: dict[str, float],
    costs: pd.DataFrame,
) -> pd.Series | float:
    """
    Computes the heating system efficiency based on the sector and carrier
    type.

    Parameters
    ----------
    heat_system : object
    carrier : str
        The type of fuel or energy carrier (e.g., 'gas', 'oil').
    nodes : pandas.Series
        A pandas Series containing node information used to match the heating efficiency data.
    efficiencies : dict
        A dictionary containing efficiency values for different carriers and sectors.
    costs : pandas.DataFrame
        A DataFrame containing boiler cost and efficiency data for different heating systems.

    Returns
    -------
    efficiency : pandas.Series or float
        A pandas Series mapping the efficiencies based on nodes for residential and services sectors, or a single
        efficiency value for other heating systems (e.g., urban central).

    Notes
    -----
    - For residential and services sectors, efficiency is mapped based on the nodes.
    - For other sectors, the default boiler efficiency is retrieved from the `costs` database.
    """

    if heat_system.value == "urban central":
        boiler_costs_name = getattr(heat_system, f"{carrier}_boiler_costs_name")
        efficiency = costs.at[boiler_costs_name, "efficiency"]
    elif heat_system.sector.value == "residential":
        key = f"{carrier} residential space efficiency"
        efficiency = nodes.str[:2].map(efficiencies[key])
    elif heat_system.sector.value == "services":
        key = f"{carrier} services space efficiency"
        efficiency = nodes.str[:2].map(efficiencies[key])
    else:
        raise ValueError(f"Heat system {heat_system} not defined.")

    return efficiency


def resolve_stock_age_ratios(
    costs_name: str,
    linear_ratios: pd.Series | list,
    valid_grouping_years: pd.Series | list,
    stock_age_profile: dict[str, dict[int, float]] | None,
) -> pd.Series | list:
    """Age distribution of the inherited stock for one technology.

    ``linear_ratios`` is the PyPSA-Eur default — installation assumed linear over
    the live grouping years — and is returned unless ``stock_age_profile`` names a
    substring of ``costs_name``. An explicit profile is reindexed on
    ``valid_grouping_years``, so a year already dead at the base year contributes
    nothing rather than shifting the others, and renormalised.

    The linear assumption over-ages a fleet that grew recently. Where the
    technology's own lifetime is shorter than ``default_heating_lifetime`` that
    costs a whole tranche between two planning horizons: reported capacity falls
    while delivered heat rises. ``docs/heat-softlink.md`` §5.
    """
    if not stock_age_profile:
        return linear_ratios
    for key, profile in stock_age_profile.items():
        if key not in costs_name:
            continue
        out = pd.Series(
            [float(profile.get(int(y), 0.0)) for y in valid_grouping_years]
        )
        total = out.sum()
        if total <= 0:
            logger.warning(
                "existing_capacities.heat_stock_age_profile[%r] puts no share on "
                "any live grouping year %s; using the linear default.",
                key,
                list(valid_grouping_years),
            )
            return linear_ratios
        if abs(total - 1.0) > 1e-6:
            logger.info(
                "heat_stock_age_profile[%r] sums to %.4f over the live grouping "
                "years; renormalising.",
                key,
                total,
            )
        return out / total
    return linear_ratios


def add_heating_capacities_installed_before_baseyear(
    n: pypsa.Network,
    costs: pd.DataFrame,
    baseyear: int,
    grouping_years: list[int],
    existing_capacities: pd.DataFrame,
    heat_pump_cop: xr.DataArray,
    heat_pump_source_types: dict[str, list[str]],
    efficiency_file: str,
    use_time_dependent_cop: bool,
    default_lifetime: int,
    energy_totals_year: int,
    capacity_threshold: float,
    use_electricity_distribution_grid: bool,
    stock_age_profile: dict[str, dict[int, float]] | None = None,
) -> None:
    """
    Add heating capacities installed before base year.

    Parameters
    ----------
    n : pypsa.Network
        Network to modify
    costs : pd.DataFrame
        Technology costs
    baseyear : int
        Base year for analysis
    grouping_years : list
        Intervals to group capacities
    heat_pump_cop : xr.DataArray
        Heat pump coefficients of performance
    use_time_dependent_cop : bool
        Use time-dependent COPs
    heating_default_lifetime : int
        Default lifetime for heating systems
    existing_capacities : pd.DataFrame
        Existing heating capacity distribution
    heat_pump_source_types : dict
        Heat pump sources by system type
    efficiency_file : str
        Path to heating efficiencies file
    energy_totals_year : int
        Year for energy totals
    capacity_threshold : float
        Minimum capacity threshold
    use_electricity_distribution_grid : bool
        Whether to use electricity distribution grid
    stock_age_profile : dict, optional
        Per-technology override of the age distribution of the inherited stock,
        ``{cost technology substring: {grouping_year: share}}``. Without it every
        technology is spread over the valid grouping years assuming installation
        was linear in the past, which over-ages a fleet that grew recently: a
        heat pump whose lifetime is shorter than ``default_lifetime`` then loses
        its oldest tranche between two planning horizons, and the reported
        capacity falls while the delivered heat rises. Walloon values and their
        derivation from the TIMES stock trajectory: ``docs/heat-softlink.md`` §5.
    """
    logger.debug(f"Adding heating capacities installed before {baseyear}")

    # Load heating efficiencies
    heating_efficiencies = pd.read_csv(efficiency_file, index_col=[1, 0]).loc[
        energy_totals_year
    ]

    ratios = []
    valid_grouping_years = []

    for heat_system in existing_capacities.columns.get_level_values(0).unique():
        heat_system = HeatSystem(heat_system)

        nodes = pd.Index(
            n.buses.location[n.buses.index.str.contains(f"{heat_system} heat")]
        )

        if (
            not heat_system == HeatSystem.URBAN_CENTRAL
        ) and use_electricity_distribution_grid:
            nodes_elec = nodes + " low voltage"
        else:
            nodes_elec = nodes

            too_large_grouping_years = [
                gy for gy in grouping_years if gy >= int(baseyear)
            ]
            if too_large_grouping_years:
                logger.warning(
                    f"Grouping years >= baseyear are ignored. Dropping {too_large_grouping_years}."
                )
            valid_grouping_years = pd.Series(
                [
                    int(grouping_year)
                    for grouping_year in grouping_years
                    if int(grouping_year) + default_lifetime > int(baseyear)
                    and int(grouping_year) < int(baseyear)
                ]
            )

            assert valid_grouping_years.is_monotonic_increasing

            if len(valid_grouping_years) == 0:
                logger.warning(
                    f"No valid grouping years found for {heat_system}. "
                    "No existing capacities will be added."
                )
                ratios = []
            else:
                # get number of years of each interval
                _years = valid_grouping_years.diff()
                # Fill NA from .diff() with value for the first interval
                _years[0] = valid_grouping_years[0] - baseyear + default_lifetime
                # Installation is assumed to be linear for the past
                ratios = _years / _years.sum()

        for index, grouping_year in enumerate(valid_grouping_years):
            ratio = ratios[index]
            # Add heat pumps
            for heat_source in heat_pump_source_types[heat_system.system_type.value]:
                costs_name = heat_system.heat_pump_costs_name(heat_source)
                # Heat pumps may carry their own age distribution: the Walloon
                # fleet is far younger than a linear spread implies.
                hp_ratio = resolve_stock_age_ratios(
                    costs_name, ratios, valid_grouping_years, stock_age_profile
                )[index]

                efficiency = (
                    heat_pump_cop.sel(
                        heat_system=heat_system.system_type.value,
                        heat_source=heat_source,
                        name=nodes,
                    )
                    .to_pandas()
                    .reindex(index=n.snapshots)
                    if use_time_dependent_cop
                    else costs.at[costs_name, "efficiency"]
                )

                n.add(
                    "Link",
                    nodes,
                    suffix=f" {heat_system} {heat_source} heat pump-{grouping_year}",
                    bus0=nodes + " " + heat_system.value + " heat",
                    bus1=nodes_elec,
                    carrier=f"{heat_system} {heat_source} heat pump",
                    efficiency=1 / efficiency.clip(lower=0.001),
                    capital_cost=costs.at[costs_name, "capital_cost"],
                    p_nom=existing_capacities.loc[
                        nodes, (heat_system.value, f"{heat_source} heat pump")
                    ]
                    * hp_ratio,
                    p_max_pu=0,
                    p_min_pu=-1 * efficiency / efficiency.clip(lower=0.001),
                    build_year=int(grouping_year),
                    lifetime=costs.at[costs_name, "lifetime"],
                )

            # add resistive heater, gas boilers and oil boilers
            n.add(
                "Link",
                nodes,
                suffix=f" {heat_system} resistive heater-{grouping_year}",
                bus0=nodes_elec,
                bus1=nodes + " " + heat_system.value + " heat",
                carrier=heat_system.value + " resistive heater",
                efficiency=costs.at[
                    heat_system.resistive_heater_costs_name, "efficiency"
                ],
                capital_cost=(
                    costs.at[heat_system.resistive_heater_costs_name, "efficiency"]
                    * costs.at[heat_system.resistive_heater_costs_name, "capital_cost"]
                ),
                p_nom=(
                    existing_capacities.loc[
                        nodes, (heat_system.value, "resistive heater")
                    ]
                    * ratio
                    / costs.at[heat_system.resistive_heater_costs_name, "efficiency"]
                ),
                build_year=int(grouping_year),
                lifetime=costs.at[heat_system.resistive_heater_costs_name, "lifetime"],
            )

            efficiency = get_efficiency(
                heat_system, "gas", nodes, heating_efficiencies, costs
            )

            n.add(
                "Link",
                nodes,
                suffix=f" {heat_system} gas boiler-{grouping_year}",
                bus0="EU gas" if "EU gas" in spatial.gas.nodes else nodes + " gas",
                bus1=nodes + " " + heat_system.value + " heat",
                bus2="co2 atmosphere",
                carrier=heat_system.value + " gas boiler",
                efficiency=efficiency,
                efficiency2=costs.at["gas", "CO2 intensity"],
                capital_cost=(
                    costs.at[heat_system.gas_boiler_costs_name, "efficiency"]
                    * costs.at[heat_system.gas_boiler_costs_name, "capital_cost"]
                ),
                p_nom=(
                    existing_capacities.loc[nodes, (heat_system.value, "gas boiler")]
                    * ratio
                    / costs.at[heat_system.gas_boiler_costs_name, "efficiency"]
                ),
                build_year=int(grouping_year),
                lifetime=costs.at[heat_system.gas_boiler_costs_name, "lifetime"],
            )

            efficiency = get_efficiency(
                heat_system, "oil", nodes, heating_efficiencies, costs
            )

            n.add(
                "Link",
                nodes,
                suffix=f" {heat_system} oil boiler-{grouping_year}",
                bus0=spatial.oil.nodes,
                bus1=nodes + " " + heat_system.value + " heat",
                bus2="co2 atmosphere",
                carrier=heat_system.value + " oil boiler",
                efficiency=efficiency,
                efficiency2=costs.at["oil", "CO2 intensity"],
                capital_cost=costs.at[heat_system.oil_boiler_costs_name, "efficiency"]
                * costs.at[heat_system.oil_boiler_costs_name, "capital_cost"],
                p_nom=(
                    existing_capacities.loc[nodes, (heat_system.value, "oil boiler")]
                    * ratio
                    / costs.at[heat_system.oil_boiler_costs_name, "efficiency"]
                ),
                build_year=int(grouping_year),
                lifetime=costs.at[
                    f"{heat_system.central_or_decentral} gas boiler", "lifetime"
                ],
            )

            efficiency = get_efficiency(
                heat_system, "biomass", nodes, heating_efficiencies, costs
            )

            # prevents redundant addition of urban central biomass boiler which tends to crash
            if (
                existing_capacities.loc[
                    nodes, (heat_system.value, "biomass boiler")
                ].sum()
                > 0
            ):
                bus0 = biomass_fuel_buses(spatial, nodes)
                n.add(
                    "Link",
                    nodes,
                    suffix=f" {heat_system} biomass boiler-{grouping_year}",
                    bus0=bus0,
                    bus1=nodes + " " + heat_system.value + " heat",
                    carrier=heat_system.value + " biomass boiler",
                    efficiency=efficiency,
                    capital_cost=efficiency
                    * costs.at["biomass boiler", "capital_cost"],
                    p_nom=(
                        existing_capacities.loc[
                            nodes, (heat_system.value, "biomass boiler")
                        ]
                        * ratio
                        / efficiency
                    ),
                    build_year=int(grouping_year),
                    lifetime=costs.at["biomass boiler", "lifetime"],
                )

            # delete links with p_nom=nan corresponding to extra nodes in country
            n.remove(
                "Link",
                [
                    index
                    for index in n.links.index.to_list()
                    if str(grouping_year) in index and np.isnan(n.links.p_nom[index])
                ],
            )

            # delete links with capacities below threshold
            n.remove(
                "Link",
                [
                    index
                    for index in n.links.index.to_list()
                    if str(grouping_year) in index
                    and n.links.p_nom[index] < capacity_threshold
                ],
            )


if __name__ == "__main__":
    if "snakemake" not in globals():
        from scripts._helpers import mock_snakemake

        snakemake = mock_snakemake(
            "add_existing_baseyear",
            configfiles="config/test/config.myopic.yaml",
            clusters="5",
            opts="",
            sector_opts="",
            planning_horizons=2030,
        )

    configure_logging(snakemake)  # pylint: disable=E0606
    set_scenario_config(snakemake)

    update_config_from_wildcards(snakemake.config, snakemake.wildcards)

    options = snakemake.params.sector

    renewable_carriers = snakemake.params.carriers

    baseyear = snakemake.params.baseyear

    n = pypsa.Network(snakemake.input.network)

    # define spatial resolution of carriers
    spatial = define_spatial(n.buses[n.buses.carrier == "AC"].index, options)
    add_build_year_to_new_assets(n, baseyear)

    costs = load_costs(snakemake.input.costs)

    grouping_years_power = snakemake.params.existing_capacities["grouping_years_power"]
    grouping_years_heat = snakemake.params.existing_capacities["grouping_years_heat"]
    # Declared on the rule since 2026-09-05; the config fallback keeps the
    # script runnable outside snakemake.
    reconcile_opts = dict(
        getattr(snakemake.params, "baseyear_reconcile", None)
        or snakemake.config.get("electricity", {}).get(
            "baseyear_reconcile_forced_build", {}
        )
    )

    add_power_capacities_installed_before_baseyear(
        n=n,
        costs=costs,
        grouping_years=grouping_years_power,
        baseyear=baseyear,
        powerplants_file=snakemake.input.powerplants,
        countries=snakemake.config["countries"],
        capacity_threshold=snakemake.params.existing_capacities["threshold_capacity"],
        lifetime_values=snakemake.params.costs["fill_values"],
        renewable_carriers=renewable_carriers,
        fill_lifetime=snakemake.params.existing_capacities.get("fill_lifetime"),
        drop_future_fueltypes=snakemake.params.existing_capacities.get("drop_future_plants"),
        agg_limits_file=getattr(
            snakemake.input,
            "agg_p_nom_limits",
            snakemake.config.get("solving", {})
            .get("agg_p_nom_limits", {})
            .get("file"),
        ),
        reconcile_baseyear_forced_build=bool(reconcile_opts.get("enable", False)),
        reconcile_standing_fleet=bool(
            reconcile_opts.get("scale_standing_fleet", False)
        ),
    )

    if options["heating"]:
        # one could use baseyear here instead (but dangerous if no data)
        fn = snakemake.input.heating_efficiencies
        year = int(snakemake.params["energy_totals_year"])
        heating_efficiencies = pd.read_csv(fn, index_col=[1, 0]).loc[year]

        add_heating_capacities_installed_before_baseyear(
            n=n,
            costs=costs,
            baseyear=baseyear,
            grouping_years=grouping_years_heat,
            heat_pump_cop=xr.open_dataarray(snakemake.input.cop_profiles),
            use_time_dependent_cop=options["time_dep_hp_cop"],
            default_lifetime=snakemake.params.existing_capacities[
                "default_heating_lifetime"
            ],
            existing_capacities=pd.read_csv(
                snakemake.input.existing_heating_distribution,
                header=[0, 1],
                index_col=0,
            ),
            heat_pump_source_types=snakemake.params.heat_pump_sources,
            efficiency_file=snakemake.input.heating_efficiencies,
            energy_totals_year=snakemake.params["energy_totals_year"],
            capacity_threshold=snakemake.params.existing_capacities[
                "threshold_capacity"
            ],
            use_electricity_distribution_grid=options["electricity_distribution_grid"],
            stock_age_profile=snakemake.params.existing_capacities.get(
                "heat_stock_age_profile"
            ),
        )

    # Set defaults for missing missing values

    if options.get("cluster_heat_buses", False):
        cluster_heat_buses(n)

    n.meta = dict(snakemake.config, **dict(wildcards=dict(snakemake.wildcards)))

    sanitize_custom_columns(n)
    sanitize_carriers(n, snakemake.config)
    add_BEWAL_nuclear(
        n=n,
        planning_horizon=int(snakemake.wildcards.planning_horizons),
        extendable_nuclear_nodes=(
            snakemake.config["electricity"]["extendable_carriers"]
            .get("extendable_nuclear_links", {})
        ),
    )
    # The existing foreign fleets in the base year: the plant data retires the
    # French reactors at 38-41 years, so without this 2025 had 39.4 GW_e of
    # French nuclear instead of about 63 (scen_central_zbe_h35 run log §10 item 8).
    # Fixed: an existing fleet is not a decision, and no 2025 corridor pins it.
    add_nuclear_lto(
        n,
        int(snakemake.wildcards.planning_horizons),
        costs,
        lto_options(snakemake.config),
        fixed=True,
    )
    apply_nuclear_inflexibility(n, snakemake.config)

    update_BEWAL_potentials(
        n=n,
        planning_horizons=int(snakemake.wildcards.planning_horizons),
        walloon_potentials=snakemake.input.get("walloon_potentials"),
    )

    apply_baseyear_pv_split(
        n=n,
        cfg=snakemake.config.get("electricity", {}).get("baseyear_pv_split")
        or {},
        baseyear=int(baseyear),
    )
    if belgian_zones.enabled(snakemake.config):
        # Multinodal Belgium, phase 2: the existing fleet and this horizon's
        # VRE go from the regional buses to their zones, after every regional
        # adjustment above has addressed them by their regional names.
        _zcfg = belgian_zones.zones_config(snakemake.config)
        belgian_zones.place_regional_assets(
            n,
            belgian_zones.load_zone_data(belgian_zones.zone_files(snakemake.input, _zcfg)),
            _zcfg,
            int(baseyear),
            grouping_years=grouping_years_power,
        )
    n.export_to_netcdf(snakemake.output[0])
