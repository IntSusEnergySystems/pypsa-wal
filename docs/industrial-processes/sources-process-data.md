# Process-level data sources and existing models (research note)

Prepared: 3 December 2026. Scope: process-level technical data, bottom-up models, decarbonisation options (not statistics/flexibility). Items marked **opened: no** were not verified in this session.

---

## (i) Data sources

| name | content | processes covered | format | licence | URL | opened |
|------|---------|-------------------|--------|---------|-----|--------|
| AIDRES (DG ENER / JRC EIGL) | Per-tonne energy, direct emissions, captured CO₂, investment/OPEX; 2018–2050 scenarios; eight alternative routes per product; NUTS3 scaling | Steel, chemicals, cement, glass, fertiliser, refineries (EU mix routes) | XLSX, SQL, reports (PDF) | EU / JRC open data (check `copyright.txt` on FTP) | https://energy.ec.europa.eu/publications/database-advancing-industrial-decarbonisation-assessing-future-use-renewable-energies-industrial_en ; https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/EIGL-Data/AIDRES/ | yes |
| MIDDEN v0.4 (PBL / TNO) | Plant-level energy and material flows, emissions, decarbonisation options (structured GPD/PCD/TC/CD) | Dutch manufacturing (expanded 2024: waste incineration, Botlek cluster) | ODS, PDF, JSON (GitHub) | CC BY 4.0 | https://www.pbl.nl/en/middenweb/the-database | yes |
| EU BREFs (JRC EIPPCB) | Applied techniques, energy/emission levels, BAT, emerging techniques; sector PDFs | CLM (cement/lime), IS (steel), GLS (glass), LVOC, PP, REF, FDM, FMP, NFM, POL, LVIC, CER, etc. | PDF (BAT conclusions) | Re-use allowed with attribution (Commission Decision 2011/833/EU) | https://eippcb.jrc.ec.europa.eu/reference | yes (index) |
| DOE Manufacturing Energy Bandwidth Studies | CT / SOA / PM / TM energy bands per sub-process; savings opportunity | Aluminium, cement, chemicals, food, glass, iron & steel, paper, refining, plastics, etc. (US) | PDF | US government public domain | https://www.energy.gov/cmei/ito/manufacturing-energy-bandwidth-studies | yes (landing; sector PDFs sampled) |
| DOE Manufacturing Energy & Carbon Footprints (2018 MECS) | Energy and GHG sankey by end use (boilers, process heat, HVAC) | 15 manufacturing sectors (~95% US primary energy) | PDF | Public domain | https://www.energy.gov/cmei/ito/manufacturing-energy-and-carbon-footprints-2018-mecs | yes |
| EIA MECS 2022 | Establishment-level fuel/electricity/heat by NAICS (newer than DOE footprints) | 21 three-digit / 50 detailed NAICS | Tables, PDF, microdata (restricted) | Public (US) | https://www.eia.gov/consumption/manufacturing/ | yes (landing + brochure) |
| DEA Technology Data – Industrial Process Heat v0005 | CAPEX/OPEX, efficiencies, temps, projections; boilers, HP, e-boilers, MVR, direct firing | Cross-cutting + sector notes (cement kiln, glass melt, etc.) | PDF datasheets | CC BY 4.0 | https://ens.dk/en/analyses-and-statistics/technology-data-industrial-process-heat | yes |
| DEA Technology Data – CCUS v0003 | Capture (amine, oxy, DAC), transport, storage; cement reference plants | Heat/power and cement plants | PDF | CC BY 4.0 | https://ens.dk/en/analyses-and-statistics/technology-data-carbon-capture-transport-and-storage | yes |
| IEA Clean Energy Technology Guide | TRL by year, descriptions, category tree; industrial heating technologies | Industry → heating (LT/MT/HT electrical, fuel-based, HP) | CSV + web tool | IEA terms (free dataset) | https://www.iea.org/data-and-statistics/data-tools/etp-clean-energy-technology-guide | yes (CSV) |
| IEA HPT Annex 58 / Project 68 HT heat pumps | Supplier landscape, working fluids, demo projects >100 °C | Cross-sector industrial HP | PDF report | IEA TCP (report) | via IEA HPT (2025 review document) | yes |
| JRC-IDEES-2023 | MS-level energy balances decomposed to processes/end uses; vintages | Industry: steel, cement, glass, chemicals, paper, food, etc. | Excel (CC BY 4.0) | CC BY 4.0 | https://data.jrc.ec.europa.eu/collection/id-0110 | yes (meta + tech report) |
| FORECAST Industry (Fraunhofer ISI) | ~80 processes; techno-economic parameters; scenarios (not public code) | EU industry subsectors | Proprietary model | Non-free | https://www.forecast-model.eu/forecast-en/index.php | yes (JRC inventory + DE doc) |
| FORECAST-Sites | Open site-level tech diffusion; partial plant DB (steel, HVC, ammonia, methanol) | Steel, chemicals (partial) | Python (AGPLv3+) | AGPLv3+ | https://github.com/fraunhofer-isi/forecast-sites | yes |
| Agora Industry | Policy roadmaps; global steel pipeline (capacity, technology, hydrogen) | Steel (primary); trackers | PDF, web tool | Agora terms | https://www.agora-industry.org/ ; tracker | yes |
| Material Economics – Industrial Transformation 2050 | Routes, costs, electricity/hydrogen needs, CCS vs circularity | Steel, cement, ammonia, plastics (EU) | PDF | Report (check publisher) | https://materialeconomics.com/ (IT2050 report) | yes |
| ETSAP / IRENA Technology Briefs (E-TechDS) | 5–10 pp + parameter table per technology cluster | Cement, solar process heat, many supply/demand techs | PDF | ETSAP open briefs | https://iea-etsap.org/open-source-models-and-data/ | yes (landing; selected PDFs) |
| UK Industrial Decarbonisation Strategy (BEIS) | Ambition, low-regret tech list, cluster CCUS, hydrogen, electrification | UK EII sectors | PDF | OGL | https://www.gov.uk/government/publications/industrial-decarbonisation-strategy | yes |
| UK CCC / Element Energy N-ZIP | Site-level deep decarb costs and pathways (supports CCC carbon budgets) | UK industry clusters | Report + model (not fully open) | CCC | https://www.theccc.org.uk/publication/deep-decarbonisation-pathways-for-uk-industry-element-energy/ | no |
| Fraunhofer / Rehfeldt et al. 2018 dataset | EU industrial heat by temperature band and process name | EU28+3, process names (BF, clinker, ethylene, …) | Journal + conference PDF | Paper | https://doi.org/10.1007/s12053-017-9571-y | yes (metadata + ECEEE paper) |
| Madeddu et al. 2020 | Electrification potential by process type and stage (St1–3) | 11 EU industry sectors | Paper + SI | Paper | https://doi.org/10.1088/1748-9326/abbd02 | yes |
| Marina et al. 2021 | HP market potential (GW, units, PJ/a) by sector to 150/200 °C | Food, paper, chemical, refinery (detailed processes) | Paper | Paper | https://doi.org/10.1016/j.rser.2020.110545 | yes |
| Kosmadakis 2019 | Waste-heat upgradable by IHTP; branch/country totals | EU branches (≤150 °C focus) | Paper | Paper | https://doi.org/10.1016/j.applthermaleng.2019.04.082 | yes (abstract/INIS) |
| ecoinvent v3.11 / v3.12 | Unit processes for materials/production; mostly LCA GHG | Many industrial unit processes in background datasets | ecoSpold / licensed DB | **Licensed**; no bulk redistribution; max ~5 data points for transparency | https://ecoinvent.org ; https://support.ecoinvent.org/ecoinvent-version-3.11 | yes (EULA + version page) |
| ProBas (UBA Germany) | >20k process datasets (energy, materials, transport) | Broad; incl. industrial intermediates | XML, PDF, XLS | Free use with attribution, no distortion | https://www.probas.umweltbundesamt.de/ | yes (landing + terms PDF) |
| US LCI (NREL) | Unit processes for US context | Manufacturing, energy | XML (openLCA) | Public | https://www.lci-library.gov/ | no |
| EU Environmental Footprint (EF) database | PEF-ready unit processes | Many product/process categories | ILCD / zip | EF licence (check per dataset) | https://environmentalfootprint.jrc.ec.europa.eu/ | no |
| Agribalyse | Agricultural + food processing LCI (FR) | Food industry chains | CSV, web | Etalab ODbL (v3.1+) | https://agribalyse.ademe.fr/ | no |
| ELCD (ILCD) | European reference LCI (legacy) | Various | ILCD | Per dataset | https://eplca.jrc.ec.europa.eu/ELCD3/ | no |
| Sphera (GaBi) | Commercial LCI/LCA | Global industry | Software DB | Commercial | https://gabi.sphera.com/ | no |
| Carbon Minds | Chemicals-focused LCI (cm.chemicals) | Petrochemicals, bulk chemicals | Licensed API/DB | Commercial | https://www.carbon-minds.com/ | no |
| EXIOBASE 3.9+ | MRIO with energy/emissions extensions; sector aggregates | 163 industries incl. manufacturing | Zenodo MAT | CC BY-NC-SA (custom); no coefficient redistribution | https://zenodo.org/records/14869924 | yes (licence text) |
| DECHEMA process BREF / studies | German process engineering data (VCI cooperation) | Chemical industry | Reports | Mixed | https://www.dechema.de/ | no |
| PRIMES industry (E3M-Lab) | EU TIMES family; industry module in ETSAP models | Subsector aggregates | Model (licensed) | ETSAP member / licence | https://iea-etsap.org/ | no |
| JRC POTEnCIA / JRC-EU-TIMES | Policy scenarios; IDEES-driven industry representation | EU MS, subsector | Model + scenarios | Mixed (IDEES open; model not) | JRC POTEnCIA pages | no |

