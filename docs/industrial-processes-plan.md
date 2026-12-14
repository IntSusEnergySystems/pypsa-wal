# Industrial process archetypes for PyPSA-Eur — research plan

*3 Dec 2026, draft v0.2. Every design choice in §4 is a proposal until its status says
"decided". Source inventories and the data behind the numbers are in
[`industrial-processes/`](industrial-processes/) (list in Annex A, with what was
re-checked and what was not).*

**Goal.** Give PyPSA-Eur, and PyPSA-Wal first, a representation of industry that
reflects the diversity of its processes: what each one consumes today, how it can
decarbonise, and how flexible it is once decarbonised. The work product is a separate
open library of process archetypes, validated against national statistics, plus an
aggregation step that turns the library into a demand baseline and a small set of
flexibility parameters per model node.

---

## 0. Summary

* **The library.** An archetype is one production route (float glass, milk powder,
  scrap steel), written as a recipe of shared unit operations (boiler, dryer, kiln,
  electrolytic cell). The draft list has 55 archetypes plus one residual per
  statistical sub-sector (§5).
* **Breadth first, in four tiers.** Every archetype starts as a sourced data sheet
  (tier 0). Only the ones that matter are promoted to a recipe (1), a thermodynamic
  model (2) and a time-resolved operating model (3). The library is complete and
  exportable from the first pass (§3.3).
* **Where the energy is.** EU27 industry used 2 800 TWh of final energy in 2019.
  Steam is 33 % of it and furnaces and kilns 35 %. Five sub-sectors (chemicals,
  minerals, food, paper, steel) carry 69 % in the EU and 82 % in Belgium (2024), and
  86 % in Wallonia (2023). Belgium is 39 % chemicals (§2.4).
* **What exists.** The PyPSA-Wal fork has flat industrial loads per carrier. Upstream
  PyPSA-Eur v2026.11 already has hourly profiles, an optional heat supply in three
  temperature bands and optional steel and cement routes. Nobody has process-based
  flexibility: Elia and ENTSO-E use assumed flexible shares (§2).
* **Language.** Hybrid, with no translation step. CoolSolve, written directly, for
  unit operations that are about working fluids (steam, drying air, heat pumps,
  combustion). Python for data, upscaling, operating models and export. The choice
  concerns about 25 unit operations and 25 archetypes, not the whole library, and is
  confirmed or revised after the pilot (§4, D3).
* **Validation.** Three independent measurements of the same plants: energy
  statistics, production volumes, verified CO2. Calibrate on 2019, test on 2023, when
  EU industry used 11 % less (§8).
* **Flexibility.** Two kinds. What the process can do by itself is passed to PyPSA as
  bounded virtual storage and shedding. What can be bought (thermal storage, hybrid
  supply) becomes investable components. One numerical test, applied identically to
  every operating model, produces the parameters (§10).
* **Integration.** Mode A, exogenous demand with profiles and flexibility, works on
  today's fork and with the TIMES soft-link. Mode B extends upstream's heat-band
  option and needs the fork brought up to v2026.11 (§11).
* **Timing.** Eight milestones, about 12 to 16 months. The first usable export
  (profiles and default flexibility for all archetypes) comes after the third, at 4 to
  6 months. These are estimates; the pilot gives the first measured effort (§14).
* **Decisions needed now** are listed in §16.

---

## 1. Why, and what is in scope

In PyPSA-Wal, industry is ten annual totals per node, one per energy carrier, spread
flat over the year. Nothing in the model knows whether a megawatt-hour of industrial
electricity feeds an arc furnace, a chlorine cell or a steam boiler.

The Walloon reference scenario shows what is at stake
([`electrification_in_industry.md`](electrification_in_industry.md)). Industry
electricity goes from 6.3 TWh in 2025 to 24.4 TWh in 2050. Chemicals steam alone adds
3.6 TWh, on electric boilers. No industrial heat pump is selected. Whether these
24 TWh are rigid or can follow wind and sun decides a large part of the 2050 system
cost, and today the model cannot tell.

Four questions are asked of every process:

1. **Baseline.** What does it consume today, per unit of product, by energy service?
2. **Decarbonisation.** Which options exist, with what energy use, cost and maturity?
3. **Flexibility.** For each option, how far can its electricity use move in time?
4. **Aggregate.** What does the sum look like at a PyPSA node?

**In scope.** Manufacturing (NACE C10–C33), mining and quarrying (B), construction (F,
as a residual). On-site utilities: boilers, combined heat and power, compressed air,
refrigeration. Non-energy feedstock, as a reported quantity.

**Optional.** Refineries and coke ovens. Statistics put them in the energy branch, but
they are industrial sites with the same unit operations.

**Out of scope.** Data centres and agriculture. Loads PyPSA-Eur already models:
electrolysers, direct air capture, synthetic fuels.

---

## 2. Starting point

### 2.1 PyPSA-Wal today

Details and line numbers:
[`current-industry-representation.md`](industrial-processes/current-industry-representation.md).

* The fork is based on PyPSA-Eur v2025.07.0. Industry demand is built from JRC-IDEES
  energy intensities and production per country, for about 25 sub-sectors, then
  distributed to nodes with the Hotmaps site database.
* `add_industry` in `scripts/prepare_sector_network.py` adds one load per carrier:
  electricity, methane, hydrogen, solid biomass, coal, naphtha, methanol, ammonia,
  low-temperature heat, process emissions. Each is `annual TWh / number of hours`.
* Low-temperature heat for industry is attached to the building heat buses.
* There is no industrial demand response, no storage and no temperature split.
* For Wallonia, the TIMES soft-link replaces ten industry totals on node `BEWAL`. The
  exported file has no process dimension. TIMES itself distinguishes processes
  (prefixes `IIS`, `ICH`, `ICM`, `ILM`, `IPP`, …), but no script exports energy by
  process: the tables of `electrification_in_industry.md` were made by hand.

### 2.2 Upstream PyPSA-Eur has moved

Checked on the upstream documentation, release notes and `config.default.yaml`
(v2026.11.1). None of the three options below is in the fork.

| Upstream option | What it does | What it leaves open |
|---|---|---|
| `sector.industry_heat` | Replaces fuel use by a heat demand in three bands (100–200, 200–500, above 500 °C), with shares per sub-sector. Supply is optimised: gas, biomass, electric boiler and heat pump up to 200 °C; gas, biomass, hydrogen above | Heat demand is counted as today's fuel input. No storage. Steel is not covered. Heat below 100 °C stays on building heat buses. No existing plants. A `min_part_load: 0.8` setting whose effect on hourly operation must be read in the code |
| `sector.endogenous_sectors` | Optimises primary steel and cement production instead of prescribing it | Two commodities |
| `temporal_electricity_industry_load` | Hourly electricity profiles per branch, from FfE measurements in Germany (reference year 2017). On by default | Electricity only. One country, one year. Profiles, not flexibility |

Consequence for this plan: the target interface is upstream's, extended. The library
must not build a parallel heat-band structure (§11).

### 2.3 What others have done

Details:
[`sources-process-data.md`](industrial-processes/sources-process-data.md),
[`sources-flexibility.md`](industrial-processes/sources-flexibility.md).

