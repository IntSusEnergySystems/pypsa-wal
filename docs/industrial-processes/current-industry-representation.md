# Current industry representation (PyPSA-Wal checkout)

Investigation date: 2025-12-03. Read-only survey of `pypsa-wal` and `TIMES_PyPSA`.

## 1. Upstream PyPSA-Eur industry chain

### Fork baseline

`config/config.default.yaml` line 6 sets `version: v2025.07.0` (PyPSA-Eur July 2025). The fork adds Walloon layers on top; no separate pin commit was checked against upstream `master`.

### Snakemake rules and scripts (build order)

| Rule | Script | Role |
|------|--------|------|
| `build_industry_sector_ratios` | `scripts/build_industry_sector_ratios.py` | JRC-IDEES EU28 average MWh/t (and tCO2/t) per sub-sector × carrier |
| `build_industry_sector_ratios_intermediate` | `scripts/build_industry_sector_ratios_intermediate.py` | Interpolates today ↔ best-in-class using `industry.sector_ratios_fraction_future` |
| `build_industrial_production_per_country` | `scripts/build_industrial_production_per_country.py` | Historical production per country (kton/a) |
| `build_industrial_production_per_country_tomorrow` | `scripts/build_industrial_production_per_country_tomorrow.py` | Future production; applies `DRI_fraction`, recycling fractions |
| `build_industrial_distribution_key` | `scripts/build_industrial_distribution_key.py` | Maps production to nodes |
| `build_industrial_production_per_node` | `scripts/build_industrial_production_per_node.py` | Nodal material production |
| `build_industrial_energy_demand_per_country_today` | `scripts/build_industrial_energy_demand_per_country_today.py` | Today's national industrial energy |
| `build_industrial_energy_demand_per_node_today` | `scripts/build_industrial_energy_demand_per_node_today.py` | Today's nodal industrial energy |
| `build_industrial_energy_demand_per_node` | `scripts/build_industrial_energy_demand_per_node.py` | Future nodal TWh/a by carrier |

Rules live in `rules/build_sector.smk` (e.g. lines 1156–1354).

### Material sub-sectors (production and ratios)

From `build_industrial_production_per_country.py` (lines 17–41) and `build_industry_sector_ratios_intermediate.py` (lines 15–41): Electric arc; DRI + Electric arc; Integrated steelworks; HVC (+ mechanical/chemical recycling); Ammonia; Chlorine; Methanol; Other chemicals; Pharmaceutical products; Cement; Ceramics & other NMM; Glass; Pulp; Paper; Printing; Food, beverages and tobacco; Alumina; Aluminium primary/secondary; Other non-ferrous metals; Transport equipment; Machinery; Textiles; Wood; Other industrial sectors.

### Aggregated energy carriers (nodal CSV → network)

`build_industrial_energy_demand_per_node.py` lines 11–21: electricity, coal, coke, solid biomass, methane, hydrogen, low-temperature heat, naphtha, ammonia, methanol, process emission, process emission from feedstock.

### Data sources (`data/` and rules)

| Source | Retrieval / path | Used in |
|--------|------------------|---------|
| JRC-IDEES | `rules/retrieve.smk` → `retrieve_jrc_idees` (`config.datasets.jrc_idees.version: latest`, `config.default.yaml` 1414–1416) | `build_industry_sector_ratios.py`, production and today-energy rules |
| Eurostat energy balances | `resources/eurostat_energy_balances.csv` | Non-EU27 countries in production rule |
| Hotmaps industrial sites | `retrieve_hotmaps_industrial_sites` | `build_industrial_distribution_key.py` |
| GEM steel / cement trackers | rules in `build_sector.smk` 1272–1273 | distribution key |
| `data/ammonia_plants.csv`, `data/refineries-noneu.csv` | static | distribution key |
| `data/ch_industrial_production_per_subsector.csv` | static | Switzerland |

### Config: `sector:` and `industry:` (decarbonisation)

- `config/config.default.yaml` `sector.industry: true` (line 635); `sector.ammonia: true` (line 978).
- `industry:` block (lines 1068–1151): `St_primary_fraction`, `DRI_fraction`, `H2_DRI`, `elec_DRI`, `Al_primary_fraction`, ammonia/HVC/chlorine/methanol tech parameters, `HVC_*_fraction` (primary, mechanical/chemical recycling, environment sequestration), `sector_ratios_fraction_future`, `waste_to_energy(_cc)`, `reference_year: 2019`, `hotmaps_locate_missing`, `oil_refining_emissions`.

Walloon runs use `config/config.walloon.yaml` with `sector.times_demand: true` (line 513) and largely keep upstream `industry:` defaults unless a scenario overlay changes them.

---

## 2. Industry in `prepare_sector_network.py`

