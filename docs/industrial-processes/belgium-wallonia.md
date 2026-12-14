# Belgium and Wallonia: industrial energy data and flexibility (research note)

Compiled: 3 December 2026. Sources marked **opened** only if page or file was accessed in this session.

---

## (i) Statistical sources

| Name | What it gives | Granularity | Years | Format | URL | Opened |
|------|---------------|-------------|-------|--------|-----|--------|
| Bilan énergétique wallon (SPW / ICEDD) | Regional energy balance, sector splits | Sector, fuel, sub-branch (industry sheet in global file) | Latest published: **2023** | XLSX, PDF chapters | https://energie.wallonie.be/home/strategies-et-chiffres/bilans/2023.html | **yes** |
| Bilan global Wallonie 2023 (file) | Full Sankey-style balance incl. industry sub-sectors | Branch × fuel (GWh PCI) | 2023 | XLSX | https://energie.wallonie.be/files/strat%C3%A9gies%20et%20politiques/Bilans/2023/bilan%20global%20Wallonie%202023.xlsx | **yes** |
| État env. wallon INDUS 1 | Walloon manufacturing industry energy indicators | 6 NACE-style branches, fuels | 1990–**2023** | Web + charts | https://etat.environnement.wallonie.be/contents/indicatorsheets/INDUS%201.html | **yes** |
| Notice méthodologique INDUS 1 (2026) | Definitions; notes 2023 industry chapter not yet on SPW portal | Metadata | 1990–2023 | PDF | https://etat.environnement.wallonie.be/files/indicateurs/INDUS/INDUS%201/Notice%20m%c3%a9thodologie_Consommation%20d%20%c3%a9nergie%20de%20l%20industrie_%c3%89dition%202026.pdf | **yes** |
| Bilan industrie Wallonie (detailed report) | Branch narratives, tables | Branch × fuel | 2020 data (latest **opened** industry PDF) | PDF | https://etat.environnement.wallonie.be/files/indicateurs/INDUS/INDUS%201/bilan-2020-industrie.pdf | **yes** |
| Vlaamse Energiebalans (VEKA) | Flemish regional balance | Sector × fuel (GWh/PJ) | 1990–2025 (portal text) | Online tables | https://www.vlaanderen.be/veka/energie-en-klimaatbeleid-in-cijfers/vlaamse-energiebalans | **yes** |
| Statistiek Vlaanderen – energiegebruik | Headline sector trends | Industry vs other sectors | Through **2024** | Web | https://www.vlaanderen.be/statistiek-vlaanderen/energie/energiegebruik | **yes** |
| VEKP voortgangsrapport 2026 | Flemish climate/energy KPIs, ESR industry energy | Sector trends | 2005–2024 | PDF | https://themis.vlaanderen.be/files/a92ddb80-b808-11f1-b456-4f9ac1419b79/download | **yes** |
| EMIS “Energie in Vlaanderen” (VITO) | Interactive balance queries | Sector × fuel | Stated **Sept 2005** on page (outdated UI) | Web app | https://emis.vito.be/nl/doel-energiebalans | **yes** |
| Bilan énergétique RBC | Brussels regional balance | Sector × fuel | **2024** (published 2026) | PDF, XLS | https://environnement.brussels/citoyen/documentation-et-outils/etat-des-lieux-de-lenvironnement/consommation-denergie | **yes** |
| Statbel / be.STAT energy by sector | National industry by Eurostat branch × fuel | Branch × fuel | **2025** (provisional) | Web, CSV, PDF | https://bestat.statbel.fgov.be/bestat/crosstable.xhtml?view=cba01953-ce44-4b19-99b2-d61a7e844f5e | **yes** |
| Belgian Energy Data Overview (FPS Economy) | National sector shares, industry fuels | Sector | **2025** provisional | PDF | https://economie.fgov.be/sites/default/files/Files/Publications/files/Belgian-Energy-Data-Overview-Juin-2026.pdf | **yes** |
| PNEC 2025 | National NECP update, FEC trajectories by sector | Belgium total; industry line in tables | 2005–2030 projections | PDF | https://www.plannationalenergieclimat.be/pnec-2025.pdf | **yes** |
| Walloon accords de branche (AdB2) | Voluntary agreements, sector indices | Per federation (14) | Reports to **2022** on portal | PDF/ZIP | https://energie.wallonie.be/home/strategies-et-chiffres/accords-de-branche-2014-2020-2023.html | **yes** |
| AdB2 sector table (2016 snapshot) | Energy and CO₂ improvement indices per federation | Federation | 2016 vs 2020 targets | Web | https://etat.environnement.wallonie.be/contents/indicatorsheets/INDUS%207.html | **yes** |
| AV2030 ADB2 synthesis (successor prep) | Lessons; ~230 firms, Conventions Carbone | Qualitative | 2021 report | PDF | http://www.pirotech.be/wp-content/uploads/2021/09/av2030-rapportanalyse-20210617-final.pdf | **yes** |
| EU ETS Union Registry / EEA viewer | Installation list, verified emissions | Installation, activity | 2005–2025 | CSV | https://www.eea.europa.eu/en/datahub/datahubitem-view/98f04097-26de-4fca-86c4-63834818c0c0/file | **yes** (metadata page) |
| Welipro BE (EU ETS aggregation) | Installations by activity/province, emissions | Site, company | **2025** verified | Web | https://be.welipro.com/emissions-co2/ciment-et-chaux | **yes** |
| Sandbag EU ETS dashboard | Maps and sector views | Installation | Historical | Web | https://sandbag.be/eu-ets-dashboard/ | **not opened** |
| CRBN.credit Belgium ETS list | Ranked installations 2025 | Installation | 2025 | Web | https://crbn.credit/eu-ets/belgium | **not opened** (500 error) |