**ecoinvent (detail, opened):** v3.12 released November 2025 (page also lists 3.11, Nov 2024). Contains industrial unit processes (e.g. metals, cement, chemicals) as part of >26k datasets. EULA: licensed not sold; redistribution of Licensed Data barred; aggregated Calculated Data may be shared statically with attribution; automated redistribution forbidden. **Implication for an open archetype library:** do not republish ecoinvent factors; use for internal calibration and cite source in publications.

---

## (ii) Existing bottom-up models

| model | open? | process granularity | flexibility per process? | main gaps vs archetype library |
|-------|-------|---------------------|--------------------------|--------------------------------|
| AIDRES | Data yes; OSMOSE routes not all public | Route-level per tonne (6 sectors); not unit-operation graphs | No | No hourly operation; limited temperature disaggregation; no open archetype equations |
| MIDDEN | Yes (CC BY) | Plant–technology–commodity; options per installation | No | NL-only; aggregated sites; not linked to EU energy system models |
| JRC-IDEES | Yes | Process/end-use rows per MS; intensities per product unit | No | Historical/stock accounting; not forward-looking decarb routes; limited mass balance |
| FORECAST Industry | No | ~80 processes; technologies (HP, H₂ DRI, …) | No explicit operability | Not open; no public archetype dataset export |
| FORECAST-Sites | Yes (code) | Site investment choice (steel, ammonia, methanol, HVC) | No | Narrow commodity set; no cement/glass/food archetypes |
| JRC-EU-TIMES / POTEnCIA | Partial (IDEES only) | TIMES processes (aggregate) | Some timeslices; not plant operational flexibility | Not unit-operation level; licence barrier |
| PRIMES | No | EU policy model industry branches | Limited | Closed; coarse processes |
| PyPSA-Eur industry | Yes (code) | Subsector intensities; optional endogenous steel/cement/ammonia/methanol; industry heat bands if enabled | **No** (annual energy; flat or branch hourly elec only) | Fixed route shares (steel); not full archetype catalogue; heat bands ≠ full MEB per process |
| IndustryPLAN / sEEnergies | Yes (Excel, CC BY) | 7 subsectors, 23 products; BAT measure catalogue | **No** (annual) | Measures as % potential, not mass balances; 2015-era catalogue |
| EnergyPLAN industry link | Yes | Receives IndustryPLAN annual demands | Hourly system only at boundary | No internal process detail |
| DemandRegio | Partial | Spatial disaggregation of demands | Unknown | Not opened here; likely no process MEB |
| Madeddu 2020 | Paper/SI | Process *types* (drying, steam, …) by sector | No | Qualitative TRL staging; no costs/investment |
| Rehfeldt 2018 | Paper | Named processes → temperature bands | No | 2012 calibration; no decarb option costs |
| Marina 2021 / Kosmadakis 2019 | Papers | Selected processes / sectors for HP | No | HP opportunity only; not full route competition |
| Neuwirth et al. / PyPSA PR 1719 | Plant DB partial open | Geolocated existing plants | No | Capacity geography, not physics |