### Entry

`prepare_sector_network` rule (`rules/build_sector.smk` 1735+) calls `add_industry` when `sector.industry` (lines 7457–7468).

### Function `add_industry` (lines 5394–6102)

| Carrier / service | Bus / component | Carrier name | Time profile |
|-------------------|-----------------|--------------|--------------|
| Solid biomass | Bus + Load + Link from biomass nodes | `solid biomass for industry` | **Flat** `p_set = TWh / nhours` (5505–5520) |
| Methane | Bus + Load + Link (+ optional `gas for industry CC`) | `gas for industry` | Flat (5568–5614) |
| Hydrogen | Load on `node H2` | `H2 for industry` | Flat (5617–5624) |
| Methanol product | Bus + Load + `methanolisation` Link | `industry methanol` | Flat (5628–5683) |
| Naphtha / oil | Bus + Load + Link (+ process CO2 on link) | `naphtha for industry` | Flat; `HVC_demand_factor` scales naphtha (5728–5774) |
| Low-temp heat | Load on **existing** `urban central heat` or `services urban decentral heat` bus | `low-temperature heat for industry` | Flat (5900–5914) |
| Electricity | Load on AC bus | `industry electricity` | Flat (5972–5978); Walloon: rescales other electricity first (5916–5970) |
| Coal (+ coke→coal) | Bus + Load + Link | `coal for industry` | Flat (6052–6101) |
| Process CO2 | Bus + negative Load + vent Link + optional `process emissions CC` | `process emissions` | Flat (5981–6031) |
| NH3 product | Load if `sector.ammonia` | `NH3` | Flat (6033–6050) |

Also inside `add_industry`: optional **extendable** supply/capture links (biomass/gas CC), Fischer-Tropsch, HVC waste **Store** with time-varying `e_max_pu` (5810–5820), waste CHP — these are system-side, not industrial demand flexibility.

Spatial buses are set in `set_spatial_co2_oil…` (~lines 86–224).

### Walloon electricity handling

- `add_industry` 5917–5939: with `times_demand`, scales country electricity loads to remove embedded industrial elec, then rescales `BEWAL` AC load using `WALLOON_ELECTRICITY_CATEGORIES` (5329–5334).
- After distribution grid: `split_industry_electricity` in `scripts/walloon_scripts/network_calibration.py` lines 38–84 moves `sector.network_calibration.industry_hv_share` (default 0.70 in `config.walloon.yaml` 376) of `industry electricity` to HV.

### Flexibility and endogenous industry technology

| Feature | Present? | Where |
|---------|----------|--------|
| Industrial load shifting / storage | **No** | All industry Loads are inelastic constants |
| Endogenous steel route (BF-BOF vs DRI) in the network | **No** | Route choice is exogenous in `build_industrial_production_per_country_tomorrow.py` via `DRI_fraction` |
| Endogenous HVC route | **Partially exogenous** | Ratios from JRC + `HVC_*_fraction` in config; naphtha Load only |
| Industrial heat by temperature level | **No** | Single `low-temperature heat for industry` bucket |
| Industrial CCS as optimisable tech | **Supply-side links only** | `gas/solid biomass for industry CC`, `process emissions CC` (5541–5614, 6017–6030) |
| Haber-Bosch / ammonia synthesis | **If `sector.ammonia`** | `add_ammonia` 1526+; separate from TIMES-zero ammonia on BEWAL |

### Related functions

`add_ammonia` (1526+), `coke_to_coal_factors` (5343+), `times_demand_twh` (4329+), `write_wallon_heat_demands` (4428+).

---

## 3. Walloon TIMES soft-link

### Export

- Rule `build_wallon_demands` (`rules/build_sector.smk` 59–93): input `sector.times_file` (`.vd`), optional `coupling_dir` / `times_mappings_dir`.
- Script `scripts/build_wallon_demands.py`: calls `times_pypsa.export_horizon` or copies pre-exported bundle.

### Output file

- Path pattern: `resources/<run>/<scenario>/wallon_demands_{year}.csv` (not in repo when absent from disk).
- Columns documented: category index + `TWh` and `PJ` (`times_data_extraction.md` lines 39–40). **~58 categories**; industry is **not** split by TIMES process — only PyPSA-aligned keys.

### Industry categories replaced on BEWAL

`build_industrial_energy_demand_per_node.py` 95–100: replaces nodal row for `wallon_node` where column names intersect `wallon_demands` — the 10 carriers listed in §1.

Non-industry TIMES categories hit `build_population_weighted_energy_totals.py` 55–65 (name match) or `prepare_sector_network.py` (electricity/heat/transport explicit lists in `times_data_extraction.md` 57–65).

### Temporal profile