---

## (ii) Walloon industry energy by branch and fuel (latest available)

**Reference year: 2023.** Two consistent SPW/ICEDD views exist:

### Totals and branches (INDUS 1, includes non-energy uses)

Source: https://etat.environnement.wallonie.be/contents/indicatorsheets/INDUS%201.html (**2023**)

| Branch | GWh final energy |
|--------|------------------|
| **Total industry (B+C manufacturing)** | **38 481** |
| Minéraux non métalliques | 11 942 |
| Chimie | 8 169 |
| Alimentaire | 6 397 |
| Sidérurgie | 9% of total (≈3 463 GWh) |
| Papier + autres branches | Not tabulated on page (residual ≈8 510 GWh from components above) |

Fuels (same source, **2023**):

| Vector | GWh | Share |
|--------|-----|-------|
| Gaz naturel | 14 572 | 38% |
| Électricité | 22% of total | ≈8 466 GWh |
| Autres énergies (ENR, cogénération, déchets valorisés) | 20% of total | ≈7 696 GWh |
| Produits pétroliers + solides | Remainder (solides −92% vs 1990; pétrole −54% over 1990–2023) |

### Branch × fuel detail (bilan global 2023 XLSX, energetic rows)

Source: https://energie.wallonie.be/files/strat%C3%A9gies%20et%20politiques/Bilans/2023/bilan%20global%20Wallonie%202023.xlsx, sheet `2023`, rows labelled “Industrie” (**2023**, GWh PCI, **opened**)

**Industry (all sub-rows) — total 35 656 GWh** (lower than INDUS 1 total; XLSX row is final energetic industry block):

| Branch | Total | Gaz | Électricité | Produits pétroliers | ENR (total column) | Déchets ind. non-REN |
|--------|-------|-----|-------------|---------------------|-------------------|----------------------|
| Sidérurgie | 3 640 | 2 193 | 1 313 | 84 | — | 12 |
| Chimie | 6 925 | 3 789 | 2 488 | 225 | 14 | — |
| Minéraux non métalliques | 10 489 | 3 248 | 1 590 | 718 | 1 450 | 1 116 |
| — dont ciment | 4 985 | 191 | 685 | 412 | 1 326 | 1 106 |
| — dont verre | 2 636 | 2 102 | 488 | 46 | — | — |
| Alimentation | 6 396 | 3 746 | 1 559 | 237 | 808 | — |
| Papier | 3 246 | 531 | 431 | 160 | 2 124 | — |
| Autres industries (agrégat) | 3 393 | 255 | 723 | 636 | 1 778 | — |

**Caveat:** INDUS 1 (**38 481 GWh**) includes non-energy uses and may differ from the XLSX industry aggregate (**35 656 GWh**). The dedicated PDF “Bilan de l’industrie 2023” is cited in the 2026 methodological note but was **not** on the SPW bilan portal when checked (**not opened**).

