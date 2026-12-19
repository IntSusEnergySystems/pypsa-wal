# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""Multinodal Belgium: split the electricity layer of BEWAL and BEVLG into zones.

Prototype of docs/transmission-granularity-plan.md §4.4 ("hub-and-spoke").
The sector stack (heat, gas, H2, transport, TIMES demands) stays on the three
regional nodes; only the electricity transmission layer is split. Static zone
data come from ``scripts/walloon_scripts/build_belgian_zones_data.py``
(``data/walloon/grid_be/<zoning>/``); the zone wind and PV profiles from
``scripts/walloon_scripts/build_belgian_zone_profiles.py``.

Each zone z of a region R (BEWAL, BEVLG) is one of three kinds:

* **two levels** (380/220 kV nodes and EHV/HV transformer data): EHV bus ``z``,
  HV bus ``z HV``, joined by the PyPSA ``Transformer`` ``z EHV-HV`` (Elia 2018
  MVA, N-1 derated, extendable at a cost per MVA). A transformer, not a link, so
  that Kirchhoff's voltage law holds across levels once the HV level is meshed;
* **one EHV bus** (380/220 kV nodes but no transformer data, Limburg): ``z``
  carries both levels;
* **HV only** (no 380/220 kV node: Hainaut West, Mons–Soignies–La Louvière,
  Brabant wallon in the ``z11`` zoning): one bus ``z HV``, reached through the
  150/70 kV corridors only.

All zone buses have ``location`` = R. The regional bus R stays as the *hub* of
everything that has no site (distribution-grid link, industry electricity load,
CHPs, electrolysers, batteries, new thermal plants). ``R hub z`` links join it
to each zone's HV-level bus; ``add_zone_constraints`` ties their flows to fixed
shares (the hub key, encoded as the links' ``p_nom`` = key x 1e5 MW, never
binding), so the hub cannot act as a copper plate between zones.

Lines: every AC line that touched R is replaced by ``BEZ a-b`` corridors between
EHV buses and to the neighbours (JAO, aggregated circuits), the candidate
corridors of the zone data (Boucle du Hainaut), and the ``BEZHV a-b`` 150/70 kV
corridors between HV-level buses (OSM, fixed). BEBRU is not split; it is fed
from the Vlaams-Brabant HV level through a link.

Sited assets moved from R to the zones (``place_regional_assets``): VRE split
per zone (existing capacity by the fleet key, potential by eligible area, zone
weather when profiles are given), run-of-river by plant, offshore wind to the
coastal zone (new vintages partly to the Princess Elisabeth Island hub, an
offshore bus with a staged radial export link to the coast), existing thermal,
nuclear and PHS to their plant's zone, DC interconnectors to their landing zone. Names of moved (not split) assets are
kept, because the regional Walloon logic addresses them by name.

Two phases, because that logic (potentials, nuclear, TIMES pins) runs on the
regional assets:

1. ``add_zone_grid`` — end of ``prepare_sector_network``: buses, transformers,
   hub links, zone lines, border NTC re-application. Same in every horizon, so
   names match across the myopic chain.
2. ``place_regional_assets`` — end of ``add_existing_baseyear`` (first horizon)
   and ``add_brownfield`` (later ones, after ``carry_forward_transformers``).
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

BIG = 1e5  # MW: hub-link scale, unconstrained links
VRE_SPLIT = {"onwind": "onwind", "solar": "solar", "solar-hsat": "solar"}
OFFSHORE = ("offwind-ac", "offwind-dc", "offwind-float")
THERMAL = ("CCGT", "OCGT", "oil", "coal", "lignite")
SEA_NEIGHBOURS = ("GB", "DK", "NO")
HUB_CARRIER = "zone hub"
HVLINK_CARRIER = "zone HV link"
OFFSHORE_HUB_CARRIER = "offshore hub export"
TRAFO_SUFFIX = " EHV-HV"
FILE_KINDS = ("zones", "lines", "transformers", "keys", "plants", "hv_lines")

DEFAULTS = {
    "enable": False,
    "zoning": "z11",
    "regions": ["BEWAL", "BEVLG"],
    "files": {},  # per-kind override of data/walloon/grid_be/<zoning>/zone_<kind>.csv
    # Column of zone_keys.csv for the hub shares: `load_oth` (households,
    # services, agriculture; JRC EIGL 2019) or `load` (all electricity, whose
    # industry part is implausible below the province level).
    "hub_key": "load_oth",
    # 150/70 kV corridors between zones (OSM, assumed ratings), fixed AC lines
    # between HV-level buses. Needed by HV-only zones.
    "hv_lines": True,
    # Brussels stays one node, linked to the HV bus of `zone`. None: the zone
    # in the `attach` column of zones.csv (zbe: Halle-Vilvoorde), else BEVLG_VBR.
    "brussels": {"zone": None, "p_nom": BIG},
    # Losses on the Belgian zone grid (corridors between zones and EHV/HV
    # transformers). Off: with `solving.options.transmission_losses` the loss
    # variable is bounded only by r * (s_max_pu * s_nom_max)^2, i.e. by the
    # +20 GW extension, so wherever the meshed zone grid gives a node a negative
    # price the LP burns energy as "loss" and builds corridors or transformers to
    # burn more (scen_central_z11, 14 Dec: 0.59 TWh on South Ardenne-North
    # Ardenne in 2050, a 3.1 GVA transformer that never carries its rating).
    # The coarse tangents gave these corridors no physical loss anyway. Border
    # ties keep their losses, as in the three-region model.
    "internal_losses": False,
    # Princess Elisabeth Island (PEI), the AC hub of the Princess Elisabeth Zone
    # (PEZ): 3.5 GW in three lots, 700 + 1 400 MW on the island's HVAC part (six
    # 220 kV export cables to Gezelle, Brugge, i.e. the coast zone), 1 400 MW
    # waiting for the replacement of the HVDC part that the government dropped
    # in June 2025. One offshore bus, linked to the coast zone's EHV bus by a
    # radial link whose rating follows `stages` (cumulative MW from that year,
    # set exogenously, so not in the objective): 2030 for the HVAC part, 2035
    # for the third lot. New fixed-bottom offshore vintages (`carriers`) go to
    # the island up to min(zone_mw, rating of the horizon) in total; the rest of
    # the regional potential (the 8 GW ceiling of custom_potentials.csv, beyond
    # any designated Belgian zone) stays on the coast bus. The existing Belgian
    # Offshore Zone (Modular Offshore Grid at Stevin) stays on the coast bus.
    # Not at the island: Nautilus (BE-GB; the model's BE-GB growth sits on
    # Nemo's landing at Gezelle through the NTC ceilings) and TritonLink (BE-DK,
    # no such link in the model). Sources: run log §14.
    "offshore_hub": {
        "enable": True,
        "name": "BEVLG PEI",
        "region": "BEVLG",
        "x": 2.4917,  # 51°30'36"N 2°29'30"E, 45 km off Ostend
        "y": 51.5100,
        "zone_mw": 3500.0,
        "carriers": ["offwind-ac"],
        "stages": {2030: 2100.0, 2035: 3500.0},
    },
    "lines": {
        "max_extension": 20000.0,
        "committed_until": 2030,
        "committed_cost_factor": 10.0,
        # Minimum reactance of an aggregated corridor (ohm at its own level),
        # plan §8: short, many-circuit corridors inside a dense area (Huy-Liège,
        # 6 circuits) otherwise come out at 0.6 ohm and widen the LP's range.
        "x_min_ehv": 1.0,
        "x_min_hv": 0.5,
        # 150/70 kV corridors (decision H1, 18 Dec 2026). Fixed by default. When
        # extendable: up to `hv_max_factor` x the zone-data rating (a finite
        # s_nom_max, which the loss approximation needs), at the 380 kV corridors'
        # cost per MW·km x `hv_cost_factor` (150 kV carries less per circuit and
        # runs more often in cable; the factor is an estimate, no source yet).
        "hv_extendable": False,
        "hv_max_factor": 3.0,
        "hv_cost_factor": 2.0,
    },
    "transformers": {
        "enable": True,
        "extendable": True,
        "x_pu": 0.13,  # short-circuit reactance on the transformer base (Elia u_k 12-16 %)
        "r_pu": 0.003,
        "investment_eur_per_mva": 20000.0,
        "lifetime": 40.0,
        "fom_pct": 1.5,
        "discount_rate": 0.035,
        "supply_cap_mva_per_year": None,
        "committed_cost_factor": 1.0,
    },
}


