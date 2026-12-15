# SPDX-FileCopyrightText: Contributors to PyPSA-Eur <https://github.com/pypsa/pypsa-eur>
#
# SPDX-License-Identifier: MIT

import copy
from functools import partial, lru_cache

import os, sys, glob
import requests


import pandas as pd
import json

path = workflow.source_path("../scripts/_helpers.py")
sys.path.insert(0, os.path.dirname(path))

from scripts._helpers import update_config_from_wildcards
from snakemake.utils import update_config


def get_config(config, keys, default=None):
    """Retrieve a nested value from a dictionary using a tuple of keys."""
    value = config
    for key in keys:
        if isinstance(value, list):
            value = value[key]
        else:
            value = value.get(key, default)
        if value == default:
            return default
    return value


def merge_configs(base_config, scenario_config):
    """Merge base config with a specific scenario without modifying the original."""
    merged = copy.deepcopy(base_config)
    update_config(merged, scenario_config)
    return merged


@lru_cache
def scenario_config(scenario_name):
    """Retrieve a scenario config based on the overrides from the scenario file."""
    return merge_configs(config, scenarios[scenario_name])


def static_getter(wildcards, keys, default):
    """Getter function for static config values."""
    config_with_wildcards = update_config_from_wildcards(
        config, wildcards, inplace=False
    )
    return get_config(config_with_wildcards, keys, default)


def dynamic_getter(wildcards, keys, default):
    """Getter function for dynamic config values based on scenario."""
    if "run" not in wildcards.keys():
        return get_config(config, keys, default)
    scenario_name = wildcards.run
    if scenario_name not in scenarios:
        raise ValueError(
            f"Scenario {scenario_name} not found in file {config['run']['scenarios']['file']}."
        )
    config_with_scenario = scenario_config(scenario_name)
    config_with_wildcards = update_config_from_wildcards(
        config_with_scenario, wildcards, inplace=False
    )
    return get_config(config_with_wildcards, keys, default)


def config_provider(*keys, default=None):
    """Dynamically provide config values based on 'run' -> 'name'.

    Usage in Snakemake rules would look something like:
    params:
        my_param=config_provider("key1", "key2", default="some_default_value")
    """
    # Using functools.partial to freeze certain arguments in our getter functions.
    if config["run"].get("scenarios", {}).get("enable", False):
        return partial(dynamic_getter, keys=keys, default=default)
    else:
        return partial(static_getter, keys=keys, default=default)


@lru_cache
def load_data_versions(file_path):
    data_versions = pd.read_csv(
        file_path,
        dtype=str,
        na_filter=False,
        delimiter=",",
        comment="#",
    )

    # Turn space-separated tags into individual columns
    data_versions["tags"] = data_versions["tags"].str.split()
    exploded = data_versions.explode("tags")
    dummies = pd.get_dummies(exploded["tags"], dtype=bool)
    tags_matrix = dummies.groupby(dummies.index).max()
    data_versions = data_versions.join(tags_matrix)

    return data_versions


def dataset_version(
    name: str,
) -> pd.Series:
    """
    Return the dataset version information and url for a given dataset name.

    The dataset name is used to determine the source and version of the dataset from the configuration.
    Then the 'data/versions.csv' file is queried to find the matching dataset entry.

    Parameters:
    name: str
        The name of the dataset to retrieve version information for.

    Returns:
    pd.Series
        A pandas Series containing the dataset version information, including source, version, tags, and URL
    """

    dataset_config = config["data"][
        name
    ]  # TODO as is right now, it is not compatible with config_provider

    # To use PyPSA-Eur as a snakemake module, the path to the versions.csv file needs to be
    # registered relative to the current file with Snakemake:
    fp = workflow.source_path("../data/versions.csv")
    data_versions = load_data_versions(fp)

    dataset = data_versions.loc[
        (data_versions["dataset"] == name)
        & (data_versions["source"] == dataset_config["source"])
        & (data_versions["supported"])  # Limit to supported versions only
        & (
            data_versions["version"] == dataset_config["version"]
            if "latest" != dataset_config["version"]
            else True
        )
        & (data_versions["latest"] if "latest" == dataset_config["version"] else True)
    ]

    if dataset.empty:
        raise ValueError(
            f"Dataset '{name}' with source '{dataset_config['source']}' for '{dataset_config['version']}' not found in data/versions.csv."
        )

    # Return single-row DataFrame as a Series
    dataset = dataset.squeeze()

    # Generate output folder path in the `data` directory
    dataset["folder"] = Path(
        "data", name, dataset["source"], dataset["version"]
    ).as_posix()

    return dataset


def solver_threads(w):
    solver_options = config_provider("solving", "solver_options")(w)
    option_set = config_provider("solving", "solver", "options")(w)
    solver_option_set = solver_options[option_set]
    threads = solver_option_set.get("threads") or solver_option_set.get("Threads") or 4
    return threads


def memory(w):
    factor = 3.0
    for o in w.opts.split("-"):
        m = re.match(r"^(\d+)h$", o, re.IGNORECASE)
        if m is not None:
            factor /= int(m.group(1))
            break
    for o in w.opts.split("-"):
        m = re.match(r"^(\d+)seg$", o, re.IGNORECASE)
        if m is not None:
            factor *= int(m.group(1)) / 8760
            break
    if w.clusters == "all" or w.clusters == "adm":
        return int(factor * (18000 + 180 * 4000))
    else:
        return int(factor * (10000 + 195 * int(w.clusters)))