**Regional context (2023):** Walloon industry = 32% of regional final energy (all sectors); CIB = 159.5 TWh — https://energie.wallonie.be/home/strategies-et-chiffres/bilans/2023.html (**opened**).

### Belgium (national, for upscaling checks)

Statbel final consumption **industry sector**, **2025** (ktoe NCV, **opened** be.STAT): **9 566 ktoe** total; gas **3 682**; electricity **2 983**; oil products **1 453**; renewables **694**.

FPS Economy overview **2025** (**opened**): industry final energy **9.2 Mtep**; mix **38.9% gas, 29.8% electricity, 15.7% oil products**.

---

## (iii) Walloon energy-intensive sites (inventory)

Emissions below are **verified EU ETS 2025** from Welipro unless noted. Capacity not found in sources opened → omitted.

| Sector | Site (municipality) | Company | Product / activity | Scale | Verified |
|--------|---------------------|---------|-------------------|-------|----------|
| Cement | Gaurain (Tournai) | CCB | Clinker | 1.04 Mt CO₂/a | **yes** (welipro) |
| Cement | Obourg (Mons) | Holcim | Clinker | 0.62 Mt CO₂/a | **yes** |
| Cement | Antoing | Heidelberg Materials | Clinker | 0.56 Mt CO₂/a | **yes** |
| Cement | Lixhe (Visé) | Heidelberg Materials | Clinker | 0.83 Mt CO₂/a | **yes** |
| Lime | Hermalle (St-Georges-sur-Meuse) | Dumont-Wautier | Lime | 0.42 Mt CO₂/a | **yes** |
| Lime | Aisemont | Carmeuse | Lime | 0.33 Mt CO₂/a | **yes** |
| Lime | Moha (Wanze) | Carmeuse | Lime | 0.18 Mt CO₂/a | **yes** |
| Lime | On (Marche-en-Famenne) | Lhoist | Lime | 0.23 Mt CO₂/a | **yes** |
| Glass (flat) | Moustier | AGC Flat Glass | Float glass | 0.25 Mt CO₂/a (Belgium list) | **not opened** (CRBN only in search) |
| Glass (hollow) | Momignies | Gerresheimer | Glass | 0.023 Mt CO₂/a | **yes** (Hainaut page) |
| Glass (container) | Ghlin (Mons) | Saverglass | Glass | 0.029 Mt CO₂/a | **yes** |
| Steel / metals | Kessales (Seraing), Ramet, Eurogal (Flémalle) | ArcelorMittal Belgium | Rolling / coating (no BF) | 0.03–0.03 Mt CO₂ each | **yes** (Liège province) |
| Steel speciality | Châtelet | Aperam | Stainless | 0.16 Mt CO₂/a | **yes** (Hainaut) |
| Steel | La Louvière | NLMK | Wire rod | 0.12 Mt CO₂/a | **yes** |
| Steel | Charleroi | Industeel | Electric steel | 0.087 Mt CO₂/a | **yes** |
| Chemicals / fertilisers | Saint-Ghislain (Tertre) | Yara | Nitric acid / fertilisers | 0.43 Mt CO₂/a | **yes** |
| Chemicals | Engis | Prayon | Phosphates | 0.050 Mt CO₂/a | **yes** (Liège search) |
| Chemicals | Jemeppe | INOVYN | Chlor-alkali chain | 0.41 Mt CO₂/a (Belgium list) | **not opened** |
| Chemicals | Feluy / Seneffe | Ineos, TotalEnergies petrochemicals | Base chemicals | 0.086–0.11 Mt CO₂/a | **yes** (Hainaut) |
| Pulp & paper | Verviers | Essity | Tissue/paper | 0.025 Mt CO₂/a | **yes** (Liège list in search) |
| Sugar | Antoing | Isera & Scaldis | Sugar refinery | 0.055 Mt CO₂/a | **yes** |
| Potato processing | Comines-Warneton | Clarebout (CL Warneton) | Frozen fries/chips | 0.078 Mt CO₂/a | **yes** |
| Potato / agri-food | Pecq | Cosucra (Warcoing) | Pea starch / ingredients | 0.041 Mt CO₂/a | **yes** |
| Dairy | Lontzen | Molkerie Walhorn | Dairy | 0.012 Mt CO₂/a | **yes** (Liège search) |
| Wood panels / insulation | Visé | Knauf Insulation | Mineral wool | 0.045 Mt CO₂/a | **yes** (Liège search) |
| Pharma / glass | Momignies | Gerresheimer | Pharmaceutical glass | (see glass) | **yes** |