def zones_config(config: dict) -> dict:
    """The ``walloon_zones`` block merged over the defaults (shallow per key)."""
    user = (config or {}).get("walloon_zones") or {}
    cfg = {k: (dict(v) if isinstance(v, dict) else v) for k, v in DEFAULTS.items()}
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k] = {**cfg[k], **v}
        else:
            cfg[k] = v
    return cfg


def enabled(config: dict) -> bool:
    return bool(((config or {}).get("walloon_zones") or {}).get("enable", False))


def default_files(zoning: str) -> dict:
    base = f"data/walloon/grid_be/{zoning}"
    out = {kind: f"{base}/zone_{kind}.csv" for kind in FILE_KINDS}
    out["zones"] = f"{base}/zones.csv"
    out["shapes"] = f"{base}/zones.geojson"
    return out


@dataclass
class ZoneData:
    zones: pd.DataFrame
    lines: pd.DataFrame
    transformers: pd.DataFrame
    keys: pd.DataFrame
    plants: pd.DataFrame
    hv_lines: pd.DataFrame | None = None
    profiles: dict | None = None  # carrier -> DataFrame (time x zone), p.u.

    def of(self, region: str) -> pd.Index:
        return self.zones.index[self.zones.region == region]

    def mva(self, z: str) -> float:
        if z not in self.transformers.index:
            return 0.0
        v = self.transformers.at[z, "mva"]
        return float(v) if pd.notna(v) else 0.0

    def has_ehv(self, z: str) -> bool:
        return int(self.zones.at[z, "ehv_nodes"]) > 0

    def two_levels(self, z: str) -> bool:
        return self.has_ehv(z) and self.mva(z) > 0

    def ehv_bus(self, z: str) -> str:
        """Bus of the zone's 380/220 kV level (the HV bus for an HV-only zone)."""
        if z not in self.zones.index or self.zones.at[z, "region"] == "BEBRU":
            return z
        return z if self.has_ehv(z) else f"{z} HV"

    def hv_bus(self, z: str) -> str:
        """Bus of the zone's 150/70 kV level (the EHV bus for a one-bus EHV zone)."""
        if z not in self.zones.index or self.zones.at[z, "region"] == "BEBRU":
            return z
        return f"{z} HV" if (self.two_levels(z) or not self.has_ehv(z)) else z


def load_zone_data(files: dict) -> ZoneData:
    hv = files.get("hv_lines")
    profiles = {}
    for carrier in ("onwind", "solar"):
        fn = files.get(f"profile_{carrier}")
        if fn and os.path.exists(fn):
            import xarray as xr

            with xr.open_dataset(fn) as ds:
                profiles[carrier] = ds["profile"].to_pandas()
    return ZoneData(
        zones=pd.read_csv(files["zones"], index_col=0),
        lines=pd.read_csv(files["lines"], index_col=0),
        transformers=pd.read_csv(files["transformers"], index_col=0),
        keys=pd.read_csv(files["keys"], index_col=0),
        plants=pd.read_csv(files["plants"], index_col=0),
        hv_lines=pd.read_csv(hv, index_col=0) if hv and os.path.exists(hv) else None,
        profiles=profiles or None,
    )


def zone_files(input_obj, cfg: dict) -> dict:
    """Snakemake inputs `zones_<kind>` when declared, else the zoning's files."""
    files = {**default_files(cfg["zoning"]), **(cfg.get("files") or {})}
    out = {}
    for kind, path in files.items():
        got = getattr(input_obj, f"zones_{kind}", None) if input_obj is not None else None
        out[kind] = got or path
    for carrier in ("onwind", "solar"):
        got = getattr(input_obj, f"zones_profile_{carrier}", None) if input_obj is not None else None
        if got:
            out[f"profile_{carrier}"] = got
    return out


def brussels_zone(data: ZoneData, cfg: dict) -> str | None:
    """Zone whose HV bus the Brussels node is linked to: the configured one, else
    the `attach` column of zones.csv, else Vlaams-Brabant (z5 / z11 data)."""
    zone = (cfg.get("brussels") or {}).get("zone")
    if not zone and "attach" in data.zones and "BEBRU" in data.zones.index:
        zone = str(data.zones.at["BEBRU", "attach"] or "")
        zone = "" if zone == "nan" else zone
    zone = zone or "BEVLG_VBR"
    if zone not in data.zones.index:
        raise ValueError(f"walloon_zones.brussels.zone {zone!r} is not a zone of {cfg.get('zoning')}")
    return zone


def offshore_hub(cfg: dict) -> dict | None:
    """The `offshore_hub` block when enabled and its region is split, else None."""
    hub = cfg.get("offshore_hub") or {}
    if not hub.get("enable", False) or hub.get("region") not in cfg["regions"]:
        return None
    return hub