#: Modules `data/custom_extra_functionality.py` imports at solve time. Snakemake
#: tracks the hook file itself, but not what it imports, so editing a constraint
#: implementation left every solved network on disk looking up to date — the run
#: then silently re-archived the *previous* answer. Same class of bug as the
#: mapping CSVs not invalidating `wallon_demands_*.csv`
#: (docs/heat-softlink.md §9).
CUSTOM_EXTRA_FUNCTIONALITY_MODULES = [
    "scripts/walloon_scripts/times_heat_softlink.py",
    "scripts/walloon_scripts/times_heat_profiles.py",
]


def input_belgian_zones(w):
    """Zone data and zone weather of the multinodal Belgian prototype (`walloon_zones`).

    Declared as inputs of prepare_sector_network, add_existing_baseyear,
    add_brownfield and the myopic solve only when the block is enabled, so a
    three-region run neither needs nor tracks them. Files of
    data/walloon/grid_be/<zoning>/ unless `walloon_zones.files` overrides a kind.
    """
    if not config_provider("walloon_zones", "enable", default=False)(w):
        return {}
    zoning = config_provider("walloon_zones", "zoning", default="z11")(w)
    base = f"data/walloon/grid_be/{zoning}"
    files = {kind: f"{base}/zone_{kind}.csv" for kind in ("lines", "transformers", "keys", "plants")}
    files["zones"] = f"{base}/zones.csv"
    if os.path.exists(f"{base}/zone_hv_lines.csv"):
        files["hv_lines"] = f"{base}/zone_hv_lines.csv"
    custom = config_provider("walloon_zones", "files", default={})(w) or {}
    files.update(custom)
    out = {f"zones_{kind}": path for kind, path in files.items()}
    out["zones_module"] = "scripts/walloon_scripts/belgian_zones.py"
    if config_provider("walloon_zones", "zone_profiles", default=True)(w):
        for tech in ("onwind", "solar"):
            out[f"zones_profile_{tech}"] = resources(
                f"belgian_zone_profiles_{zoning}_{{clusters}}_{tech}.nc"
            )
    return out


def input_custom_extra_functionality(w):
    path = config_provider(
        "solving", "options", "custom_extra_functionality", default=False
    )(w)
    if path:
        return os.path.join(os.path.dirname(workflow.snakefile), path)
    return []


def input_custom_extra_functionality_modules(w):
    """The modules above, declared as rule *inputs* so their content is tracked.

    ``custom_extra_functionality`` is a **param** (``solve_network.py`` imports
    the module from that path), and a param only retriggers a rule when its
    *value* changes — the path does not change when the file does. Declaring the
    modules as inputs is what makes an edit invalidate the solved networks.
    """
    if not input_custom_extra_functionality(w):
        return []
    # Plain workdir-relative paths, like every other repo file a rule reads.
    # Do NOT resolve against `workflow.snakefile`: that is what the upstream
    # `custom_extra_functionality` line does, and on this checkout it produces a
    # path that does not exist (`<repo>/../data/...`).
    return [module for module in CUSTOM_EXTRA_FUNCTIONALITY_MODULES if os.path.exists(module)]


def input_times_heating_targets(w):
    """TIMES per-technology heat targets, only for a TIMES-coupled run.

    Option C (``sector.times_heat.energy_mix``) reads them in
    ``custom_extra_functionality``; without ``sector.times_demand`` there is no
    ``.vd`` to extract them from, so the input must not be declared at all.
    """
    if config_provider("sector", "times_demand", default=False)(w):
        return resources("heating_targets_{planning_horizons}.csv")
    return []


def input_times_heating_capacities(w):
    """TIMES base-year heat stock, only when it replaces the EU-dataset row."""
    if config_provider(
        "sector", "times_heat", "base_year_capacities", default=False
    )(w):
        return resources("heating_capacities_{planning_horizons}.csv")
    return []


def input_times_wallon_demands_baseyear(w):
    """Base-year ``wallon_demands``, only for the ``times_base_year`` split.

    The TIMES archetype urban/rural split drifts across horizons (59 % rural in
    2025 → 37 % in 2050), which moves dwellings between PyPSA heat buses. Freezing
    the split at the first planning horizon needs that horizon's export as well as
    the current one.
    """
    if (
        config_provider("sector", "times_heat", "urban_rural_split", default="times")(w)
        == "times_base_year"
    ):
        baseyear = config_provider("scenario", "planning_horizons", 0)(w)
        return resources(f"wallon_demands_{baseyear}.csv")
    return []


def output_model(path_template):
    def _output_model(w):
        if config_provider("solving", "options", "store_model")(w):
            return path_template.format(**dict(w))
        return []

    return _output_model


def solved_previous_horizon(w):
    planning_horizons = config_provider("scenario", "planning_horizons")(w)
    i = planning_horizons.index(int(w.planning_horizons))
    planning_horizon_p = str(planning_horizons[i - 1])

    return (
        RESULTS
        + "networks/base_s_{clusters}_{opts}_{sector_opts}_"
        + planning_horizon_p
        + ".nc"
    )


def input_cutout(wildcards, cutout_names="default"):

    cutouts_path = dataset_version("cutout")["folder"]

    if cutout_names == "default":
        cutout_names = config_provider("atlite", "default_cutout")(wildcards)

    if isinstance(cutout_names, list):
        return [f"{cutouts_path}/{cn}.nc" for cn in cutout_names]
    else:
        return f"{cutouts_path}/{cutout_names}.nc"
