# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Build the static data of the multinodal Belgian prototype (``walloon_zones``).

The three Belgian regions of the model (BEWAL, BEVLG, BEBRU) are split into
electricity *zones* (docs/transmission-granularity-plan.md §4.4, "hub-and-spoke";
first prototype logged in docs/logs/2026-12-14_belgian_zones_prototype.md). This
script turns public grid data into five small CSV files that
``scripts/walloon_scripts/belgian_zones.py`` reads when it splits a network:

``zones.csv``            zone id, region, label, NUTS3 members, coordinates
``zone_substations.csv`` every Elia node of the JAO model with its zone
``zone_lines.csv``       inter-zone and zone-to-neighbour AC corridors (aggregated)
``zone_transformers.csv`` EHV/HV transformation (MVA) per zone
``zone_keys.csv``        distribution keys per zone (load, VRE potential, VRE fleet)
``zone_plants.csv``      existing thermal and hydro plants with their zone
``zone_hv_lines.csv``    150/70 kV corridors between zones (OSM), when extracted

Raw inputs are downloaded once and kept OUTSIDE the repository (licence terms
differ per source, and the disk of the office machine is small). Their URLs and
download dates are in ``data/walloon/grid_be/SOURCES.md``. Default location:
``/sylvain/mount/pypsa-wal-data/grid_be/sources``.

* JAO Core static grid model, 9th release (data of March 2026): Elia lines,
  tie-lines (R, X, B, length, current ratings in A).
* Elia static grid data of 31 Dec 2018 (Wayback Machine copy): substation codes
  and full names, transformers with a 220/380 kV primary and their MVA.
* Elia grid hosting-capacity map (export of 14 Dec 2026): substation codes with
  coordinates.
* Elia open data ods121 (380 kV sites), ods032 (monitored PV capacity per
  province, end 2025).
* powerplantmatching 0.8.1 (Belgian extract of the PyPSA-Eur cache): onshore
  wind units with coordinates, to place the existing wind fleet.
* JRC EIGL electricity-demand rasters 2019 (1 km, CC BY 4.0).
* repo resources: NUTS3 shapes, the ``adm`` availability matrices, powerplants.
* OpenStreetMap power lines of Belgium (Geofabrik extract filtered with GDAL's OSM
  driver on NIC6, ``osm_nic6/power_lines.geojson``), for the 150/70 kV corridors
  between zones. Ratings are assumed per circuit (``HV_MVA_PER_CIRCUIT``).

Run (light, < 1 GB RAM)::

    PYTHONPATH=. python scripts/walloon_scripts/build_belgian_zones_data.py --zoning z11

    PYTHONPATH=. python scripts/walloon_scripts/build_belgian_zones_data.py --zoning z5

Zones are groups of NUTS3 arrondissements inside one region (``ZONINGS``), a first
cut rather than the constrained clustering of plan §4.4. Three zonings:

