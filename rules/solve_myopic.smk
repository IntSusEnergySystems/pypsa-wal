# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT


rule add_existing_baseyear:
    message:
        "Adding existing infrastructure for base year for {wildcards.clusters} clusters, {wildcards.planning_horizons} planning horizons, {wildcards.opts} electric options and {wildcards.sector_opts} sector options"
    params:
        baseyear=config_provider("scenario", "planning_horizons", 0),
        sector=config_provider("sector"),
        existing_capacities=config_provider("existing_capacities"),
        carriers=config_provider("electricity", "renewable_carriers"),
        costs=config_provider("costs"),
        heat_pump_sources=config_provider("sector", "heat_pump_sources"),
        energy_totals_year=config_provider("energy", "energy_totals_year"),
        conventional=config_provider("conventional"),
        # Read straight from snakemake.config until 2026-09-05, so editing the
        # flag or the pins left the brownfield network stale (F7). Both are
        # declared now: the flag as a param, the caps file as an input.
        baseyear_reconcile=config_provider(
            "electricity", "baseyear_reconcile_forced_build"
        ),
    input:
        unpack(input_belgian_zones),
        network=resources(
            "networks/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.nc"
        ),
        powerplants=resources("powerplants_s_{clusters}.csv"),
        walloon_potentials=config_provider("electricity", "walloon_potentials"),
        agg_p_nom_limits=config_provider("solving", "agg_p_nom_limits", "file"),
        nuclear_p_max_pu=config_provider("conventional", "nuclear", "p_max_pu"),
        costs=lambda w: resources(
            f"costs_{config_provider('scenario', 'planning_horizons',0)(w)}_processed.csv"
        ),
        cop_profiles=resources("cop_profiles_base_s_{clusters}_{planning_horizons}.nc"),
        existing_heating_distribution=resources(
            "existing_heating_distribution_base_s_{clusters}_{planning_horizons}.csv"
        ),
        heating_efficiencies=resources("heating_efficiencies_{clusters}_{planning_horizons}.csv"),
    output:
        resources(
            "networks/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}_brownfield.nc"
        ),
    wildcard_constraints:
        # TODO: The first planning_horizon needs to be aligned across scenarios
        # snakemake does not support passing functions to wildcard_constraints
        # reference: https://github.com/snakemake/snakemake/issues/2703
        planning_horizons=config["scenario"]["planning_horizons"][0],  #only applies to baseyear
    threads: 1
    resources:
        mem_mb=3000,
    log:
        logs(
            "add_existing_baseyear_base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.log"
        ),
    benchmark:
        benchmarks(
            "add_existing_baseyear/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}"
        )
    script:
        scripts("add_existing_baseyear.py")


def input_profile_tech_brownfield(w):
    return {
        f"profile_{tech}": resources("profile_{clusters}_" + tech + ".nc")
        for tech in config_provider("electricity", "renewable_carriers")(w)
        if tech != "hydro"
    }


rule add_brownfield:
    message:
        "Adding brownfield constraints for existing infrastructure for {wildcards.clusters} clusters, {wildcards.planning_horizons} planning horizons, {wildcards.opts} electric options and {wildcards.sector_opts} sector options"
    params:
        H2_retrofit=config_provider("sector", "H2_retrofit"),
        H2_retrofit_capacity_per_CH4=config_provider(
            "sector", "H2_retrofit_capacity_per_CH4"
        ),
        threshold_capacity=config_provider("existing_capacities", "threshold_capacity"),
        snapshots=config_provider("snapshots"),
        drop_leap_day=config_provider("enable", "drop_leap_day"),
        carriers=config_provider("electricity", "renewable_carriers"),
        heat_pump_sources=config_provider("sector", "heat_pump_sources"),
        tes=config_provider("sector", "tes"),
        dynamic_ptes_capacity=config_provider(
            "sector", "district_heating", "ptes", "dynamic_capacity"
        ),
        transmission_limit=config_provider("electricity", "transmission_limit_myopic"),
        conventional=config_provider("conventional"),
    input:
        unpack(input_belgian_zones),
        unpack(input_profile_tech_brownfield),
        costs=resources("costs_{planning_horizons}_processed.csv"),
        walloon_potentials=config_provider("electricity", "walloon_potentials"),
        nuclear_p_max_pu=config_provider("conventional", "nuclear", "p_max_pu"),
        ntc_floors="data/walloon/ntc_floors.csv",
        # Re-applied after set_transmission_limit re-costs the branches.
        transmission_cost_overrides=config_provider(
            "sector", "network_calibration", "transmission_cost_overrides", default=[]
        ),
        network=resources(
            "networks/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.nc"
        ),
        network_p=solved_previous_horizon,  #solved network at previous time step
    output:
        resources(
            "networks/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}_brownfield.nc"
        ),
    threads: 4
    resources:
        mem_mb=10000,
    log:
        logs(
            "add_brownfield_base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.log"
        ),
    benchmark:
        benchmarks(
            "add_brownfield/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}"
        )
    script:
        scripts("add_brownfield.py")


ruleorder: add_existing_baseyear > add_brownfield


rule solve_sector_network_myopic:
    message:
        "Solving sector-coupled network with myopic foresight for {wildcards.clusters} clusters, {wildcards.planning_horizons} planning horizons, {wildcards.opts} electric options and {wildcards.sector_opts} sector options"
    params:
        solving=config_provider("solving"),
        foresight=config_provider("foresight"),
        co2_sequestration_potential=config_provider(
            "sector", "co2_sequestration_potential", default=200
        ),
        custom_extra_functionality=input_custom_extra_functionality,
        sector=config_provider("sector"),
    input:
        unpack(input_belgian_zones),
        network=resources(
            "networks/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}_brownfield.nc"
        ),
        co2_totals_name=resources("co2_totals_{clusters}_{planning_horizons}.csv"),
        heating_targets=input_times_heating_targets,
        # Not read by the script — declared so that editing a constraint
        # implementation invalidates the solved networks. Without it Snakemake
        # sees an up-to-date network, skips the solve, and a comparison run
        # silently re-archives the *previous* answer.
        custom_extra_functionality_modules=input_custom_extra_functionality_modules,
    output:
        network=RESULTS
        + "networks/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.nc",
        config=RESULTS
        + "configs/config.base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.yaml",
        model=(
            RESULTS
            + "models/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.nc"
            if config["solving"]["options"]["store_model"]
            else []
        ),
        # Option B': the reconstructed per-group heat profiles the solve was
        # pinned to. Declared (rather than written next to the log) so that the
        # `shadow` directory copies it back and Snakemake can clean it up.
        heating_profiles=(
            RESULTS
            + "heating_profiles/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}.csv"
            if config.get("sector", {})
            .get("times_heat", {})
            .get("profile", {})
            .get("enable", False)
            and config.get("sector", {})
            .get("times_heat", {})
            .get("profile", {})
            .get("export", True)
            else []
        ),
    shadow:
        shadow_config
    log:
        solver=RESULTS
        + "logs/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}_solver.log",
        memory=RESULTS
        + "logs/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}_memory.log",
        python=RESULTS
        + "logs/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}_python.log",
    threads: solver_threads
    resources:
        mem_mb=config_provider("solving", "mem_mb"),
        runtime=config_provider("solving", "runtime", default="6h"),
    benchmark:
        (
            RESULTS
            + "benchmarks/solve_sector_network/base_s_{clusters}_{opts}_{sector_opts}_{planning_horizons}"
        )
    script:
        scripts("solve_network.py")