**Belgium ETS (all regions):** 270 installations reported **36.1 Mt** verified CO₂ in 2025 (EEA hub metadata, **opened**). Wallonia hosts all clinker kilns and most lime (Welipro ciment/chaux, **opened**).

---

## (iv) Studies: industrial electrification and flexibility assumptions

| Study | Year | Geographic scope | Quantitative assumptions (industry / flexibility) | URL | Opened |
|-------|------|------------------|--------------------------------------------------|-----|--------|
| Elia AdeqFlex **2025** (2036 horizon) | 2024–25 pub. | Belgium | New industrial electrification **~1.7 GW** gross (vs **3.3 GW** in AdeqFlex’23); **45%** flexibility on new loads (vs **70%**); process flex: ovens **80%**, e-boilers **75%**, heat pumps **40%**, EAF **75%**, CCS **0%** | Scenario PDF: https://www.elia.be/-/media/project/elia/elia-site/public-consultations/2024/20241104_public-consultation-on-the-methodology-the-basis-data-and-scenarios/adeqflex25_accompanying_scenario_document.pdf | **yes** |
| Elia AdeqFlex **2024** (2034) | 2024 | Belgium | **~75%** of new industrial/data-centre/electrolyser load curtailable in CENTRAL scenario; **~2 700 MW** theoretical new load vs **~800 MW** net at scarcity in **2030** | Issuu excerpt / study | **yes** (excerpt) |
| Elia *Powering Industry towards Net Zero* | 2022 | Belgium (+ DE) | Industrial electricity **+50%** by 2030 (Belgium); qualitative flexibility in business cases | Press PDF: https://www.50hertz.com/Portals/1/Dokumente/Medien/Pressemitteilungen/2022/20221118_NetZero-Viewpoint_EliaGroup_EN.pdf | **yes** |
| IE-Net energiedebat compilation | 2022 | Belgium | Table: **+18 TWh** extra industry electricity by 2030 (Elia column); sector breakdown (steel, cement, chemicals, food, etc.) | https://www.ie-net.be/sites/default/files/bestanden/Energiedebat%202022_Presentaties.pdf | **not opened** |
| EnergyVille **PATHS 2050** Main 2025 | 2025 | Belgium | Industry final energy ~**124 TWh** today; electricity **+20–30 TWh** by 2050 (**+50–80%**); **+6 TWh** industry electricity by 2030 in main scenarios; industrial heat pumps **~1.2 GWth** (~0.6 GWₑ) by 2050; steel **+4–7 TWh** electricity 2025–2050 | https://perspective2050.energyville.be/results/main-edition-2025/industry-sector | **yes** |
| PATHS2050 SHIFT (Climact/Vlaio follow-up) | 2024 | Belgium (steel focus in excerpt) | **26 TWh** industry electricity in 2050; **60%** of steel energy as electricity | https://energyville.be/sites/energyville/files/upload/Final-report-PATHS2050-SHIFT-2024.pdf | **yes** |
| Climact FPS scenarios | 2021 | Belgium | Total electricity **121 TWh** by 2050 in CORE-95 (national, incl. H₂/e-fuels); industry electrification shares by subsector in 2050 | https://pathwaysexplorer.climact.com/assets/pdf/studies/BE_FPS_Report_052021.pdf | **yes** |
| Climact Flemish industry roadmap (Vlaio) | 2020 | Flanders | Electricity **+60% to +190%** vs today under pathways (quote on Climact site) | https://climact.com/en/a-climate-roadmap-for-the-flemish-industry/ | **not opened** |
| VITO GALILEO D1.1 | 2024+ | Belgium | Technical industrial flexibility archetypes (steel BF-BOF vs EAF); no national TWh in excerpt | https://galileo.vito.be/sites/galileo/files/downloads/Deliverable%201.1%20-%20Technical%20Flexibility%20Potential%20and%20Belgium%20Energy%20System%20Impact.pdf | **yes** |
| Febeliec | 2026 | Belgium | No new TWh; cites CRM DSM shares (**3–5%** of auction volumes); references Elia AdeqFlex’25 | https://www.febeliec.be/data/1780064768Febeliec_response_FOD_CRM_consultation_20260529.pdf | **yes** |
| PACE 2030 (Wallonia) | 2023 | Wallonia | Qualitative: industry transition, **Conventions Carbone** successor to accords de branche; no industrial TWh table in sections opened | https://awac.be/wp-content/uploads/2023/03/PACE-2030_adopte-GW-21-mars-2023.pdf | **not opened** |
| PNEC 2025 | 2025 | Belgium | Industry FEC not declining to 2030 in WAM narrative; sector table includes industry line in GWh (federal compilation) | https://www.plannationalenergieclimat.be/pnec-2025.pdf | **yes** |
| Fluxys / industry molecules | — | Belgium | Infrastructure for H₂/CCS; no industrial electricity flex % in docs opened | https://www.fluxys.com/en/natural-gas-and-biomethane/empowering-you/operational-information | **not opened** |

