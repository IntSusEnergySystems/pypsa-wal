# scen_central_flat_res_costs — renewable costs (biogas included) flat at their 2025 value (NIC6, 1 h, weather 2010)

**Status (18 Oct 2026): solved 4/4 optimal, landed, pypsa2html published. Compared with the new central (its log §7). §11 critical review and cost-path analysis written 18 Oct. Committed.**
Operator: Claude desktop agent, office computer, on S. Quoilin's instruction. Sister run: [`2026-10-17_scen_central_new_costs_pv65_2010_1h.md`](2026-10-17_scen_central_new_costs_pv65_2010_1h.md).

## 1. Identification
Scenario `scen_central_flat_res_costs`, results `results/walloon/scen_central_flat_res_costs`. HEAD `fba412b7` (+ comment-only edits, committed after). Merged with origin/development_plan `442f437b` (updated learning-curve costs) the same morning. TIMES export `scen_central_v1_3gw_261009_0910.vd`, as the central.

## 2. Goal
What if renewable technologies stopped getting cheaper after 2025? One change against the new central (`scen_central`, ground PV 6.5 GW, updated costs): **investment, FOM, VOM, fuel and lifetime of the renewable technologies are held at their 2025 value in every horizon.**

## 3. Parameters
* New file `data/walloon/custom_costs_scen_central_flat_res_costs.csv`, **generated** by `scripts/walloon_scripts/build_flat_res_costs.py` from `custom_costs.csv` and the technology-data 2025 table (`data/costs/archive/v0.14.0/costs_2025.csv`); scenario key `costs.custom_cost_fn`. `test/test_flat_res_costs.py` (10 tests; fails on a stale file).
* Technologies: onwind, offwind (+ AC/DC/float stations and connections), solar, solar-rooftop (+ commercial, residential), solar-utility (+ single-axis tracking), hydro, ror, geothermal, central geothermal heat source, central/decentral solar thermal, biogas, biogas CC, biogas upgrading, biogas manure, biogas plus hydrogen. **Not frozen:** solid-biomass plants, heat pumps, storage, electrolysis, grids (conversion/storage technologies). The list is `FLAT_TECHNOLOGIES` in the script.
* Lifetime is frozen too: technology-data lengthens some lifetimes with the year (central geothermal 25 -> 30 years), which would otherwise lower the annuity (first version of the test caught it).
* Test through `prepare_costs`: for 2030/2040/2050 only the listed technologies differ from the central table, and each equals its 2025 value; the 2025 tables are byte-identical (`costs_2025_processed.csv`, same md5).
* **Known quirk, not caused by this scenario:** the generators of the base electricity network (`base_s_adm_elec.nc`) take their marginal cost from the table of `costs.year` (**2050**), not from the horizon. So the central carries the learned 2050 onshore-wind VOM (1.623 EUR/MWh) in every horizon, while this scenario carries the frozen 1.9035. Result: the 2025 LPs differ (8 onwind generators, `marginal_cost` only) and the 2025 objective is **+6.5e7 EUR (+0.02 %)** above the central although the 2025 cost tables are identical.

## 4. Execution
Local prepare of both runs (`batch_20261016_scripts/prepare_0617.sh`, 8 GB cap, 112 steps, 10:13, peak 6.1 GB). Push, then one orchestrator for both scenarios: `REMOTE=nic6 RUN_NAME="scen_central scen_central_flat_res_costs" ./cluster/nic5.sh solve` (40 cores / 75 000 MB, Gurobi 32 threads, 6 h limit), launched 10:35. Old `scen_central` tree archived first (`results/_archive_20261017/scen_central_13gw_pre_costs_update`, NIC6 `pypsa-wal-archive/20261017/`).
Chain `chain_0617b.sh`: wait for 4/4 optimal, `land_0617.sh` (pull, postprocess, ptx_report, review_run, heat fidelity), `publish_0617.sh B` (pypsa2html report, hub, Sankeys, rsync). All local steps under `cluster/capped.sh`, one at a time (shared flock), per `run_from_office_computer.md` §7.