def hub_export_mw(hub: dict, year: int) -> float:
    """Export rating of the offshore hub in `year`: the last stage reached."""
    stages = {int(k): float(v) for k, v in (hub.get("stages") or {}).items()}
    return max([v for k, v in stages.items() if k <= int(year)], default=0.0)


def coast_zone(data: ZoneData, region: str) -> str:
    """The region's zone flagged `offshore` (Stevin), else its first EHV zone."""
    zones = data.of(region)
    if "offshore" in data.zones:
        coast = data.zones.loc[zones][data.zones.loc[zones, "offshore"].astype(bool)].index
        if len(coast):
            return coast[0]
    return [z for z in zones if data.has_ehv(z)][0]


def annuity(rate: float, lifetime: float) -> float:
    return rate / (1.0 - (1.0 + rate) ** -lifetime) if rate > 0 else 1.0 / lifetime


def _ensure_carrier(n, carrier: str) -> None:
    if carrier not in n.carriers.index:
        n.add("Carrier", carrier)


def _fill_custom(n, c: str, names) -> None:
    """Give new components the neutral value of the network's custom columns.

    PyPSA-Eur adds non-standard columns (``reversed`` on links) that later code
    uses as a boolean mask; a NaN there breaks
    ``add_lossy_bidirectional_link_constraints``.
    """
    static = n.components[c].static
    names = pd.Index(names).intersection(static.index)
    if names.empty:
        return
    for col in static.columns:
        if col in n.components[c].defaults.index:
            continue
        vals = static.loc[names, col]
        if not vals.isna().any():
            continue
        if static[col].dropna().map(type).eq(bool).all() or col == "reversed":
            static.loc[names, col] = False
            static[col] = static[col].astype(bool)  # query("... and reversed") needs a bool dtype
        elif pd.api.types.is_numeric_dtype(static[col]):
            static.loc[names, col] = 0.0
        else:
            static.loc[names, col] = ""


def _input_attrs(n, c: str) -> list[str]:
    d = n.components[c].defaults
    return [a for a in d.index[d.status.str.startswith("Input")] if a != "name"]


def _clone(n, c: str, old: str, rows: pd.DataFrame) -> None:
    """Add copies of component `old` named `rows.index`, overriding `rows` columns."""
    static = n.components[c].static
    base = pd.DataFrame([static.loc[old]] * len(rows), index=rows.index)
    for col in rows.columns:
        base[col] = rows[col]
    attrs = set(_input_attrs(n, c))
    custom = [col for col in static.columns if col not in n.components[c].defaults.index]
    keep = [col for col in base.columns if col in attrs or col in custom]
    n.add(c, base.index, **{col: base[col] for col in keep})
    for attr, df in n.components[c].dynamic.items():
        if old in df.columns:
            new = pd.DataFrame({name: df[old] for name in rows.index}, index=df.index)
            n.components[c].dynamic[attr] = pd.concat([df.drop(columns=rows.index, errors="ignore"), new], axis=1)


# --------------------------------------------------------------------------- #
# Phase 1 — the zonal electricity grid
# --------------------------------------------------------------------------- #


def add_zone_grid(n, data: ZoneData, cfg: dict, year: int, ntc_csv: str | None = None) -> None:
    """Zone buses, transformers, hub links and zone lines (idempotent)."""
    regions = list(cfg["regions"])
    zones_all = [z for r in regions for z in data.of(r)]
    if any(data.hv_bus(z) in n.buses.index for z in zones_all):
        logger.info("Belgian zones already present; add_zone_grid skipped.")
        return
    hv_only = [z for z in zones_all if not data.has_ehv(z)]
    if hv_only and not (cfg.get("hv_lines", True) and data.hv_lines is not None):
        raise ValueError(
            f"zones {hv_only} have no 380/220 kV node and need the 150/70 kV corridors "
            "(walloon_zones.hv_lines and zone_hv_lines.csv)"
        )

    for carrier in (HUB_CARRIER, HVLINK_CARRIER):
        _ensure_carrier(n, carrier)

    trafo = cfg["transformers"]
    t_cost = trafo["investment_eur_per_mva"] * (
        annuity(trafo["discount_rate"], trafo["lifetime"]) + trafo["fom_pct"] / 100.0
    )
    committed = year <= int(cfg["lines"]["committed_until"])
    # Transformers keep their normal cost in committed horizons by default: the
    # EHV/HV list is the 2018 one, so builds there partly fill a data gap.
    t_factor = float(trafo.get("committed_cost_factor", 1.0)) if committed else 1.0
    hub_key = cfg["hub_key"]

    for region in regions:
        zones = data.of(region)
        country = n.buses.at[region, "country"] if "country" in n.buses else "BE"
        buses = {}
        for z in zones:
            if data.has_ehv(z):
                buses[z] = 380.0
            if data.hv_bus(z) != z:
                buses[data.hv_bus(z)] = 150.0
        zone_of_bus = {b: (b[:-3] if b.endswith(" HV") else b) for b in buses}
        names = list(buses)
        n.add(
            "Bus",
            names,
            x=[data.zones.at[zone_of_bus[b], "x"] for b in names],
            y=[data.zones.at[zone_of_bus[b], "y"] for b in names],
            carrier="AC",
            v_nom=[buses[b] for b in names],
            country=country,
            location=region,
            unit="MW",
        )

        keys = data.keys.loc[zones, hub_key]
        n.add(
            "Link",
            [f"{region} hub {z}" for z in zones],
            bus0=region,
            bus1=[data.hv_bus(z) for z in zones],
            carrier=HUB_CARRIER,
            p_nom=(keys / keys.sum() * BIG).values,
            p_min_pu=-1.0,
            efficiency=1.0,
            lifetime=np.inf,
            build_year=0,
        )

        if trafo.get("enable", True):
            two = [z for z in zones if data.two_levels(z)]
            mva = np.array([data.mva(z) for z in two])
            pu = np.array([float(data.transformers.at[z, "n1_pu"]) for z in two])
            n.add(
                "Transformer",
                [f"{z}{TRAFO_SUFFIX}" for z in two],
                bus0=two,
                bus1=[data.hv_bus(z) for z in two],
                s_nom=mva,
                s_nom_min=mva,
                s_nom_max=mva + float(cfg["lines"]["max_extension"]),
                s_nom_extendable=bool(trafo.get("extendable", True)),
                x=float(trafo["x_pu"]),
                r=float(trafo["r_pu"]),
                s_max_pu=pu,
                capital_cost=t_cost * t_factor,
                lifetime=np.inf,
                build_year=0,
                type="",
            )
            for z in zones:
                if data.has_ehv(z) and not data.two_levels(z):
                    logger.warning("Zone %s has no EHV/HV transformer data: one bus for both levels.", z)

    bru = cfg["brussels"]
    bru_zone = brussels_zone(data, cfg)
    if "BEBRU" in n.buses.index and bru_zone:
        n.add(
            "Link",
            f"BEBRU-{data.hv_bus(bru_zone)}",
            bus0="BEBRU",
            bus1=data.hv_bus(bru_zone),
            carrier=HVLINK_CARRIER,
            p_nom=float(bru.get("p_nom", BIG)),
            p_min_pu=-1.0,
            efficiency=1.0,
            lifetime=np.inf,
            build_year=0,
        )

    _add_offshore_hub(n, data, cfg, year)
    _replace_lines(n, data, cfg, year)
    if cfg.get("hv_lines", True) and data.hv_lines is not None:
        _add_hv_lines(n, data, cfg)

    _fill_custom(n, "Link", n.links.index[n.links.carrier.isin([HUB_CARRIER, HVLINK_CARRIER, OFFSHORE_HUB_CARRIER])])
    _fill_custom(n, "Line", n.lines.index[n.lines.index.str.startswith(("BEZ ", "BEZHV "))])
    _fill_custom(n, "Transformer", n.transformers.index[n.transformers.index.str.endswith(TRAFO_SUFFIX)])
    _fill_custom(n, "Bus", n.buses.index[n.buses.location.isin(regions) & (n.buses.index != n.buses.location)])

    if ntc_csv:
        from scripts.walloon_scripts.set_NTCs import apply_ntc_limits

        apply_ntc_limits(n, ntc_csv)

    logger.info(
        "Belgian zones (%s) added: %d zones, %d EHV corridors, %d HV corridors, %d transformers.",
        cfg["zoning"],
        len(zones_all),
        n.lines.index.str.startswith("BEZ ").sum(),
        n.lines.index.str.startswith("BEZHV ").sum(),
        n.transformers.index.str.endswith(TRAFO_SUFFIX).sum(),
    )


