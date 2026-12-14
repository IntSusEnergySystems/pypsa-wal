# Industrial processes: statistics sources and taxonomies

Research note (3 Dec 2026). Only sources actually opened in this session are marked **yes** in the last column.

## 1. Data sources

| Name | What it gives | Granularity | Years | Format | Licence | URL | Opened |
|------|---------------|-------------|-------|--------|---------|-----|--------|
| **JRC-IDEES-2023** | MS energy-economy-emissions; industry by sub-sector, process end uses, carriers, physical output | 11 Eurostat-aligned sectors; energy-intensive sub-sectors (e.g. integrated steelworks, electric arc, cement, glass, basic chemicals); process + non-process end uses (motors, steam, lighting…) | 2000–2023 | Excel per MS | CC BY 4.0 | https://data.jrc.ec.europa.eu/collection/id-0110 | yes |
| JRC-IDEES technical report (JRC144707) | Methodology, calibration, sector trees | Same as IDEES | 2000–2023 | PDF | EU © / CC parts | https://publications.jrc.ec.europa.eu/repository/handle/JRC144707 | no |
| JRC-IDEES-2021 report (JRC137809) | Annex Tables 12–15: full process lists & NACE map | As above | ≤2021 in doc | PDF | EU © | https://publications.jrc.ec.europa.eu/repository/bitstream/JRC137809/JRC137809_01.pdf | yes |
| **Eurostat `nrg_bal_c`** | Complete energy balances; industry FC by Eurostat product/industry split | 13 industry sub-sector flows plus the total (`FC_IND_*`); carriers (SIEC) | 1990–2024 (data upd. Jun 2026) | API, SDX, XLS | Eurostat © + free re-use policy | https://ec.europa.eu/eurostat/web/energy/data | yes (API) |
| **Eurostat `nrg_d_indq_n`** | Final industry energy by **NACE Rev.2** class + carrier | ~55 NACE codes under industry | 2017–2024 | API | As above | https://ec.europa.eu/eurostat/databrowser/view/nrg_d_indq_n/default/table | yes (API) |
| Eurostat `nrg_d_indq_n` metadata | Definitions, collection rules | — | — | HTML | — | https://ec.europa.eu/eurostat/cache/metadata/en/nrg_d_indq_n_esms.htm | no |
| **Eurostat PRODCOM** | Production volumes by PRODCOM product (tonnes etc.) | 8-digit products; NACE-linked; confidentiality flags | Typically 2015–2023/24 | DB query, bulk files | Eurostat © | https://ec.europa.eu/eurostat/databrowser/product/page/DS-056120 | yes (landing) |
| **Odyssee-MURE database** | Harmonised EU+ branch energy, prices, ODEX, physical intensities | 15 industry branches (chemicals, steel, cement, glass, paper, food…) | 1990–2024 EU (2024 partly estimated) | Web UI / subscription export | Free for EU public bodies; subscription otherwise | https://www.indicators.odyssee-mure.eu/energy-efficiency-database.html | yes |
| Odyssee policy brief (industry) | Interpretation, branch shares, savings | Eurostat-aligned branches | to 2024 | HTML | Public | https://www.odyssee-mure.eu/publications/policy-brief/industry-energy-efficiency-trends.html | yes |
| **AGEB Anwendungsbilanzen** | Germany industry **end-use** split (process heat, space heat, motors, cooling, IKT…) | 14 industry branches + application types | 2014–2024 | PDF | Public reports | https://ag-energiebilanzen.de/wp-content/uploads/EBD24e_AnwBil.pdf | yes |
| AGEB portal | Download index for application balances | — | 2011–2024 | HTML/PDF | Public | https://ag-energiebilanzen.de/daten-und-fakten/anwendungsbilanzen/ | yes |
| Fraunhofer **FORECAST Industry** | Bottom-up processes, motors, steam, furnaces; DE/EU scenarios | 60+ intensive processes; Eurostat/AGEB branches | Scenario years to 2050 | Model docs / tables | Varies | https://web.jrc.ec.europa.eu/policy-model-inventory/explore/models/model-forecast-industry/ | yes |
| **Hotmaps** industrial task | Benchmark **H&C FEC** by process; temperature bands; site DB | 60+ processes (Table 11); 8 heating + 3 cooling bands | Base year 2015 EU28 | PDF, CSV (GitLab) | CC BY (project) | https://www.hotmaps-project.eu/wp-content/uploads/2018/03/D2.3-Hotmaps_for-upload_revised-final_.pdf | yes |
| Hotmaps industrial sites CSV | Georeferenced plants, excess heat bands | Plant/product | ~2018 | CSV | Open repo | https://gitlab.com/hotmaps/industrial_sites/industrial_sites_Industrial_Database/-/blob/master/data/Industrial_Database.csv | no |
| **sEEnergies D5.1** | EU28 industrial sites; **excess heat** by temperature level | 6 Eurostat industry sectors; levels 25 / 55 / 95 °C | ~2015 | PDF, ArcGIS hub | CC BY 4.0 | https://www.seenergies.eu/wp-content/uploads/sites/25/2020/04/sEEnergies-WP5_D5.1-Excess_heat_potentials_of_industrial_sites_in_Europe.pdf | yes |
| sEEnergies open data hub | Feature services (industry + DH) | Site level | 2021 upd. | GIS | CC BY | https://s-eenergies-open-data-euf.hub.arcgis.com/datasets | no |
| **IEA Energy End-uses & Efficiency Indicators** | Industry sub-sector energy, activity, decomposition | IEA industry sub-sectors; end uses | 2000–2024 | CSV/XLS (licensed) | Commercial licence | https://www.iea.org/data-and-statistics/data-product/energy-end-uses-and-efficiency-indicators | yes |
| **US EIA MECS** | US manufacturing energy by subsector and **end use** (fuel, feedstock, steam…) | NAICS manufacturing | 2022 releasing (final 2026) | Tables / API | US public domain | https://www.eia.gov/consumption/manufacturing/ | yes |
| **EU ETS (EU Law)** | Installation verified emissions, activity codes | NACE / ETS activity types | Annual phases | EUTL / Union Registry | Public for compliance data | https://ec.europa.eu/clima/ets/welcome_en | yes (empty shell) |
| **EEA ETS data viewer** | Searchable ETS installations | Country, sector, year | 2005+ | Web | EEA © | https://www.eea.europa.eu/data-and-maps/data/emissions-trading-viewer-3 | no |
| **E-PRTR / IED reporting** | Facility emissions, releases, activity categories | NACE / Annex I activities | Annual | Web / download | Public | https://prtr.eea.europa.eu/ | no |
| **EU-BRITE BREF list** | IED **process taxonomies** & BAT conclusions dates | 37+ sectoral/horizontal BREFs | Adoption 2001–2026 | HTML/PDF | EU ©, free re-use w/ attribution | https://bureau-industrial-transformation.jrc.ec.europa.eu/reference | yes |
| **AIDRES** | Heavy industry routes, **per-tonne** energy & CO₂ by product | Steel, cement, glass, chemicals, fertiliser, refinery; NUTS3 capacity | Reference 2018 | XLSX | EC publication | https://energy.ec.europa.eu/publications/database-advancing-industrial-decarbonisation-assessing-future-use-renewable-energies-industrial_en | yes |
| **Global Energy Monitor (GIST)** | Asset-level steel (and related) capacity, technology | Plant, owner, method | Operating + pipeline | CSV, map | GEM terms | https://globalenergymonitor.org/projects/global-steel-plant-tracker/ | yes |
| Spatial Finance Initiative asset trackers | Financial-institution-linked industrial assets | Project-specific | Varies | Web | — | https://www.spatialfinanceinitiative.com/ | no |
| Eurostat energy balance guide | Official labels for `FC_IND_*` codes | 13 industry sub-sectors plus the total | — | PDF | — | https://ec.europa.eu/eurostat/documents/38154/4956218/ENERGY-BALANCE-GUIDE.pdf | yes |