## 5. Timings (sacct)
2025 1:16:55, 2030 35 min, 2040 27 min, 2050 27 min (flat solved at about the same speed as the central). Chain solved 10:35 -> 13:27.

## 6. Resources
Solve `MaxRSS`: 54-61 GB of 73 GiB requested (2030 the largest, 60.8 GB). Local: prepare 6.1 GB, postprocess 3-5 GB, review 5.7 GB, ptx 3.9 GB, html 3.4 GB peak (91 pages, 2 min). `/` was at 82 % (other projects' `/tmp` data) during the run; nothing of this run writes there (TMPDIR on the mount).

## 7. Results
`Optimal objective`: 2025 3.35401688e11 · 2030 3.76754206e11 · 2040 2.68693309e11 · 2050 **3.04947826e11**.
BEWAL (GW installed / TWh), from the solved networks:

| | 2030 | 2040 | 2050 |
|---|---|---|---|
| ground PV | 0.91 / 0.87 | 6.39 / 6.20 | **6.50** / 6.31 (cap) |
| rooftop PV | 4.71 / 4.52 | 11.10 / 10.77 | 11.98 / 11.62 (= TIMES floor) |
| onshore wind | 3.97 / 8.75 | **6.50** / 14.97 | **6.50** / 14.97 (potential cap) |
| offshore | 0 | 0 | 0 |

Whole model (6 countries), GW: onwind 200 / 183 / 255, solar 355 / 336 / 592, offwind 111 / 167 / 283 (2030 / 40 / 50).
Comparison with the new central: [`2026-10-17_scen_central_new_costs_pv65_2010_1h.md`](2026-10-17_scen_central_new_costs_pv65_2010_1h.md) §7. Objective above the central: 2025 +0.02 % (artefact, §3), 2030 +0.61 %, 2040 +1.6 %, **2050 +5.7 % (+1.64e10 EUR)**.
`review_run.py`: 170 PASS / 30 INFO / 14 WARN / 9 FAIL = the nine known foreign-nuclear rows (F11). Heat-profile fidelity residual 2.05e-6 TWh.

## 8. Publication
https://pypsa.squoilin.eu/scen_central_flat_res_costs_20261017/ (hub, pypsa2html, Sankey: HTTP 200). S3 / Explorer: not uploaded (not asked).

## 9. Issues and fixes
1. **Postprocess pulled the pypsa2html report in.** Since the merge of origin/development_plan the hub target (`html/index.html`, requested because `TIMES_SANKEY=1`) depends on `generate_html_report`, so `nic5.sh postprocess` started an HTML build under the plain 10 GB cap and the Snakemake run died before `network_cost_report.py` (0 of 3 network-cost CSVs). Fix: `land_0617.sh` sets `TIMES_SANKEY=0`; the publish phase builds hub, Sankeys and report under their own caps. The aborted attempt was killed by PID and the tree re-landed.
2. **`summary.json`.** The merged `rules/pypsa2html.smk` declares `html/pypsa/summary.json` as an output; the installed pypsa2html (`26305ed`) writes it to `html/pypsa/summaries/<scenario>/`. The hub dry run then planned a second report build and the safety check aborted the publish. Fix in `publish_0617.sh` (step 1b): copy the summary up one level and `snakemake --touch` the report rule (runs nothing). Not fixed in the repo: the rule and the library disagree on the path (to settle with the pypsa2html author).
3. The central's 2040 solve stalled on plain settings and was solved with NumericFocus (central log §9.1). This scenario solved on plain settings in every horizon.

## 10. Follow-ups
* The comparison with the central is in its log (objectives, BEWAL and model-wide capacities); costs by technology and prices are not analysed.
* Solid-biomass conversion plants are not frozen; extend `FLAT_TECHNOLOGIES` if they should be.
* Settle the `summary.json` location (item 9.2) and the `costs.year = 2050` marginal-cost quirk (item 3 above) with the model owners.
* **§11 (18 Oct):** the run is sound. Frozen renewable costs add +2.3 / +5.6 / +21.6 bn EUR/yr (2030 / 40 / 50) to the six-country system, almost entirely as a price effect on the same fleet. Total VRE capacity is unchanged; the mix shifts to onshore wind and the carbon price rises. In Wallonia only 2040 ground PV and 2050 rooftop move; prices rise by about 15 EUR/MWh. Steep / central / flat comparison in R1–R4.

## 11. Critical review

**Reviewed by / date:** Claude desktop agent (Opus 5.5) for S. Quoilin, 18 Oct 2026, home computer, trees pulled from NIC6. Scripted half: `review_run.py --full`. Judgement half: recomputed from the solved networks of three runs that differ only in the renewable cost path:

| label | tree | cost of PV / onshore / offshore / biogas after 2025 |
|---|---|---|
| **steep** | `scen_central_pv65` (16 Oct, [log](2026-10-16_scen_central_pv65_2010_1h.md)) | learning curve of 5 Sep (DEA 2022 slope via technology-data) |
| **central** | `scen_central` (17 Oct, [log](2026-10-17_scen_central_new_costs_pv65_2010_1h.md)) | DEA Aug 2026 slope for PV and onshore (`442f437b`); offshore and biogas plant as steep (biogas upgrading 2030 −6 %) |
| **flat** | this run | every listed technology held at its 2025 value |

Steep and central differ by `442f437b` only (same 6.5 GW cap, same code otherwise; the `configs/` differ only by the name of the identical potentials file). Central and flat differ by one config key, `costs.custom_cost_fn`. The run-level review of the central (provenance, soft link, TIMES balance) is its §11 and is not repeated here.

**Headline counts:** 197 PASS · 30 INFO · 14 WARN · 10 FAIL (`--full`): the nine F11 foreign-nuclear rows and the `--full` false positive on the empty 2025 BEWAL `H2` bus (central §11). No provenance FAIL: all four snapshots are identical apart from `planning_horizons`.

| Level | Verdict |
|---|---|
| 0 provenance | pass: one key differs from the central; the transferred demand and heat files are byte-identical (`wallon_demands_*`, `heating_targets_*`, `road_transport_*_shares`, `heating_capacities_*`, `natural_charging_shape_*`). Other resource differences are cosmetic: set ordering in a string column of `powerplants_s_adm.csv`, transport files equal to 2e-16, and four stale 24 Sep `ev_charging_mode_split_*` files in the central tree that the current code no longer writes |
| 0b commit intent | pass (table below) |
| 1 solve | pass: plain settings in every horizon (514 / 214 / 203 / 181 barrier iterations). The central's 2040 used NumericFocus, so 2040 comparisons carry that caveat (central R4b) |
| 2 TIMES soft link | pass: identical to the central; 2050 biomass-boiler shortfall 0.72 TWh_th (36 % of the pinned heat, central 44 %) |
| 3 accounting identities | pass (the H2 2025 false positive) |
| 4 constraint compliance | pass; in 2040 the BEWAL PV build-rate limit binds (R3) |
| 5 realism | pass with caveats: ground PV +548 MW/yr 2030 → 2040 (central +497) |
| 6 prices / costs | pass with caveats: one hour at −0.29 EUR/MWh in 2030, at barrier-tolerance size (the central's minimum that year is +0.003), so the checklist's "never below zero" (level 6) no longer holds to the letter |
| 7 TIMES consistency | **on cost slope this run, not the central, is the one that matches the TIMES export** (central R1); BEWAL 2050 rooftop sits on the TIMES capacity (R3) |
| 8 robustness | the comparison is itself the robustness test (R1–R4) |

### Commit intent (level 0b)

Code `fba412b7` + comment-only edits (`c14a7a26`). Commits before it: see the central §11.

| commit | class | intended behaviour | observable | |
|---|---|---|---|---|
| `fba412b7` `custom_costs_scen_central_flat_res_costs.csv` generated by `build_flat_res_costs.py` | config / data | investment, FOM, VOM, fuel and lifetime of `FLAT_TECHNOLOGIES` at their 2025 effective value; nothing else changes; 2025 tables identical | `costs_<y>_processed.csv` against the central: 2025 byte-identical; 2030–2050 differ only on biogas (+ CC, manure, plus hydrogen, upgrading), central geothermal heat, offwind (+ float, stations, connections from 2040), onwind and the solar family. In the networks, the capital-cost change sits only on the frozen carriers (zero on every other carrier); BEWAL onwind-2050 annuity 166.6 k EUR/MW/yr = the 2025 value. The 2025 objective is +6.5e7 (+0.02 %), entirely the base-network onshore VOM (central R5) | pass |

### Findings

**R1. Freezing renewable costs at 2025 costs the six-country system 2.3 / 5.6 / 21.6 bn EUR/yr more in 2030 / 2040 / 2050. Almost all of it is the same fleet bought at a higher price; re-optimising saves next to nothing.**

Unit costs (EUR/kW investment; in brackets, the network annuity of the BEWAL vintage in k EUR/MW/yr, grid connection included):

| 2050 vintage | steep | central | flat | flat / central (annuity) |
|---|---:|---:|---:|---:|
| utility PV | 325 (56.0) | 407 (65.4) | 526 (77.3) | 1.18 |
| rooftop PV | 549 (66.1) | 681 (80.1) | 920 (102.1) | 1.27 |
| onshore wind | 1 296 (150.2) | 1 335 (154.0) | 1 450 (166.6) | 1.08 |
| offshore wind (turbine; connections frozen too) | 1 916 | 1 916 | 2 224 | 1.18 |
| floating offshore | 1 987 | 1 987 | 2 955 | 1.46 |
| biogas plant | 1 223 | 1 223 | 1 548 | 1.27 |

System cost, whole model, bn EUR/yr. "Annualised" = annuity × capacity of every component of every vintage + operating cost, from the networks. The Gurobi objective counts only the capacity built in that horizon (§7):

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| annualised, steep | 545.89 | 543.74 | 473.52 | 513.56 |
| annualised, central | 545.89 | 545.31 | 475.80 | 520.46 |
| annualised, flat | 545.96 | 547.61 | 481.37 | **542.10** |
| flat − central | +0.07 | +2.31 (+0.4 %) | +5.57 (+1.2 %) | **+21.64 (+4.2 %)** |
| central − steep | 0 | +1.57 | +2.28 | +6.90 |
| objective, flat − central | +0.07 | +2.30 | +4.25 | +16.40 |

Decomposition of flat − central, bn EUR/yr: the **price effect** is the central's own fleet (all vintages, central dispatch) priced at the flat unit costs, matched asset by asset; what remains is re-optimisation and path dependence:

| | 2030 | 2040 | 2050 |
|---|---:|---:|---:|
| offshore wind (turbines + connections) | +1.04 | +3.77 | **+12.36** |
| ground PV | +0.49 | +0.80 | **+5.26** |
| onshore wind | +0.51 | +0.70 | +1.90 |
| biogas (plant, upgrading) | +0.15 | +0.20 | +1.53 |
| rooftop PV (BEWAL only) | +0.02 | +0.14 | +0.20 |
| operating cost (onshore VOM, biogas) | +0.12 | +0.12 | +0.41 |
| **price effect** | +2.32 | +5.73 | +21.65 |
| re-optimisation (Δ − price effect) | −0.01 | −0.16 | −0.01 |

Steep → central is the same picture: 2050 +6.90 = +6.89 price effect (ground PV 6.17, onshore 0.53, rooftop 0.20) and ≈ 0 re-optimisation (−0.22 in 2040).
*Reading.* The model does change its mix (R2), but those changes are worth ≤ 0.2 bn/yr out of a 21.6 bn gap: the cost surface is nearly flat in the direction of the VRE mix. The cost of slower learning is ~4 % of the 2050 system cost, and it is paid, not avoided. Integrated over 2025–2050 with pypsa2html's horizon weights (5/10/10/10 years, undiscounted), that is ≈ 0.3 trillion EUR for the six countries; quote only as an order of magnitude (checklist: cumulative figures depend on the weighting).

**R2. Total renewable capacity does not fall when costs are frozen: the CO2 cap holds it up. The mix shifts towards the technology that learns least (onshore wind), and gas-CCS and hydrogen storage grow a little.**

Whole model, 2050 (2040 in brackets), GW:

| | steep | central | flat |
|---|---:|---:|---:|
| onshore wind | 211 (177) | 216 (176) | **255** (183) |
| offshore wind | 292 (168) | 306 (176) | **283** (167) |
| ground PV | 699 (371) | 609 (336) | 592 (336) |
| rooftop PV (Belgium only) | 21.0 (17.2) | 13.0 (11.2) | 12.0 (11.2) |
| **all VRE** | 1 223 (733) | **1 144** (699) | **1 142** (698) |
| VRE generation, TWh | 2 411 | 2 400 | 2 385 |
| onshore curtailment | 21.1 % | 19.5 % | 14.1 % |
| gas CCGT CC | 2.3 (0.2) | 6.9 (1.2) | 8.9 (2.1) |
| gas CCGT / OCGT | 26.0 | 27.3 | 28.6 |
| batteries, GW / GWh | 159 / 1 320 | 150 / 1 301 | 152 / 1 358 |
| electrolysis, GW_in / H2 store, GWh | 64.6 / 3 015 | 63.6 / 3 031 | 66.0 / 3 884 |
| nuclear (capped) | 86.8 | 86.8 | 86.8 |

* **Central → flat.** The same 1.14 TW of VRE, delivering 15 TWh less (−0.6 %). Onshore +38 GW (DE +19.4, NL +16.4, GB +2.9) replaces offshore −23 GW (NL −9.1, GB −6.8, DE −4.3, FR −3.1) and ground PV −17 GW (DE −12.8, GB −4.7). Freezing hits onshore least (its annuity rises 8 %, against 18 % for offshore and PV), so onshore gains share. With less offshore, less onshore is curtailed (14 % instead of 20 %), so the onshore build is partly recovered energy. Gas-CCS +2 GW (+5.5 TWh), unabated gas +1.3 GW (+3 TWh), H2 storage +28 %.
* **Steep → central.** The flatter PV curve removes 90 GW of ground PV and 8 GW of Belgian rooftop. Offshore (+14 GW, its learning unchanged), CCGT CC (+4.6 GW) and fewer batteries (−9 GW) replace them. VRE energy hardly changes (−12 TWh): the extra PV of the steep case was low-value midday energy that needed batteries.
* **Why VRE does not shrink.** The 2050 `CO2Limit` binds hard: 652 / 673 / **726 EUR/t**. Renewables stay the cheapest way to meet it even at 2025 costs, so dearer renewables raise the carbon price instead of reducing renewables. In 2040: 111 / 116 / 141 EUR/t, plus the BEWAL national cap (31 / 27 / 47), so the effective Walloon carbon value is 142 / 143 / **188** EUR/t.
* **Heating follows electricity prices.** In 2040 flat replaces 1.2 bn/yr of rural air-source heat pumps with 2.1 bn/yr of ground-source ones model-wide. Dearer electricity favours the higher COP. BEWAL effective COP 2.36 → 2.41.

**R3. In Wallonia, volumes barely move: the potentials, the build-rate limit and the TIMES rooftop floor already set them. What moves is prices and the rent on the capped potentials.**

BEWAL, GW (TWh):

| | steep | central | flat | what binds |
|---|---:|---:|---:|---|
| onshore wind 2030 / 2040 / 2050 | 3.97 / 6.50 / 6.50 | same | same | build-rate limit (2030), 6.5 GW cap (2040, 2050), in all three |
| ground PV 2040 | **6.39** (6.20) | **5.89** (5.71) | **6.39** (6.20) | PV build-rate limit in steep and flat (5 996 + 7 174 = 13 170 MW new = 2 × 658.5 × 10); interior in the central |
| ground PV 2050 | 6.50 | 6.50 | 6.50 | 6.5 GW cap in all three |
| rooftop PV 2040 | 11.10 | 11.10 | 11.10 | TIMES floor in all three |
| rooftop PV 2050 | **14.06** (13.64) | **13.05** (12.66) | **11.98** (11.62) | interior, interior, **TIMES floor** |
| batteries 2040 / 2050 | 3.46 / 4.89 | 3.30 / 4.57 | 2.27 / 4.07 | free (weakly determined) |
| CCGT CC 2050, GW_e | 0 (0) | 0.18 (0.47) | 0.47 (1.25) | free (marginal) |
| CCGT + OCGT 2040, GW_e | 2.53 | 2.66 | 2.45 | |
| nuclear, net imports | identical (caps) | | | 1.03 / 3.0 GW; 6.47 / 10.00 TWh net in 2040 / 2050 |

* **The 2040 ground-PV response is not monotonic.** Steep builds more PV because PV is cheap. Flat builds the same amount for the opposite reason: electricity is dear. The market value of new ground PV is 63.6 / 71.0 / **85.4 EUR/MWh**, up 20 % from central to flat, while its annuity rises only 12 % (59.6 / 68.9 / 77.3 k EUR/MW/yr). The central sits exactly at break-even (rent 0.0) and stops 0.5 GW below the build-rate limit. Dearer renewables everywhere raise the value of Walloon PV faster than its cost.
* **2050 rooftop** follows the textbook direction. Annuity 66.1 / 80.1 / 102.1 against market value 68.1 / 82.5 / 98.6 EUR/MWh: interior in steep and central, pushed down to the TIMES floor in flat (rent −6.4 k EUR/MW/yr). TIMES has 11.98 GW of rooftop in 2050 with its own flat costs (central R1). With flat costs PyPSA lands on the same capacity.
* **Rents on the capped potentials rise as renewables get dearer.** Newest onshore vintage, 2050: 54.6 / 68.4 / **82.2 k EUR/MW/yr** (market value 90.6 / 98.2 / 110.0 EUR/MWh). Ground PV 2050: 7.5 / 11.7 / 14.4. This is the shadow cost of the 6.5 GW caps: each extra MW of Walloon wind potential is worth 20 % more under flat costs than under the central.
* **Prices.** BEWAL mean AC price 98.4 / 100.1 / **114.7** EUR/MWh (2040) and 118.8 / 129.5 / **144.5** (2050), load-weighted 106.2 / 107.9 / 122.9 and 128.5 / 139.5 / 155.1. The increase is European, not Walloon: 2050 DE 113 / 120 / 132, FR 96 / 100 / 113, NL 97 / 102 / 114, GB 94 / 99 / 111. BEWAL H2 2050 122 / 126 / 137 EUR/MWh. Import-cap dual 2040 −3.9 / −2.9 / −10.0, 2050 −8.0 / −12.7 / −15.4 EUR/MWh; 2040 capture-cap dual −18.7 / −15.4 / −32.2 EUR/t.
* **What it costs Wallonia.** Two different measures, both bn EUR/yr:

| | 2030 | 2040 | 2050 |
|---|---:|---:|---:|
| Walloon-located assets (bus1 at BEWAL), annualised, central → flat | 5.50 → 5.55 | 6.62 → 6.74 | 8.69 → 8.97 (+0.28) |
| Walloon AC + LV demand valued at the BEWAL nodal price, central → flat | 3.39 → 3.43 | 4.88 → 5.55 (+0.67) | 8.16 → 9.08 (+0.92) |
| same, steep → central | 3.36 → 3.39 | 4.80 → 4.88 | 7.52 → 8.16 (+0.64) |

  The direct cost of dearer Walloon renewables is small (+0.28 bn in 2050: onshore +0.06, ground PV +0.06, rooftop +0.09, biogas +0.07), because the Walloon fleet barely changes. The price channel is three times larger: Wallonia buys at a European marginal price set by the dearer European fleet. The second row is an indicator, not a bill: the marginal price includes the 673–726 EUR/t carbon dual, and bills are computed from the zonal HV price plus tariffs (`bill_harmonisation.py`). The same higher price also raises the revenue of Walloon generators (rents above).
* **Capture.** 2040: 6.00 Mt in all three (cap binding, same split). 2050: 6.64 / 6.79 / 7.01 Mt, the difference being CCGT CC (0 / 0.15 / 0.40 Mt); cap (8 Mt) slack.

**R4. What this experiment does and does not isolate.**
* **The freeze is Europe-wide.** `costs.custom_cost_fn` changes the cost table of all six countries. The Walloon results above are therefore mostly the response to a European price change (R3), not to Walloon costs. A Walloon-only freeze would need node-specific capital costs; the model has none.
* **The frozen list is renewable generation only.** Solid-biomass plants, heat pumps, batteries, electrolysers and grids still learn (flat log §3). A "no technology progress" case would cost more and shift less towards storage and hydrogen.
* **Myopic path dependence.** The 2050 networks inherit different 2030–2040 fleets (e.g. 5.5 vs 6.0 GW of 2040 ground PV in BEWAL), so the 2050 differences mix the 2050 decision with the path. The near-zero re-optimisation term (R1) suggests the path effect is small in cost.
* **2040 solver settings** differ between central (NumericFocus) and flat (plain). The 2040 BEWAL ground PV of the central is interior with zero rent, the variable most exposed to that (central R4b).
* **2025** differs by +6.5e7 EUR only, through the base-network onshore VOM (central R5); the 2025 fleets are identical.
* One weather year (2010); curtailment and battery sizes are conditional on it.

### What passed cleanly

* Experiment hygiene: one config key, identical transferred inputs, identical 2025 cost tables and 2025 fleet, capital-cost differences only on the frozen carriers.
* All soft-link, balance, potential, NTC, import-cap and capture-cap checks as in the central (same numbers to ±0.00 % on every transferred carrier). Heat load closes to 2e-6 TWh.
* Capacity factors (onshore 25.2–26.3 %, PV 11.0–11.1 %), BEWAL curtailment 0 %.
* Solved on plain settings in every horizon with fewer barrier iterations than the central in 2025 and 2040.

### Numbers that must not be published as-is

* **"Learning saves X bn"** without saying it is a six-country system cost, annualised, model-wide freeze, under a binding CO2 cap. Do not use the Gurobi objective difference (+16.4 bn in 2050) as the system-cost difference (+21.6): the objective leaves out earlier vintages.
* **The cumulative figure (≈ 0.3 trillion EUR)** beyond an order of magnitude.
* **Any Walloon capacity difference as a "cost effect"** without naming the binding constraint: onshore and 2050 ground PV are cap-bound in all three runs, and 2040 ground PV moves in the same direction under cheaper and dearer PV (R3).
* BEWAL batteries and CCGT CC from either run (weakly determined, central §11).
* The foreign onshore/offshore split (R2): a near-flat direction of the optimum, 14–21 % onshore curtailment.
* The 2030 −0.29 EUR/MWh hour as a "negative price".

### Review follow-ups

| # | Action | Owner |
|---|---|---|
| 1 | Report the flat run beside the central whenever PyPSA VRE results are set against TIMES: on cost slope it is TIMES's twin (central R1) | modeller |
| 2 | Decide which learning path is the reference (DEA 2026 slope, or flat as TIMES has it) and align the two models; the choice moves Walloon 2050 rooftop by 1 GW and the Walloon price by 15 EUR/MWh, not the onshore or ground-PV volumes | modeller / ICEDD |
| 3 | If the question is "what if technologies stop improving", extend `FLAT_TECHNOLOGIES` to storage, electrolysis, heat pumps and solid-biomass plants and re-run | ops |
| 4 | If the question is Walloon policy, a Walloon-only cost sensitivity needs node-specific capital costs (not supported today) | code |
| 5 | Add the price-effect / re-optimisation decomposition of R1 to the comparison pages of pypsa2html (the review scripts are in the session scratchpad; worth a `scripts/walloon_scripts/compare_cost_paths.py`) | code |