| Work | What it gives | Limit for our purpose |
|---|---|---|
| FORECAST (Fraunhofer ISI) | About 80 processes, the deepest European model | Not open |
| AIDRES (European Commission, 2023) | Energy, emissions and cost per tonne for decarbonisation routes; 6 sectors, 16 products | Routes per tonne, no unit operations, no hourly operation |
| MIDDEN (PBL and TNO, v0.4, 2024) | Plant-level flows and decarbonisation options, open | The Netherlands only |
| JRC-IDEES-2023 | Final energy by sub-sector and end use, every member state, 2000–2023 | Generic end uses; no products in food or chemicals; no temperatures (§2.4) |
| Heitkoetter et al. 2021 | Open demand-response parameters for German cement, pulp, paper, air separation | Today's processes; shift times of 2–4 h |
| Elia adequacy studies; ENTSO-E | Flexible share of new industrial load | Assumptions, not derived from processes. Elia: 75 % for electric boilers, 40 % for heat pumps. ENTSO-E: 35 % as fallback (reported by the research note, not re-checked) |
| VITO GALILEO D1.1 | Technical flexibility archetypes for Belgian industry | Scope to be read; possible overlap, worth a contact |

From the sources reviewed, no open library combines unit operations, temperature
levels, decarbonised variants and flexibility, and no model derives the flexibility of
*decarbonised* processes from process models.

### 2.4 The numbers that set the scale

Final energy use of industry, TWh. Eurostat `nrg_bal_c` for EU27 and Belgium
(recomputed from the API), SPW energy balance for Wallonia (re-read from the 2023
workbook). Blast-furnace transformation and feedstock are outside these totals.

| Sub-sector | EU27 2019 | EU27 2024 | Belgium 2024 | Wallonia 2023 |
|---|---:|---:|---:|---:|
| Chemicals | 593 | 529 (21 %) | 45.0 (39 %) | 6.9 (19 %) |
| Non-metallic minerals | 390 | 333 (13 %) | 13.0 (11 %) | 10.5 (29 %) |
| Food, beverages, tobacco | 320 | 320 (13 %) | 18.9 (17 %) | 6.4 (18 %) |
| Paper, pulp, printing | 380 | 294 (12 %) | 6.4 (6 %) | 3.2 (9 %) |
| Iron and steel | 290 | 241 (10 %) | 11.0 (10 %) | 3.6 (10 %) |
| Machinery | 197 | 168 (7 %) | 3.0 (3 %) | 1.2 (3 %, metal products) |
| Not elsewhere specified | 128 | 164 (7 %) | 4.4 (4 %) | 3.4 (10 %, other) |
| Construction | 119 | 118 (5 %) | 3.4 (3 %) | in other |
| Wood | 100 | 103 (4 %) | 3.3 (3 %) | in other |
| Non-ferrous metals | 108 | 81 (3 %) | 3.2 (3 %) | 0.2 (1 %) |
| Transport equipment | 86 | 79 (3 %) | 0.9 (1 %) | in other |
| Mining and quarrying | 44 | 38 (2 %) | 0.7 (1 %) | 0.3, in minerals |
| Textile and leather | 42 | 32 (1 %) | 1.3 (1 %) | 0.2 (1 %) |
| **Total** | **2 800** | **2 506** | **114.5** | **35.7** |

Inside Walloon minerals: cement 5.0 TWh, glass 2.6 TWh, others including lime
2.5 TWh.

By kind of end use, EU27 2019, from JRC-IDEES-2023
([`idees-coverage.md`](industrial-processes/idees-coverage.md)):

| Kind of end use | TWh | Share |
|---|---:|---:|
| Furnaces, kilns, other process heat | 981 | 35 % |
| Steam | 916 | 33 % |
| Motors, pumps, fans, compressed air | 537 | 19 % |
| Drying | 87 | 3 % |
| Other electric processes | 73 | 3 % |
| Cooling | 60 | 2 % |
| Electric arc and aluminium electrolysis | 58 | 2 % |
| Low-enthalpy heat | 55 | 2 % |
| Lighting | 30 | 1 % |

Three readings.

* **Steam is one third of industrial energy, and it is one unit operation.** Six
  IDEES rows hold 683 of the 916 TWh: basic chemicals 192, food 155, paper machines
  151, other chemicals 69, wood 64, other industries 52. Electric boilers, heat pumps,
  storage and hybrid supply all apply there.
* **IDEES is detailed where industry is concentrated and generic where it is
  diverse.** It has 254 end-use rows; 61 cover 80 % of EU27 industry and 99 cover
  90 % (Belgium: 45 and 79). But food, wood, machinery, textiles, other chemicals and
  pharmaceuticals have no product split. Basic chemicals are one block. Lime, bricks
  and tiles are one block of 160 TWh. Glass is one block. That is where the library
  adds information.
* **Belgium is not the EU average.** Validation on EU totals says little about
  Belgium, and Wallonia differs again: minerals lead, not chemicals.

---

## 3. Approach

### 3.1 One pipeline, applied to every archetype

| Stage | Question | Output |
|---|---|---|
| S1 Dossier | What is this process, who runs it, what do the sources say? | Sourced data sheet |
| S2 Baseline model | What does one unit of product need? | Energy-service vector per unit of product |
| S3 Validation | Does it add up to the statistics? | Gap per sub-sector and country |
| S4 Decarbonisation | What replaces what? | One variant per option |
| S5 Flexibility | What can move, how far, at what cost? | Flexibility parameters per variant |
| S6 Export | What does PyPSA need? | Baseline profile and aggregated parameters |

### 3.2 An archetype is a recipe of unit operations

The diversity of industry is in the products. The equipment is far less diverse:
boilers, dryers, evaporators, kilns, furnaces, mills, compressors, chillers,
electrolytic cells. An archetype is therefore written as a **recipe**: a list of unit
operations with the mass flow and the energy service each one needs per unit of
product.

Three things follow.

* A decarbonisation variant is a **substitution** in the recipe (gas boiler → electric
  boiler, steam dryer → heat-pump dryer). It is not a new model.
* Flexibility is characterised **once per unit operation** and inherited by every
  archetype that uses it. The long tail of small processes gets flexibility numbers
  without bespoke modelling.
* The physics is modelled once per unit operation and reused.

The numbers of §2.4 support this: the steam system alone, modelled once, touches a
third of industrial energy.

### 3.3 Four fidelity tiers, breadth first

| Tier | Name | What the archetype is | Decarbonisation | Flexibility |
|---|---|---|---|---|
| 0 | Statistical | Specific consumption by carrier and end use, from literature | Literature factors | Literature defaults |
| 1 | Recipe | Unit operations with mass flows and service demands | Substitution of unit operations | Inherited from unit operations |
| 2 | Physical | Tier 1, with the unit operations solved thermodynamically | Re-solved | Inherited, with computed sizes |
| 3 | Operational | Tier 2 plus a time-resolved operating model | Re-solved | Computed by the test protocol (§10) |

**Every archetype starts at tier 0, and all of them reach tier 0 before any goes
deeper.** The library is therefore complete, and exportable to PyPSA, from the first
breadth pass on. Later work replaces weak numbers with better ones. Marginal processes
stay at tier 0 or 1 for good.

Promotion to a higher tier is decided by three criteria: share of industrial energy,
expected electrification or flexibility, and data availability.

### 3.4 The statistics always close

Bottom-up archetypes never sum to the statistics. Each sub-sector gets a **residual
archetype** that takes the difference. The size of the residual is the quality
indicator of the library. It is reported, never hidden in a scaling factor.

### 3.5 What is new

* **Agents read what nobody has time to read.** The EU reference documents on best
  available techniques (BREFs, about 37 of them) hold consumption ranges for most
  processes in thousands of pages. Systematic extraction into sourced data sheets is
  the task agents are best at.
* **Triangulation.** Each archetype is checked against energy statistics, production
  volumes, verified CO2 emissions and life-cycle inventories, which are independent
  measurements of the same plants.
* **A natural experiment.** EU27 industry used 11 % less energy in 2023 than in 2019.
  If the specific consumptions are right, the change in production explains the
  change in energy (§8).
