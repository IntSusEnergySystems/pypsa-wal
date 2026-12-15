# Belgian zone data — sources

Inputs of `scripts/walloon_scripts/build_belgian_zones_data.py`, which writes the
CSV files of the zonings in this folder — `z5/` (first 5-zone cut) and `z11/`
(11 Walloon zones) — for the multinodal Belgium prototype (`walloon_zones`,
[`docs/transmission-granularity-plan.md`](../../../docs/transmission-granularity-plan.md) §4.4).
The raw files are **not** in the repository: they are kept, one folder per source,
under `/sylvain/mount/pypsa-wal-data/grid_be/sources/` on the office computer, each
folder with the scout's `REPORT.md` (URL, HTTP status, size, date). Re-run the
builder after replacing a raw file (`--zoning z5|z11`); it takes a few seconds and
< 1 GB. Zone wind and PV profiles are not here: the workflow builds them from the
cutout (rule `build_belgian_zone_profiles`).

All downloads: 14 Dec 2026.

## Used

| Source | What the builder takes from it | Where / how | Licence |
|---|---|---|---|
| **JAO Core static grid model**, 9th release (`202603`, data of Mar 2026) | 130 Elia lines (79 at 380 kV, 51 at 220 kV) and 16 tie-lines: R, X, length, current rating (`Fixed`, else `DLRmin`) → aggregated inter-zone and border corridors (`zone_lines.csv`) | jao.eu/static-grid-model (zip, no challenge). The 10th release (`202609`, 25 Nov 2026) holds only an HTML map, the 8th (`202509`) is also kept | JAO terms of use (not checked) |
| **Elia static grid data, 31 Dec 2018** (`20181231-grid-static-data-.xlsx`) | substation codes ↔ full names; the 67 transformers with a 220/380 kV primary, of which those with a ≤ 170 kV secondary are the EHV/HV transformation per zone (`zone_transformers.csv`) | no longer on elia.be; Wayback Machine capture of 1 Apr 2022 (`web.archive.org/web/20220401233011id_/…20181231-grid-static-data-.xlsx`) | Elia (not checked) |
| **Elia hosting-capacity map**, export of 14 Dec 2026 (sheets 2029, 2033) | substation codes with coordinates (placing the JAO nodes) | `griddata.elia.be/eliabecontrols.prod/interface/HostingCapacityMap/v2/download` (plain GET) | Elia (not checked) |
| **Elia open data** ods121 (380 kV sites), ods032 (PV, monitored capacity per province at 2025-12-31 23:45 UTC) | 380 kV site coordinates; PV fleet per province → `solar_existing` key | opendata.elia.be API v2.1 | Elia open-data licence (not checked) |
| **JRC EIGL electricity-demand rasters 2019** (1 km, EPSG:3035: `tot`, `ind`, `oth`, `tra`, `tri`) | electricity demand per zone → hub key `load` and `industry` | data.jrc.ec.europa.eu, DOI 10.2905/JRC.XDKBE3R; files at `jeodpp.jrc.ec.europa.eu/ftp/public/JRC-OpenData/Live/EIGL-Data/RASTER/` | CC BY 4.0 |
| **powerplantmatching 0.8.1** (Belgian extract of the PyPSA-Eur cache) | 83 onshore wind units with coordinates (~1.76 GW of the 3.58 GW monitored by Elia end 2025) → `onwind_existing` key | the cached `powerplants.csv` of the workflow | MIT / source licences |
| **OpenStreetMap**, Belgian extract of 7 Dec 2026 (828 MB PBF) | power lines with `voltage`, `circuits`, `cables` tags → 150/70 kV corridors between zones (`zone_hv_lines.csv`); ratings assumed per circuit (150 kV 200 MVA, 70 kV 70 MVA, 36 kV 25 MVA) | downloaded on the NIC6 login node from `download.openstreetmap.fr/extracts/europe/belgium-latest.osm.pbf` (Geofabrik was throttled to ~0.35 MB/s), filtered with GDAL's OSM driver in a Slurm job (`osm_nic6/extract2.sh`); only the three GeoJSON files (4.7 MB) came back | ODbL |
| repo resources | NUTS3 shapes (zone polygons), `availability_matrix_adm_{onwind,solar}.nc` (eligible area per zone → potential keys), `powerplants_s_adm.csv` (plants per zone) | `resources/` | — |

The raster units are not documented in the files (the Belgian sum is 7.6 × 10⁶,
an order of magnitude below the national consumption in MWh); only shares are
used, so the unit does not matter.

## Not obtained — needs a person (note for S. Quoilin)

| Source | Why it failed | What to do |
|---|---|---|
| **JRC European Energy Storage Inventory** (Belgian battery projects) | the export endpoint behind ses.jrc.ec.europa.eu/storage-inventory-maps returns 404 to scripted requests | In a browser: storage-inventory-maps → Countries = Belgium → list view → export. Needed to site utility batteries (they stay on the regional hub in this prototype) |
| **Elia note on voltage and reactive power management** (May 2022) | elia.be behind Cloudflare (403); the Wayback copy is truncated | Download by hand from elia.be. Only needed to validate 70/150 kV line parameters |
| **Elia high-voltage grid map 2023** (PDF) | elia.be behind Cloudflare; no direct link found | Download by hand from elia.be → our infrastructure. Ground truth for the 150/70 kV topology |
| **Purchala et al. 2005**, IEEE PES GM, doi 10.1109/PES.2005.1489581 (Table I, r/x of the 70–380 kV Belgian grid) | paywalled; no open-access copy (Unpaywall, OpenAlex, Lirias unreachable) | Through the ULiège IEEE Xplore access. Only for validating 70/150 kV parameters |
| **Walloon PV per commune** (SPW Énergie, carte dynamique) and **Brussels PV per commune** | no downloadable per-commune table found (opendata.wallonie.be unreachable; data.brussels 403) | Ask SPW Énergie / Bruxelles Environnement, or use the commune data of `workflow_pv_wal`. The prototype uses Elia's per-province PV instead. Flanders is covered (VEKA per-commune file, downloaded, not yet used) |
| **Elia ods090** (per-minute archive of the DSO infeed per station) | every monthly file returns 403 (Azure blob) | The plan's data request to Elia (§11); start collecting ods091 meanwhile |

## Known limits of the derived data

* The EHV/HV transformer list is the **2018** one. Units added since (Achêne's
  second 380/70 kV, Lixhe, Rimière …) are missing; Limburg and Brussels have no
  unit with a 220/380 kV primary in the file, so their HV level is linked to the
  EHV level without a limit.
* Ratings are JAO's `DLRmin` (the lower end of the dynamic rating) or the fixed
  rating; they are thermal ratings per circuit, summed per corridor, then derated
  by `s_max_pu` (0.7) in the model like every other line.
* Tie-line reactances are rescaled in the model so that each border keeps the
  equivalent reactance of the three-region network (the neighbours are single
  nodes at their centroid); only their split between zones comes from JAO.
* Wind fleet per zone comes from powerplantmatching units (about half the fleet);
  ods031 gives wind per region only.
* HV corridors count only OSM ways with a voltage tag whose two ends fall in two
  zones (1 468 km of Belgian lines carry no voltage tag); the ratings are assumed,
  not Elia's. Corridors below 150 MVA (single 70 kV circuits) are dropped. Corridor length and reactance use the distance between the zones'
  EHV points, not the way length (border-crossing ways are often short segments).