``z5``   5 Walloon zones, each with at least one 380/220 kV node (first prototype,
         HV level radial behind each zone's EHV/HV transformation)
``z11``  11 Walloon zones following the 150 kV feeding areas. Three of them
         (Hainaut West, Mons–Soignies–La Louvière, Brabant wallon) hold no
         380/220 kV node and exist only through the 150/70 kV corridors.
         Flanders by province (5 zones).
``zbe``  the 11 Walloon zones and 14 Flemish zones on the same principle
         (Leuven and the Westhoek HV-only). Brussels-Capital, a single
         arrondissement, stays one node attached to Halle-Vilvoorde.

Outputs go to ``data/walloon/grid_be/<zoning>/``. The builder fails if a Belgian
zone cannot be reached through EHV lines, transformers and HV corridors.
"""

from __future__ import annotations

import argparse
import logging
import re
import unicodedata
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import xarray as xr
from shapely.geometry import Point, box

logger = logging.getLogger(__name__)

SOURCES = Path("/sylvain/mount/pypsa-wal-data/grid_be/sources")
OUT = Path("data/walloon/grid_be")

FLANDERS_BRUSSELS = {
    "BEVLG_WVL": ("BEVLG", "West-Vlaanderen (coast, offshore)", ["BE251", "BE252", "BE253", "BE254", "BE255", "BE256", "BE257", "BE258"]),
    "BEVLG_OVL": ("BEVLG", "Oost-Vlaanderen without Waasland", ["BE231", "BE232", "BE233", "BE234", "BE235"]),
    "BEVLG_ANT": ("BEVLG", "Antwerpen, Waasland (port, Doel)", ["BE211", "BE212", "BE213", "BE236"]),
    "BEVLG_VBR": ("BEVLG", "Vlaams-Brabant", ["BE241", "BE242"]),
    "BEVLG_LIM": ("BEVLG", "Limburg", ["BE223", "BE224", "BE225"]),
    "BEBRU": ("BEBRU", "Brussels-Capital (kept as one node)", ["BE100"]),
}
# zone id -> (region, label, NUTS3 2021 codes). The id starts with the region
# code so that name-based code reading the first five characters still finds
# the region (`BEWAL_HAI`[:5] == "BEWAL").
ZONINGS = {
    "z5": {
        "BEWAL_HAI": ("BEWAL", "Hainaut", ["BE323", "BE328", "BE329", "BE32A", "BE32B", "BE32C", "BE32D"]),
        "BEWAL_NBW": ("BEWAL", "Namur, Brabant wallon, Dinant", ["BE310", "BE351", "BE352", "BE353"]),
        "BEWAL_LIE": ("BEWAL", "Liège, Huy, Waremme", ["BE331", "BE332", "BE334"]),
        "BEWAL_VER": ("BEWAL", "Verviers, Ostbelgien (Brume, Coo)", ["BE335", "BE336"]),
        "BEWAL_LUX": ("BEWAL", "Luxembourg province", ["BE341", "BE342", "BE343", "BE344", "BE345"]),
        **FLANDERS_BRUSSELS,
    },
    "z11": {
        "BEWAL_HOW": ("BEWAL", "Hainaut West (Tournai, Mouscron, Ath)", ["BE328", "BE32A"]),
        "BEWAL_MSL": ("BEWAL", "Mons, Soignies, La Louvière", ["BE323", "BE32C", "BE329"]),
        "BEWAL_CHA": ("BEWAL", "Charleroi, Thuin (Courcelles, Gouy, Tergnée, Monceau)", ["BE32B", "BE32D"]),
        "BEWAL_BWA": ("BEWAL", "Brabant wallon", ["BE310"]),
        "BEWAL_NAM": ("BEWAL", "Namur, Philippeville (Champion)", ["BE352", "BE353"]),
        "BEWAL_DIN": ("BEWAL", "Dinant, Condroz (Achêne)", ["BE351"]),
        "BEWAL_HUW": ("BEWAL", "Huy, Waremme (Gramme, Tihange)", ["BE331", "BE334"]),
        "BEWAL_LGE": ("BEWAL", "Liège (Lixhe, Rimière, Seraing, Awirs, Jupille)", ["BE332"]),
        "BEWAL_VER": ("BEWAL", "Verviers, Ostbelgien (Brume, Coo)", ["BE335", "BE336"]),
        "BEWAL_ANO": ("BEWAL", "North Ardenne: Marche, Bastogne (Marcourt, Villeroux)", ["BE342", "BE343"]),
        "BEWAL_ASU": ("BEWAL", "South Ardenne: Arlon, Virton, Neufchâteau (Aubange)", ["BE341", "BE344", "BE345"]),
        **FLANDERS_BRUSSELS,
    },
}
# zbe: Flanders at the Walloon granularity, on its 150 kV feeding areas (15 Dec
# 2026): arrondissements grouped around their 380/220 kV nodes. Leuven and the
# Westhoek hold no 380/220 kV node (HV-only); Dendermonde-Aalst (Buggenhout) and
# the two Limburg zones have no transformer in the 2018 list (one bus for both
# levels). Brussels-Capital is one arrondissement: it stays one node.
WALLONIA_11 = {z: v for z, v in ZONINGS["z11"].items() if z.startswith("BEWAL")}
ZONINGS["zbe"] = {
    **WALLONIA_11,
    "BEVLG_ANT": ("BEVLG", "Antwerpen, port (Zandvliet, Lillo, Massenhoven)", ["BE211"]),
    "BEVLG_MEC": ("BEVLG", "Mechelen (Lint)", ["BE212"]),
    "BEVLG_KEM": ("BEVLG", "Kempen: Turnhout (Meerhout)", ["BE213"]),
    "BEVLG_LIN": ("BEVLG", "Limburg North: Maaseik (Van Eyck)", ["BE225"]),
    "BEVLG_LIS": ("BEVLG", "Limburg South: Hasselt, Tongeren (André Dumont, Zutendaal)", ["BE224", "BE223"]),
    "BEVLG_LEU": ("BEVLG", "Leuven", ["BE242"]),
    "BEVLG_HVV": ("BEVLG", "Halle-Vilvoorde (Bruegel, Verbrande Brug, Drogenbos, Mekingen)", ["BE241"]),
    "BEVLG_DEN": ("BEVLG", "Dendermonde, Aalst (Buggenhout)", ["BE232", "BE231"]),
    "BEVLG_WAS": ("BEVLG", "Waasland: Sint-Niklaas (Doel, Kallo, Mercator)", ["BE236"]),
    "BEVLG_GNT": ("BEVLG", "Gent, Eeklo (Rodenhuize, Horta, Eeklo Noord)", ["BE234", "BE233"]),
    "BEVLG_KOR": ("BEVLG", "Kortrijk, Oudenaarde (Avelgem)", ["BE254", "BE235"]),
    "BEVLG_ROE": ("BEVLG", "Roeselare, Tielt (Izegem)", ["BE256", "BE257"]),
    "BEVLG_KUS": ("BEVLG", "Coast: Brugge, Oostende (Stevin, Gezelle; offshore, Nemo)", ["BE251", "BE255"]),
    "BEVLG_WHK": ("BEVLG", "Westhoek: Ieper, Diksmuide, Veurne", ["BE253", "BE252", "BE258"]),
    "BEBRU": ("BEBRU", "Brussels-Capital (one node, attached to Halle-Vilvoorde)", ["BE100"]),
}
# Zone whose HV bus the Brussels node is linked to (belgian_zones `brussels`):
# the zone of the 380/150 kV stations around Brussels. Written to zones.csv.
BRUSSELS_ATTACH = {"z5": "BEVLG_VBR", "z11": "BEVLG_VBR", "zbe": "BEVLG_HVV"}
ZONES = ZONINGS["z11"]  # set from --zoning in main()
ZONING = "z11"

# Roles derived from the substations (zone of the named node).
DC_LANDINGS = {"ALEGRO CONVERTOR STATION": "DE", "GEZELLE": "GB"}  # Nemo lands at Gezelle
OFFSHORE_NODE = "STEVIN"
# Boucle du Hainaut: new 380 kV Avelgem–Courcelles, about 85 km, 6 GW (Elia).
# Elia targets 2032-2033 (May 2026). The Walloon government provisionally
# adopted the corridor (plan de secteur revision) on 12 Oct 2026, a public
# inquiry follows in early 2027, then the building permit. Taken from 2033, i.e.
# the 2040 horizon of the 10-year chain (plan §3), floor 6 GW usable.
# Ventilus: 380 kV Zeebrugge (Stevin) - Izegem - Avelgem, 82 km, 6 GW, in service
# "in the course of 2029-2030" per Elia (project page; press release 30 Oct 2025,
# permits still under consultation), so taken from 2031 = the 2040 horizon.
# Late 2026: works start Sept 2026 / spring 2027; the permit of the underground
# Zeebrugge-Brugge section is suspended by the Raad voor Vergunningsbetwistingen
# (DBRC press release). Princess Elisabeth Island: see belgian_zones.py
# DEFAULTS["offshore_hub"] (not a corridor of this file).
# Izegem-Avelgem already exists at 380 kV in the JAO model: there Ventilus is a
# floor on the existing corridor. Both ends in one zone (z5, z11: West-Vlaanderen)
# -> nothing to add.
CANDIDATES = [
    dict(a="AVELGEM", b="COURCELLES", from_year=2033, floor_usable_mw=6000.0, length=85.0,
         x_per_km=0.125, label="Boucle du Hainaut (Avelgem-Courcelles, 2 x 380 kV)"),
    dict(a="STEVIN", b="IZEGEM", from_year=2031, floor_usable_mw=6000.0, length=55.0,
         x_per_km=0.125, label="Ventilus (Stevin-Izegem, new 380 kV)"),
    dict(a="IZEGEM", b="AVELGEM", from_year=2031, floor_usable_mw=6000.0, length=27.0,
         x_per_km=0.125, label="Ventilus (Izegem-Avelgem, existing corridor reinforced)"),
]

# Provinces of ods031/ods032 -> NUTS3 codes (2021).
PROVINCES = {
    "Hainaut": ["BE323", "BE328", "BE329", "BE32A", "BE32B", "BE32C", "BE32D"],
    "Liège": ["BE331", "BE332", "BE334", "BE335", "BE336"],
    "Namur": ["BE351", "BE352", "BE353"],
    "Luxembourg": ["BE341", "BE342", "BE343", "BE344", "BE345"],
    "Walloon-Brabant": ["BE310"],
    "Antwerp": ["BE211", "BE212", "BE213"],
    "East-Flanders": ["BE231", "BE232", "BE233", "BE234", "BE235", "BE236"],
    "West-Flanders": ["BE251", "BE252", "BE253", "BE254", "BE255", "BE256", "BE257", "BE258"],
    "Flemish-Brabant": ["BE241", "BE242"],
    "Limburg": ["BE223", "BE224", "BE225"],
}
# Elia open data ods032 (PV), monitored capacity per province at
# 2025-12-31 23:45 UTC, MW. ods031 (wind) is split by region only.
PV_2025 = {
    "Hainaut": 1021.08, "Liège": 803.24, "Namur": 449.19, "Luxembourg": 354.81,
    "Walloon-Brabant": 344.68, "Antwerp": 1973.37, "East-Flanders": 1981.02,
    "West-Flanders": 1856.27, "Flemish-Brabant": 1134.12, "Limburg": 1528.22,
}

# Approximate coordinates (lon, lat) of nodes that have no hosting-capacity
# site code. Only the arrondissement they fall in matters for the zone.
MANUAL_COORDS = {
    "ST-AMAND": (4.55, 50.48),
    "ZUTENDAAL": (5.58, 50.95),
    "ZUTTENDAAL": (5.58, 50.95),
    "SART-TILMAN": (5.58, 50.58),
    "MEKINGEN": (4.24, 50.79),
    "BUGGENHOUT": (4.20, 51.01),
    "LIEFKENSHOEK": (4.30, 51.28),
    "SENONCHAMPS": (5.66, 49.99),
    "BASTOGNE": (5.72, 50.00),
    "ROUVROY": (5.48, 49.54),
    "BELVAL": (5.87, 49.52),
    "DUVAL": (5.50, 50.60),
    "LA TROQUE": (5.50, 50.61),
    "COO": (5.86, 50.39),
    "AWIRS": (5.418, 50.585),
    "TIHANGE": (5.27, 50.535),
    "ALEGRO CONVERTOR STATION": (5.68, 50.75),
    "NEMO CONVERTOR STATION": (3.20, 51.27),
    "NEMO": (3.20, 51.27),
}

# Foreign end of a JAO tie-line -> neighbour node of the model.
FOREIGN = {
    "MASTAING": "FR", "AVELIN": "FR", "LONNY": "FR", "CHOOZ": "FR", "MOULAINE": "FR",
    "MT-SAINT-MARTIN": "FR", "MAASBRACHT": "NL", "RILLAND": "NL",
    "SCHIFFLANGE": "LU", "SANEM": "LU", "OXYLUX": "LU",
}

# Walloon plants whose coordinates the clustered powerplant table overwrote
# (every BEWAL row carries the BEWAL node position). Name -> NUTS3 of the site,
# so that the mapping holds for any zoning.
PLANT_NUTS3 = {
    "SAINT-GHISLAIN TGV1": "BE323",
    "AMERCOEUR 3": "BE32B",
    "TGV MARCINELLE": "BE32B",
    "TGV DE SERAING": "BE332",
    "TURBOJET CIERREUX": "BE342",
    "CENTRALE TAG3 D'ANGLEUR": "BE332",
    "THIANGE 1": "BE331",
    "THIANGE 2": "BE331",
    "THIANGE 3": "BE331",
    "POMPAGE COO I-II": "BE335",
    "CENTRALE DE POMPAGE DE LA PLATE TAILLE": "BE353",
    "HYDRO DE BÃœTGENBACH": "BE336",
    "HYDRO DE LA VIERRE (CHINY)": "BE345",
}
# NUTS 2013 Hainaut codes still used in plant names -> NUTS 2021.
OLD_HAINAUT = {"BE321": "BE32A", "BE322": "BE32B", "BE323": "BE323", "BE324": "BE328",
               "BE325": "BE32C", "BE326": "BE32D", "BE327": "BE328"}

# Assumed rating per circuit of the HV lines that join two zones (OSM gives no
# rating): round values for the usual Belgian conductors, to be replaced by
# Elia's data (plan §11, request 2). MVA per circuit by nominal kV.
HV_MVA_PER_CIRCUIT = {150: 200.0, 132: 180.0, 110: 120.0, 70: 70.0, 66: 70.0, 36: 25.0, 30: 20.0}
HV_X_OHM_PER_KM = 0.40  # per circuit, overhead, at the line's own voltage
HV_MIN_KV, HV_MAX_KV_LINE = 30.0, 170.0
# Corridors weaker than this are dropped (plan §8: "drop stubs"): single 70 kV
# circuits between Ardenne zones carry < 100 MW and add reactances 100x the
# backbone's, which hurt the LP's conditioning.
HV_MIN_CORRIDOR_MVA = 150.0

EHV_MIN_KV = 200.0  # primary side of an EHV/HV transformer
HV_MAX_KV = 170.0  # secondary side (150, 70, 36 kV ...)


def norm(name: str) -> str:
    """Upper case, no accents, no tee prefix / voltage suffix / SNCB tag."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    s = s.upper().strip()
    s = re.sub(r"^Y\s+[-–]?\s*", "", s)  # tee node; the dash is gone after NFKD
    s = re.sub(r"\s*\d{3}\s*KV$", "", s)
    s = re.sub(r"\s+SNCB$", "", s)
    s = re.sub(r"^CENTRALE\s+", "", s)
    s = re.sub(r"\s*\(.*\)$", "", s)
    s = re.sub(r"^TIHANGE.*", "TIHANGE", s)
    s = s.replace("VAN MAERLANT", "MAERLANT")
    return s.strip()


def read_hc_sites(sources: Path) -> pd.DataFrame:
    frames = []
    for sheet in ("2029", "2033"):
        d = pd.read_excel(
            sources / "elia_opendata/hosting_capacity/HostingCapacityMap.xlsx",
            sheet_name=sheet,
            header=None,
            skiprows=2,
        ).iloc[:, :5]
        d.columns = ["site", "substation", "kv", "lon", "lat"]
        frames.append(d)
    hc = pd.concat(frames)
    # known errors of the export: swapped lon/lat (BAEKE) and (0, 0) rows
    swap = hc.lon > 45
    hc.loc[swap, ["lon", "lat"]] = hc.loc[swap, ["lat", "lon"]].values
    hc = hc[(hc.lon.between(2.4, 6.5)) & (hc.lat.between(49.4, 51.6))]
    return hc.groupby("site")[["lon", "lat"]].median()


def code_names(sources: Path) -> dict[str, str]:
    """Normalised full name -> Elia 5-letter code (Elia static grid data 2018)."""
    lines = pd.read_csv(sources / "jao_elia2018/elia_static_2018/lines.csv")
    trafos = pd.read_csv(sources / "jao_elia2018/elia_static_2018/transformers.csv")
    pairs = pd.concat(
        [
            lines[["Substation 1", "Substation 1 - Full name"]].set_axis(["c", "n"], axis=1),
            lines[["Substation 2", "Substation 2 - Full name"]].set_axis(["c", "n"], axis=1),
            trafos[["Substation", "Substation - Full name"]].set_axis(["c", "n"], axis=1),
        ]
    ).drop_duplicates()
    out = {}
    for c, n in pairs.itertuples(index=False):
        key = norm(n)
        # prefer the plain code over the "+" / SNCB variants
        if key not in out or "+" in out[key]:
            out[key] = str(c).strip()
    return out


def locate(name: str, names: dict, hc: pd.DataFrame, o121: pd.DataFrame):
    key = norm(name)
    code = names.get(key)
    if code is not None:
        for c in (code, code.rstrip("+")):
            if c in hc.index:
                return tuple(hc.loc[c, ["lon", "lat"]])
    if key in o121.index:
        return tuple(o121.loc[key, ["lon", "lat"]])
    if key in MANUAL_COORDS:
        return MANUAL_COORDS[key]
    for c in hc.index:  # 5-letter prefix of the name
        if key.replace(" ", "")[:5] == c:
            return tuple(hc.loc[c, ["lon", "lat"]])
    return None


def zone_shapes(nuts3_fn: Path) -> gpd.GeoDataFrame:
    nuts = gpd.read_file(nuts3_fn).set_index("index")
    rows = []
    for z, (region, label, codes) in ZONES.items():
        missing = set(codes) - set(nuts.index)
        if missing:
            raise ValueError(f"NUTS3 codes {missing} of zone {z} not in {nuts3_fn}")
        geom = nuts.loc[codes].union_all() if hasattr(nuts, "union_all") else nuts.loc[codes].unary_union
        rows.append(dict(zone=z, region=region, label=label, nuts3=" ".join(codes), geometry=geom))
    return gpd.GeoDataFrame(rows, crs=nuts.crs).set_index("zone")


def zone_of(lon, lat, shapes):
    p = Point(lon, lat)
    hit = shapes.index[shapes.contains(p)]
    if len(hit):
        return hit[0]
    d = shapes.distance(p)
    return d.idxmin() if d.min() < 0.05 else None


def build_substations(sources, shapes):
    names = code_names(sources)
    hc = read_hc_sites(sources)
    o = pd.read_csv(sources / "elia_opendata/ods121/ods121_380kv_sites.csv", sep=";")
    o["lon"] = o.geopoint.str.extract(r"\[([0-9.]+),")[0].astype(float)
    o["lat"] = o.geopoint.str.extract(r", ([0-9.]+)\]")[0].astype(float)
    o121 = o.assign(key=o.assetname.map(norm)).groupby("key")[["lon", "lat"]].first()

    lines = pd.read_csv(sources / "jao_elia2018/jao_sgm/elia_lines.csv")
    ties = pd.read_csv(sources / "jao_elia2018/jao_sgm/elia_tielines.csv")
    nodes = pd.unique(
        pd.concat([lines.Full_name, lines["Full_name.1"], ties.Full_name]).astype(str)
    )
    rows, missing = [], []
    for name in nodes:
        key = norm(name)
        if key.startswith("OFFSHORE"):
            rows.append(dict(name=name, key=key, lon=np.nan, lat=np.nan, zone="offshore"))
            continue
        if key in FOREIGN or key == "DIFFERDANGE" or key == "OBERZIER":
            continue
        xy = locate(name, names, hc, o121)
        if xy is None:
            missing.append(f"{name!r} ({key})")
            continue
        rows.append(dict(name=name, key=key, lon=xy[0], lat=xy[1], zone=zone_of(*xy, shapes)))
    if missing:
        raise ValueError("no coordinates for JAO nodes: " + ", ".join(missing))
    subs = pd.DataFrame(rows).drop_duplicates("name").set_index("name")
    if subs.zone.isna().any():
        raise ValueError(f"nodes outside every zone: {subs.index[subs.zone.isna()].tolist()}")
    return subs


def aggregate(group: pd.DataFrame) -> pd.Series:
    """Parallel equivalent of a set of circuits, on a 380 kV base."""
    s = group.s_nom.sum()
    y = (1.0 / group.x380).sum()
    return pd.Series(
        dict(
            s_nom=s,
            x=1.0 / y,
            r=1.0 / (1.0 / group.r380.clip(lower=1e-4)).sum(),
            length=(group.s_nom * group.length).sum() / s,
            circuits=len(group),
            kv=" ".join(sorted({str(int(v)) for v in group.kv})),
            members="; ".join(group.label),
        )
    )


def circuits(df, a, b, subs):
    # match the JAO headers by prefix: their unit symbols (Ω, μS) vary in encoding
    ren = {}
    for c in df.columns:
        for prefix, short in (("Voltage_level", "kv"), ("Reactance_X", "x"), ("Resistance_R", "r"), ("Length_", "length")):
            if str(c).startswith(prefix):
                ren[c] = short
    df = df.rename(columns=ren)
    amp = df.Fixed.fillna(df["DLRmin(A)"])
    df["s_nom"] = np.sqrt(3) * df.kv * amp / 1000.0
    scale = (380.0 / df.kv) ** 2
    df["x380"] = df.x * scale
    df["r380"] = df.r * scale
    df["label"] = df[a].astype(str) + " – " + df[b].astype(str) + " " + df.kv.astype(int).astype(str)
    return df


def build_lines(sources, subs):
    zone = subs.zone.to_dict()
    lines = circuits(pd.read_csv(sources / "jao_elia2018/jao_sgm/elia_lines.csv"), "Full_name", "Full_name.1", subs)
    lines["z0"] = lines.Full_name.map(zone)
    lines["z1"] = lines["Full_name.1"].map(zone)
    lines = lines.dropna(subset=["z0", "z1", "s_nom"])
    lines = lines[(lines.z0 != lines.z1) & (lines.z0 != "offshore") & (lines.z1 != "offshore")]
    pair = lines[["z0", "z1"]].apply(sorted, axis=1, result_type="expand")
    lines[["bus0", "bus1"]] = pair.values
    internal = lines.groupby(["bus0", "bus1"]).apply(aggregate, include_groups=False)

    ties = circuits(pd.read_csv(sources / "jao_elia2018/jao_sgm/elia_tielines.csv"), "Full_name", "Full_name.1", subs)
    country = ties.Comment.str.extract(r"Tie-line to (FR|NL|LU|DE)")[0]
    ties = ties.assign(country=country).dropna(subset=["country"])
    ties = ties[~ties.Comment.str.contains("HVDC", na=False)]

    def be_end(row):
        for col in ("Full_name", "Full_name.1"):
            if row[col] in zone and zone[row[col]] not in (None, "offshore"):
                return zone[row[col]]
        # Luxembourg tee (Y – DIFFERDANGE): the Belgian end is Aubange
        return zone.get("AUBANGE")

    ties["bus0"] = ties.apply(be_end, axis=1)
    ties["bus1"] = ties.country
    ties = ties.dropna(subset=["s_nom"])
    # The LU tee is described twice (LU part and BE part of one circuit):
    # keep the BE part only, the LU part is the same circuit seen from Creos.
    ties = ties[~ties.Comment.str.startswith("LU Part")]
    border = ties.groupby(["bus0", "bus1"]).apply(aggregate, include_groups=False)
    out = pd.concat([internal.assign(kind="internal"), border.assign(kind="border")])
    out.index = [f"BEZ {a}-{b}" for a, b in out.index]
    out.index.name = "name"
    out.insert(0, "bus1", [i.split(" ", 1)[1].split("-")[1] for i in out.index])
    out.insert(0, "bus0", [i.split(" ", 1)[1].split("-")[0] for i in out.index])
    return out


def build_transformers(sources, subs, shapes):
    t = pd.read_csv(sources / "jao_elia2018/elia_static_2018/transformers.csv")
    t = t[(t.V1 >= EHV_MIN_KV) & (t.V2 <= HV_MAX_KV)].copy()
    t["mva"] = t[["Pnom1", "Pnom2"]].min(axis=1)
    hc = read_hc_sites(sources)
    zones = []
    for _, r in t.iterrows():
        code = str(r.Substation).strip()
        name = norm(r["Substation - Full name"])
        if code in hc.index:
            xy = tuple(hc.loc[code, ["lon", "lat"]])
        else:
            hit = subs[subs.key == name]
            xy = tuple(hit.iloc[0][["lon", "lat"]]) if len(hit) else MANUAL_COORDS.get(name)
        zones.append(zone_of(*xy, shapes) if xy else None)
    t["zone"] = zones
    if t.zone.isna().any():
        raise ValueError(f"transformers without zone: {t[t.zone.isna()].Substation.tolist()}")
    per_zone = t.groupby("zone").agg(
        mva=("mva", "sum"),
        largest=("mva", "max"),
        units=("mva", "size"),
        sites=("Substation", lambda s: " ".join(sorted(set(s)))),
    )
    # N-1 per zone: the transformation left when the largest unit is out,
    # bounded to [0.5, 0.9] (one-unit zones are backed up through the HV mesh,
    # which the prototype does not model).
    per_zone["n1_pu"] = ((per_zone.mva - per_zone.largest) / per_zone.mva).clip(0.5, 0.9).round(3)
    per_zone = per_zone.reindex(list(ZONES)).fillna({"mva": 0.0, "largest": 0.0, "units": 0, "sites": "", "n1_pu": 1.0})
    return per_zone, t


def _tags(other_tags) -> dict:
    return dict(re.findall(r'"([^"]+)"=>"([^"]*)"', str(other_tags or "")))


def build_hv_lines(osm_lines_fn: Path, shapes, zone_xy: pd.DataFrame) -> pd.DataFrame:
    """150/70 kV corridors between zones from OSM ways (GDAL OSM driver export).

    A way whose two ends fall in two different Belgian zones joins them. Its
    circuits come from `circuits` (else `cables` / 3, else 1), split evenly over
    the voltages of a multi-voltage tag; each circuit gets the assumed rating of
    its voltage. Untagged ways (no voltage) are ignored, so the corridors are a
    lower bound (OSM misses ~15 % of the official HV circuit length).

    The ways that cross a zone border are often short segments, so their own
    length says nothing about the electrical distance: a corridor's length is
    the distance between the two zones' EHV points x 1.25 (PyPSA-Eur's
    `lines.length_factor`), and each circuit gets HV_X_OHM_PER_KM over that
    length, on a 150 kV base.
    """
    lines = gpd.read_file(osm_lines_fn)
    rows = []
    for _, way in lines.iterrows():
        tags = _tags(way.get("other_tags"))
        volts = []
        for v in str(tags.get("voltage", "")).split(";"):
            try:
                kv = float(v) / 1000.0
            except ValueError:
                continue
            if HV_MIN_KV <= kv <= HV_MAX_KV_LINE:
                volts.append(kv)
        if not volts or way.geometry is None or way.geometry.is_empty:
            continue
        geom = way.geometry
        coords = list(geom.coords) if geom.geom_type == "LineString" else [c for part in geom.geoms for c in part.coords]
        z0 = zone_of(*coords[0], shapes)
        z1 = zone_of(*coords[-1], shapes)
        if z0 is None or z1 is None or z0 == z1:
            continue
        try:
            n_circ = float(tags.get("circuits") or float(tags.get("cables", 3)) / 3.0)
        except ValueError:
            n_circ = 1.0
        n_circ = max(n_circ, 1.0)
        a, b = sorted((z0, z1))
        for kv in volts:
            c = n_circ / len(volts)
            mva = HV_MVA_PER_CIRCUIT.get(int(round(kv)), 200.0 if kv > 120 else 70.0) * c
            rows.append(dict(bus0=a, bus1=b, kv=kv, circuits=c, s_nom=mva, osm_id=way.get("osm_id")))
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows)

    def corridor(g):
        a, b = g.name
        dx = (zone_xy.at[a, "x"] - zone_xy.at[b, "x"]) * 111.32 * np.cos(np.radians(50.5))
        dy = (zone_xy.at[a, "y"] - zone_xy.at[b, "y"]) * 110.57
        length = 1.25 * float(np.hypot(dx, dy))
        y = (g.circuits / (HV_X_OHM_PER_KM * length * (150.0 / g.kv) ** 2)).sum()
        return pd.Series(
            dict(
                s_nom=g.s_nom.sum(),
                x=1.0 / y,
                length=length,
                circuits=g.circuits.sum(),
                kv=" ".join(sorted({str(int(round(v))) for v in g.kv})),
                ways=g.osm_id.nunique(),
            )
        )

    out = df.groupby(["bus0", "bus1"]).apply(corridor, include_groups=False)
    weak = out.s_nom < HV_MIN_CORRIDOR_MVA
    if weak.any():
        logger.info("HV corridors below %.0f MVA dropped: %s", HV_MIN_CORRIDOR_MVA,
                    ", ".join(f"{a}-{b} ({v:.0f})" for (a, b), v in out.loc[weak, "s_nom"].items()))
    out = out[~weak]
    out.index = [f"BEZHV {a}-{b}" for a, b in out.index]
    out.index.name = "name"
    out.insert(0, "bus1", [i.split(" ", 1)[1].split("-")[1] for i in out.index])
    out.insert(0, "bus0", [i.split(" ", 1)[1].split("-")[0] for i in out.index])
    return out