### JRC-IDEES industry structure (from opened JRC137809 Annex)

**Energy-intensive sectors and sub-sectors**

| Sector | Sub-sectors | Example process-related end uses |
|--------|-------------|----------------------------------|
| Iron & steel (ISI) | Integrated steelworks; Electric arc | Sinter/pellet; BF/BOF; smelters; EAF; refining & rolling; finishing |
| Non-ferrous metals (NFM) | Alumina; Al primary/secondary; Other NFM | Electrolysis; refining; casting; finishing |
| Chemicals (CHI) | Basic chemicals; Other chemicals; Pharmaceuticals | Steam/furnaces; cooling; generic electric process |
| Non-metallic minerals (NMM) | Cement; Glass; Ceramics & other NMM | Kilns, preheat, grinding; glass forming/annealing |
| Pulp, paper & printing (PPA) | Pulp; Paper; Printing | Pulping; paper machine; finishing; printing |

**Non-energy-intensive sectors (no sub-sector split):** FBT, transport equipment, machinery, textiles/leather, wood, other (mining, construction, misc. manufacturing). Each has process end uses plus shared non-process uses (motors, compressors, lighting, low-enthalpy heat).

### Eurostat `nrg_bal_c` industry codes (`FC_IND_*`, SIEC TOTAL)