def _add_offshore_hub(n, data: ZoneData, cfg: dict, year: int) -> None:
    """Offshore hub bus (every horizon, so carried vintages find it) and its
    radial export link to the coast zone, rated for `year` (0 before the first
    stage). Lifetime inf: add_brownfield does not carry it, each horizon re-adds it."""
    hub = offshore_hub(cfg)
    if hub is None:
        return
    name, region = hub["name"], hub["region"]
    land = data.ehv_bus(coast_zone(data, region))
    country = n.buses.at[region, "country"] if "country" in n.buses else "BE"
    n.add("Bus", name, x=float(hub["x"]), y=float(hub["y"]), carrier="AC", v_nom=220.0,
          country=country, location=region, unit="MW")
    _ensure_carrier(n, OFFSHORE_HUB_CARRIER)
    p = hub_export_mw(hub, year)
    n.add("Link", f"{name} export", bus0=name, bus1=land, carrier=OFFSHORE_HUB_CARRIER, p_nom=p,
          p_min_pu=-1.0, efficiency=1.0, lifetime=np.inf, build_year=0)
    logger.info("Offshore hub %s -> %s: export %.0f MW in %s.", name, land, p, year)


def _split_offshore_hub(n, cfg: dict, region: str, year: int, names) -> None:
    """Move the hub's share of the new offshore vintages from the coast bus to the hub.

    The regional `p_nom_max` R of a new vintage is a total: the solve's land-use
    constraint subtracts the existing vintages with the same name prefix. The hub
    copy gets the prefix of the hub bus, total E_hub + h with
    h = clip(min(zone_mw, export) - E_hub, 0, R - E_coast - E_hub); the coast
    vintage keeps R - (E_hub + h), so the two headrooms sum to the regional one.
    """
    hub = offshore_hub(cfg)
    if hub is None or hub["region"] != region or hub["name"] not in n.buses.index:
        return
    cap = min(float(hub["zone_mw"]), hub_export_mw(hub, year))
    if cap <= 0:
        return
    gens = n.generators
    for carrier in hub.get("carriers", ["offwind-ac"]):
        new = [g for g in names if gens.at[g, "carrier"] == carrier and gens.at[g, "p_nom_extendable"]]
        if not new:
            continue
        fixed = gens[(gens.carrier == carrier) & ~gens.p_nom_extendable]
        e_hub = fixed.loc[fixed.bus == hub["name"], "p_nom"].sum()
        e_coast = fixed.loc[fixed.bus == gens.at[new[0], "bus"], "p_nom"].sum()
        for g in new:
            r = float(gens.at[g, "p_nom_max"])
            room = r - e_coast - e_hub if np.isfinite(r) else np.inf
            h = float(np.clip(cap - e_hub, 0.0, max(room, 0.0)))
            # The coast keeps R - (E_hub + h) even when the island is full
            # (h = 0): the land-use constraint subtracts existing vintages per
            # name prefix, so the island's fleet would otherwise not count
            # against the regional ceiling (scen_central_zbe_h35, 2050:
            # 9.77 GW built against a 6.27 GW ceiling).
            if np.isfinite(r):
                n.generators.loc[g, "p_nom_max"] = r - (e_hub + h)
            if h <= 0:
                continue
            rows = pd.DataFrame(index=[hub["name"] + g[len(region):]])
            rows["bus"] = hub["name"]
            rows["p_nom"] = 0.0
            rows["p_nom_min"] = 0.0
            rows["p_nom_max"] = e_hub + h
            _clone(n, "Generator", g, rows)
            logger.info("%s: %.0f MW of headroom on %s (cap %.0f MW, existing there %.0f MW).",
                        g, h, hub["name"], cap, e_hub)


#: Static column recording a deterrent multiplied into a line's `capital_cost`
#: (the committed-grid factor). `restore_committed_costs` divides it out of the
#: solved network so that reports book the real annuity.
COST_FACTOR = "committed_cost_factor"


def restore_committed_costs(n) -> float:
    """Divide the committed-grid deterrent out of the lines' `capital_cost`.

    Called on the solved network just before export (solve_network). The LP has
    already used the deterrent; from here on `capital_cost` is the corridor's
    real annuity, so `make_summary` and pypsa2html book real costs (run log
    scen_central_zbe_h35 §10 item 3: Flemish line capex 345 / 439 M EUR in
    2025 / 2030 against 120 M EUR in 2040). Returns the factor-weighted capex
    removed, in EUR/a (0 when nothing was marked).
    """
    if COST_FACTOR not in n.lines:
        return 0.0
    f = n.lines[COST_FACTOR].fillna(1.0)
    marked = f.index[f != 1.0]
    if marked.empty:
        return 0.0
    before = float((n.lines.loc[marked, "capital_cost"] * n.lines.loc[marked, "s_nom_opt"]).sum())
    n.lines.loc[marked, "capital_cost"] /= f[marked]
    n.lines.loc[marked, COST_FACTOR] = 1.0
    after = float((n.lines.loc[marked, "capital_cost"] * n.lines.loc[marked, "s_nom_opt"]).sum())
    logger.info("Committed-grid deterrent removed from %d lines: capex %.1f -> %.1f M EUR/a.",
                len(marked), before / 1e6, after / 1e6)
    return before - after