def raster_sums(raster_fn, shapes):
    import rasterio
    import rasterio.mask

    out = {}
    with rasterio.open(raster_fn) as src:
        geoms = shapes.to_crs(src.crs)
        for z, g in geoms.geometry.items():
            arr, _ = rasterio.mask.mask(src, [g], crop=True, nodata=0, filled=True)
            out[z] = float(np.nansum(np.where(arr > 0, arr, 0)))
    return pd.Series(out)


def potential_keys(avail_fn, shapes):
    """Eligible area per zone from the `adm` availability matrix.

    The matrix gives, per Belgian region and cutout cell, the eligible share of
    the cell inside that region's Voronoi cell. Summing over the three regions
    gives the eligible share inside Belgium; it is spread over the zones in
    proportion to the zone's area in the cell (admin zones, so western Hainaut
    counts for Hainaut even though its Voronoi cell is BEVLG's)."""
    da = xr.open_dataset(avail_fn)
    da = da[list(da.data_vars)[0]]
    be = da.sel(bus=[b for b in da.bus.values if str(b).startswith("BE")]).sum("bus")
    dx = float(np.diff(da.x.values[:2])[0]) / 2
    dy = float(np.diff(da.y.values[:2])[0]) / 2
    sub = be.where(be > 0, drop=True)
    shapes_m = shapes.to_crs(3035)
    total = pd.Series(0.0, index=shapes.index)
    for y in sub.y.values:
        for x in sub.x.values:
            a = float(sub.sel(x=x, y=y))
            if not np.isfinite(a) or a <= 0:
                continue
            cell = gpd.GeoSeries([box(x - dx, y - dy, x + dx, y + dy)], crs=4326).to_crs(3035).iloc[0]
            inter = shapes_m.intersection(cell).area
            if inter.sum() <= 0:
                continue
            total += a * cell.area * inter / inter.sum() / 1e6  # km² eligible
    return total


