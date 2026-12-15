# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Hourly wind or PV capacity factors per Belgian zone (``walloon_zones``).

The regional profiles (``profile_adm_<tech>.nc``) give one weather series per
region. This rule computes one per zone of the chosen zoning, with the same
cutout, the same resource settings and the same eligibility as the regional
profile: the ``adm`` availability matrix (eligible share of each cutout cell in
Belgium) is spread over the zones in proportion to the zone's area in the cell,
and atlite converts the weather with the layout ``capacity factor x area x
capacity_per_sqkm``, as ``build_renewable_profiles`` does.

``belgian_zones.place_regional_assets`` uses the zone profiles as deviations from
the region (p_z = p_R + q_z - q_R), so the regional calibration is kept on
average. Output: ``profile`` (time x zone, p.u.) and ``p_nom_max`` (zone, MW, the
eligible capacity, for weighting).
"""


import logging

import geopandas as gpd
import numpy as np
import xarray as xr

from scripts._helpers import configure_logging, get_snapshots, load_cutout, set_scenario_config

logger = logging.getLogger(__name__)


def zone_matrix(cutout, availability: xr.DataArray, shapes: gpd.GeoDataFrame) -> xr.DataArray:
    """Eligible share of each cell per zone (zone, y, x)."""
    cells = cutout.grid.to_crs(3035)
    zones = shapes.to_crs(3035)
    be = availability.sel(bus=[b for b in availability.bus.values if str(b).startswith("BE")]).sum("bus")
    be = be.sel(x=cutout.coords["x"], y=cutout.coords["y"], method="nearest")
    be = be.assign_coords(x=cutout.coords["x"], y=cutout.coords["y"])
    inter = np.zeros((len(zones), len(cells)))
    for j, cell in enumerate(cells.geometry):
        a = zones.intersection(cell).area.values
        if a.sum() > 0:
            inter[:, j] = a / a.sum()
    frac = xr.DataArray(
        inter.reshape(len(zones), *cutout.shape),
        coords={"zone": zones.index.values, "y": cutout.coords["y"], "x": cutout.coords["x"]},
        dims=["zone", "y", "x"],
    )
    return frac * be


if __name__ == "__main__":
    if "snakemake" not in globals():
        from scripts._helpers import mock_snakemake

        snakemake = mock_snakemake(
            "build_belgian_zone_profiles", zoning="z11", clusters="adm", technology="onwind"
        )
    configure_logging(snakemake)
    set_scenario_config(snakemake)

    technology = snakemake.wildcards.technology
    params = snakemake.params.renewable[technology]
    resource = dict(params["resource"])
    tech = next(t for t in ["panel", "turbine"] if t in resource)
    models = resource[tech]
    if isinstance(models, dict):
        resource[tech] = models[next(iter(models))]
    resource["show_progress"] = False
    correction_factor = params.get("correction_factor", 1.0)
    capacity_per_sqkm = params["capacity_per_sqkm"]

    shapes = gpd.read_file(snakemake.input.shapes).set_index("zone")
    minx, miny, maxx, maxy = shapes.total_bounds
    sns = get_snapshots(snakemake.params.snapshots, snakemake.params.drop_leap_day)
    cutout = load_cutout(snakemake.input.cutout, time=sns)
    cutout = cutout.sel(x=slice(minx - 0.5, maxx + 0.5), y=slice(miny - 0.5, maxy + 0.5))
    logger.info("Cutout subset for Belgium: %s cells, %d hours.", cutout.shape, len(cutout.coords["time"]))

    availability = xr.open_dataarray(snakemake.input.availability_matrix)
    matrix = zone_matrix(cutout, availability, shapes)

    area = cutout.grid.to_crs(3035).area / 1e6
    area = xr.DataArray(area.values.reshape(cutout.shape), [cutout.coords["y"], cutout.coords["x"]])

    func = getattr(cutout, resource.pop("method"))
    capacity_factor = correction_factor * func(capacity_factor=True, **resource)
    layout = capacity_factor * area * capacity_per_sqkm

    stacked = matrix.stack(spatial=["y", "x"])
    profile = func(
        matrix=stacked,
        layout=layout,
        index=stacked.indexes["zone"],
        per_unit=True,
        return_capacity=False,
        **resource,
    )
    profile = correction_factor * profile.rename("profile")
    if "zone" not in profile.dims:
        profile = profile.rename({profile.dims[-1]: "zone"})
    p_nom_max = (capacity_per_sqkm * matrix * area).sum(["y", "x"]).rename("p_nom_max")

    ds = xr.merge([profile.transpose("time", "zone"), p_nom_max])
    ds.attrs["zoning"] = snakemake.wildcards.zoning
    ds.attrs["technology"] = technology
    means = ds["profile"].mean("time").to_pandas().round(3)
    logger.info("Mean capacity factor per zone (%s):\n%s", technology, means.to_string())
    ds.to_netcdf(snakemake.output[0])