`FC_IND_E` (total); `FC_IND_IS_E` iron & steel; `FC_IND_CPC_E` chemical & petrochemical; `FC_IND_NFM_E` non-ferrous metals; `FC_IND_NMM_E` non-metallic minerals; `FC_IND_TE_E` transport equipment; `FC_IND_MAC_E` machinery; `FC_IND_MQ_E` mining & quarrying; `FC_IND_FBT_E` food, beverages & tobacco; `FC_IND_PPP_E` paper, pulp & printing; `FC_IND_WP_E` wood; `FC_IND_CON_E` construction; `FC_IND_TL_E` textile & leather; `FC_IND_NSP_E` not elsewhere specified.

### `nrg_d_indq_n` (opened via API metadata)

Disaggregated **final** industry energy by **NACE Rev.2** (divisions/groups, e.g. C17, C20, C23, C24…) and SIEC product. Period **2017–2024**; units ktoe, GWh, TJ. Does **not** give end-use or temperature. EU aggregate and Belgium total for 2024 were **confidential** in API pull; Belgium 2023 total available.

### Hotmaps / FORECAST temperature bands (process **heating**)

`<100`; `100–200`; `200–500`; `500–1000`; `>1000` °C. Cooling: `<−30`; `−30–0`; `0–15` °C. Source: Hotmaps D2.3 Table 12.

### sEEnergies excess-heat levels (not demand)

Level 1 = 25 °C; Level 2 = 55 °C; Level 3 = 95 °C (DH-oriented salvage temperatures).

---

## 2. Taxonomies (mapping anchors)

| Taxonomy | Scope | Notes |
|----------|-------|-------|
| **NACE Rev.2** | Economic activity | Eurostat energy (`nrg_d_indq_n`), PRODCOM, ODYSSEE branches. **NACE Rev.2.1** (2026) not checked in this session. |
| **PRODCOM list** | Product statistics | 8-digit products; map to NACE; watch confidentiality in small MS/products. |
| **Eurostat energy balance products** | 13 industry sub-sector FC flows plus the total | Not identical to NACE (e.g. blast furnaces in ISI). |
| **EU ETS / IED Annex I** | Regulated installations | Activity headings align with large combustion, mineral, metals, chemical clusters. |
| **BREF documents (EU-BRITE)** | Process technologies under IED | See table below (adoption/published dates from EU-BRITE, opened Dec 2026). |
| **JRC-IDEES process list** | Modelling decomposition | Tables 12–13 JRC137809 (opened). |
| **FORECAST process list** | 60+ intensive + cross-cutting modules | Hierarchical: branch → process → technology; mirrors Eurostat/AGEB (JRC model page + Hotmaps Table 11 opened). |
| **AIDRES products** | Deep decarbonisation archetypes | 6 sectors, 16 products (steel primary/secondary; cement PC II & LC3; glass types; ammonia/urea/HNO₃; olefins/polymers; refinery LLF). |

### BREF documents (IED), adoption / latest BATC (from EU-BRITE reference page)