**What is largely not done (for this programme):**

- No **open**, EU-wide library of **steady-state archetype MEBs** with explicit unit operations, temperature-level heat services, and decarb variants in one machine-readable schema.
- No model couples those archetypes to **PyPSA-Eur** with **endogenous route choice** *and* **hourly/process flexibility** (batch furnaces, digesters, CHP).
- **AIDRES** and **MIDDEN** are closest on routes/options but are either macro-per-tonne (AIDRES) or country-specific (MIDDEN).
- LCI databases (ecoinvent, Carbon Minds) give **environmental** unit processes, not **energetic archetypes** for TIMES/PyPSA with investment trajectories.

---

## (iii) Decarbonisation option sources

**Structured catalogues (TRL / cost / year):**

| source | what it structures | opened |
|--------|-------------------|--------|
| IEA Clean Energy Technology Guide | TRL 2020–2025, tech descriptions (HP, induction, arc/plasma, rotary compression heater, fuel switching) | yes |
| DEA industrial process heat + CCUS catalogues | CAPEX, OPEX, performance, learning rates, retrofit vs grassroot | yes |
| MIDDEN TC tables | Technology characteristics + decarbonisation options per plant | yes |
| AIDRES routes | Eight scenarios with costs and emissions per route | yes |
| IEA HPT Annex 58/68 | HT heat pump suppliers, temps, demo scale | yes |
| BREF “emerging techniques” sections | Qualitative emerging tech per sector | partial (index only) |
| Material Economics IT2050 | Route menus, cost uplift %, electricity/TWh by pathway | yes |

