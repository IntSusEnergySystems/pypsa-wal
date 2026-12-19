# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Guards for the multinodal-Belgium split (`walloon_zones`).

On a toy network with the three Belgian regional buses and their neighbours,
the split must

1. conserve every regional total it redistributes (existing VRE, potential
   headroom, thermal and nuclear capacity), so that a zonal run differs from a
   three-region run only through the grid;
2. leave nothing sited on a regional hub and no component pointing at a bus
   that does not exist;
3. keep the names that the regional Walloon logic addresses (nuclear, thermal
   fleets, DC links) — that logic runs before the split in every horizon;
4. reproduce the regional border capacity when the NTC ceilings are applied to
   the zone ties;
5. encode the hub key in the hub-link capacities, which is what the solve-time
   share constraint reads;
6. build the three kinds of zones of the 11-zone and Belgium-wide zonings (two levels joined by a
   PyPSA Transformer, one EHV bus, HV only) and reach HV-only zones through the
   150/70 kV corridors.

The zone data are the committed CSV files of data/walloon/grid_be/<zoning>/.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pypsa
import pytest

from scripts.walloon_scripts import belgian_zones as bz

REGIONS = {"BEWAL": (5.39, 50.38), "BEVLG": (4.37, 51.13), "BEBRU": (4.23, 50.82)}
NEIGHBOURS = {"FR": (3.1, 47.1), "NL": (5.33, 52.31), "LU": (6.06, 49.68), "DE": (9.2, 51.1), "GB": (-2.0, 53.3)}


def toy_network() -> pypsa.Network:
    n = pypsa.Network()
    n.set_snapshots(pd.date_range("2025-01-01", periods=4, freq="h"))
    for b, (x, y) in {**REGIONS, **NEIGHBOURS}.items():
        n.add("Bus", b, x=x, y=y, carrier="AC", v_nom=380.0, country=b[:2], location=b)
    n.add("Bus", "EU uranium", carrier="uranium", location="EU")
    lines = [("BEVLG", "BEWAL", 5094.0), ("BEBRU", "BEWAL", 3396.0), ("BEBRU", "BEVLG", 3396.0),
             ("BEVLG", "FR", 2639.0), ("BEWAL", "FR", 2433.0), ("BEVLG", "NL", 4857.0), ("BEWAL", "LU", 343.0),
             ("FR", "DE", 5000.0)]
    for i, (a, b, s) in enumerate(lines):
        n.add("Line", str(i), bus0=a, bus1=b, s_nom=s, s_nom_min=s, s_nom_extendable=True, x=10.0, r=1.0,
              length=100.0, capital_cost=2300.0, s_max_pu=0.7, num_parallel=1.0, carrier="AC")
    for region, wind, ext_max in (("BEWAL", 1500.0, 6500.0), ("BEVLG", 900.0, 4250.0)):
        p = pd.Series(0.3, index=n.snapshots)
        n.add("Generator", f"{region} 0 onwind-2015", bus=region, carrier="onwind", p_nom=wind, p_max_pu=p, build_year=2015, lifetime=25)
        n.add("Generator", f"{region} 0 onwind-2025", bus=region, carrier="onwind", p_nom_extendable=True,
              p_nom_max=ext_max, p_nom_min=100.0, p_max_pu=p, build_year=2025, lifetime=25, capital_cost=1e5)
        n.add("Generator", f"{region} 0 solar-2025", bus=region, carrier="solar", p_nom_extendable=True,
              p_nom_max=1000.0, p_max_pu=p * 0.5, build_year=2025, lifetime=25, capital_cost=5e4)
    n.add("Generator", "BEVLG 0 offwind-ac-2025", bus="BEVLG", carrier="offwind-ac", p_nom=2262.0)
    n.add("Generator", "BEWAL ror", bus="BEWAL", carrier="ror", p_nom=113.0)
    n.add("StorageUnit", "BEWAL PHS", bus="BEWAL", carrier="PHS", p_nom=1310.0, max_hours=5.0)
    n.add("Link", "BEWAL nuclear-1985", bus0="EU uranium", bus1="BEWAL", carrier="nuclear", p_nom=3000.0, efficiency=0.33, build_year=1985)
    n.add("Link", "BEWAL CCGT-1995", bus0="BEWAL", bus1="BEWAL", carrier="CCGT", p_nom=800.0, efficiency=0.58, build_year=1995)
    n.add("Link", "BEWAL CCGT-2025", bus0="BEWAL", bus1="BEWAL", carrier="CCGT", p_nom_extendable=True, efficiency=0.6, build_year=2025)
    n.add("Link", "ALEGrO", bus0="BEWAL", bus1="DE", carrier="DC", p_nom=1000.0)
    n.add("Link", "ALEGrO-reversed", bus0="DE", bus1="BEWAL", carrier="DC", p_nom=1000.0)
    n.add("Link", "Nemo", bus0="GB", bus1="BEVLG", carrier="DC", p_nom=1000.0)
    n.links["reversed"] = n.links.index.str.endswith("-reversed")
    return n