def build_keys(sources, shapes, repo):
    keys = pd.DataFrame(index=shapes.index)
    keys["region"] = shapes.region
    raster = sources / "jrc/eigl_demand"
    for tag in ("tot", "ind", "oth", "tra", "tri"):
        fn = next(raster.glob(f"*{tag}*.tif"), None)
        if fn is None:
            raise FileNotFoundError(f"EIGL raster '{tag}' not found in {raster}")
        keys[f"eigl_{tag}"] = raster_sums(fn, shapes)
    for tech in ("onwind", "solar"):
        keys[f"area_{tech}"] = potential_keys(repo / f"resources/availability_matrix_adm_{tech}.nc", shapes)

    # PV fleet end 2025 per province, spread over the province's zones by
    # eligible solar area; wind fleet: no province split queried, use onwind area.
    nuts = gpd.read_file(repo / "resources/nuts3_shapes.geojson").set_index("index")
    pv = pd.Series(0.0, index=shapes.index)
    for prov, codes in PROVINCES.items():
        member = {z: [c for c in codes if c in ZONES[z][2]] for z in ZONES}
        member = {z: c for z, c in member.items() if c}
        area = pd.Series({z: nuts.loc[c].to_crs(3035).area.sum() for z, c in member.items()})
        pv[area.index] += PV_2025[prov] * area / area.sum()
    keys["fleet_solar"] = pv
    # Wind: ods031 has no province split (Wallonia / Flanders only). The onshore
    # units of powerplantmatching 0.8.1 (cached Belgian extract, ~1.76 GW of the
    # 3.58 GW monitored end 2025) carry real coordinates; their zone shares
    # locate the fleet.
    ppm = pd.read_csv(sources / "osm_pv_misc/ppm/ppm_be.csv")
    wind = ppm[(ppm.fueltype == "Wind") & (ppm.technology == "Onshore")].dropna(subset=["lon", "lat"])
    wind = wind.assign(zone=[zone_of(x, y, shapes) for x, y in zip(wind.lon, wind.lat)])
    keys["fleet_onwind"] = wind.groupby("zone").capacity.sum().reindex(shapes.index).fillna(0.0)

    def share(col):
        return keys.groupby("region")[col].transform(lambda s: s / s.sum() if s.sum() > 0 else 1 / len(s))

    keys["load"] = share("eigl_tot")
    # Households, services, agriculture (the raster's `oth` layer, which tracks
    # population within a few %). The `ind` layer places industry implausibly at
    # arrondissement level (Nivelles 30 % of Walloon industrial electricity,
    # Charleroi 3.7 %, La Louvière 0.4 %), so finer zonings key the hub on this.
    keys["load_oth"] = share("eigl_oth")
    keys["industry"] = share("eigl_ind")
    keys["onwind"] = share("area_onwind")
    keys["solar"] = share("area_solar")
    keys["solar_existing"] = share("fleet_solar")
    keys["onwind_existing"] = share("fleet_onwind")
    return keys