**Six example processes — concrete documents and numbers available:**

| process | source document(s) | kind of numbers (from opened pages) |
|---------|-------------------|--------------------------------------|
| Steam cracking | Material Economics IT2050; IEA CTG (HT electrical); ETSAP LVOC brief (not opened) | ~1100–1600 °C core heat; CCS >90% capture potential stated; electrified cracker in option list; large dedicated electricity if electrified |
| Cement clinker | IETSAP/IETSAP cement brief (Yumpu excerpt); DEA process-heat cat. | ~3.3 GJ/t clinker thermal (efficient kiln); ~1450 °C reaction; grinding ~90–150 kWh/t cement; MVR/hot disc/biomass rotary options in DEA text |
| Container glass | DEA industrial process heat (glass melting); EU GLS BREF (not opened) | Direct flame radiation for melt; fuels ~43% direct firing in Danish industry table; electric melting listed among electric heating options |
| Milk powder | EU FDM BREF (not opened); IEA CTG low/medium heat | FDM BREF covers dairy drying/spray drying BAT; use MIDDEN/IDEES for intensities if plant-level needed |
| Paper drying | Marina et al. 2021; DOE paper bandwidth (not opened) | EU28 paper: up to 7.9 GW HP capacity to 200 °C; 245 PJ/a process heat coverage potential; drying typically <200 °C |
| EAF / DRI steel | Agora climate-neutral steel 2024; AIDRES; PyPSA-Eur config docs | H₂-DRI pipeline ~89 Mt announced; ~51 kg H₂/t steel cited in PyPSA (Vogl); route shares exogenous in PyPSA; BF-BOF vs H₂/gas DRI+EAF energy per t in AIDRES tables |