def split_network(extra: dict | None = None, year: int = 2025, grouping_years=(1990, 1995, 2000, 2025)):
    cfg = bz.zones_config({"walloon_zones": {"enable": True, **(extra or {})}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    n = toy_network()
    bz.add_zone_grid(n, data, cfg, year, ntc_csv=f"data/walloon/ntc_{year}.csv")
    bz.place_regional_assets(n, data, cfg, year, grouping_years=list(grouping_years) if grouping_years else None)
    return n, data, cfg


ZONINGS = ["z11", "zbe"]
# Zone of the coast (Nemo, offshore) and the one-bus / HV-only zones per zoning.
COAST = {"z11": "BEVLG_WVL", "zbe": "BEVLG_KUS"}
ONE_BUS = {"z11": ["BEVLG_LIM"], "zbe": ["BEVLG_LIN", "BEVLG_LIS", "BEVLG_DEN"]}
HV_ONLY = {"z11": ["BEWAL_HOW", "BEWAL_MSL", "BEWAL_BWA"],
           "zbe": ["BEWAL_HOW", "BEWAL_MSL", "BEWAL_BWA", "BEVLG_LEU", "BEVLG_WHK"]}


@pytest.fixture(scope="module", params=ZONINGS)
def split(request):
    before = toy_network()
    n, data, cfg = split_network({"zoning": request.param})
    return before, n, data, cfg


def by_location(n, c, attr, carriers):
    df = n.components[c].static
    df = df[df.carrier.isin(carriers)]
    col = "bus1" if c == "Link" else "bus"
    return df[attr].groupby(df[col].map(n.buses.location)).sum()


def test_totals_conserved(split):
    before, n, *_ = split
    for c, attr, carriers in (
        ("Generator", "p_nom", ["onwind", "solar", "ror", "offwind-ac"]),
        ("Generator", "p_nom_min", ["onwind", "solar"]),
        ("Link", "p_nom", ["nuclear", "CCGT"]),
        ("StorageUnit", "p_nom", ["PHS"]),
    ):
        pd.testing.assert_series_equal(
            by_location(before, c, attr, carriers), by_location(n, c, attr, carriers), check_names=False
        )
    for region, total in (("BEWAL", 6500.0), ("BEVLG", 4250.0)):
        g = n.generators[(n.generators.carrier == "onwind") & (n.generators.bus.map(n.buses.location) == region)]
        assert np.isclose(g.loc[g.p_nom_extendable, "p_nom_max"].sum() - g.loc[~g.p_nom_extendable, "p_nom"].sum(),
                          total - before.generators.at[f"{region} 0 onwind-2015", "p_nom"])


def test_nothing_sited_on_hubs_and_no_dangling_bus(split):
    _, n, *_ = split
    for region in ("BEWAL", "BEVLG"):
        assert n.generators[n.generators.bus == region].empty
        assert n.storage_units[n.storage_units.bus == region].empty
        assert n.lines[(n.lines.bus0 == region) | (n.lines.bus1 == region)].empty
    for c in ("Generator", "StorageUnit", "Line", "Link", "Transformer"):
        df = n.components[c].static
        for col in [x for x in df.columns if x == "bus" or (x.startswith("bus") and x[3:].isdigit())]:
            used = df[col][df[col].fillna("") != ""]
            assert used.isin(n.buses.index).all(), (c, col, used[~used.isin(n.buses.index)].unique())


def test_sites_and_names(split):
    _, n, _, cfg = split
    coast = COAST[cfg["zoning"]]
    assert n.links.at["BEWAL nuclear-1985", "bus1"] == "BEWAL_HUW"  # Tihange
    assert n.links.at["BEWAL CCGT-1995", "bus1"] == "BEWAL_LGE"  # Seraing
    assert n.links.at["BEWAL CCGT-2025", "bus1"] == "BEWAL"  # new thermal stays on the hub
    assert n.links.at["ALEGrO", "bus0"] == "BEWAL_LGE"  # Lixhe
    assert n.links.at["ALEGrO-reversed", "bus1"] == "BEWAL_LGE"
    assert n.links.at["Nemo", "bus1"] == coast  # Gezelle
    assert n.generators.at["BEVLG 0 offwind-ac-2025", "bus"] == coast
    assert n.storage_units.at["BEWAL PHS", "bus"] == "BEWAL_VER"  # Coo
    assert n.links.reversed.dtype == bool


def test_border_capacity_is_the_ntc(split):
    from scripts.walloon_scripts.set_NTCs import read_ntc_pairs

    _, n, *_ = split
    ntc = read_ntc_pairs("data/walloon/ntc_2025.csv")
    for country, iso3 in (("FR", "FRA"), ("NL", "NLD"), ("LU", "LUX")):
        ties = n.lines[n.lines.index.str.startswith("BEZ ") & ((n.lines.bus0 == country) | (n.lines.bus1 == country))]
        usable = (ties.s_nom * ties.s_max_pu).sum()
        assert np.isclose(usable, ntc[tuple(sorted(["BEL", iso3]))], rtol=1e-6), country


def test_hub_key_in_capacity(split):
    _, n, data, cfg = split
    hubs = n.links[n.links.carrier == bz.HUB_CARRIER]
    for region, grp in hubs.groupby("bus0"):
        share = grp.p_nom / grp.p_nom.sum()
        key = data.keys.loc[[l.split(" hub ")[1] for l in grp.index], cfg["hub_key"]]
        assert np.allclose(share.values, (key / key.sum()).values)
        assert grp.p_nom.min() > 500.0  # never binding in practice


def test_three_kinds_of_zones(split):
    _, n, data, cfg = split
    zoning = cfg["zoning"]
    # two levels joined by a PyPSA Transformer
    assert "BEWAL_CHA" in n.buses.index and "BEWAL_CHA HV" in n.buses.index
    t = n.transformers.loc["BEWAL_CHA EHV-HV"]
    assert (t.bus0, t.bus1) == ("BEWAL_CHA", "BEWAL_CHA HV") and t.s_nom_extendable
    assert np.isclose(t.s_nom_min, data.mva("BEWAL_CHA"))
    # one EHV bus (no transformer data)
    for z in ONE_BUS[zoning]:
        assert z in n.buses.index and f"{z} HV" not in n.buses.index, z
    # HV only, reached through the 150/70 kV corridors
    for z in HV_ONLY[zoning]:
        assert z not in n.buses.index and f"{z} HV" in n.buses.index
        hv = n.lines[n.lines.index.str.startswith("BEZHV ") & ((n.lines.bus0 == f"{z} HV") | (n.lines.bus1 == f"{z} HV"))]
        assert len(hv) >= 2, z
    hv = n.lines[n.lines.index.str.startswith("BEZHV ")]
    assert not hv.s_nom_extendable.any()
    assert "BEBRU" not in set(hv.bus0) | set(hv.bus1)


def test_hv_only_zones_need_corridors():
    with pytest.raises(ValueError, match="150/70 kV corridors"):
        split_network({"hv_lines": False})
    n, _, _ = split_network({"zoning": "z5", "hv_lines": False, "hub_key": "load"})
    assert not n.lines.index.str.startswith("BEZHV ").any()


def test_transformer_capacity_carried_forward():
    n, data, cfg = split_network(year=2030, grouping_years=None)
    n_p = n.copy()
    n_p.transformers["s_nom_opt"] = n_p.transformers.s_nom_min + 250.0
    n2, _, _ = split_network(year=2040, grouping_years=None)
    bz.carry_forward_transformers(n2, n_p)
    common = n2.transformers.index[n2.transformers.index.str.endswith(bz.TRAFO_SUFFIX)]
    assert np.allclose(n2.transformers.loc[common, "s_nom_min"], n_p.transformers.loc[common, "s_nom_opt"])


def test_boucle_candidate_from_2033():
    """Elia targets 2032-33: in from 2033, i.e. absent in 2030, at its floor in 2040."""
    n30, data, _ = split_network(year=2030, grouping_years=None)
    n40, _, _ = split_network(year=2040, grouping_years=None)
    name = "BEZ BEVLG_WVL-BEWAL_CHA"
    assert int(data.lines.at[name, "from_year"]) == 2033
    assert name not in n30.lines.index
    assert np.isclose(n40.lines.at[name, "s_nom_min"] * n40.lines.at[name, "s_max_pu"], 6000.0)


def test_model_built_thermal_stays_on_hub():
    """A thermal link built on the hub keeps the hub when carried to a later horizon."""
    cfg = bz.zones_config({"walloon_zones": {"enable": True}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    n = toy_network()
    bz.add_zone_grid(n, data, cfg, 2030, ntc_csv="data/walloon/ntc_2030.csv")
    n.add("Link", "BEWAL CCGT-2025-carried", bus0="BEWAL", bus1="BEWAL", carrier="CCGT", p_nom=500.0, build_year=2025)
    bz.place_regional_assets(n, data, cfg, 2030)  # add_brownfield call: no grouping years
    assert n.links.at["BEWAL CCGT-2025-carried", "bus1"] == "BEWAL"


def test_zone_profiles_are_deviations():
    """p_z = clip(p_R + q_z - q_R): the key-weighted zone mean stays the regional profile."""
    cfg = bz.zones_config({"walloon_zones": {"enable": True}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    zones = data.of("BEWAL")
    n = toy_network()
    rng = np.random.default_rng(0)
    q = pd.DataFrame(rng.uniform(0.2, 0.4, (4, len(zones))), index=n.snapshots, columns=zones)
    data.profiles = {"onwind": q}
    regional = pd.Series(0.3, index=n.snapshots)
    p = bz._zone_profiles(n, data, "onwind", zones, regional)
    w = data.keys.loc[zones, "onwind"] / data.keys.loc[zones, "onwind"].sum()
    assert np.allclose(p.mul(w.values, axis=1).sum(axis=1), regional)


def test_hv_corridors_fixed_after_brownfield_limits():
    """add_brownfield's set_transmission_limit makes every line extendable; the
    placement step that follows must put the 150/70 kV corridors back to fixed
    (the loss approximation refuses extendable lines with an infinite s_nom_max)."""
    cfg = bz.zones_config({"walloon_zones": {"enable": True}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    n = toy_network()
    bz.add_zone_grid(n, data, cfg, 2030, ntc_csv="data/walloon/ntc_2030.csv")
    n.lines["s_nom_extendable"] = True  # what set_transmission_limit("opt") does
    bz.place_regional_assets(n, data, cfg, 2030)
    hv = n.lines[n.lines.index.str.startswith("BEZHV ")]
    assert len(hv) and not hv.s_nom_extendable.any()
    ext = n.lines[n.lines.s_nom_extendable]
    assert np.isfinite(ext.loc[ext.index.str.startswith("BEZ"), "s_nom_max"]).all()


def test_zone_grid_lossless_border_ties_lossy():
    """Internal corridors and EHV/HV transformers get r = 0 (no loss variable to
    burn energy in at negative-price zone nodes); border ties keep their r."""
    cfg = bz.zones_config({"walloon_zones": {"enable": True}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    n = toy_network()
    bz.add_zone_grid(n, data, cfg, 2030, ntc_csv="data/walloon/ntc_2030.csv")
    bz.place_regional_assets(n, data, cfg, 2030)
    be = n.buses.location.isin(["BEWAL", "BEVLG", "BEBRU"])
    z = n.lines[n.lines.index.str.startswith(("BEZ ", "BEZHV "))]
    inner = z.bus0.map(be) & z.bus1.map(be)
    assert inner.any() and (z.loc[inner, "r"] == 0).all()
    assert (z.loc[~inner, "r"] > 0).all()
    tr = n.transformers[n.transformers.index.str.endswith(bz.TRAFO_SUFFIX)]
    assert len(tr) and (tr.r == 0).all()
    lossy = bz.zones_config({"walloon_zones": {"enable": True, "internal_losses": True}})
    m = toy_network()
    bz.add_zone_grid(m, data, lossy, 2030, ntc_csv="data/walloon/ntc_2030.csv")
    bz.place_regional_assets(m, data, lossy, 2030)
    assert (m.transformers.loc[tr.index, "r"] > 0).all()


def test_zbe_brussels_and_boucle():
    """zbe: Brussels hangs on Halle-Vilvoorde (zones.csv `attach`), its OSM
    corridors are not used, and the Boucle du Hainaut joins Avelgem's zone
    (Kortrijk) to Courcelles' (Charleroi) from 2033."""
    n, data, cfg = split_network({"zoning": "zbe"}, year=2040, grouping_years=None)
    assert bz.brussels_zone(data, cfg) == "BEVLG_HVV"
    bru = n.links[n.links.bus0 == "BEBRU"]
    assert list(bru.bus1) == ["BEVLG_HVV HV"]
    assert not ((n.lines.bus0 == "BEBRU") | (n.lines.bus1 == "BEBRU")).any()
    assert np.isclose(n.lines.at["BEZ BEVLG_KOR-BEWAL_CHA", "s_nom_min"] * n.lines.at["BEZ BEVLG_KOR-BEWAL_CHA", "s_max_pu"], 6000.0)
    flemish = data.of("BEVLG")
    assert len(flemish) == 14
    hubs = n.links[(n.links.carrier == bz.HUB_CARRIER) & (n.links.bus0 == "BEVLG")]
    assert len(hubs) == 14
    # z11 keeps Vlaams-Brabant
    _, d11, c11 = split_network()
    assert bz.brussels_zone(d11, c11) == "BEVLG_VBR"


def test_zbe_ventilus_from_2031():
    """Ventilus: a new Coast-Roeselare corridor (Stevin-Izegem) and a floor on
    the existing Roeselare-Kortrijk one (Izegem-Avelgem), both 6 GW usable from
    the 2040 horizon; the 2030 grid keeps the JAO corridor and no new line."""
    n30, data, _ = split_network({"zoning": "zbe"}, year=2030, grouping_years=None)
    n40, _, _ = split_network({"zoning": "zbe"}, year=2040, grouping_years=None)
    new, old = "BEZ BEVLG_KUS-BEVLG_ROE", "BEZ BEVLG_KOR-BEVLG_ROE"
    assert new not in n30.lines.index
    assert np.isclose(n30.lines.at[old, "s_nom_min"], data.lines.at[old, "s_nom"])
    for name in (new, old):
        assert np.isclose(n40.lines.at[name, "s_nom_min"] * n40.lines.at[name, "s_max_pu"], 6000.0), name


def offshore_split(zoning: str, year: int, hub_existing: float = 0.0, extra: dict | None = None):
    """Toy network with a new regional offshore vintage (8 GW total potential,
    the custom_potentials ceiling) and, optionally, a vintage already on the hub."""
    cfg = bz.zones_config({"walloon_zones": {"enable": True, "zoning": zoning, **(extra or {})}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    n = toy_network()
    p = pd.Series(0.4, index=n.snapshots)
    n.add("Generator", f"BEVLG 0 offwind-ac-{year}", bus="BEVLG", carrier="offwind-ac", p_nom_extendable=True,
          p_nom_max=8000.0, p_max_pu=p, build_year=year, lifetime=30, capital_cost=3e5)
    bz.add_zone_grid(n, data, cfg, year, ntc_csv=f"data/walloon/ntc_{year}.csv")
    if hub_existing:
        n.add("Generator", "BEVLG PEI 0 offwind-ac-2030", bus="BEVLG PEI", carrier="offwind-ac",
              p_nom=hub_existing, build_year=2030, lifetime=30)
    bz.place_regional_assets(n, data, cfg, year, grouping_years=None)
    return n, data, cfg


@pytest.mark.parametrize("zoning", ZONINGS)
def test_offshore_hub_export_stages(zoning):
    """Princess Elisabeth Island: an offshore bus in every horizon, its export
    link to the coast zone at 0 / 2.1 / 3.5 GW in 2025 / 2030 / 2040."""
    for year, rating in ((2025, 0.0), (2030, 2100.0), (2040, 3500.0)):
        n, *_ = offshore_split(zoning, year)
        assert "BEVLG PEI" in n.buses.index and n.buses.at["BEVLG PEI", "location"] == "BEVLG"
        link = n.links.loc["BEVLG PEI export"]
        assert (link.bus0, link.bus1) == ("BEVLG PEI", COAST[zoning])
        assert np.isclose(link.p_nom, rating) and not link.p_nom_extendable and link.p_min_pu == -1.0
    hub = bz.zones_config({})["offshore_hub"]
    assert bz.hub_export_mw(hub, 2034) == 2100.0 and bz.hub_export_mw(hub, 2035) == 3500.0


def test_offshore_hub_takes_new_vintages_up_to_its_rating():
    """New fixed-bottom vintages go to the island up to min(zone, export rating);
    the coast keeps the rest; the two headrooms sum to the regional one; the
    existing Belgian Offshore Zone stays on the coast."""
    coast = COAST["zbe"]
    n, *_ = offshore_split("zbe", 2025)
    assert not (n.generators.bus == "BEVLG PEI").any()
    assert n.generators.at["BEVLG 0 offwind-ac-2025", "bus"] == coast
    for year, on_hub in ((2030, 2100.0), (2040, 3500.0)):
        n, *_ = offshore_split("zbe", year)
        g_hub, g_coast = f"BEVLG PEI 0 offwind-ac-{year}", f"BEVLG 0 offwind-ac-{year}"
        assert n.generators.at[g_hub, "bus"] == "BEVLG PEI" and n.generators.at[g_coast, "bus"] == coast
        assert np.isclose(n.generators.at[g_hub, "p_nom_max"], on_hub)
        assert np.isclose(n.generators.at[g_coast, "p_nom_max"], 8000.0 - on_hub)
        assert n.generators_t.p_max_pu[g_hub].equals(n.generators_t.p_max_pu[g_coast].rename(g_hub))
    # 2.1 GW built on the island in 2030 and carried to 2040: totals per name
    # prefix, as the solve's land-use constraint subtracts existing vintages
    n, *_ = offshore_split("zbe", 2040, hub_existing=2100.0)
    g_hub, g_coast = "BEVLG PEI 0 offwind-ac-2040", "BEVLG 0 offwind-ac-2040"
    assert np.isclose(n.generators.at[g_hub, "p_nom_max"], 3500.0)  # headroom 1 400
    assert np.isclose(n.generators.at[g_coast, "p_nom_max"], 4500.0)  # headroom 4 500 - 2 262
    room = (3500.0 - 2100.0) + (4500.0 - 2262.0)
    assert np.isclose(room, 8000.0 - 2262.0 - 2100.0)


def test_committed_deterrent_is_recorded_and_removed_after_the_solve():
    """2030 (committed grid): internal corridors cost x10 in the LP, the factor is
    recorded per line, and `restore_committed_costs` gives the reports the real
    annuity back. 2040: no factor, nothing to restore."""
    n30, *_ = split_network({"zoning": "zbe"}, year=2030, grouping_years=None)
    n40, *_ = split_network({"zoning": "zbe"}, year=2040, grouping_years=None)
    col = bz.COST_FACTOR
    marked = n30.lines.index[n30.lines[col] != 1.0]
    assert len(marked) and (n30.lines.loc[marked, col] == 10.0).all()
    assert marked.str.startswith("BEZ ").all()
    assert not n30.lines.loc[marked, "bus1"].isin(["NL", "FR", "DE", "LU", "GB"]).any()
    real = n40.lines.loc[marked, "capital_cost"]
    assert np.allclose(n30.lines.loc[marked, "capital_cost"], 10.0 * real)
    n30.lines["s_nom_opt"] = n30.lines.s_nom
    removed = bz.restore_committed_costs(n30)
    assert removed > 0
    assert np.allclose(n30.lines.loc[marked, "capital_cost"], real)
    assert (n30.lines[col] == 1.0).all()
    n40.lines["s_nom_opt"] = n40.lines.s_nom
    assert bz.restore_committed_costs(n40) == 0.0


def test_zone_corridors_carry_their_own_voltage():
    """`v_nom_line` = the corridor's own level, also where a one-bus zone puts a
    150 kV corridor on a 380 kV bus (Limburg)."""
    assert bz.corridor_kv("150 70") == 150.0 and bz.corridor_kv("220 380") == 380.0
    assert np.isnan(bz.corridor_kv(""))
    n, *_ = split_network({"zoning": "zbe"}, year=2040, grouping_years=None)
    col = bz.LINE_VOLTAGE
    ehv = n.lines.index[n.lines.index.str.startswith("BEZ ")]
    hv = n.lines.index[n.lines.index.str.startswith("BEZHV ")]
    assert len(ehv) and len(hv)
    assert n.lines.loc[ehv, col].isin([220.0, 380.0]).all()
    assert (n.lines.loc[hv, col] <= 150.0).all()
    assert n.lines.at["BEZ BEVLG_LIN-BEVLG_LIS", col] == 380.0
    assert n.lines.at["BEZHV BEVLG_LIN-BEVLG_LIS", col] == 150.0
    assert n.buses.at[n.lines.at["BEZHV BEVLG_LIN-BEVLG_LIS", "bus0"], "v_nom"] == 380.0


def test_full_island_still_counts_against_the_regional_ceiling():
    """Island full (no new island vintage): the coast vintage still loses the
    island's fleet from the regional ceiling. Before the fix the coast kept the
    whole ceiling and scen_central_zbe_h35 built 9.77 GW against 6.27 in 2050."""
    n, *_ = offshore_split("zbe", 2050, hub_existing=3500.0)
    assert "BEVLG PEI 0 offwind-ac-2050" not in n.generators.index
    assert np.isclose(n.generators.at["BEVLG 0 offwind-ac-2050", "p_nom_max"], 8000.0 - 3500.0)


def test_offshore_hub_can_be_disabled():
    n, *_ = offshore_split("zbe", 2040, extra={"offshore_hub": {"enable": False}})
    assert "BEVLG PEI" not in n.buses.index and "BEVLG PEI export" not in n.links.index
    assert np.isclose(n.generators.at["BEVLG 0 offwind-ac-2040", "p_nom_max"], 8000.0)


def _hv_extendable(year: int, factor: float = 3.0, cost: float = 2.0):
    return split_network({"zoning": "zbe", "lines": {"hv_extendable": True, "hv_max_factor": factor,
                                                    "hv_cost_factor": cost}},
                         year=year, grouping_years=None)


def test_hv_corridors_extendable_up_to_a_cap_at_a_150kv_cost():
    """H1 (18 Dec 2026): the 150/70 kV corridors may grow up to hv_max_factor x
    their zone-data rating, at the 380 kV cost per MW·km x hv_cost_factor."""
    n, data, cfg = _hv_extendable(2040)
    hv = n.lines.index[n.lines.index.str.startswith("BEZHV ")]
    ehv = n.lines.index[n.lines.index.str.startswith("BEZ ")]
    assert len(hv) and n.lines.loc[hv, "s_nom_extendable"].all()
    base = data.hv_lines.s_nom.reindex(hv)
    assert np.allclose(n.lines.loc[hv, "s_nom_max"], 3.0 * base)
    assert np.allclose(n.lines.loc[hv, "s_nom_min"], n.lines.loc[hv, "s_nom"])
    per_km = (n.lines.loc[ehv, "capital_cost"] / n.lines.loc[ehv, "length"]).median()
    assert np.allclose(n.lines.loc[hv, "capital_cost"], 2.0 * per_km * n.lines.loc[hv, "length"])
    # the default keeps them fixed
    n0, *_ = split_network({"zoning": "zbe"}, year=2040, grouping_years=None)
    hv0 = n0.lines.loc[n0.lines.index.str.startswith("BEZHV ")]
    assert not hv0.s_nom_extendable.any() and np.allclose(hv0.s_nom_max, hv0.s_nom)


def test_hv_corridors_carry_the_committed_deterrent_and_what_was_built():
    n30, data, cfg = _hv_extendable(2030)
    hv = n30.lines.index[n30.lines.index.str.startswith("BEZHV ")]
    inner = hv[n30.lines.loc[hv, "bus0"].map(n30.buses.location).isin(["BEWAL", "BEVLG", "BEBRU"])
               & n30.lines.loc[hv, "bus1"].map(n30.buses.location).isin(["BEWAL", "BEVLG", "BEBRU"])]
    assert len(inner) and (n30.lines.loc[inner, bz.COST_FACTOR] == 10.0).all()
    # a later horizon: brownfield carried a build above the cap; the cap never cuts it
    n = toy_network()
    bz.add_zone_grid(n, data, cfg, 2050, ntc_csv="data/walloon/ntc_2050.csv")
    line = hv[0]
    built = 4.0 * float(data.hv_lines.at[line, "s_nom"])
    n.lines.loc[line, ["s_nom", "s_nom_max"]] = [built, np.inf]
    bz.place_regional_assets(n, data, cfg, 2050)
    assert n.lines.at[line, "s_nom_min"] == built and n.lines.at[line, "s_nom_max"] == built
    assert n.lines.at[line, "s_nom_extendable"]


def test_hv_cost_factor_survives_the_brownfield_cost_reset():
    """add_brownfield's update_transmission_costs resets every line to `length x
    HVAC overhead` before the zone rules run; the HV factor must be applied again
    (v3 ran at x1 from 2030 because it was only set at creation, 19 Dec 2026)."""
    cfg = bz.zones_config({"walloon_zones": {"enable": True, "zoning": "zbe",
                                             "lines": {"hv_extendable": True, "hv_cost_factor": 2.0}}})
    data = bz.load_zone_data(bz.zone_files(None, cfg))
    n = toy_network()
    bz.add_zone_grid(n, data, cfg, 2040, ntc_csv="data/walloon/ntc_2040.csv")
    n.lines["capital_cost"] = 23.0 * n.lines.length  # what update_transmission_costs does
    bz.place_regional_assets(n, data, cfg, 2040)
    hv = n.lines.index[n.lines.index.str.startswith("BEZHV ")]
    ehv = n.lines.index[n.lines.index.str.startswith("BEZ ")]
    assert np.allclose(n.lines.loc[ehv, "capital_cost"], 23.0 * n.lines.loc[ehv, "length"])
    assert np.allclose(n.lines.loc[hv, "capital_cost"], 46.0 * n.lines.loc[hv, "length"])