#: Static column carrying a zone corridor's own nominal voltage (kV). Bus
#: v_nom is not enough: a one-bus zone (Limburg) carries its 150/70 kV corridors
#: on its 380 kV bus. pypsa2html reads it through `maps.grid.voltage_column`.
LINE_VOLTAGE = "v_nom_line"


def corridor_kv(value) -> float:
    """Highest voltage in a corridor's `kv` field ("150 70" -> 150, "220 380" -> 380)."""
    try:
        tokens = [float(t) for t in str(value).replace(",", " ").split()]
    except ValueError:
        return float("nan")
    return max(tokens) if tokens else float("nan")


def _replace_lines(n, data: ZoneData, cfg: dict, year: int) -> None:
    be_regions = set(cfg["regions"]) | {"BEBRU"}
    touch = n.lines.bus0.isin(be_regions) | n.lines.bus1.isin(be_regions)
    old = n.lines.loc[touch]
    if old.empty:
        raise ValueError("no AC line touches the Belgian regions; nothing to replace")

    cost_per_mw_km = float((old.capital_cost / old.length.replace(0, np.nan)).median())
    s_max_pu = float(old.s_max_pu.median())

    lines = data.lines.copy()
    if "kind" not in lines:
        lines["kind"] = "internal"
    cand = lines[lines.kind == "candidate"]
    lines = lines[lines.kind != "candidate"]
    for col in ("bus0", "bus1"):
        lines[col] = [data.ehv_bus(b) for b in lines[col]]
        cand = cand.assign(**{col: [data.ehv_bus(b) for b in cand[col]]})
    lines = lines[lines.bus0.isin(n.buses.index) & lines.bus1.isin(n.buses.index)]

    # Border impedance: keep each border's equivalent reactance from the regional
    # model (neighbours are single nodes at their centroid), split across the
    # zone ties in the JAO ratio.
    for country in lines.loc[lines.kind == "border", "bus1"].unique():
        o = old[(old.bus0 == country) | (old.bus1 == country)]
        z = lines[(lines.kind == "border") & (lines.bus1 == country)]
        if o.empty or z.empty:
            continue
        x_old = 1.0 / (1.0 / o.x).sum()
        x_new = 1.0 / (1.0 / z.x).sum()
        r_old = 1.0 / (1.0 / o.r.clip(lower=1e-4)).sum()
        r_new = 1.0 / (1.0 / z.r.clip(lower=1e-4)).sum()
        lines.loc[z.index, "x"] *= x_old / x_new
        lines.loc[z.index, "r"] *= r_old / r_new
        lines.loc[z.index, "length"] = np.average(o.length, weights=o.s_nom)
        logger.info("Border BE-%s: zone ties scaled to the regional x %.2f ohm (x%.1f).", country, x_old, x_old / x_new)

    n.remove("Line", old.index)

    add = pd.DataFrame(index=lines.index)
    add["bus0"] = lines.bus0
    add["bus1"] = lines.bus1
    add["s_nom"] = lines.s_nom
    add["s_nom_min"] = lines.s_nom
    add["s_nom_extendable"] = True
    add["s_nom_max"] = lines.s_nom + float(cfg["lines"]["max_extension"])
    add["x"] = lines.x.clip(lower=float(cfg["lines"].get("x_min_ehv", 0.0)))
    add["r"] = lines.r
    add["length"] = lines.length
    add["num_parallel"] = lines.circuits.astype(float)
    add["capital_cost"] = cost_per_mw_km * lines.length
    add["s_max_pu"] = s_max_pu
    add["carrier"] = "AC"
    add["type"] = ""
    add["lifetime"] = np.inf
    add["build_year"] = 0

    # Candidate corridors enter from their year on, held at their floor in phase 2
    # (a zero-capacity line would still impose its angle difference).
    for name, c in cand.iterrows():
        if year < int(c.from_year) or name in add.index:
            continue
        floor = float(c.floor_usable_mw) / s_max_pu
        add.loc[name] = dict(
            bus0=c.bus0, bus1=c.bus1, s_nom=floor, s_nom_min=floor, s_nom_extendable=True,
            s_nom_max=floor + float(cfg["lines"]["max_extension"]), x=c.x, r=c.r, length=c.length,
            num_parallel=float(c.circuits), capital_cost=cost_per_mw_km * c.length, s_max_pu=s_max_pu,
            carrier="AC", type="", lifetime=np.inf, build_year=0,
        )
    n.add("Line", add.index, **{col: add[col] for col in add.columns})
    kv = data.lines.reindex(add.index)["kv"] if "kv" in data.lines else pd.Series(np.nan, index=add.index)
    n.lines.loc[add.index, LINE_VOLTAGE] = kv.map(corridor_kv).values