---

## (v) Measured / disaggregated consumption data

| Provider | What exists | Resolution | Years | ID / access | URL | Opened |
|----------|-------------|------------|-------|-------------|-----|--------|
| **Elia Open Data** | System load, generation, balancing — **no public dataset by industrial sector or by Elia-connected site** in catalog | 15 min / 1 h for system series | Varies | Portal: https://opendata.elia.be/explore/ | **yes** (portal landing; no industry series found) |
| **Elia Metering API** | Net offtake per **contracted grid user** access point | **Quarter-hourly**, also daily/monthly | Per user history | Contractual API (not public) | Described: https://www.elia.be/-/media/project/elia/elia-site/users-group/ug/wg-belgian-grid/2025/20250613/wg_belgian_grid_13062025_bundeld.pdf | **yes** |
| **CREG study F2904** | Aggregate **121** Elia-connected industrial customers; **16.3 TWh** net offtake **2023**; 15-min measurements aggregated | 15 min (internal) | 2015–2023 | Publication **F2904**, 5 Dec 2024 | https://www.creg.be/sites/default/files/assets/Publications/Studies/F2904NL.pdf | **yes** |
| **Fluvis / DSO data** | Industrial consumption mostly at **distribution** level (Fluvius, ORES, RESA, etc.) — not compiled here | — | — | — | — | **not opened** |
| **Fluxys gas EDP** | **Site-level** hourly metering for transmission end-users (logged-in); public aggregate industrial offtake **not identified** | Hourly (contractual) | Per site | **gasdata.fluxys.com**; API via MyFluxys technical contact | https://www.fluxys.com/en/natural-gas-and-biomethane/products-services/ztp-trans-data-services-end-users | **yes** |
| **Fluxys API example** | Hourly flow at node | Hourly | User-defined | `apigateway.portalextranet.flbe.fluxys.com/.../flowmeasurement/node/new/hourly/get` | Technical PDF: https://www.fluxys.com/-/media/project/fluxys/public/corporate/fluxyscom/documents/fluxys-belgium/commercial/operational-information/technical-requirements.pdf | **yes** |

---

## (vi) Gaps and caveats

1. **Walloon industry 2023 PDF** (ICEDD chapter) referenced but **not downloaded**; branch/fuel detail relies on INDUS 1 + global XLSX.
2. **INDUS vs XLSX totals differ** (38 481 vs 35 656 GWh, about 2.8 TWh); likely non-energy and methodological boundaries — align with industry bilan chapter when published.
3. **Post-2020 AIE/Eurostat autoproducer heat rule** breaks time series for chemistry, food, paper (noted on INDUS 1).
4. **AdB / Conventions Carbone:** latest **public federation energy indices** on environment portal are **2016**; annual reports to **2022** on SPW portal — **2023–2025 sector energy not opened** in this session.
5. **No open Walloon hourly industrial electricity**; CREG gives **national** Elia-connected aggregates only.
6. **No open national/ regional industrial gas time series** from Fluxys without contract; only per-site customer data.
7. **Statbel 2025** and FPS overview are **provisional**; regional balances lag (Wallonia **2023**, Brussels **2024**, Flanders portal claims through **2025** tables).
8. **Flexibility percentages** in AdeqFlex are **assumptions for adequacy**, not measured industrial DSM potential (contrast VITO GALILEO technical archetypes).
9. **Site capacities** (t clinker/a, MW) largely **missing** in sources opened; EU ETS emissions used as scale proxy.
10. **Climact / PACE / Antwerp@C** quantitative Walloon splits **not opened**; national model results must be soft-linked with care.

---

*End of note.*