| Code | Name | Adopted / published (EU-BRITE) |
|------|------|--------------------------------|
| CAK | Chlor-alkali | BATC 12.2013 |
| CER | Ceramics | BREF 08.2007; formal draft 04.2026; review started |
| CLM | Cement, lime, MgO | BATC 04.2013 |
| CWW | CWWM chemical sector | BATC 06.2016 |
| ECM | Economics/cross-media | REF 07.2006 |
| EFS | Emissions from storage | BREF 07.2006 |
| ENE | Energy efficiency | BREF 02.2009 |
| FDM | Food, drink, milk | BATC 12.2019 |
| FMP | Ferrous metals processing | BATC 11.2022 |
| GLS | Glass | BATC 03.2012 |
| ICS | Industrial cooling | BREF 12.2001 |
| IRPP | Intensive poultry/pigs | BATC 02.2017 |
| IS | Iron & steel | BATC 03.2012 |
| LAN | Landfills | Drawing up (MR 10.2025) |
| LCP | Large combustion | BATC 12.2021 |
| LVIC | LV inorganic (new) | Drawing up (MR 01.2023) |
| LVIC-AAF | LVIC ammonia, acids, fertilisers | BREF 08.2007 |
| LVIC-S | LVIC solids & others | BREF 08.2007 |
| LVOC | Large volume organic chemicals | BATC 12.2017 |
| MIN | Mining ores | Drawing up (MR 03.2025) |
| NFM | Non-ferrous metals | BATC 06.2016 |
| OFC | Organic fine chemicals | BREF 08.2006 |
| PBG | Battery gigafactories | Drawing up (MR 10.2026) |
| POL | Polymers | BREF 08.2007 |
| PP | Pulp, paper, board | BATC 09.2014 |
| REF | Oil & gas refining | BATC 10.2014 |
| ROM | Monitoring emissions | REF 07.2018 |
| SA | Slaughterhouses, ABP | BATC 12.2023 |
| SF | Smitheries & foundries | SF BATC 11.2024 |
| SIC | Speciality inorganic chemicals | BREF 08.2007 |
| STM | Surface treatment metals/plastics | Review (D1 02.2025) |
| STS | Organic solvent surface treatment | BATC 06.2020 |
| TAN | Tanning | BATC 02.2013 |
| TXT | Textiles | BREF 01.2023; BATC 12.2022 |
| UCOL | Livestock uniform conditions | CID 10.2026 |
| WBP | Wood-based panels | BATC 11.2015 |
| WGC | Waste gas management (chemical) | BATC 12.2022 |
| WI | Waste incineration | BATC 12.2019 |
| WT | Waste treatment | BATC 08.2018 |

---

## 3. Key numbers (with URL and reference year)

Conversion used: **1 ktoe = 11.63 TWh** (EU energy balance NCV convention).

### 3.1 Industry final energy — Eurostat `nrg_bal_c`, `FC_IND_E`, SIEC TOTAL, KTOE

Source API: `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_bal_c` (opened 3 Dec 2026).

| Geo | Year | ktoe | TWh | Share note |
|-----|------|------|-----|------------|
| EU27_2020 | 2019 | 240,772 | 2,800 | Pre-COVID peak |
| EU27_2020 | 2024 | 215,501 | 2,506 | Latest in table |
| Belgium | 2019 | 10,692 | 124.4 | |
| Belgium | 2024 | 9,847 | 114.5 | |

### 3.2 Industry sub-sectors — `nrg_bal_c` (same API, KTOE, 2019 & 2024)

**EU27 2024 (share of `FC_IND_E`)**

| Code | ktoe | % |
|------|------|---|
| FC_IND_CPC_E | 45,479 | 21.1 |
| FC_IND_NMM_E | 28,660 | 13.3 |
| FC_IND_FBT_E | 27,540 | 12.8 |
| FC_IND_PPP_E | 25,256 | 11.7 |
| FC_IND_IS_E | 20,730 | 9.6 |
| FC_IND_MAC_E | 14,482 | 6.7 |
| FC_IND_NSP_E | 14,095 | 6.5 |

**Belgium 2024**

| Code | ktoe | % |
|------|------|---|
| FC_IND_CPC_E | 3,872 | 39.3 |
| FC_IND_FBT_E | 1,626 | 16.5 |
| FC_IND_NMM_E | 1,118 | 11.4 |
| FC_IND_IS_E | 945 | 9.6 |
| FC_IND_PPP_E | 550 | 5.6 |

**Belgium 2019:** chemicals 3,968 ktoe (37.1%); food 1,664 (15.6%); NMM 1,360 (12.7%); iron & steel 1,036 (9.7%).

### 3.3 NACE industry total — `nrg_d_indq_n`, Belgium, TJ NCV

API opened 3 Dec 2026. **BE, NACE TOTAL, SIEC TOTAL, 2023:** 388,069 TJ (≈ **107.8 TWh**). **2024:** confidential (`|C`). EU27 2024 total confidential in same query.

### 3.4 Germany end-use example (not Belgium) — AGEB Anwendungsbilanzen 2024

Source: https://ag-energiebilanzen.de/wp-content/uploads/EBD24e_AnwBil.pdf (opened). **Industry total FEC 2024: 2,187.5 PJ** (≈ 607 TWh). Of this: **process heat 1,465.2 PJ**; all heat 1,610.5 PJ; mechanical energy 468.5 PJ; cooling 49.7 PJ; IKT+lighting 58.8 PJ.

