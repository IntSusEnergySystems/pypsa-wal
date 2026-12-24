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
| **Elia ods090** (archive of the DSO infeed per station) | every monthly file still returns 403 (Azure blob) | **Obtained another way, 24 Dec 2026:** the monthly archives are in the Export tab of ods091 (Feb 2025 – Nov 2026, one reading every 2 minutes, 288 MB), kept in `sources/elia_ods091/`. Not used by the builder yet: `docs/elia-dso-demand-plan.md` |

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

## Grid projects and the offshore hub (checked 17 Dec 2026)

Project dates and ratings set by hand: `CANDIDATES` in
`build_belgian_zones_data.py` (corridors, floors) and `offshore_hub` in
`belgian_zones.DEFAULTS`. Several elia.be pages refuse scripted requests (403),
so these facts come from search results and the press. Check them on elia.be
before any publication.

| Project | Model | Facts used | Sources |
|---|---|---|---|
| **Boucle du Hainaut** (Avelgem–Courcelles) | candidate corridor, 6 GW usable floor from **2033** (was 2035) | new 380 kV line, 6 GW, about 85 km. Elia targets 2032–2033 (May 2026; first target 2029–2030). Walloon government's provisional adoption of the corridor (plan de secteur revision), 12 Oct 2026. Public inquiry early 2027, final adoption end 2027, then the building permit | [Elia project page](https://www.elia.be/en/infrastructure-and-projects/infrastructure-projects/boucle-du-hainaut); [DH, 20 May 2026](https://www.dhnet.be/dernieres-depeches/2026/05/20/elia-prevoit-la-mise-en-service-de-la-ligne-boucle-du-hainaut-pour-2032-2033-EZMPN76ZGVA7LGOL5CUGZGHMQE/); [Trends](https://trends.levif.be/a-la-une/energie/boucle-du-hainaut-feu-vert-a-un-trace-mi-aerien-mi-enterre-et-dix-conditions-pour-elia/); [UCM, 14 Oct 2026](https://www.ucmvoice.be/2026/10/14/boucle-du-hainaut-le-projet-se-debloque-enfin/); [Seneffe](https://www.seneffe.be/ma-commune/boucle-du-hainaut/boucle-du-hainaut) |
| **Ventilus** (Gezelle/Stevin–Izegem–Avelgem) | zbe: new Coast–Roeselare candidate corridor plus a floor on Roeselare–Kortrijk, 6 GW usable from **2031** | 380 kV, 82 km, 6 GW; Izegem–Avelgem raised from 3 to 6 GW. In service "in the course of 2029–2030" (Oct 2025). Works start Sept 2026 or spring 2027; the permit of the underground Zeebrugge–Brugge section is suspended by the Raad voor Vergunningsbetwistingen | [Elia project page](https://www.elia.be/en/infrastructure-and-projects/infrastructure-projects/ventilus); [Elia press release, 30 Oct 2025](https://www.elia.be/en/press/2025/10/20251030_ventilus-press-release); [DBRC press release](https://www.dbrc.be/persbericht-update-ventilus); [Het Nieuws van West-Vlaanderen](https://www.hetnieuwsvanwestvlaanderen.be/de-werken-voor-het-ventilus-project-van-82-km-lang-starten-op-14-september/) |
| **Princess Elisabeth Island** (PEI) | offshore bus `BEVLG PEI` (51.51 N, 2.49 E); radial export link to the coast zone, **2.1 GW from 2030, 3.5 GW from 2035**; new `offwind-ac` vintages on the island up to that rating | Princess Elisabeth Zone 3.5 GW in three lots (700 + 1 400 + 1 400 MW). The HVAC part (six 220 kV export cables, 2 × 165 km, landing at Blankenberge/Zeebrugge, to Gezelle) connects the first two lots, about 2.1 GW; cable laying from Jan 2027, island electrical installation 2029–2031. The government dropped the HVDC part in June 2025. The third lot waits for a cheaper replacement concept (Elia, CREG), with a second BE–UK link, possibly a point-to-point Nautilus. First 700 MW tender scrapped July 2025, new framework approved July 2026. **2035 for the third lot is a modelling assumption**: no date has been announced | [Elia press release, 4 Feb 2025](https://www.eliagroup.eu/en/press/2025/02/20250204_elia-temporarily-postpones-signing-hvdc-contracts-for-princess-elisabeth-island); [Ocean Energy Resources, 7 Jun 2025](https://ocean-energyresources.com/2025/06/07/elia-welcomes-decision-to-optimise-princess-elisabeth-project/); [HVDC World, 9 Jun 2025](https://hvdcworld.com/news/princess-elisabeth-energy-island-will-proceed-without-its-high-voltage-direct-current-hvdc-component); [Offshore Wind, 20 Jun 2025](https://www.offshorewind.biz/2025/06/20/construction-starts-on-hvac-infrastructure-for-belgian-offshore-energy-hub); [Elia NL Ventilus page](https://www.elia.be/nl/infrastructuur-en-projecten/infrastructuurprojecten/ventilus) (landing, Gezelle); [Wikipedia](https://en.wikipedia.org/wiki/Princess_Elisabeth_Island) (coordinates, 16 Dec 2026 revision) |
| **Nautilus** (BE–GB, 1.4 GW) | not at the island: BE–GB growth sits on Nemo (landing Gezelle) through the NTC ceilings | hybrid design not pursued; point-to-point option studied; UK landing moved to Grain; Ofgem consultation on timelines Sept–Oct 2026 | [Elia project page](https://www.elia.be/en/infrastructure-and-projects/infrastructure-projects/nautilus); [National Grid](https://www.nationalgrid.com/national-grid-ventures/connection-agreement-suffolk-nautilus-interconnector-removed) |
| **TritonLink** (BE–DK, hybrid) | not modelled (no BE–DK link in the network) | Elia and Energinet aim at 2036 (earlier TYNDP entry: 2032); in the EU list of projects of mutual interest (Delegated Regulation (EU) 2026/764) | [Elia project page](https://www.elia.be/en/infrastructure-and-projects/infrastructure-projects/tritonlink); [EUR-Lex 2026/764](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=celex%3A32026R0764) |

## Phase-shifting transformers (checked 17 Dec 2026)

Drawn on the report's grid maps (`config/pypsa2html.yaml`, `maps.grid.phase_shifters`); **not modelled**
(decision P2 of `docs/logs/2026-12-18_scen_central_zbe_h35_v2_2010_1h.md`). Elia's own pages refuse
scripted requests, so several facts come from search snippets; nothing here was checked against Elia's
asset register.

| Zone tie | Substation (Elia side) | Units / rating | Status and source |
|---|---|---|---|
| `BEZ BEVLG_ANT-NL` (Zandvliet–Rilland 380 kV) | Zandvliet | 1, rating not stated | Built (Elia Brabo III press release, 14 Jul 2025, via search snippet: "a phase-shifting transformer was built in Zandvliet"); planned in Verboomen et al. 2008, https://repository.tudelft.nl/file/File_1d75aacc-a45a-4896-9819-82dec0041f92 |
| `BEZ BEVLG_LIN-NL` (Van Eyck–Maasbracht 380 kV) | Van Eyck (Kinrooi) | 2 planned in 2008 | Plans in the same TU Delft papers (one names the site Kinrooi); built status not confirmed by a primary source |
| `BEZ BEWAL_CHA-FR` (Monceau–Chooz 220 kV) | Monceau | 1 × 400 MVA, 220/150 kV | CIGRE A2-202-2006 (grid implementation of a 400 MVA 220/150 kV PST in the Belgian network) |
| `BEZ BEWAL_ASU-LU` (Aubange–Luxembourg 220 kV) | Aubange | 2 × 600 MVA, 220/220 kV, ±30° | Contract awarded 26 Jun 2018 (TED 425677-2018, https://ted.europa.eu/en/notice/425677-2018/pdf); commissioning date not found |
| `BEZ BEWAL_DIN-FR` (Achêne–Lonny 380 kV) | Achêne | 1 | Delivered Nov 2025 (Elia news, Nov 2025, via search snippet); energisation not confirmed |

Open: the Zandvliet and Monceau commissioning years, whether both Van Eyck units were built, and a
2016 framework tender (TED 105840-2016) for a 220/150 kV 400 MVA unit replacing an old one at an
unnamed site.