def _add_hv_lines(n, data: ZoneData, cfg: dict) -> None:
    """150/70 kV corridors between HV-level buses (AC lines; fixed unless `lines.hv_extendable`).

    AC lines rather than links: an HV corridor between two regions must count
    in the Walloon import cap, which sums every cross-region line. Corridors
    touching BEBRU are skipped (Brussels hangs on Vlaams-Brabant through its
    own link). Reactances are given on 150 kV and converted to bus0's level for
    one-bus zones whose bus is at 380 kV.
    """
    hv_lines = data.hv_lines
    hv_lines = hv_lines[~hv_lines.bus0.eq("BEBRU") & ~hv_lines.bus1.eq("BEBRU")].copy()
    hv_lines["b0"] = [data.hv_bus(b) for b in hv_lines.bus0]
    hv_lines["b1"] = [data.hv_bus(b) for b in hv_lines.bus1]
    keep = hv_lines.b0.isin(n.buses.index) & hv_lines.b1.isin(n.buses.index)
    if not keep.all():
        logger.warning("HV corridors skipped, buses missing: %s", hv_lines.index[~keep].tolist())
    hv_lines = hv_lines[keep]
    v0 = hv_lines.b0.map(n.buses.v_nom).fillna(150.0)
    x = hv_lines.x.clip(lower=float(cfg["lines"].get("x_min_hv", 0.0))) * (v0 / 150.0) ** 2
    ehv = n.lines.loc[n.lines.index.str.startswith("BEZ ")]
    s_max_pu = float(ehv.s_max_pu.median())
    # The 380 kV corridors cost `cost_per_mw_km x length` (_replace_lines; the
    # committed-grid factor comes later, in _apply_line_rules).
    cost_per_mw_km = float((ehv.capital_cost / ehv.length.replace(0, np.nan)).median())
    lc = cfg["lines"]
    ext = bool(lc.get("hv_extendable", False))
    n.add(
        "Line",
        hv_lines.index,
        bus0=hv_lines.b0.values,
        bus1=hv_lines.b1.values,
        s_nom=hv_lines.s_nom.values,
        s_nom_min=hv_lines.s_nom.values,
        s_nom_max=(hv_lines.s_nom * (float(lc.get("hv_max_factor", 1.0)) if ext else 1.0)).values,
        s_nom_extendable=ext,
        capital_cost=(cost_per_mw_km * float(lc.get("hv_cost_factor", 1.0)) * hv_lines.length).values,
        x=x.values,
        r=0.2 * x.values,
        length=hv_lines.length.values,
        num_parallel=hv_lines.circuits.values,
        s_max_pu=s_max_pu,
        carrier="AC",
        type="",
        lifetime=np.inf,
        build_year=0,
    )
    # The corridor's own voltage: a one-bus zone puts a 150 kV corridor on a
    # 380 kV bus, so the bus v_nom does not tell the level (reports, maps).
    kv = hv_lines["kv"] if "kv" in hv_lines else pd.Series(150.0, index=hv_lines.index)
    n.lines.loc[hv_lines.index, LINE_VOLTAGE] = kv.map(corridor_kv).values
    logger.info("HV corridors between zones: %d lines, %.0f MVA in total.", len(hv_lines), hv_lines.s_nom.sum())


def carry_forward_transformers(n, n_p) -> None:
    """Keep the EHV/HV capacity built in earlier horizons (add_brownfield).

    Same convention as the lines: ``s_nom`` stays the 2018 value (it sets the
    impedance), ``s_nom_min`` becomes what the previous horizon solved.
    """
    if n_p is None or n_p.transformers.empty or n.transformers.empty:
        return
    common = n.transformers.index.intersection(n_p.transformers.index)
    common = common[common.str.endswith(TRAFO_SUFFIX)]
    if common.empty:
        return
    prev = n_p.transformers.loc[common, "s_nom_opt"].fillna(n_p.transformers.loc[common, "s_nom"])
    n.transformers.loc[common, "s_nom_min"] = np.maximum(n.transformers.loc[common, "s_nom_min"], prev)
    n.transformers.loc[common, "s_nom_max"] = np.maximum(n.transformers.loc[common, "s_nom_max"], prev)
    logger.info("EHV/HV transformation carried forward: %.0f MVA in %d zones.", prev.sum(), len(common))


# --------------------------------------------------------------------------- #
# Phase 2 — sited assets into their zones
# --------------------------------------------------------------------------- #


def _grouping_year(date_in, grouping_years):
    gy = np.asarray(sorted(grouping_years))
    return gy[np.clip(np.digitize(date_in, gy, right=True), 0, len(gy) - 1)]


def _plant_carrier(row) -> str | None:
    fuel, tech = str(row.Fueltype), str(row.Technology)
    if fuel == "Nuclear":
        return "nuclear"
    if fuel == "Natural Gas":
        return "CCGT" if tech == "CCGT" else "OCGT"
    if fuel == "Oil":
        return "oil"
    if fuel in ("Hard Coal", "Coal"):
        return "coal"
    if fuel == "Lignite":
        return "lignite"
    if fuel == "Hydro":
        return {"Run-Of-River": "ror", "Pumped Storage": "PHS", "Reservoir": "hydro"}.get(tech)
    return None


def _plant_zone_shares(data: ZoneData, region: str, carrier: str, year=None, grouping_years=None):
    p = data.plants[(data.plants.bus == region) & data.plants.zone.notna()].copy()
    if p.empty:
        return pd.Series(dtype=float)
    p["carrier"] = p.apply(_plant_carrier, axis=1)
    p = p[p.carrier == carrier]
    if year is not None and grouping_years and not p.empty:
        gy = _grouping_year(p.DateIn.fillna(2000).values, grouping_years)
        sel = p[gy == int(year)]
        if not sel.empty:
            p = sel
    s = p.groupby("zone").Capacity.sum()
    return s / s.sum() if s.sum() > 0 else s


def _vintage(name: str):
    tail = name.rsplit("-", 1)
    return int(tail[1]) if len(tail) == 2 and tail[1].isdigit() else None


def _zone_profiles(n, data: ZoneData, carrier: str, zones, regional: pd.Series) -> pd.DataFrame | None:
    """Zone p_max_pu: the regional profile plus each zone's deviation from the
    region in the atlite zone profiles.

    p_z(t) = clip(p_R(t) + q_z(t) - q_R(t), 0, 1), with q the zone profiles and
    q_R their eligible-capacity-weighted mean over the region's zones. The
    regional calibration (resource classes, corrections) is kept on average and
    each zone gets its own weather.
    """
    key = VRE_SPLIT.get(carrier, carrier)
    if not data.profiles or key not in data.profiles:
        return None
    q = data.profiles[key]
    if not set(zones).issubset(q.columns):
        return None
    q = q[list(zones)]
    q.index = pd.to_datetime(q.index)
    # time aggregation of the network: average the hourly profile over each snapshot
    sns = pd.to_datetime(n.snapshots)
    if not q.index.equals(sns):
        smap = pd.Series(sns, index=sns).reindex(q.index, method="ffill")
        q = q.groupby(smap.values).mean().reindex(sns).ffill().bfill()
    w = data.keys.loc[list(zones), key]
    w = w / w.sum()
    q_r = q.mul(w.values, axis=1).sum(axis=1)
    out = q.sub(q_r, axis=0).add(regional.reindex(sns).values, axis=0).clip(0.0, 1.0)
    return out