Annual TWh → constant MW (`/ nhours`) everywhere. No hourly industrial shape from TIMES (heat TIMES commodities are annual; electricity sub-annual in TIMES is not imported for industry — cf. `times_heat_profiles.py` header lines 13–17).

### Config

- `config/config.walloon.yaml`: `run.wallon_node: BEWAL` (46), `sector.times_demand: true` (513), `sector.times_file` (514).
- `config/scenarios.walloon.yaml`: per-scenario `sector.times_file` (e.g. `scen_demande_haute` line 60).

### Walloon-only extras

- `industry_cc_floor` (`config.walloon.yaml` 525–529): constraint on industrial capture, not demand shape.
- `data/walloon/times_industrial_capture_scen_*.csv`: floors for item 9 (CCS alignment).

---

## 4. TIMES industrial granularity

### Soft-link export (PyPSA categories)

`TIMES_PyPSA/data/extraction_rules.csv` — **10 Industry rows**: electricity, ammonia (zero by design), coal, coke, hydrogen, low-temperature heat, methane, methanol (zero), naphtha, solid biomass. Filtered on **Aggregation Level 2** process labels + carriers (`README.md` extraction section).

### TIMES model processes (finer grain)

`mapping_processes.csv` rows with `Sector=IND` use **3-letter prefixes** (sample): IAM, IBK, IBO, ICE, ICH, ICM, ICO, IGF, IGH, IIS, ILM, IML, INF, INM, IOF, IOI, IPO, IPP, IQR, ISG, NEC, NEO, CHPIND… Process codes follow VEDA naming, e.g. `ICHSTMELC01` (chemicals electric steam), `IISELAFUR01` (EAF), `ICMPRC22` (cement kiln). Energy services appear as commodities such as `ICHHTH`, `ICHMCH`, `ICHPRC` (documented in `aggregation.md` and `docs/electrification_in_industry.md`).

### Script for process-level electrification doc?

**Not found in either repository.** `docs/electrification_in_industry.md` cites a specific `.vd` and manual process/technology tables; no `build_electrification*.py` or Makefile target. Process-level data would come from `times-pypsa qa` outputs (`qa_flows_{year}.csv`) or custom parsing of `.vd` `VAR_FIn`/`VAR_FOut` by process — **to be built**.

`TIMES_PyPSA/times_pypsa/indicators.py` line 885 references `Industry process heat` for indicator pages (aggregate, not full process export).

---

## 5. Extension hooks (proposed)

### (a) Hourly non-flat industry load

| Hook | File | Lines | Notes |
|------|------|-------|-------|
| Primary | `add_industry` | 5972–5978, 5505–5520, etc. | Replace scalar `p_set` with `loads_t.p_set` DataFrame |
| Data pipe | `build_industrial_energy_demand_per_node.py` | output CSV | Could add profile files per carrier |
| Precedent | `add_heat` | 3603 `p_set=heat_load.loc[n.snapshots]` | Sector heat already hourly |
| Precedent | `scripts/walloon_scripts/times_heat_profiles.py` | whole module | Reconstructs hourly heat from TIMES shares + PyPSA shape |
| Walloon elec | `add_industry` + `n.loads_t.p_set[wallon_node]` | 5932–5939 | Today only uniform scaling, not shape |

### (b) Flexibility (virtual storage, shedding, hybrid heat)

| Mechanism | Pattern | File | Lines |
|-----------|---------|------|-------|
| EV virtual battery | `Store` on bus + `e_min_pu` from profile | `add_EVs` | 2611–2628 |
| EV split flexible/inflexible load | Two Loads | `add_EVs` | 2546–2565 |
| Residential heat DSM | `Store` on heat bus | `add_heat` | 3606–3658 |
| Decentral thermal storage | water tank Bus/Link/Store | `add_heat` | 3662–3724 |
| Global load shedding | extra Generator/Load, marginal cost | `solve_network.py` | ~475–489 |
| Hybrid boilers + HP | multiple Links to heat bus | `add_heat` (and heat soft-link constraints) | see `times_heat_softlink.py` |

**Industry-specific:** add `Store` on `industry electricity` bus (mirror `add_EVs`); or dedicated `industry heat` bus with electric/gas Links + `Store` (mirror decentral heat + `times_heat_profiles` pattern). `low-temperature heat for industry` today attaches to **building** heat buses (5904–5911) — a new bus would avoid coupling to residential DSM.

Clean insertion points: end of `add_industry` before return; optional call from `prepare_sector_network` main block after `add_industry` (7458).

---

## Undetermined / absent in checkout

- No `wallon_demands_*.csv` on disk in workspace (gitignored resources).
- No automated script provenance for `electrification_in_industry.md`.
- Exact upstream git merge point beyond `version: v2025.07.0` label.