def build_plants(repo, shapes):
    p = pd.read_csv(repo / "resources/walloon/scen_central/powerplants_s_adm.csv", index_col=0)
    p = p[p.Country == "BE"].copy()

    def zone_of_nuts3(code):
        code = OLD_HAINAUT.get(code, code)
        for z, (_, _, codes) in ZONES.items():
            if code in codes:
                return z
        return None

    def zone(row):
        if row.Name in PLANT_NUTS3:
            return zone_of_nuts3(PLANT_NUTS3[row.Name])
        m = re.search(r"_(BE\d[0-9A-Z]{2})_", str(row.Name))
        if m:
            return zone_of_nuts3(m.group(1))
        if row.bus == "BEWAL":
            return None  # position overwritten, unknown
        return zone_of(row.lon, row.lat, shapes)

    p["zone"] = p.apply(zone, axis=1)
    # A plant of region R must sit in a zone of R (zone_of may fall across the
    # regional border, e.g. Drogenbos in BEBRU's table but in Vlaams-Brabant).
    region = p.zone.map(lambda z: ZONES[z][0] if z in ZONES else None)
    p.loc[region != p.bus, "zone"] = None
    return p[["Name", "Fueltype", "Technology", "Capacity", "DateIn", "DateOut", "bus", "zone"]]