---

## (iv) Open-source tools for archetype MEBs

| tool | one-line suitability |
|------|---------------------|
| **TESPy** (oemof) | Strong fit for steady-state thermal networks (steam, HP, HX); component-graph matches unit-operation thinking; CoolProp fluids; AGPL ecosystem. |
| **IDAES PSE** | Flowsheet optimization (chemicals, power); detailed unit models; heavier than needed for simple MEB but good for validation of chemical routes. |
| **DWSIM** | GUI flowsheeting (CAPE-OPEN); useful prototyping; less attractive for scripted libraries. **opened: no** |
| **OpenModelica** (e.g. ClaRa, ThermoPower) | DAE/transient capable; power/process libraries exist; steeper learning curve for plant-wide MEB. **opened: no** |
| **Cantera** | Reaction kinetics and flame chemistry; niche for calcination/combustion detail, not full plant MEB. **opened: no** |
| **CoolProp / REFPROP wrappers** | Property backend for TESPy/own equations; not a modeller alone. |

---

## (v) Gaps and caveats

1. **Licence patchwork:** Open redistribution favours JRC (IDEES, AIDRES FTP), MIDDEN, DEA catalogues, DOE/US government PDFs, ProBas. **ecoinvent, Sphera, Carbon Minds** cannot seed a redistributable open library of numeric factors.
2. **US vs EU:** Bandwidth and MECS are US-centric; EU BREFs give techniques and qualitative energy levels but inconsistently give per-tonne SEC in machine-readable form.
3. **Temperature levels:** Rehfeldt/Kosmadakis/Marina provide bands; only DEA + some BREFs link options to explicit °C and costs.
4. **Investment costs:** AIDRES, DEA, Material Economics give route-level costs; IDEES and IndustryPLAN do not replace equipment-level CAPEX for new archetypes.
5. **Temporal resolution:** Almost all sources are **annual**. PyPSA-Eur adds branch hourly electricity profiles only; **operational flexibility** remains a research gap.
6. **Version drift:** ecoinvent 3.12 (2025), IDEES-2023, MIDDEN 0.4 (2024), AIDRES (2023 data drop), DEA cat. v0005/v0003 (2024). Re-verify before publication.
7. **Duplicate work to avoid:** Rebuilding AIDRES per-tonne tables or MIDDEN plant facts; re-deriving IDEES calibration; copying IndustryPLAN measure lists without unit-level MEB extension.
8. **Primary direction:** Compose archetypes from **BREF + DEA + bandwidth/EIPPCB** SEC points, calibrate to **IDEES/AIDRES**, validate selectively with **ecoinvent** (internal) or **ProBas**, publish only licence-clean derived SEC/MEB values with provenance.

---

## References opened in this session (short)

- AIDRES: EC publication + JRC FTP index; DOI paper 10.52202/069564-0237  
- MIDDEN v0.4: PBL database page  
- ecoinvent EULA + version 3.11/3.12 notice  
- DEA process heat & CCUS PDFs (April 2024 amendments)  
- IEA Clean Energy Technology Guide CSV  
- JRC-IDEES and EIPPCB BREF index  
- PyPSA-Eur release notes / industry design (v2026.11)  
- FORECAST documentation, FORECAST-Sites GitHub  
- Agora steel 2024 PDF; Material Economics IT2050 PDF  
- Madeddu, Rehfeldt, Marina, Kosmadakis papers/metadata  
- UK Industrial Decarbonisation Strategy PDF  
- TESPy documentation; IDAES licence page  
- EXIOBASE Zenodo licence excerpt  