### 3.5 ODYSSEE branch shares (EU, interpretive)

Source: https://www.odyssee-mure.eu/publications/policy-brief/industry-energy-efficiency-trends.html (Jan 2026 brief; Eurostat-based). ~**70%** of EU industry FEC in 5 branches: chemicals **20%**, non-metallic minerals **14%**, paper **14%**, food **13%**, steel **10%**. Electricity share in industry **33%** in 2024.

### 3.6 JRC-IDEES process-level energy (largest by sub-sector)

**Not extracted:** IDEES Excel files were not opened. Use IDEES industry sheets per MS for calibrated process/carrier tables. Structure in §1.

### 3.7 Industrial heat by temperature level (Europe)

| Dataset | Metric | Numbers found | Year | URL |
|---------|--------|---------------|------|-----|
| Hotmaps D2.3 Fig. 32 | **H&C final energy** by sub-sector & temp band | EU28 industry **graph only**; bands listed in text; numeric bars not in extracted text | 2015 | Hotmaps D2.3 PDF (§1) |
| Hotmaps D2.3 | Excess heat (cement, glass, steel, paper) | **63.3 TWh/a** total above 100 °C; cement ~**25 TWh** in 200–500 °C band (text) | 2015 EU28 | Same PDF |
| sEEnergies D5.1 | **Excess heat potential** (not demand) | **960 PJ** at 25 °C; **425 PJ** at 95 °C; ~**9%** and **4%** of industrial FEC | Bottom-up EU | sEEnergies D5.1 PDF |

**No opened source gave a full EU-27 industrial process-**heat demand** split by temperature for 2019/2024.**

---

## 4. Sector associations (production & benchmarks)

| Association | Typical publications | URL | Opened |
|-------------|---------------------|-----|--------|
| worldsteel / EUROFER | Global/regional crude steel production, statistical yearbooks, CO₂ methodology | https://worldsteel.org/data/annual-production-steel/ ; https://www.eurofer.eu | yes (worldsteel home only) |
| CEMBUREAU | EU/MS cement production, energy/clinker benchmarks | https://cembureau.eu | no (404 on key-figures) |
| EuLA (lime) | EU lime production statistics | https://eula.eu | no |
| Glass Alliance / FEVE | Container/flat glass production, recycling | https://feve.org | no |
| Cefic | Chemicals production, energy/CO₂ facts | https://cefic.eu | no |
| Fertilizers Europe | Fertiliser production & energy use | https://www.fertilizerseurope.com | no |
| Euro Chlor | Chlor-alkali production, electricity intensity | https://www.eurochlor.org | no |
| CEPI | Pulp & paper production, energy indicators | https://cepi.org | no |
| European Aluminium | Primary/secondary Al production, energy | https://european-aluminium.eu | no |
| FoodDrinkEurope | Food sector production, sustainability data | https://www.fooddrinkeurope.eu | no |
| CEFS | EU sugar production | https://www.cefs-sugar.org | no |
| Cerame-Unie | Ceramic tiles/bricks production | https://www.cerameunie.eu | no |

---

## 5. Gaps and caveats

- **Belgium is chemicals-heavy** (~37–39% of FC_IND) vs EU average ~21%; steel/paper shares lower than EU mean.
- **`nrg_d_indq_n`** is the main **public NACE×carrier** table but **confidentiality** blocks some 2024 aggregates; earliest year **2017** (no 2019 series start).
- **Eurostat vs NACE vs IDEES:** balance products (`FC_IND_*`), NACE (`nrg_d_indq_n`), and IDEES sub-sectors differ; use Table 14–15 JRC137809 for mapping.
- **JRC-IDEES** is **modelled/processed** to match balances, not raw survey data.
- **Temperature data** mostly from **Hotmaps/FORECAST/sEEnergies** (2015-era EU28); sEEnergies reports **excess heat**, not demand; no fresh EU27 demand-by-band table opened for 2019/2024.
- **PRODCOM** essential for tonnages but **confidential cells** common for Belgium/small products.
- **ETS/E-PRTR** best for **installation** activity and emissions; EEA viewers not opened (503).
- **AGEB Anwendungsbilanzen** is **Germany-only** but best open example of **end-use** splits in industry.
- **IEA/MECS** require licences / US geography for end-use benchmarking.
- **Sector association** statistics need direct downloads; most association pages not opened in this session.