* **One flexibility test for all.** The same numerical experiment is run on every
  operating model, and its result is fitted to the same reduced form (§10). Numbers
  are comparable across processes, which literature values are not.
* **Flexibility by inheritance** (§3.2).

---

## 4. Design choices

Status: **P** proposed, **D** decided.

| # | Choice | Recommendation | Status |
|---|---|---|---|
| D1 | What an archetype is | A product route, written as a recipe of shared unit operations | P |
| D2 | Level of detail | Four tiers, breadth first | P |
| D3 | Modelling language | Hybrid: CoolSolve for fluid-based unit operations, Python for everything else. No translation step. Confirmed after the pilot | P |
| D4 | Where the code lives | New repository; generic unit operations also go to the CoolSolve Library | P |
| D5 | Interface quantity | Energy services by temperature band and delivery mode, not final energy by fuel | P |
| D6 | Reference year and geographies | Calibrate on 2019, test on 2023; EU27, Germany, Belgium; Wallonia is the first application | P |
| D7 | Closing the balance | Residual archetype per sub-sector | P |
| D8 | Who chooses the decarbonisation option | Exogenous first (mode A), endogenous heat supply next (mode B, on upstream's option) | P |
| D9 | Flexibility representation | Process flexibility as virtual storage and shedding; utility flexibility as investable components | P |
| D10 | Where flexibility numbers come from | Standard test protocol and surrogate fit; inheritance for low tiers | P |
| D11 | Baseline profile | Composed from operating-regime descriptors; FfE branch profiles as tier-0 default | P |
| D12 | Spatial allocation | Site registry from the EU emissions trading register, each site mapped to an archetype | P |
| D13 | Provenance | Source, grade and range for every number | P |
| D14 | Licensed data (ecoinvent) | Validation only, never redistributed | P |

### D3 — Modelling language

Evidence: [`coolsolve-assessment.md`](industrial-processes/coolsolve-assessment.md).

What the assessment found:

| For CoolSolve | Against CoolSolve |
|---|---|
| Steam, humid air, combustion, chemical equilibrium and refrigerants are built in | No properties for solids (limestone, clinker, glass, steel). Constants or lookup tables are needed |
| 336 library models, 311 verified. Many were converted by language-model workers following a written workflow | Those were translations with a reference solution. New models have none |
| Boilers, heat exchangers, heat pumps including high-temperature ones, steam turbines and cooling towers exist | No dryer, no evaporator with vapour recompression, no kiln, thin thermal storage |
| A 30-equation example solved in 0.6 s from the command line | The command line cannot set parameters or sweep them, and its JSON output has no solution values. They are in the `.sol` file or the REST interface |
| Equations are readable by a process engineer | No optimisation. `$INCLUDE` reaches only the model folder and the embedded library. No agent guide for writing models |

The options:

| Option | For | Against |
|---|---|---|
| Python only | Agents are fluent. One language | Balances must be sequenced by hand or wrapped in a solver. Models are code, hard for a process engineer to review |
| Python first, CoolSolve later | Fast start | Every model is written twice. Two sources of truth that drift |
| CoolSolve only | One readable form | No optimisation, weak for data and hourly series, no solids |
| **Hybrid (recommended)** | Each tool does what it is good at. One source of truth per layer | Two tools. A thin calling layer must be written |

Recommended split:

* **No language at all** for tiers 0 and 1. They are data. This covers most of the
  library, so the language question concerns about 25 unit operations and 25
  archetypes.
* **CoolSolve, written directly,** for unit operations governed by working fluids:
  steam systems, boilers, heat pumps, vapour recompression, dryers, evaporators,
  refrigeration, combustion and flue-gas losses, steam accumulators. This is the
  third of industrial energy where electrification and flexibility play out.
* **Decided in the pilot** for process cores governed by solids and stoichiometry
  (calcination, melting, electrolysis). They are a few lines of balance with tabulated
  constants. CoolSolve if it is no harder than Python, otherwise plain Python
  functions.
* **Python** for the registry, statistics, upscaling, validation, operating models
  (linear programmes, same stack as PyPSA) and export.
* CoolSolve results are cached with the archetype. Aggregation never re-solves a
  model.

"Python first, then translate" is the option to avoid: it doubles the work for no
gain in the result.

What would change the recommendation: in the pilot, one archetype is written both
ways by agents. If CoolSolve needs more than about twice the iterations to reach a
verified model, or produces models the reviewer cannot check, tier 2 goes to Python.

Work this implies in CoolSolve, none of it blocking:

* a Python runner (copy the model to a temporary folder, pass parameters as a lookup
  table, run, read `.sol`);
* an agent guide for writing unit-operation models;
* optionally, parameters on the command line and solution values in the JSON output,
  which would remove the workaround.

### D5 — Interface quantity

Final energy by fuel describes today's equipment. It does not describe the process.
The archetype states what the process **needs**:

* heat, by temperature band and by delivery mode (hot water, steam, thermal oil,
  direct-fired, electro-thermal);
* cold, by temperature band;
* mechanical work, electrochemical work, lighting and auxiliaries;
* feedstock and process emissions.

The delivery mode matters as much as the temperature. Heat delivered by steam or hot
water can be supplied by any device and stored. Heat delivered by a flame in contact
with the product cannot.

Bands: below 100, 100–200, 200–500, 500–1000, above 1000 °C. These are the Hotmaps
and FORECAST bands, and they aggregate exactly onto the three bands of upstream's
`industry_heat`.

Fuel use is then the result of a **supply variant** applied to the services. Country
differences in fuel mix are inputs, not model errors. This also removes a limit of the
upstream option, which counts heat demand as today's fuel input.

### D8 — Who chooses the decarbonisation option

| Mode | What PyPSA receives | Who chooses the technology | Use |
|---|---|---|---|
| A Exogenous | Demand per carrier, hourly, plus flexibility parameters | A scenario, or TIMES | First deliverable. Works on today's fork. Natural fit for the TIMES soft-link |
| B Endogenous heat supply | Heat demand per band; boilers, heat pumps and storage as investable components | PyPSA, for heat supply | Target. Extends upstream's `industry_heat` |
| C Endogenous routes | Material demand and competing production routes | PyPSA | Exists upstream for steel and cement. Not extended by this programme |

### D9 — Two kinds of flexibility

* **Process flexibility**: scheduling, thermal inertia, intermediate product storage,
  shedding. It depends on the process and cannot be bought. It is passed to PyPSA as
  bounded virtual storage and shedding.
* **Utility flexibility**: thermal storage, hybrid supply (electric boiler next to a
  fuel boiler), over-capacity. It can be bought. In mode B it is a set of investable
  PyPSA components with costs from the library; in mode A it is a scenario input.

---

## 5. Taxonomy and archetype list

### 5.1 Three levels

| Level | What | Count | Role |
|---|---|---|---|
| 1 | Statistical sub-sector (Eurostat `nrg_bal_c`) | 13 | Where the balance closes |
| 2 | Archetype (production route) | 55 in draft v0 | What is modelled |
| 3 | Unit operation | About 40, of which about 25 need a physical model | What is reused |

Each archetype carries its mapping to the other classifications: NACE class, PRODCOM
product codes, JRC-IDEES sub-sector and end-use rows, activity code in the emissions
trading register, BREF, AIDRES product, TIMES-Wal process prefix.

### 5.2 Selection rule

Within each sub-sector, archetypes are added in decreasing order of energy use until
85–90 % of the sub-sector is covered. The rest is the residual. A process that is
small in energy stays in if it is large in flexibility (air separation, cold stores).

### 5.3 Draft list, v0

This list comes from judgement, before the coverage ranking of milestone M1. Regime,
service and flexibility are expectations to be confirmed by each dossier. An asterisk
marks archetypes that TIMES-Wal already distinguishes.

**Iron and steel** (EU27 10 %, Belgium 10 %, Wallonia 10 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| STL-BFBOF | Integrated route: coke oven, sinter, blast furnace, converter | Continuous | Reduction and melting above 1000 °C | 2 | Low |
| STL-EAF* | Scrap-based electric arc furnace | Batch | Electric melting | 3 | High: batch timing, shedding |
| STL-DRI | Direct reduction (gas, hydrogen) with arc furnace | Continuous and batch | Reduction 500–1000 °C, electric melting | 2 | Medium: storage of reduced iron |
| STL-ROLL | Reheating and hot rolling | Semi-continuous | Direct-fired above 1000 °C | 2 | Low to medium |
| STL-FIN* | Cold rolling, annealing, coating | Continuous lines | 500–1000 °C | 1 | Low |
| MET-FOUND | Foundries, ferrous and non-ferrous | Batch, shifts | Melting | 1 | Medium: melting schedule |

**Non-ferrous metals** (EU27 3 %, Belgium 3 %, Wallonia 1 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| NFM-ALPRIM | Primary aluminium smelting | Continuous | Electrochemical | 1 | High, from literature |
| NFM-ALUMINA | Alumina refining | Continuous | Steam, calcination | 1 | Low |
| NFM-ALSEC | Secondary aluminium, rolling, extrusion | Batch | Melting 500–1000 °C | 1 | Medium |
| NFM-CU | Copper smelting and electrorefining | Continuous | Smelting, electrochemical | 1 | Medium |
| NFM-ZN | Zinc electrowinning | Continuous | Electrochemical | 1 | High |

**Chemicals** (EU27 21 %, Belgium 39 %, Wallonia 19 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| CHM-STEAM* | Steam-driven chemical site: distillation, reaction, drying | Continuous | Steam | 3 | High through the utility: hybrid boilers, storage |
| CHM-CRACK | Steam cracking of naphtha and gas | Continuous | Direct-fired 500–1000 °C, steam, compression | 2 | Low |
| CHM-NH3 | Ammonia, nitric acid, fertilisers | Continuous | Reforming, compression, feedstock | 2 | Medium with electrolytic hydrogen |
| CHM-CL2 | Chlor-alkali electrolysis | Continuous | Electrochemical, steam | 3 | High |
| CHM-ASU | Air separation | Continuous | Compression | 3 | High: liquid product storage |
| CHM-MEOH | Methanol and synthesis-gas chemicals | Continuous | Reforming, compression | 1 | Low |
| CHM-POLY | Polymerisation | Continuous | Steam, extrusion, cooling | 2 | Low to medium |
| CHM-INORG | Inorganic bulk: soda ash, phosphates, pigments | Continuous | Calcination, steam | 1 | Low |
| CHM-FINE | Fine chemicals, pharmaceuticals, consumer chemicals | Batch | Steam below 200 °C, chilled water, clean rooms | 2 | Medium: batch timing |

**Non-metallic minerals** (EU27 13 %, Belgium 11 %, Wallonia 29 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| NMM-CLINKER* | Cement clinker | Continuous | Calcination and sintering above 1000 °C, process CO2 | 2 | Low |
| NMM-GRIND* | Raw-meal and cement grinding | Batch with silos | Mechanical | 3 | High |
| NMM-LIME* | Lime and dolime | Continuous | Calcination 500–1000 °C and above, process CO2 | 2 | Low |
| NMM-FLOAT* | Flat glass | Continuous, multi-year campaign | Melting above 1000 °C | 2 | Very low |
| NMM-CONT* | Container glass | Continuous | Melting above 1000 °C | 2 | Low: electric boost |
| NMM-WOOL* | Glass fibre, glass wool, stone wool | Continuous | Melting, curing | 1 | Low |
| NMM-BRICK | Bricks and roof tiles | Continuous | Tunnel kiln, drying | 2 | Low for the kiln, medium for drying |
| NMM-TILE | Tiles, sanitaryware, refractories | Continuous | Spray drying, roller kiln | 1 | Low |
| NMM-GYPSUM | Gypsum and plasterboard | Continuous | Calcining and drying below 200 °C | 1 | Medium |
| NMM-ASPHALT | Asphalt and concrete products | Daytime, seasonal | Drying, direct-fired | 1 | Shapes the profile |

**Paper, pulp, printing** (EU27 12 %, Belgium 6 %, Wallonia 9 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| PPP-PAPER* | Paper and board machine, with recovered-fibre preparation | Continuous | Steam for drying | 3 | Medium through the steam supply |
| PPP-KRAFT* | Chemical pulp with recovery boiler | Continuous | Steam from black liquor, lime kiln | 2 | Medium: back-pressure turbines |
| PPP-MECH | Mechanical pulp | Batch with pulp storage | Electric refiners | 1 | High, from literature |
| PPP-TISSUE | Tissue | Continuous | Steam and direct-fired hood | 1 | Low |

**Food, beverages, tobacco** (EU27 13 %, Belgium 17 %, Wallonia 18 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| FBT-SUGAR* | Beet sugar | Seasonal campaign | Steam for evaporation, pulp drying | 2 | Medium. Strong seasonality |
| FBT-POWDER | Milk and whey powder | Continuous | Evaporation, spray drying | 3 | Medium |
| FBT-DAIRY* | Liquid milk, cheese, butter | Daily batches | Heat below 100 °C, cold | 2 | Medium: hot water and ice storage |
| FBT-POTATO* | Potato products, frozen vegetables | Continuous | Frying, blanching, freezing | 2 | Medium |
| FBT-BREW | Malting, brewing, soft drinks | Batch | Steam below 200 °C, kilning, cooling | 2 | Medium |
| FBT-STARCH | Starch, milling, sweeteners | Continuous | Steam for evaporation and drying | 1 | Medium through the steam supply |
| FBT-OILS | Vegetable oils and fats | Continuous | Steam | 1 | Low |
| FBT-MEAT | Slaughtering and meat processing | Shifts | Hot water, refrigeration | 1 | Medium |
| FBT-BAKERY | Bakery, biscuits, confectionery | Shifts | Ovens 200–500 °C | 1 | Low |
| FBT-FEED | Animal feed and pet food | Shifts | Steam, drying | 1 | Low |
| FBT-COLD | Cold stores and freezing | Continuous | Refrigeration | 1 | High, from literature |

**Other sub-sectors** (EU27 28 %, Belgium 19 %, Wallonia 14 %)

| ID | Archetype | Regime | Main energy service | Tier | Expected flexibility |
|---|---|---|---|---|---|
| WOD-PANEL* | Wood-based panels | Continuous | Drying, hot pressing | 1 | Low |
| WOD-SAW | Sawmills, kiln drying, pellets | Shifts | Drying below 200 °C | 1 | Medium |
| MFG-METAL | Metal products: forging, heat treatment, surface treatment | Shifts | Furnaces, baths | 1 | Medium |
| MFG-MACH | Machinery and assembly | Shifts | Motors, compressed air, space heating | 1 | Low |
| MFG-AUTO | Vehicle assembly | Shifts | Paint-shop ovens, ventilation | 1 | Low |
| MFG-ELEC | Electronics and semiconductors | Continuous | Clean rooms, process cooling | 0 | Low |
| MFG-PLAST | Rubber and plastics processing | Shifts or continuous | Electric extrusion and moulding | 1 | Low |
| TXT-FINISH | Textile finishing | Shifts | Steam, drying | 0 | Low |
| MIN-QUARRY* | Quarrying | Daytime | Crushing, mobile plant | 1 | Medium |
| CON-SITE | Construction sites | Daytime, seasonal | Mobile machinery | 0 | None |

Target after the depth pass: 7 archetypes at tier 3, 17 at tier 2, 28 at tier 1, 3 at
tier 0.

**Unit operations, draft v0.**

| Family | Unit operations |
|---|---|
| Heat supply | Fuel boiler, combined heat and power, electric boiler, heat pump by band, vapour recompression, direct burner (gas, hydrogen, oxygen-fuel), resistance, induction, arc, plasma |
| Heat use | Evaporator, dryer (convective, spray, contact), distillation reboiler, pasteuriser, cooker and fryer, oven, kiln (rotary, shaft, tunnel, roller), melting furnace, reheating and heat-treatment furnace |
| Cold | Chiller, industrial refrigeration with cold store, cooling tower |
| Mechanical | Mill, crusher, compressor, pump, fan, refiner, extruder, compressed-air system |
| Electrochemical | Chlor-alkali, aluminium, zinc and copper cells |
| Storage | Steam accumulator, hot-water tank, high-temperature solid or molten-salt storage, ice storage, product and intermediate storage |
| Cross-cutting | Space heating and ventilation of halls, lighting |

---

## 6. What an archetype contains

### 6.1 Files

| File | Tier | Content |
|---|---|---|
| `archetype.yaml` | 0+ | Identity, mappings, functional unit, operating regime, recipe, parameters with provenance, variants, cached results |
| `dossier.md` | 0+ | Process description, flow sheet, sources read, values extracted with page references, open issues |
| `model.eescode`, `.sol` | 2+ | The thermodynamic model and its regression baseline |
| `operation.yaml` | 3 | Parameters of the operating model: capacities, storages, minimum loads, balancing window |
| `validation.md` | 0+ | Generated: checks passed, gaps |

Sketch of `archetype.yaml`. Values are left out on purpose.

```yaml
id: FBT-POWDER
name: Milk and whey powder
functional_unit: t powder
maps: {nace: C10.51, prodcom: [...], idees: FBT, bref: FDM, times_wal: IML}
tier: 2
regime: {type: continuous, hours_per_year: ..., season: milk_supply}
recipe:
  - {op: pasteuriser,  service: heat/<100/hot_water, per_fu: {value: ..., low: ..., high: ..., unit: MWh/t, source: ..., grade: B}}
  - {op: evaporator,   service: heat/100-200/steam,  per_fu: {...}}
  - {op: spray_dryer,  service: heat/200-500/direct, per_fu: {...}}
  - {op: motors,       service: work,                per_fu: {...}}
variants:
  - {id: base,     supply: {steam: gas_boiler, direct: gas_burner}}
  - {id: electric, replace: {evaporator: evaporator_mvr, steam: heat_pump_steam, direct: electric_air_heater}}
results: {}   # filled by the build, never by hand
```

### 6.2 The energy-service vector

Per functional unit, every archetype and every variant returns the same vector:

* heat by band (below 100, 100–200, 200–500, 500–1000, above 1000 °C) and delivery
  mode (hot water, steam, thermal oil, direct-fired, electro-thermal);
* cold by band (below −30, −30 to 0, 0 to 15 °C);
* work: motors, compressed air, pumps and fans;
* electrochemical work;
* lighting and auxiliaries; space heating;
* feedstock; process CO2;
* by-product fuels (black liquor, off-gases) and recoverable waste heat by band.

### 6.3 Provenance

Every number carries value, low, high, unit, source with page or table, date read,
reader (agent or person) and a grade.

| Grade | Meaning |
|---|---|
| A | Statistics, or measured plant data |
| B | BREF, peer-reviewed paper, official technology catalogue |
| C | Output of a model in the library, or a secondary source |
| D | Estimate |

The ranges are carried to the aggregate, so each export comes with an uncertainty
band.

### 6.4 Definition of done

| Stage | Done when |
|---|---|
| S1 Dossier | Process described. At least two independent sources for specific consumption. Every value has page and grade. Open issues listed |
| S2 Baseline | Service vector computed. Mass and energy balances close within 1 %. Specific consumption inside the BREF range, or the deviation explained |
| S3 Validation | Upscaled in the calibration and test geographies. Gap reported. CO2 check done where sites are mapped |
| S4 Decarbonisation | Each applicable option family (§9) has a variant, or a stated reason for its absence. Costs and maturity sourced |
| S5 Flexibility | Parameters of the reduced form given per variant, with their origin: computed, inherited or literature |
| S6 Export | Appears in the export tables. Regression test passes |

---

## 7. Data sources

Check column: **V** verified at the source while writing this plan; **R** opened by a
research agent, not re-checked; **L** listed, not opened. Full tables with links,
licences and formats are in the notes of Annex A.

### 7.1 Statistical targets

| Source | Used for | Access | Check |
|---|---|---|---|
| Eurostat `nrg_bal_c` | Final energy by sub-sector and carrier, 13 sub-sectors, 1990–2024 | Open, API | V |
| Eurostat `nrg_d_indq_n` | The same by NACE division, from 2017. 55 codes, but detail below two digits is mostly empty and there is no EU27 aggregate | Open, API | V |
| JRC-IDEES-2023 | End-use split per sub-sector and member state, physical output, 2000–2023. Already in the fork under `data/jrc_idees/` | CC BY 4.0 | V |
| AGEB Anwendungsbilanzen | Germany: end uses (process heat, motors, cooling) by branch, yearly to 2024. The only yearly open end-use balance found | Open, PDF | R |
| SPW energy balance of Wallonia | Branch by fuel, 2023 | Open, XLSX | V |
| Statbel, FPS Economy; Flemish and Brussels balances | Belgium and the other regions | Open | R |
| Hotmaps D2.3; Rehfeldt et al. 2018; Fleiter et al. 2025 | Heat by temperature band. Hotmaps and Rehfeldt are calibrated on 2012–2015; Fleiter is what upstream uses | Open, paper | R |
| Odyssee-MURE | Branch intensities, cross-check | Partly by subscription | R |

No open source gives a recent EU27 split of industrial heat demand by temperature.
The band split is therefore a result of the library, checked against older studies
and the German end-use balance.

### 7.2 Production volumes and sites

| Source | Used for | Access | Check |
|---|---|---|---|
| Eurostat PRODCOM | Production by product. Confidential cells are common for Belgium | Open | R |
| JRC-IDEES-2023 physical output | Tonnes for steel, aluminium, cement, glass, pulp, paper; indices elsewhere | CC BY 4.0 | V |
| Sector associations (steel, cement, lime, glass, chemicals, chlorine, paper, aluminium, sugar) | Production and benchmarks | Mixed | L |
| EU emissions trading register (EUTL, EEA) | Installations, activity codes, verified CO2. Belgium: 270 installations | Open | R |
| Welipro | Walloon installations with verified CO2 | Open | R |
| Global Energy Monitor trackers | Steel and cement plants. Already used upstream | Open, terms | R |
| Hotmaps and sEEnergies site databases | Sites, about 2015–2018. Used by PyPSA-Eur today | CC BY | L |
| European industrial emissions portal | Facilities and activities | Open | L |

### 7.3 Process data

| Source | Used for | Access | Check |
|---|---|---|---|
| BREFs (European IPPC Bureau) | Consumption ranges per process, techniques, emerging techniques | Open, PDF, re-use with attribution | R (index) |
| AIDRES | Energy and emissions per tonne, 16 products, with routes to 2050 | Open, XLSX | V |
| MIDDEN v0.4 | Dutch plants: flows, technologies, options | CC BY 4.0, ODS and JSON | V |
| Hotmaps D2.3, Table 11 | Heating and cooling benchmarks for 60+ processes | CC BY | R |
| US DOE bandwidth studies; EIA MECS 2022 | Sub-process consumption bands; end-use splits. US plants | Public domain | R |
| ProBas (German environment agency) | Process data sets | Free with attribution | R |
| ecoinvent 3.12 | Private cross-check of specific consumption | Licensed. No redistribution | R |

### 7.4 Decarbonisation options

| Source | Used for | Access | Check |
|---|---|---|---|
| Danish Energy Agency catalogues: industrial process heat, carbon capture | Cost, efficiency and temperature limits of boilers, heat pumps, vapour recompression, direct electric heating, capture | CC BY 4.0, PDF | R |
| IEA clean energy technology guide | Maturity by technology | Free, CSV | R |
| IEA heat pump programme, Annex 58 | High-temperature heat pumps: suppliers, temperatures | Report | R |
| Material Economics 2019; Agora Industry | Route menus and costs for steel, cement, chemicals | Reports | R |
| Madeddu et al. 2020; Marina et al. 2021 | Electrification potential; heat pump potential | Papers | R |
| MIDDEN, AIDRES | Options per plant and per product | As above | V |

### 7.5 Flexibility and load profiles

| Source | Used for | Access | Check |
|---|---|---|---|
| Kleinhans 2014; Zerrahn and Schill 2015; Gils 2016 | Reduced formulations | Open | R |
| Heitkoetter et al. 2021 and its data set | Parameters for German processes | Open | R |
| Kopernikus SynErgie; FfE | German potentials, 23 processes | Reports | R |
| Agora Industry 2025 | Thermal storage: cost, temperature, efficiency | Report | R |
| Elia adequacy and flexibility studies | Belgian assumptions on new industrial loads | Open, PDF | R |
| FfE normalised industrial load profiles | Hourly shapes by branch, Germany. Used upstream | Open | R |
| CREG study F2904 | 121 industrial customers on the Elia grid, 16.3 TWh in 2023, from 15-minute data. Aggregate only | Open, PDF | R |

There is no public hourly load by industrial branch for Belgium. Elia and Fluxys hold
it per customer, under contract.

---

## 8. Validation

### 8.1 Three levels

| Level | Check | Against |
|---|---|---|
| Unit | Specific consumption of the archetype | BREF range, plant data (MIDDEN), AIDRES, ecoinvent, thermodynamic minimum |
| Sub-sector | Sum of archetypes times production | Eurostat and IDEES, fuels and electricity separately |
| System | Whole industry; CO2; hourly shape | Eurostat total; verified emissions; measured aggregate load where it exists |

### 8.2 Calibration and test

* **Calibrate** on EU27, 2019. It is the last year before the pandemic and the gas
  crisis, and the industry reference year in the PyPSA-Eur configuration.
* **Test in space**: Germany and Belgium, 2019, with the same archetypes. Only the
  production volumes and the technology mix (route shares, fuel mix) change.
* **Test in time**: 2023. EU27 industry used 2 497 TWh against 2 795 in 2019 (IDEES).
  The archetypes must reproduce the drop from the change in production.
* **Apply** to Wallonia, with the regional balance and the TIMES base year.

Archetypes are not tuned per country. A country that does not fit is explained by its
technology mix or reported as a gap.

### 8.3 Indicators and thresholds

| Indicator | Definition | Proposed threshold |
|---|---|---|
| Coverage | Share of sub-sector energy in non-residual archetypes | At least 85 % |
| Closure gap | (archetypes − statistics) / statistics, per sub-sector | Within 10 % in calibration, 20 % in test |
| Total gap | Same, whole industry | Within 5 % |
| CO2 gap | Computed against verified emissions, mapped sites | Within 15 % |

The thresholds are proposals. They are fixed at the gate after the pilot.

### 8.4 What the statistics cannot do

A country gives about 13 numbers per year; the library has 55 archetypes. Statistics
cannot validate one archetype. Two answers:

* the unit-level checks, which are per archetype;
* variation across 27 countries and two years. Sub-sector energy regressed on
  production volumes gives a statistical estimate of specific consumption, independent
  of the engineering one. PRODCOM confidentiality limits it.

### 8.5 Licensed data

ecoinvent is used on a local copy. The scripts read it and report only deviations
("electricity per tonne within x % of the ecoinvent activity"). No ecoinvent value
enters the repository. The exact terms are to be read in the licence the group holds.

---

## 9. Decarbonisation options

### 9.1 Option families

| Family | Examples |
|---|---|
| Efficiency and heat recovery | Best available techniques, heat integration |
| Electrified utilities | Electric boiler, heat pump, vapour recompression |
| Electrified process core | Resistance, induction, arc and plasma furnaces; electric kilns and melters |
| Hydrogen | Fuel, reductant, feedstock |
| Biomass and waste fuels | Solid biomass, biomethane, refuse-derived fuel |
| Carbon capture | On process CO2; oxygen-fuel firing |
| Route change | Direct reduction with arc furnace, recycling, alternative binders |
| Hybrid supply | Two carriers in parallel on the same service |

Hybrid supply is listed as an option because it is the link to flexibility.

### 9.2 What a variant holds

* the substitution in the recipe, and where it applies (share of capacity, retrofit or
  new build);
* the service vector after substitution, computed;
* investment, fixed cost, lifetime;
* maturity and earliest year;
* constraints: temperature limit, product quality, grid connection.

### 9.3 Rules

* A variant is defined at unit-operation level whenever possible. "Steam up to 200 °C
  from a gas boiler" has the same alternatives in every archetype.
* Costs are stored in the format of the PyPSA `technology-data` tables, so mode B
  reads them the usual way.
* Each variant is mapped to its TIMES-Wal technology where one exists (the electric
  boiler variant of CHM-STEAM is `ICHSTMELC01`). The mapping also shows what TIMES
  lacks: it selects no industrial heat pump today.

---

## 10. Flexibility

### 10.1 Mechanisms

| Mechanism | Example | Kind | In PyPSA |
|---|---|---|---|
| Batch timing | Arc furnace, batch reactor | Process | Virtual storage |
| Intermediate product storage | Cement silo, pulp tower, liquid oxygen | Process | Virtual storage |
| Thermal inertia | Cold store, furnace holding | Process | Virtual storage with losses |
| Shedding | Electrolysis cell line | Process | Generator at a cost |
| Thermal storage | Steam accumulator, hot-water tank, high-temperature storage | Utility | Store on a heat bus |
| Hybrid supply | Electric boiler beside a gas boiler | Utility | Two links on a heat bus |
| Over-capacity | Larger electric boiler than the average load | Utility | Extendable link |

Hybrid supply differs from the others: it has no duration limit. Its cost is the fuel
and its CO2, and it lasts as long as the fuel boiler and its connection are kept.

### 10.2 The reduced form

After Kleinhans (2014) and Heitkoetter et al. (2021). One flexibility class is a
buffer around a baseline:

```
L0(t)   baseline load of the class                                 [MW]
Λ       installed capacity of the class                            [MW]
Δt      longest time energy may be advanced or delayed             [h]
g_dec, g_inc   lowest and highest load as a share of capacity      [-]

load        g_dec·Λ  ≤  L(t)  ≤  g_inc·Λ
buffer      e(t) = e(t−1) + (L(t) − L0(t))·1h
            −∫[t−Δt, t] L0   ≤   e(t)   ≤   ∫[t, t+Δt] L0
```

In PyPSA this is a `Store` with time-varying `e_min_pu` and `e_max_pu`, a `Link`
whose rating is `g_inc·Λ` and whose `p_min_pu` is `g_dec/g_inc`, and the baseline as a
`Load` behind the link. It is the pattern `add_EVs` already uses. Losses and an
activation cost are added where the process has them. Shedding is a `Generator` on the
same bus with a marginal cost and an annual energy limit.

### 10.3 The test protocol

Applied identically to every operating model (tier 3). The operating model is a small
linear programme: hourly throughput of each unit operation, storage levels, carriers
used; capacities, minimum loads, ramps; a production target over a balancing window
(day, week or campaign).

1. **Reference.** Operation at a flat price. This is the baseline `L0(t)`.
2. **Step tests.** Largest reduction, and largest increase, that can be held for
   0.25, 1, 4, 8, 24 and 72 h with the production target met.
3. **Recovery.** Energy and time needed to return to the reference state.
4. **Price tests.** Cost-optimal operation against hourly price series: Belgian
   day-ahead prices of 2019 and 2023, and nodal prices of a PyPSA-Wal 2050 run.
5. **Fit.** The parameters of §10.2 that best reproduce steps 2 and 4. If the error
   stays high, the archetype is split into two classes, a fast small one and a slow
   large one.

The fit error is reported with the parameters. Steps 2 and 3 do not depend on prices,
which limits the circularity of fitting flexibility against prices it will change. A
final check closes the loop: PyPSA is run with the reduced form, its prices are fed
back to the operating models, and the two dispatches are compared.

### 10.4 Parameters delivered per archetype and variant

| Parameter | Unit |
|---|---|
| Baseline profile | Normalised hourly series |
| Capacity relative to average load | – |
| Lowest and highest load | Share of capacity |
| Shift time Δt | h |
| Equivalent storage capacity | Hours of average load |
| Losses: standing and per cycle | % per hour, % |
| Activation cost | €/MWh shifted |
| Sheddable share, its cost, its annual limit | %, €/MWh, h per year |
| Share of heat that can switch carrier, and to which | % |
| Enabling investment | €/kW, €/kWh |
| Notice and ramp time | min. Kept as information; PyPSA is hourly |
| Origin | Computed, inherited or literature |

### 10.5 Lower tiers

* Tier 2 and tier 1 inherit the parameters of their unit operations and of their
  operating regime. A steam system has the same options wherever it is.
* Tier 0 takes literature values. Reported by the research note, to be re-read at the
  source before use: shift times of 2–4 h for cement mills, pulping, paper and air
  separation in Germany; ±25 % for up to 48 h for a modulated aluminium smelter;
  steam storage at 100–300 €/kWh installed.

### 10.6 Aggregation

Summing power and energy over loads with different shift times overstates what the
sum can do. The literature documents it. Rules:

* aggregate inside classes of similar shift time (up to 2 h, 2–8 h, 8–48 h, longer),
  never across;
* keep shedding in separate cost tiers;
* keep hybrid supply out of the storage classes;
* check each aggregate against the sum of its members on the price tests.

### 10.7 What we expect to find

Stated now so that the pilot can contradict it.

* Utility flexibility outweighs process flexibility in a decarbonised system.
* Electric boilers are flexible; heat pumps run as base load unless they have storage,
  because of their investment cost.
* Continuous high-temperature processes offer close to nothing.
* Batch electric and electrochemical processes offer a lot, for hours, not days.
* Hybrid supply is the only large long-duration option, and its availability is a
  question of keeping gas boilers and their network.

---

## 11. Aggregation and the PyPSA-Eur interface

### 11.1 Export tables

| Table | Content | Mode |
|---|---|---|
| `industry_demand` | Node × carrier, annual | A |
| `industry_services` | Node × sub-sector × band and delivery mode, annual | B |
| `industry_profiles` | Node × carrier or service × hour, normalised | A, B |
| `industry_flexibility` | Node × class: parameters of §10.4 | A, B |
| `industry_supply_options` | Technology × band: efficiency and cost | B |

The export is a set of files. PyPSA-Eur does not import the library.

### 11.2 From archetypes to nodes

Sites from the emissions trading register are mapped to archetypes by activity code
and NACE class, and scaled by verified emissions or capacity. Energy not carried by
registered sites is distributed with the existing keys. Compared with the Hotmaps
database used today, the register is current and yearly.

### 11.3 Mode A in the fork

* The hourly profile replaces the scalar `p_set` in `add_industry`.
* The flexible share of industry electricity moves to a class bus with a store,
  following `add_EVs`.
* Shedding is a generator on that bus.
* All of it is behind a configuration switch that is off by default. Existing runs do
  not change.

For Wallonia, TIMES gives the technology mix. Two pieces are missing and are part of
milestone M1:

* an export of TIMES energy flows **by process** from the `.vd` file;
* the mapping from TIMES processes to archetype variants.

With them, each megawatt-hour of the 24.4 TWh inherits the profile and flexibility of
its process.

### 11.4 Mode B on upstream

Mode B needs the three upstream options of §2.2, so the fork must first be brought to
v2026.11. The library then provides what upstream leaves open:

* heat demand per band as useful heat, per sub-sector, from the archetypes;
* the band below 100 °C on industrial buses of its own;
* thermal storage per band where the delivery mode allows it;
* process flexibility classes;
* profiles for heat as well as electricity.

The intent is to contribute this upstream rather than keep it in the fork.

### 11.5 The result to show

Three runs of PyPSA-Wal for 2050: flat industry (today), profiles only, profiles with
flexibility. Compared on system cost, peak residual load, curtailment and backup
capacity. This is the headline result of the programme.

---

## 12. Library architecture

Working name: `industry-archetypes`.

```
taxonomy/          archetype registry and mappings (NACE, PRODCOM, IDEES, ETS, BREF, TIMES-Wal)
unit_operations/   one folder per unit operation: data sheet, model, baseline, README
archetypes/        one folder per archetype (§6.1)
statistics/        retrieval scripts and tidy tables
sites/             site registry with archetype assignment
validation/        upscaling and gap reports
flexibility/       operating models, test protocol, fit
export/            PyPSA-Eur tables
tools/             CoolSolve runner, index builder, dashboard
```

* One Python package. No workflow manager until the build is slow enough to need one.
* **CoolSolve runner**: copies a model and the files it includes to a temporary
  folder, writes the parameters as a lookup table, runs the command line, reads the
  `.sol` file. Nothing is duplicated in the repository.
* **Generic unit operations** are also proposed to the CoolSolve Library under a new
  top category, where they get its regression tests and become available to every
  CoolSolve user. Archetypes, data and Python stay in the new repository.
* **Dashboard**: one generated page, as in the CoolSolve Library: tier, stage,
  coverage, gap and provenance grades per archetype.
* **Licences**: an open licence for the code and CC BY 4.0 for the data. The open
  sources of §7 allow it. ecoinvent and EXIOBASE values never enter.

---

## 13. Working method with agents

### 13.1 Unit of work

One archetype at one stage is one agent session. The dossier is its memory. The
orchestrator keeps the status table, not the content.

### 13.2 Roles

| Role | Does | Model |
|---|---|---|
| Harvester | Reads sources, fills the dossier (S1) | Fast, low cost |
| Modeller | Recipe, model, variants, operating model (S2, S4, S5) | Strongest available |
| Reviewer | Re-opens the cited pages, re-runs the model, signs or rejects | A different model family from the modeller |
| Orchestrator | Plans, dispatches, merges, updates the dashboard | – |
| Person | Gates, and review of the largest archetypes with sector experts | – |

### 13.3 Rules

* No number without a source and a page. "Not found" is a valid result. Nothing is
  filled from memory.
* Agents write to files and return short summaries.
* Every model checks its own mass and energy balances.
* The reviewer re-opens every source behind a number that carries more than 5 % of an
  archetype's energy.
* The closure against statistics is the last line of defence.

The research notes behind this plan were produced under the first two rules. Checking
about ten of their load-bearing items at the source found two slips (a miscount and a
unit), since corrected in the notes, and no invented source among the items checked.
Some agents could not open paywalled papers and said so.
This is the error rate to plan for, and the reason for the reviewer.

### 13.4 Measuring

The pilot records time, tokens and iterations per archetype and stage. The budget of
the breadth and depth passes is set from these measurements, not from the estimates
of §14.

---

## 14. Milestones and decision gates

Durations are estimates, not derived from measured throughput.

| # | Milestone | Deliverables | Gate | Weeks |
|---|---|---|---|---|
| M0 | Plan agreed | This document, decisions of §16 | G0: choices D1–D14 | – |
| M1 | Foundations | Repository and schema. Statistical target tables (Eurostat, IDEES, Walloon balance). Coverage ranking and archetype list v1. CoolSolve runner and agent guide. TIMES export by process. Site registry v0 | G1: archetype list and tier targets frozen | 4–6 |
| M2 | Pilot | Four archetypes through all six stages. One of them written in CoolSolve and in Python. Test protocol run on two. Mode A tested in PyPSA-Wal | G2: language (D3), schema, thresholds, flexibility parameters; measured effort | 6–8 |
| M3 | Breadth pass | All archetypes at tier 0 or 1. Unit-operation catalogue with default flexibility. Closure report for EU27, Germany, Belgium, Wallonia. Export v1 | G3: coverage and residual per sub-sector; first comparison of flat and profiled industry | 8–10 |
| M4 | Depth pass, baseline | Tier 2 for 24 archetypes. Validation in space and in time. CO2 check | – | 10–12 |
| M5 | Decarbonisation | Variants for all archetypes of tier 1 and above. Cost table. TIMES-Wal mapping. Overlaps M4 | G4: variants reviewed | 8–10 |
| M6 | Flexibility | Tier 3 for 7 archetypes and their variants. Parameters for all. Aggregation rules checked | G5: fit errors accepted | 10–12 |
| M7 | Integration | Mode A with TIMES in PyPSA-Wal. Mode B on upstream. The three-run comparison | – | 6–8 |
| M8 | Release | Version 1.0 of code and data, archived. Data paper and methods paper. Contribution to PyPSA-Eur | – | 4–6 |

About 12 to 16 months in total with M4 and M5 overlapping. The first usable export is
at M3, after 4 to 6 months.

**Proposed pilot archetypes.**

| Archetype | Why |
|---|---|
| CHM-STEAM | Largest electrification item in Wallonia. Tests the generic, utility-driven archetype on which the long tail depends |
| FBT-POWDER, or FBT-POTATO | Low-temperature heat, heat pumps and vapour recompression. Tests CoolSolve where it is strongest |
| STL-EAF | Batch and electric. Tests process flexibility and the operating model |
| NMM-LIME, or NMM-CONT | High temperature, solids, process CO2. Tests CoolSolve where it is weakest |

**First two weeks of M1.**

1. Statistical target tables, from the scripts already used for §2.4.
2. Archetype list v1, with IDEES rows and Walloon branches mapped.
3. Schema of `archetype.yaml`, tried on the four pilot archetypes at tier 0.
4. CoolSolve runner and the agent guide.

---

## 15. Risks

| Risk | Answer |
|---|---|
| Agents invent or misread numbers | Provenance rules, reviewer of another model family, closure |
| The bottom-up does not close: double counting of on-site heat and power, boundary between industry and energy branch | Explicit boundary conventions; residual archetype; gap reported |
| PRODCOM confidentiality, worst for Belgium and chemicals | Capacities from the emissions register and trackers; IDEES output; associations |
| Temperature and end-use data are old | German end-use balance as anchor; band split treated as a result with a range |
| No public industrial load profiles in Belgium | Request aggregates from Elia, CREG or SPW; FfE profiles as fallback |
| Flexibility cannot be checked against observation | Literature ranges; CREG's 15-minute aggregate as evidence of today's response |
| The reduced form overstates aggregate flexibility | Classes by shift time; check against members |
| CoolSolve gaps: solids, command line | Pilot gate; Python fallback per unit operation |
| Upstream keeps moving. It added three industry options in one release | Interface as files; align on upstream bands; contribute early |
| The fork is far from upstream | Mode A first; decide when to rebase |
| Scope creep over 55 archetypes | Tiers; promotion criteria; fixed list after G1 |
| Licensed data leak into the repository | Never stored; checked at review |
| Overlap with VITO GALILEO | Contact before M2 |

---

## 16. Decisions needed

1. **Language (D3).** Accept "hybrid, CoolSolve written directly, confirmed after the
   pilot"? Are the small CoolSolve additions (parameters on the command line, solution
   values in JSON) worth doing now?
2. **Repository.** Name, organisation, licences.
3. **Reference years (D6).** 2019 for calibration, 2023 for the test.
4. **Pilot archetypes.** The four of §14, and which alternative in the two pairs.
5. **ecoinvent.** Which version and in what form is it available (files, Brightway
   project)?
6. **Fork.** When to bring PyPSA-Wal to upstream v2026.11. Mode B depends on it.
7. **TIMES.** Can the TIMES team export flows by process, and is feedback to TIMES
   wanted (heat pumps)?
8. **Contacts.** Elia, CREG or SPW for aggregate load profiles; VITO for GALILEO;
   sector federations for expert review.
9. **Means.** Which models for the modeller and reviewer roles, and how much review
   time per gate.

---

## 17. Progress log

| Date | What |
|---|---|
| 3 Dec 2026 | Plan skeleton. Six research notes commissioned and received. Key items re-checked at the source. JRC-IDEES-2023 coverage ranking extracted. Plan v0.2 written. |

---

## Annex A. Research notes

All in [`industrial-processes/`](industrial-processes/).

| Note | Content | Re-checked at the source |
|---|---|---|
| [`current-industry-representation.md`](industrial-processes/current-industry-representation.md) | Industry in the fork and in the TIMES soft-link, with line numbers and hooks | Function locations. Absence of the upstream options in the fork |
| [`coolsolve-assessment.md`](industrial-processes/coolsolve-assessment.md) | CoolSolve and its library for process models | Library counts, `$INCLUDE` rule, parametric REST route, absence of an agent guide. Not re-run: the command-line test |
| [`sources-statistics-taxonomy.md`](industrial-processes/sources-statistics-taxonomy.md) | Statistical sources, taxonomies, BREF list | Eurostat totals and shares, recomputed. The NACE table, whose detail is thinner than the note suggests |
| [`idees-coverage.md`](industrial-processes/idees-coverage.md) | JRC-IDEES-2023 by sub-sector and end use, ranking, specific energy. Extraction script appended | Totals against Eurostat (0.2 % apart). Three rows re-read from the workbook |
| [`sources-process-data.md`](industrial-processes/sources-process-data.md) | Process data, existing models, decarbonisation sources, tools | AIDRES and MIDDEN pages. Upstream PyPSA-Eur options |
| [`sources-flexibility.md`](industrial-processes/sources-flexibility.md) | Parameters per process, formulations, indicators, load profiles | Nothing: the publisher and Elia blocked downloads. Parameters are to be re-read before use |
| [`belgium-wallonia.md`](industrial-processes/belgium-wallonia.md) | Regional statistics, site inventory, Belgian studies, measured data | The Walloon 2023 balance. The site inventory is partial and not re-checked |