def connectivity(zones, lines, trafo, hv_lines) -> list[str]:
    """Belgian zones that no path of EHV lines, transformers and HV corridors reaches."""
    import networkx as nx

    g = nx.Graph()
    for z, row in zones.iterrows():
        g.add_node(f"{z} HV")
        if row.ehv_nodes > 0:
            g.add_node(z)
            # a zone without transformer data is one merged bus (belgian_zones)
            g.add_edge(z, f"{z} HV")
    for _, l in lines[lines.kind != "candidate"].iterrows():
        g.add_edge(l.bus0, l.bus1)
    if hv_lines is not None and not hv_lines.empty:
        for _, l in hv_lines.iterrows():
            g.add_edge(f"{l.bus0} HV", f"{l.bus1} HV")
    if "BEBRU" in zones.index:  # belgian_zones `brussels` link
        g.add_edge("BEBRU HV", f"{BRUSSELS_ATTACH[ZONING]} HV")
    for c in ("FR", "NL", "LU", "DE", "GB"):
        g.add_edge(c, "abroad")
    reach = nx.node_connected_component(g, "abroad") if "abroad" in g else set()
    return [z for z in zones.index if f"{z} HV" not in reach]


def roles(zones, subs, lines):
    """DC landing zones, the offshore zone and candidate corridors, from the nodes."""
    zone = subs.zone.to_dict()
    key_zone = subs.reset_index().groupby("key").zone.first()
    zones["dc_landing"] = ""
    for node, country in DC_LANDINGS.items():
        z = key_zone.get(node)
        if z in zones.index:
            zones.loc[z, "dc_landing"] = (zones.at[z, "dc_landing"] + " " + country).strip()
    zones["offshore"] = zones.index == key_zone.get(OFFSHORE_NODE)
    rows = []
    lines = lines.copy()
    for col in ("from_year", "floor_usable_mw"):
        if col not in lines:
            lines[col] = np.nan
    for c in CANDIDATES:
        a, b = sorted((key_zone[c["a"]], key_zone[c["b"]]))
        if a == b:
            continue
        name = f"BEZ {a}-{b}"
        if name in lines.index:  # floor on an existing corridor
            lines.loc[name, "from_year"] = c["from_year"]
            lines.loc[name, "floor_usable_mw"] = c["floor_usable_mw"]
            lines.loc[name, "members"] = f"{lines.at[name, 'members']}; {c['label']}"
            continue
        rows.append(
            dict(name=f"BEZ {a}-{b}", bus0=a, bus1=b, s_nom=0.0, x=c["x_per_km"] * c["length"],
                 r=0.1 * c["x_per_km"] * c["length"], length=c["length"], circuits=2, kv="380",
                 members=c["label"], kind="candidate", from_year=c["from_year"],
                 floor_usable_mw=c["floor_usable_mw"])
        )
    if not rows:
        return zones, lines
    cand = pd.DataFrame(rows).set_index("name")
    cand = cand[~cand.index.isin(lines.index)]
    return zones, pd.concat([lines, cand])


