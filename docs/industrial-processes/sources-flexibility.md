# Industrial electricity demand flexibility — literature note

Compiled 3 December 2026. Focus: shiftable industrial load, storage-equivalent representations, indicators, load-profile data. URLs or DOIs on every row; `opened` flag from pages accessed in this research session.

---

## 1. Per-process flexibility parameters

| Process | Flexibility mechanism | Typical parameters (units) | Source | opened |
| --- | --- | --- | --- | --- |
| **Cement raw mill** | Batch / silo buffering; load shift (no shed) | Δt=4 h; flex. share φ=0.65; αdec=0; αinc=0.95; ηsocio=0.61; inv. 1500 €/MW; var. 200 €/MWh | Heitkoetter et al. 2021, Table 3 ([doi:10.1016/j.adapen.2020.100001](https://doi.org/10.1016/j.adapen.2020.100001)) | full text |
| **Mechanical wood pulping** | Storage / batch | Δt=2 h; φ=0.83; αinc=0.95; ηsocio=0.7; var. 250 €/MWh | same Table 3 | full text |
| **Paper production** | Stock / machine scheduling | Δt=3 h; φ=0.86; αinc=0.95; ηsocio=0.15; var. 200 €/MWh | same Table 3 | full text |
| **Recycled paper pulping** | Buffer storage | Δt=3 h; φ=0.85; ηsocio=0.7; var. 100 €/MWh | same Table 3 | full text |
| **Air separation (ASU)** | Product tanks; partial modulate | Δt=4 h; φ=0.86; αdec=0.4; αinc=0.95; ηsocio=0.3; var. 150 €/MWh; no full shutdown | same Table 3; [10.1016/j.adapen.2020.100001](https://doi.org/10.1016/j.adapen.2020.100001) | full text |
| **Industrial process heat (generic)** | Thermal buffers / hybrid steam | Δt≈3 h; φ≈0.8; αdec≈0.2; αinc≈0.95; inv. 3500 €/MW; var. 100 €/MWh | Heitkoetter 2021 Table 3 (from Gils industrial process heat) | full text |
| **Primary aluminium electrolysis** | “Virtual battery”: amperage + shell heat exchangers | ±25% power; up to 48 h; line: ±23 MW (120 pots); ≥90 min zero power; ~1 GWh energy buffer | NRW Energy4Climate / TRIMET ([energy4climate.nrw](https://www.energy4climate.nrw/praxisbeispiele/flexible-aluminiumelektrolyse-by-trimet)); Depree TMS2016 ([PDF](https://enpot.com/assets/technical-resources/Depree-TMS2016-The-Virtual-Battery.pdf)) | full text |
| **Chlor-alkali electrolysis** | Cl₂ storage + downstream chain | Example plant: Pnom 2.34 MW; +13% / min 42%; storage horizon 3 h; ramp 142%/h | Woll et al. RWTH ([PDF](https://publications.rwth-aachen.de/record/852879/files/852879.pdf)) | full text |
| **Chlor-alkali (optimisation)** | Tank storage; spot + reserves | ~50% load cut at peak vs flat baseline (illustrative); 5–15% cost savings in realistic ops | Arundo / INEOS whitepaper ([PDF](https://arundo.com/assets/insights/minimize-energy-costs-with-the-energy-optimizer.pdf)) | full text |
| **Copper electrolysis** | Tank residence time | Pnom 14.97 MW; +10.5%; min 0%; unlimited storage (model) | Woll et al. RWTH Table | full text |
| **Steel EAF (batch)** | Campaign / batch time-shift | Elia: 75% of new EAF load “flexible”; slow up/down only (hours notice) | Elia AdeqFlex scenario doc ([PDF](https://www.elia.be/-/media/project/elia/elia-site/public-consultations/2024/20241104_public-consultation-on-the-methodology-the-basis-data-and-scenarios/adeqflex25_accompanying_scenario_document.pdf)) Table 8-1 | full text |
| **Electric boiler / hybrid steam** | Bivalent gas backup modulation | 75% flexible share; ramping + fast/slow markets when hybrid | Elia Table 8-1; short-term flex PDF ([PDF](https://www.elia.be/-/media/project/elia/elia-site/public-consultations/2024/20241104_public-consultation-on-the-methodology-the-basis-data-and-scenarios/adeqflex25_assumptions_for_the_assessment_on_short_term_flexibility.pdf)) | full text |
| **Electric industrial ovens** | Hybrid / load shed | 80% flexible share (new electrified load) | Elia Table 8-1 | full text |
| **Cold storage (industrial)** | Thermal inertia | DR shift classes 1–6 h; ηDR 98–95.5%; sred 70%, sinc 90% | Gils 2016 REMix Tables 6–7 ([PDF](https://elib.dlr.de/99320/1/Gils_EconomicDRPotential_rev1.pdf)) | full text |
| **Industrial process shed (Al, Cl, steel)** | Curtailable electrolysis / furnace | Load shedding class tshift=8760 h; Germany ProcessShed-Ind ~1.6 GW west region capacity | Gils 2016 Table 7–8 | full text |
| **Process shift (pulp, paper, cement, ASU)** | Shift without annual energy change | tshift 2–48 h classes; national ProcessShift-Ind ~1.8 GW (west) | Gils 2016 Table 7–8 | full text |
| **Electrolyser (H₂)** | Curtail + annual energy constraint | Min load 10% (DSM) vs 30% + 5%/h ramp (no DSM); constant baseline profile | REMIND–PyPSA-Eur Table 2 ([doi:10.1088/2516-1083/ae3ffe](https://iopscience.iop.org/article/10.1088/2516-1083/ae3ffe)) | full text |
| **Electrolyser (EU market study)** | Price-curtailable load | Bid price 86.2 €/MWh; annual H₂ target must be met | smartEn/DNV 2022 Appendix A.1.2.9 ([PDF](https://smarten.eu/wp-content/uploads/2022/10/SmartEN-DSF-benefits-2030-Report%5FDIGITAL-1.pdf)) | full text |
| **Ruths steam accumulator** | Steam pressure vessel | 100–250 °C typ.; 1–3 h duration; full system 100–300 €/kWh; vessel-only model 39–50 €/kWh at 250 °C | Agora Industry 2025 ([PDF](https://www.agora-industry.org/fileadmin/Projekte/2026/2025-05_EU_Electrothermal_Storage/A-IND_436_Unlocking_industrial_flexibility_with_thermal_storage_WEB.pdf)); SINTEF HighEFF Table 3-4 ([PDF](https://www.sintef.no/globalassets/project/higheff/deliverables-2019/d3.3_2019.01-thermal-storage-for-improved-utilization-of-renewable-energy-in-steam-production.pdf)) | full text |
| **Molten-salt / solid HT storage** | Sensible heat | 60–150 €/kWh (salt); 60–200 €/kWh (solid); RTE 92–97% (<600 °C); losses 1–3%/d | Agora Industry Table 2 | full text |
| **Steam accumulator (commercial range)** | Process steam 2–20 bar | 200–400 €/kWh for 100 kWh–1 MWh; large molten salt ~30–60 €/kWh | IEA-ES Annex 19 final report ([PDF](https://www.iea-es.org/wp-content/uploads/public/Annex-19-Final-Report-07-2010.pdf)) | full text |
| **Germany industry (aggregate)** | Mix of processes + cross-cutting | Technical load ↓ 2–3 GW processes; ↑ 0.3–1.3 GW; with cross-cutting ↓~3–4.4 GW (~3.8–5.5% peak) | FfE aggregators paper citing Gils/Klobasa/Paulus ([PDF](https://www.ffe.de/wp-content/uploads/2020/01/Diskussionspapier-The-Role-of-Aggregators-in-Facilitating-Industrial-Demand-Response.pdf)) | full text |
| **Germany (economic screening)** | Tertiary reserve via DSM | Technical 6.4 GW ≥1 h; sociotechnical 3.5 GW; inv. 200–8000 €/MW; var. <500 €/MWh | DIW roundup citing BET 2015 ([link](https://www.diw.de/de/diw_01.c.532829.de/publikationen/roundup/2016_0096/demand_response_in_germany__technical_potential__benefits_and_regulatory_challenges.html)) | full text |
| **Europe (hourly theoretical)** | Sector load profiles + shift rules | Min ↓61 GW and ↑68 GW every hour (EU-wide, all sectors incl. tertiary/households) | Gils 2014 abstract RePEc ([doi:10.1016/j.energy.2014.02.019](https://doi.org/10.1016/j.energy.2014.02.019)) | abstract only |
| **Germany SynErgie (updated)** | 23 processes scaled | ≥15 min: ↑9.0 GW / ↓10.7 GW; 46–48 TWh/a shifted energy | FfE SynErgie phase 2 ([link](https://www.ffe.de/en/projects/das-kopernikus-projekt-synergie/)) | full text |
| **EU industry DSR 2030** | Curtailment by VoLL band | 21.7 GW total; 5 bands; var. 207–1097 €/MWh; max curtail 1–24 h | smartEn/DNV 2022 Table 1.1 | full text |
| **Belgium existing industry** | Market response | ~1.7 GW existing industrial flexibility | Agoria webinar on Elia study ([link](https://www.agoria.be/en/services/expertise/green-transition/climate-and-energy/energy-market/key-takeaways-from-the-webinar-on-elias-adequacy-flexibility-study-2026-2036)) | full text |

**Legend (Heitkoetter):** Δt = time frame of management [h]; φ = flexible share of installed capacity; αdec/αinc = max decrease/increase share relative to Λ; ηsocio = socio-technical share of annual energy.

---

## 2. Energy-system model formulations

### 2.1 Kleinhans (2014) — storage-equivalent DSM (class 1: shift, fixed annual energy)

Categories \(c\) with horizon \(\Delta t_c\), scheduled load \(L_c(t)\) and capacity \(\Lambda_c(t)\) [MW]. Realised load \(R_c(t)\); charge rate \(P_c^R(t)=R_c(t)-L_c(t)\); state \(E_c^R(t)=\int_0^t P_c^R\,\mathrm{d}t'\).

Envelopes ([arXiv:1401.4121](https://arxiv.org/abs/1401.4121), opened: full text):

- \(E^{\max}_c(t)=\int_t^{t+\Delta t_c} L_c(t')\,\mathrm{d}t'\)
- \(E^{\min}_c(t)=-\int_{t-\Delta t_c}^t L_c(t')\,\mathrm{d}t'\)
- \(P^{\max}_c(t)=\Lambda_c(t)-L_c(t)\); \(P^{\min}_c(t)=-L_c(t)\)

Feasibility: \(E^{\min}_c \le E_c^R \le E^{\max}_c\) and \(P^{\min}_c \le P_c^R \le P^{\max}_c\).

### 2.2 Heitkoetter et al. (2021) — Kleinhans + asymmetric shift (dsmlib)

Same storage interpretation; adds \(P^{\mathrm{inc}}(t)=\Lambda\gamma_{\mathrm{inc}}-L(t)\), \(P^{\mathrm{dec}}(t)=-(L(t)-\Lambda\gamma_{\mathrm{dec}})\) with \(\gamma_{\mathrm{inc}},\gamma_{\mathrm{dec}}\in[0,1]\). Energy pre/postpone buffers as integrals of \(L\) over \(\Delta t\). Equations (1)–(8) in [doi:10.1016/j.adapen.2020.100001](https://doi.org/10.1016/j.adapen.2020.100001).

### 2.3 Zerrahn & Schill (2015) — linear load-shift linking

After fixing Goransson et al. “undue recovery” with \(d_t^{st}+d_t^{dt}\le \max\{C^{up},C^{do}\}\), alternative formulation ([PDF](http://wolfpeterschill.de/wp-content/uploads/Zerrahn_Schill_2015_Energy.pdf), [doi:10.1016/j.energy.2015.03.037](https://doi.org/10.1016/j.energy.2015.03.037)):

- \(\mathrm{DSM}^{up}_t = \sum_{tt=t-L}^{t+L} \mathrm{DSM}^{do}_{t,tt}\)
- \(\mathrm{DSM}^{up}_t \le C^{up}\)
- \(\sum_{t=tt-L}^{tt+L} \mathrm{DSM}^{do}_{t,tt} \le C^{do}\)
- \(\mathrm{DSM}^{up}_{tt} + \sum_{t=tt-L}^{tt+L} \mathrm{DSM}^{do}_{t,tt} \le \max\{C^{up},C^{do}\}\)
- Optional recovery: \(\sum_{tt=t}^{t+R-1} \mathrm{DSM}^{up}_{tt} \le C^{up}\,L\)

### 2.4 Gils (2016) — REMix functional storage

Industrial/commercial loads aggregated to shift classes with \(t_{\mathrm{shift}}\) and efficiency \(\eta_{DR}\); separate **ProcessShift-Ind** (pulp, paper, cement, ASU) and **ProcessShed-Ind** (Al, Cu, steel, chlorine). Socio shares \(s_{\mathrm{red}}, s_{\mathrm{inc}}\) per appliance. [doi:10.1016/j.apenergy.2015.10.083](https://doi.org/10.1016/j.apenergy.2015.10.083), preprint [PDF](https://elib.dlr.de/99320/1/Gils_EconomicDRPotential_rev1.pdf).

### 2.5 PyPSA-Eur (latest docs checked Dec 2026)

| Feature | Implementation | Industrial? |
| --- | --- | --- |
| Residential heat DSM | Thermal mass `Store`; checkpoint SOC; `sector.residential_heat.dsm` | No |
| BEV DSM | `Store` + min SOC at hour; `bev_dsm`, `bev_dsm_availability`, `bev_energy` | No |
| Industry electricity | Flat annual/8760 or **temporal_electricity_industry_load** (FfE profiles) | Profiles only, **no DSM** |
| Electrolyser flexibility | Not default industry; sector-coupled studies use min load / ramp ([REMIND–PyPSA-Eur](https://iopscience.iop.org/article/10.1088/2516-1083/ae3ffe)) | H₂ only |

Refs: [Industry design](https://pypsa-eur.readthedocs.io/en/latest/design/industry/); [Supply/demand DSM](https://pypsa-eur.readthedocs.io/en/stable/supply_demand/); [Config](https://pypsa-eur.readthedocs.io/en/latest/configuration/); PR [#1875](https://github.com/PyPSA/pypsa-eur/pull/1875) (opened: full text).

### 2.6 Other models (brief)

| Model | Industrial flexibility handling | Source | opened |
| --- | --- | --- | --- |
| **Calliope** | `demand` techs with storage/subsets; no standard EU-industry archetype in core docs | calliope.readthedocs.io | not opened |
| **Balmorel** | Exogenous demand; DR via external projects | balmorel.com | not opened |
| **DIETER** | Germany sector coupling; literature DR exogenous | dieter-projekt.de | not opened |
| **TIMES** | Paulus–Borggrefe: shed vs shift; Zerrahn notes TIMES often hourly cap + annual energy only | [doi:10.1016/j.apenergy.2010.03.017](https://doi.org/10.1016/j.apenergy.2010.03.017) | abstract only |
| **ENTSO-E ERAA** | Explicit DSR as bid bands; fallback 35% flexible share × Eurostat sector load | [ERAA 2025 Annex 2 PDF](https://eepublicdownloads.blob.core.windows.net/public-cdn-container/clean-documents/sdc-documents/ERAA/ERAA_2025/Annex%202%20amended%20final.pdf) | full text |

### 2.7 Aggregation: virtual battery pitfalls

- **Naïve sum** of per-device \(P^{\max}\), \(E^{\max}\) **overestimates** heterogeneous loads (EV smart charging proof; [arXiv:2406.12755](https://arxiv.org/html/2406.12755v1)).
- **Hao et al.**: sufficient vs necessary virtual-battery polytopes; Minkowski sum for TCLs ([OSTI 2458240](https://www.osti.gov/servlets/purl/2458240)).
- **NREL**: inner (conservative) vs outer (infeasible) approximations; scaled outer ([PDF](https://docs.nlr.gov/docs/fy25osti/85618.pdf)).
- **FlexOffer** (not opened here): contract-based aggregation alternative to single battery.

**Kirchem et al. 2019/2020:** process models need exogenous prices; UC/ED co-optimisation ignores process physics — integrated coupling recommended ([doi:10.1016/j.apenergy.2019.114321](https://doi.org/10.1016/j.apenergy.2019.114321), opened: abstract + WP637 full text).

---

## 3. Flexibility indicators (definitions from literature only)

| Indicator | Definition | Source | opened |
| --- | --- | --- | --- |
| **Shiftable power** \(P^{\mathrm{inc}}, P^{\mathrm{dec}}\) | Max upward/downward deviation from scheduled load at \(t\) | Heitkoetter Eqs. (3)–(4); Kleinhans \(P^{\max}, P^{\min}\) | full text |
| **Equivalent storage capacity** \(E^{\max}, E^{\min}\) | Integrable shiftable energy within \(\Delta t\) | Kleinhans (4a–b); Heitkoetter (5)–(6) | full text |
| **Time frame of management** \(\Delta t\) | Max advance/delay of energy service | Kleinhans \(\Delta t_c\); Heitkoetter Table 3 | full text |
| **Flexible share** \(\phi\) or \(s_{\mathrm{red}}/s_{\mathrm{inc}}\) | Fraction of capacity or load participating | Heitkoetter \(\phi\); Gils 2016 Table 6 | full text |
| **EFP (energy flexibility potential)** | GW or TWh/a available for call-off duration | SynErgie FfE ([link](https://www.ffe.de/en/projects/das-kopernikus-projekt-synergie/)) | full text |
| **Storage-equivalent size/capacity** | “Size” = energy [MWh]; “capacity” = power [MW] | Kleinhans §2 terminology | full text |
| **E/P ratio** | Storage energy relative to shiftable power (e.g. heat pumps E/P=2–3 h) | REMIND–PyPSA-Eur Table 2 | full text |
| **VoLL / bid price bands** | Activation price for curtailable DSR [€/MWh] | smartEn/DNV; ERAA explicit DSR | full text |
| **Max up time** | Consecutive curtailment hours | smartEn/DNV Table 1.1 (1–24 h) | full text |
| **ηDR** | Efficiency / rebound from shifted load profile | Gils 2016 Table 7 | full text |

No single standard **“flexibility factor”** symbol found across sources; ENTSO-E uses **flexible load share (35%)** as scalar on sector consumption (ERAA Annex 2).

---

## 4. Hourly / sub-daily industry load profiles

| Dataset | Resolution | Coverage | Licence | URL | opened |
| --- | --- | --- | --- | --- | --- |
| **FfE normalized industrial profiles** | 60 min, 2017 | DE; 13 Eurostat NACE branches; dimensionless (∑=1) | CC-BY-4.0 | [opendata.ffe.de id 59](https://opendata.ffe.de/dataset/normalized-industrial-electrical-load-profiles-germany/) | full text |
| **DemandRegio TUB BLP** | 15 min, 2009–2018 | 32 industry+CTS subsectors DE | Zenodo / project site | [doi:10.5281/zenodo.4576493](https://doi.org/10.5281/zenodo.4576493); [demandregio.er.tu-berlin.de](https://demandregio.er.tu-berlin.de/) | full text |
| **dsmlib region4FLEX** | 15 min, 2018/2030 | DE NUTS-3; scheduled loads + DR buffers for industry technologies | CC-BY-4.0 / GPL-3 code | [doi:10.5281/zenodo.3988920](https://doi.org/10.5281/zenodo.3988920) | full text |
| **Heitkoetter industrial DR** | 15 min potentials | Cement, pulp, paper, ASU + process heat profiles | With Zenodo bundle | same Zenodo | full text |
| **ENTSO-E DFT / scenarios** | Hourly | National demand; DSR as separate capacity dataset | ENTSO-E publications | ERAA Annex 2 | full text |
| **BDEW SLP industry (legacy)** | Daily shape | Used in Heitkoetter when no branch profile; often **flat** for EII | BDEW via Gils 2014 methodology | cited in Heitkoetter §2.3 | full text |
| **eLOAD / FORECAST** | — | Not retrieved in this session | — | — | not opened |
| **TSO metered industry** | Varies | Country-specific; often confidential aggregates | — | — | not opened |

**Synthetic vs measured:** FfE profiles from regression on industrial meter data (Ganz et al. 2021); steel/paper assumed near-flat. DemandRegio from large metered sample (Seim thesis, [depositonce bitstream](https://api-depositonce.tu-berlin.de/server/api/core/bitstreams/7f4dc79f-47a6-4e0c-bc50-431cf932818d/content), opened: full text).

---

## 5. Gaps and caveats

1. **PyPSA-Eur has no first-class industrial DSM** — only temporal load shapes and sector H₂ electrolyser knobs; archetype flexibility must be added (Kleinhans/Heitkoetter layer or Zerrahn linking).
2. **Double counting** if thermal storage (steam accumulator) and electrical shift are both modeled without coupling.
3. **Aggregation bias:** summing cement + paper + ASU into one virtual battery overstates multi-hour energy unless Minkowski/inner approximations or per-\(\Delta t\) categories (Kleinhans \(C\) classes).
4. **Gils (2014) full paper** paywalled here; Europe-wide 61/68 GW figures are **all sectors**, not industry-only.
5. **Paulus & Borggrefe (2011)** process-level technical data not re-opened; 2660 MW headline from secondary sources only (abstract opened).
6. **Steurer (2017) PhD, dena, Klobasa (2007), BET (2015)** — cited in DIW/FfE but primary tables not opened in this session.
7. **Elia / smartEn industrial parameters** are **scenario assumptions** (flex %, VoLL bands), not measured fleets.
8. **Decarbonisation changes flexibility:** electric ovens, e-boilers, heat pumps add **new** shiftable load (Elia); legacy chlorine/aluminium potentials do not transfer 1:1 to electrified lime/glass.
9. **Spatial resolution:** Heitkoetter plant registry for EII; ENTSO-E 35% rule is **national sector** without plant constraints.
10. **Cold storage / sugar beet campaigns** — seasonal patterns mentioned in ERAA/Gils but weak in normalized FfE steel/cement profiles.

---

## 6. Key references (quick index)

| Reference | DOI/URL | opened |
| --- | --- | --- |
| Gils 2014 Energy | 10.1016/j.energy.2014.02.019 | abstract only |
| Paulus & Borggrefe 2011 | 10.1016/j.apenergy.2010.03.017 | abstract only |
| Kleinhans 2014 | arXiv:1401.4121 | full text |
| Zerrahn & Schill 2015 | 10.1016/j.energy.2015.03.037 | full text |
| Gils 2016 Applied Energy | 10.1016/j.apenergy.2015.10.083 | full text (preprint) |
| Heitkoetter et al. 2021 | 10.1016/j.adapen.2020.100001 | full text |
| Kirchem et al. 2019 | 10.1016/j.apenergy.2019.114321 | abstract only |
| smartEn/DNV 2022 | [PDF](https://smarten.eu/wp-content/uploads/2022/10/SmartEN-DSF-benefits-2030-Report%5FDIGITAL-1.pdf) | full text |
| Kopernikus SynErgie | [synergie-projekt.de](https://synergie-projekt.de/ergebnis/flexpotenzial-industrie) | full text |
| Elia AdeqFlex 2026–36 | elia.be PDFs above | full text |