def _split_vre(n, data: ZoneData, region: str, carrier: str) -> None:
    gens = n.generators[(n.generators.bus == region) & (n.generators.carrier == carrier)]
    if gens.empty:
        return
    zones = data.of(region)
    key = VRE_SPLIT[carrier]
    k_pot = data.keys.loc[zones, key]
    k_pot = k_pot / k_pot.sum()
    k_ex = data.keys.loc[zones, f"{key}_existing"]
    k_ex = k_ex / k_ex.sum() if k_ex.sum() > 0 else k_pot
    buses = [data.hv_bus(z) for z in zones]

    def set_profiles(g, names):
        if g not in n.generators_t.p_max_pu.columns:
            return
        prof = _zone_profiles(n, data, carrier, zones, n.generators_t.p_max_pu[g])
        if prof is not None:
            prof.columns = names
            n.generators_t.p_max_pu[names] = prof.values

    for g, row in gens[~gens.p_nom_extendable].iterrows():
        rows = pd.DataFrame(index=[z + g[len(region):] for z in zones])
        rows["bus"] = buses
        rows["p_nom"] = row.p_nom * k_ex.values
        rows["p_nom_min"] = row.p_nom_min * k_ex.values
        rows["p_nom_max"] = row.p_nom_max * k_ex.values if np.isfinite(row.p_nom_max) else np.inf
        _clone(n, "Generator", g, rows)
        set_profiles(g, list(rows.index))
        n.remove("Generator", g)

    # existing capacity per zone now (including vintages carried from n_p)
    zone_bus = n.generators.bus.isin(buses) & (n.generators.carrier == carrier)
    existing = n.generators.loc[zone_bus & ~n.generators.p_nom_extendable].groupby("bus").p_nom.sum()
    existing = pd.Series([existing.get(b, 0.0) for b in buses], index=zones)
    for g, row in gens[gens.p_nom_extendable].iterrows():
        # The regional p_nom_max is a total including the existing fleet: the
        # solve's land-use constraint subtracts the existing vintages (grouped
        # by name prefix, i.e. per zone here). Each zone gets its existing
        # fleet plus its key share of the regional headroom, *signed*, so that
        # the sum of the zonal headrooms is exactly the regional one, including
        # the cases where the regional value sits below the fleet and the solve
        # falls back on p_nom_min (BEWAL ground PV in 2025).
        if np.isfinite(row.p_nom_max):
            free = row.p_nom_max - existing.sum()
            p_max = existing.values + free * k_pot.values
        else:
            p_max = np.full(len(zones), np.inf)
        rows = pd.DataFrame(index=[z + g[len(region):] for z in zones])
        rows["bus"] = buses
        rows["p_nom"] = row.p_nom * k_pot.values
        rows["p_nom_min"] = row.p_nom_min * k_pot.values
        rows["p_nom_max"] = p_max
        _clone(n, "Generator", g, rows)
        set_profiles(g, list(rows.index))
        n.remove("Generator", g)
        logger.info(
            "%s split over %d zones: potential %.0f MW (existing %.0f MW)%s.",
            g, len(zones), row.p_nom_max, existing.sum(),
            ", zone weather" if data.profiles else "",
        )


def _split_by_shares(n, c: str, name: str, region: str, shares: pd.Series, bus_of) -> None:
    rows = pd.DataFrame(index=[z + name[len(region):] for z in shares.index])
    row = n.components[c].static.loc[name]
    rows["bus"] = [bus_of(z) for z in shares.index]
    for attr in ("p_nom", "p_nom_min", "p_nom_max"):
        v = row[attr]
        rows[attr] = v * shares.values if np.isfinite(v) else v
    _clone(n, c, name, rows)
    n.remove(c, name)


def _landing(n, data: ZoneData, region: str, other: str) -> str:
    zones = data.of(region)
    tagged = data.zones.loc[zones, "dc_landing"].fillna("").astype(str) if "dc_landing" in data.zones else None
    if tagged is not None:
        hit = tagged.index[tagged.str.split().apply(lambda c: other in c)]
        if len(hit):
            return data.ehv_bus(hit[0])
    if other in SEA_NEIGHBOURS and "offshore" in data.zones:
        off = data.zones.loc[zones][data.zones.loc[zones, "offshore"].astype(bool)].index
        if len(off):
            return data.ehv_bus(off[0])
    ehv = [z for z in zones if data.has_ehv(z)]
    x, y = n.buses.at[other, "x"], n.buses.at[other, "y"]
    d = np.hypot(data.zones.loc[ehv, "x"] - x, data.zones.loc[ehv, "y"] - y)
    return d.idxmin()


def place_regional_assets(n, data: ZoneData, cfg: dict, year: int, grouping_years=None) -> None:
    """Move or split the sited assets still attached to the regional buses.

    `grouping_years` marks the base-year call (add_existing_baseyear): only then
    are the existing thermal links (pre-base-year fleet) placed by plant data.
    Thermal links the model built on the hub in an earlier horizon reach later
    horizons through add_brownfield as fixed links on the hub and stay there,
    so an asset keeps one location over its life.
    """
    for region in cfg["regions"]:
        if region not in n.buses.index:
            continue
        zones = data.of(region)
        ehv_zones = [z for z in zones if data.has_ehv(z)]

        for carrier in VRE_SPLIT:
            _split_vre(n, data, region, carrier)

        ror = n.generators.index[(n.generators.bus == region) & (n.generators.carrier == "ror")]
        shares = _plant_zone_shares(data, region, "ror")
        for g in ror:
            if shares.empty:
                n.generators.loc[g, "bus"] = data.hv_bus(zones[0])
            else:
                _split_by_shares(n, "Generator", g, region, shares, data.hv_bus)

        off = n.generators.index[(n.generators.bus == region) & n.generators.carrier.isin(OFFSHORE)]
        if len(off):
            n.generators.loc[off, "bus"] = data.ehv_bus(coast_zone(data, region))
            _split_offshore_hub(n, cfg, region, year, off)

        for su in n.storage_units.index[n.storage_units.bus == region]:
            s = _plant_zone_shares(data, region, n.storage_units.at[su, "carrier"])
            n.storage_units.loc[su, "bus"] = data.ehv_bus(s.idxmax() if not s.empty else ehv_zones[0])

        links = n.links
        nuclear_site = _plant_zone_shares(data, region, "nuclear")
        for l in links.index[(links.bus1 == region) & (links.carrier == "nuclear")]:
            if not nuclear_site.empty:
                n.links.loc[l, "bus1"] = data.ehv_bus(nuclear_site.idxmax())

        existing = links[(links.bus1 == region) & links.carrier.isin(THERMAL) & ~links.p_nom_extendable]
        if grouping_years is None:
            existing = existing.iloc[0:0]
        for l, row in existing.iterrows():
            s = _plant_zone_shares(data, region, row.carrier, _vintage(l), grouping_years)
            if not s.empty:
                n.links.loc[l, "bus1"] = data.ehv_bus(s.idxmax())

        dc = links[(links.carrier == "DC") & ((links.bus0 == region) | (links.bus1 == region))]
        for l, row in dc.iterrows():
            end = "bus0" if row.bus0 == region else "bus1"
            other = row.bus1 if end == "bus0" else row.bus0
            n.links.loc[l, end] = _landing(n, data, region, other)

    _apply_line_rules(n, data, cfg, year)