def main():
    global ZONES, ZONING
    logging.basicConfig(level=logging.INFO)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--zoning", choices=sorted(ZONINGS), default="z11")
    ap.add_argument("--sources", type=Path, default=SOURCES)
    ap.add_argument("--repo", type=Path, default=Path("."))
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    ZONES = ZONINGS[args.zoning]
    ZONING = args.zoning
    args.out = args.out or OUT / args.zoning
    args.out.mkdir(parents=True, exist_ok=True)

    shapes = zone_shapes(args.repo / "resources/nuts3_shapes.geojson")
    subs = build_substations(args.sources, shapes)
    lines = build_lines(args.sources, subs)
    trafo, units = build_transformers(args.sources, subs, shapes)
    keys = build_keys(args.sources, shapes, args.repo)
    plants = build_plants(args.repo, shapes)

    pts = subs[subs.zone.isin(list(ZONES))]
    zones = shapes.drop(columns="geometry").copy()
    zones["x"] = pts.groupby("zone").lon.mean().reindex(zones.index)
    zones["y"] = pts.groupby("zone").lat.mean().reindex(zones.index)
    rp = shapes.to_crs(3035).representative_point().to_crs(4326)
    zones["x"] = zones.x.fillna(rp.x)
    zones["y"] = zones.y.fillna(rp.y)
    zones["ehv_nodes"] = pts.groupby("zone").size().reindex(zones.index).fillna(0).astype(int)

    osm = args.sources / "osm_nic6/power_lines.geojson"
    hv_lines = build_hv_lines(osm, shapes, zones[["x", "y"]]) if osm.exists() else pd.DataFrame()
    if hv_lines.empty:
        logger.warning("No OSM HV lines (%s): zone HV levels stay radial.", osm)
    zones, lines = roles(zones, subs, lines)
    zones["attach"] = ""
    if "BEBRU" in zones.index:
        zones.loc["BEBRU", "attach"] = BRUSSELS_ATTACH[ZONING]
    cut = connectivity(zones, lines, trafo, hv_lines)
    if cut:
        raise ValueError(f"zones not connected to the rest of the grid: {cut}")

    zones.to_csv(args.out / "zones.csv")
    subs.to_csv(args.out / "zone_substations.csv")
    lines.to_csv(args.out / "zone_lines.csv", float_format="%.4g")
    trafo.to_csv(args.out / "zone_transformers.csv")
    units.to_csv(args.out / "zone_transformer_units_2018.csv", index=False)
    keys.to_csv(args.out / "zone_keys.csv", float_format="%.6g")
    plants.to_csv(args.out / "zone_plants.csv")
    if not hv_lines.empty:
        hv_lines.to_csv(args.out / "zone_hv_lines.csv", float_format="%.4g")
        logger.info("HV lines between zones:\n%s", hv_lines.to_string())
    shapes.reset_index().to_file(args.out / "zones.geojson", driver="GeoJSON")
    logger.info("zones:\n%s", zones.to_string())
    logger.info("lines:\n%s", lines.drop(columns="members").to_string())
    logger.info("transformers:\n%s", trafo.to_string())
    logger.info("keys:\n%s", keys.to_string())


if __name__ == "__main__":
    main()