def _apply_line_rules(n, data: ZoneData, cfg: dict, year: int) -> None:
    # 150/70 kV corridors. add_brownfield's set_transmission_limit makes every
    # line extendable (s_nom_max stays inf), which the solve's loss approximation
    # refuses ("requires finite s_nom_max for extendable branches"). Fixed by
    # default; with `lines.hv_extendable` (H1) they keep what earlier horizons
    # built (s_nom, carried by brownfield) and may grow up to `hv_max_factor` x
    # the zone-data rating.
    hv = n.lines.index[n.lines.index.str.startswith("BEZHV ")]
    hv_ext = bool(cfg["lines"].get("hv_extendable", False))
    if len(hv):
        n.lines.loc[hv, "s_nom_min"] = n.lines.loc[hv, "s_nom"]
        if hv_ext:
            base = data.hv_lines.s_nom.reindex(hv).fillna(n.lines.loc[hv, "s_nom"])
            cap = base * float(cfg["lines"].get("hv_max_factor", 1.0))
            n.lines.loc[hv, "s_nom_extendable"] = True
            n.lines.loc[hv, "s_nom_max"] = np.maximum(cap, n.lines.loc[hv, "s_nom"])
        else:
            n.lines.loc[hv, "s_nom_extendable"] = False
            n.lines.loc[hv, "s_nom_max"] = n.lines.loc[hv, "s_nom"]
    zl = n.lines.index[n.lines.index.str.startswith("BEZ ")]
    regions = set(cfg["regions"]) | {"BEBRU"}
    loc = n.buses.location
    internal = zl[n.lines.loc[zl, "bus0"].map(loc).isin(regions) & n.lines.loc[zl, "bus1"].map(loc).isin(regions)]
    cand = data.lines[data.lines["kind"] == "candidate"] if "kind" in data.lines else data.lines.iloc[0:0]
    if not cfg.get("internal_losses", False):
        # Lossless zone grid (see DEFAULTS["internal_losses"]): r = 0 sets the
        # loss variable's upper bound to zero. Candidates are internal too.
        n.lines.loc[internal.union(hv), "r"] = 0.0
        tr = n.transformers.index[n.transformers.index.str.endswith(TRAFO_SUFFIX)]
        n.transformers.loc[tr, "r"] = 0.0
    internal = internal.difference(cand.index)
    if hv_ext and len(hv):
        # Price the HV corridors in every horizon, not only at creation: in a
        # brownfield horizon `update_transmission_costs` has just reset every line
        # to `length x HVAC overhead` (the 380 kV basis), which dropped the factor
        # (scen_central_zbe_h35_v3 ran x1 from 2030, run log D-K). Basis: the
        # 380 kV corridors' cost per MW·km, read before the committed factor below.
        per_km = float((n.lines.loc[zl, "capital_cost"] / n.lines.loc[zl, "length"].replace(0, np.nan)).median())
        if np.isfinite(per_km):
            n.lines.loc[hv, "capital_cost"] = (
                per_km * float(cfg["lines"].get("hv_cost_factor", 1.0)) * n.lines.loc[hv, "length"]
            )
        internal = internal.union(hv)
    if year <= int(cfg["lines"]["committed_until"]):
        f = float(cfg["lines"]["committed_cost_factor"])
        n.lines.loc[internal, "capital_cost"] *= f
        # Recorded so that `restore_committed_costs` can take the deterrent out
        # of the solved network: it steers the LP, it is not a cost.
        if COST_FACTOR not in n.lines:
            n.lines[COST_FACTOR] = 1.0
        n.lines[COST_FACTOR] = n.lines[COST_FACTOR].fillna(1.0)
        n.lines.loc[internal, COST_FACTOR] *= f
        logger.info("Committed-grid horizon %s: internal zone lines cost x%.0f.", year, f)
    # Floors: candidate corridors and existing corridors a project reinforces
    # (Ventilus on Izegem-Avelgem in zbe), from their year on.
    floors = data.lines[data.lines["floor_usable_mw"].notna()] if "floor_usable_mw" in data.lines else cand
    for name, c in floors.iterrows():
        if name not in n.lines.index or year < int(c.from_year):
            continue
        s = float(c.floor_usable_mw) / float(n.lines.at[name, "s_max_pu"])
        n.lines.loc[name, "s_nom_min"] = max(n.lines.at[name, "s_nom_min"], s)
        n.lines.loc[name, "s_nom_max"] = max(n.lines.at[name, "s_nom_max"], s)
        n.lines.loc[name, "s_nom"] = max(n.lines.at[name, "s_nom"], s)
        logger.info("%s: floor %.0f MW usable from %s.", c.get("members", name), c.floor_usable_mw, int(c.from_year))


# --------------------------------------------------------------------------- #
# Solve-time constraints
# --------------------------------------------------------------------------- #


def add_zone_constraints(n, snapshots, config: dict, planning_horizons=None) -> None:
    """Hub shares (hub key) and the optional transformer supply cap."""
    if not enabled(config):
        return
    cfg = zones_config(config)
    hubs = n.links[n.links.carrier == HUB_CARRIER]
    if hubs.empty:
        logger.warning("walloon_zones enabled but no hub link in the network.")
        return
    p = n.model["Link-p"]
    dim = [d for d in p.dims if d != "snapshot"][0]
    for region, grp in hubs.groupby("bus0"):
        if len(grp) < 2:
            continue
        k = grp.p_nom / grp.p_nom.sum()
        total = p.sel({dim: grp.index}).sum(dim)
        for z in grp.index[:-1]:
            n.model.add_constraints(
                p.sel({dim: z}) - float(k[z]) * total == 0,
                name=f"zone_hub_share-{z}",
            )
        logger.info("Hub shares at %s: %s", region, k.round(3).to_dict())

    cap = cfg["transformers"].get("supply_cap_mva_per_year")
    trafos = n.transformers.index[n.transformers.index.str.endswith(TRAFO_SUFFIX) & n.transformers.s_nom_extendable]
    if cap and len(trafos) and "Transformer-s_nom" in n.model.variables:
        horizons = sorted(int(h) for h in config["scenario"]["planning_horizons"])
        year = int(str(planning_horizons)[-4:]) if planning_horizons is not None else horizons[0]
        prev = [h for h in horizons if h < year]
        years = year - prev[-1] if prev else 5
        s = n.model["Transformer-s_nom"]
        sdim = s.dims[0]
        base = float(n.transformers.loc[trafos, "s_nom_min"].sum())
        n.model.add_constraints(
            s.sel({sdim: trafos}).sum() <= base + float(cap) * years,
            name="zone_transformer_supply_cap",
        )
        logger.info("Transformer supply cap: +%.0f MVA over %d years.", float(cap) * years, years)
