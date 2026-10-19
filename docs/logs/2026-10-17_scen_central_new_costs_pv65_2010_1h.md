# scen_central — new central: ground PV capped at 6.5 GW + updated costs (NIC6, 1 h, weather 2010)

**Status (18 Oct 2026): solved 4/4 optimal, landed, pypsa2html published. Comparison with the flat-cost run written (§7). §11 critical review written 18 Oct. Committed.**
Operator: Claude desktop agent, office computer, on S. Quoilin's instruction. Sister run: [`2026-10-17_scen_central_flat_res_costs_2010_1h.md`](2026-10-17_scen_central_flat_res_costs_2010_1h.md). Predecessor (old costs, same 6.5 GW cap): [`2026-10-16_scen_central_pv65_2010_1h.md`](2026-10-16_scen_central_pv65_2010_1h.md).

## 1. Identification
Scenario `scen_central`, results `results/walloon/scen_central`. Code: HEAD `fba412b7` (merge of origin/development_plan `442f437b` + the 6.5 GW commit `9e6988ed`). TIMES export `scen_central_v1_3gw_261009_0910.vd`. The 13 Oct central (13 GW, old costs) is archived in `results/_archive_20261017/scen_central_13gw_pre_costs_update` (NIC6: `pypsa-wal-archive/20261017/`).

## 2. Goal
Re-run the central after two changes: (a) BEWAL ground PV `p_nom_max` 13 000 -> 6 500 MW in every scenario (master CSV, commit `9e6988ed`; sensitivity run of 16 Oct), (b) the colleague's updated costs / learning curves merged from origin (`442f437b`).

## 3. Parameters
Nothing else changed in the scenario block (the cap comes from the master CSV, the costs from the merged `custom_costs*.csv`). 2025 is unchanged against the 16 Oct run to 1e-7, 2030+ differ by the costs (§7).

## 4. Execution
Local prepare (112 steps, 8 GB cap) of this run and the flat-cost run together, push, one orchestrator `REMOTE=nic6 RUN_NAME="scen_central scen_central_flat_res_costs"` (40 cores / 75 000 MB, Gurobi 32 threads, 6 h), launched 10:35.
**2040 stalled (see §9.1)** and was solved on a second orchestrator; the final tree is assembled from three solves:

| horizon | solver settings | Slurm job | elapsed |
|---|---|---|---|
| 2025 | plain (`config_cluster_nic6.yaml`) | 48937 | 1:35:56 |
| 2030 | plain | 49016 | 34 min |
| 2040 | **NumericFocus 3 + ScaleFlag 2** (`config_cluster_nic6_numericfocus.yaml`) | 49111 | 3:49:32 |
| 2050 | plain, run in a **clone directory** (`pypsa-wal-plain`) from the NumericFocus 2040 network | 49313 | 34 min |

Failed / cancelled attempts: 2040 plain 49080 (41 min) and its identical repeat in the clone 49224 (44 min), both "Sub-optimal"; 2050 NumericFocus 49276 cancelled at 59 min (iteration 39) once the plain 2050 had solved. Peak `MaxRSS` 55-61 GB of 73 GiB.
Landing and publication under `cluster/capped.sh`, one step at a time, as for the flat run (`land_0617.sh`, `publish_0617.sh`).

## 7. Results
`Optimal objective`: 2025 3.35336258e11 · 2030 3.74449838e11 · 2040 2.64447336e11 · 2050 **2.88549610e11**.

| objective, 1e11 EUR | 2025 | 2030 | 2040 | 2050 |
|---|---|---|---|---|
| 16 Oct, 6.5 GW, old costs (`scen_central_pv65`) | 3.35336298 | 3.72882640 | 2.63609697 | 2.84817750 |
| **new central** (6.5 GW, new costs) | 3.35336258 | 3.74449838 | 2.64447336 | 2.88549610 |
| flat renewable costs (sister run) | 3.35401688 | 3.76754206 | 2.68693309 | 3.04947826 |

* Cost update (central against the 16 Oct run): 2025 unchanged (-4e-8 relative), 2030 +1.57e9 EUR (+0.42 %), 2040 +0.84e9 (+0.32 %), 2050 +3.73e9 (+1.31 %).
* Flat renewable costs against the new central: 2025 +6.5e7 (+0.02 %, an artefact: base-network onshore-wind VOM follows `costs.year`, see the flat log §3), 2030 +2.30e9 (+0.61 %), 2040 +4.25e9 (+1.6 %), 2050 **+1.64e10 (+5.7 %)**.

BEWAL, GW installed / TWh:

| | 2030 | 2040 | 2050 |
|---|---|---|---|
| ground PV, central | 0.91 / 0.87 | 5.89 / 5.71 | 6.50 / 6.31 (cap) |
| ground PV, flat | 0.91 / 0.87 | 6.39 / 6.20 | 6.50 / 6.31 (cap) |
| rooftop PV, central | 4.71 / 4.53 | 11.10 / 10.77 | 13.05 / 12.66 |
| rooftop PV, flat | 4.71 / 4.52 | 11.10 / 10.77 | 11.98 / 11.62 (TIMES floor) |
| onshore wind, both | 3.97 / 8.75 | 6.50 / 14.96 | 6.50 / 14.97 (potential cap) |

Whole model (six countries), GW in 2050, central vs flat: onshore 216 vs 255, solar 609 vs 592, offshore AC 68 vs 54, offshore DC 238 vs 229. The cap on Walloon ground PV (6.5 GW) binds only in 2050 in both runs; in 2040 the central, with learning, builds 0.5 GW less ground PV than the flat run and the same rooftop.
`review_run.py`: 170 PASS / 30 INFO / 14 WARN / **10 FAIL** = the nine known foreign-nuclear rows (F11) + **the provenance check that the 2040 config snapshot differs from 2025's beyond the horizon: it does, by the NumericFocus overlay (deliberate, §9.1)**. Heat-profile fidelity residual 2.7e-6 TWh.

## 8. Publication
https://pypsa.squoilin.eu/scen_central_20261017/ (hub, pypsa2html report, Sankey: HTTP 200). The 13 Oct page `scen_central_20261013` (13 GW, old costs) stays online for comparison. S3 / Explorer: not uploaded (not asked).

## 9. Issues and fixes
1. **2040 stalled twice on plain settings.** Barrier "Sub-optimal termination" at iteration 400, exactly the same iteration trace in the original and in the clone (the plain solve is deterministic here): `scripts/solve_network.py` refuses to export a network without a certified optimum, so the chain stopped. The plain run's final objective (2.64447634e11) is 1.1e-6 above the certified one (2.64447336e11): the point was good, the status was not. Remedy used: `NumericFocus 3` + `ScaleFlag 2` (the 13 Sep batch's second-line remedy; the overlay file was never committed, recreated as `cluster/config_cluster_nic6_numericfocus.yaml`), which converged after 3:49 (iteration ~210). The 2050 horizon solved on plain settings (180 iterations, 31 min) in a clone directory from the certified 2040 network, so the slow settings were not needed again. Whether the stall is related to the old `threshold_capacity: 0` finding (13 Sep log §14.1; upstream set it to 10 in `c094ff46`) was not tested.
2. The upstream merge made the hub target depend on the pypsa2html report; postprocess and publish were adapted (flat log §9.1-9.2).
3. Orchestration bookkeeping: `cluster/.last_jobs_nic6` was overwritten by each relaunch (original orchestrator pid 3469678, clone 3518464 / 3534252). Two orchestrators cannot share a directory: the clone was made with `rsync -a` (anchored excludes `/results /tmp /.cache /cluster/logs /.snakemake/{locks,incomplete,slurm_logs}`) plus the 2025/2030 results.

## 10. Follow-ups
* Consider whether a certified-optimal-or-1e-6 rule is acceptable for the stall (the guard in `solve_network.py` is deliberate; the 2040 point was 1.1e-6 from the optimum), or whether to set `NumericFocus` only on the horizons that need it.
* The other scenarios tied to the central (biomethane_industrie, noccsccgt, nuc4gw family, ...) now carry the 6.5 GW cap in their configuration but were not re-run.
* Two trees differ in solver settings by horizon (2040): same objective to 1e-6, but the provenance check says so.
* `/` was at 82 % (other projects' `/tmp`); not ours.
* **§11 critical review (18 Oct):** the run is sound. Main caveats: the TIMES export has no learning on PV, onshore wind or biogas (R1), and in Wallonia constraints set the PV/wind volumes, so only 2040 ground PV and 2050 rooftop respond to costs (R2). The effect of the cost assumptions is in §11 of the flat log.

## 11. Critical review

**Reviewed by / date:** Claude desktop agent (Opus 5.5) for S. Quoilin, 18 Oct 2026, on the home computer. Trees pulled from NIC6 (`/scratch/.../pypsa-wal/results/walloon/{scen_central,scen_central_flat_res_costs,scen_central_pv65}`, plus their `resources/`); the stale 1 Oct local `scen_central` was moved to `results/_archive_20261018/` and `resources/_archive_20261018/`.
Scripted half: `review_run.py --full` on this tree and on the flat one. Judgement half: every number below was recomputed from the solved networks of three trees: this one, the flat-cost sister run and the 16 Oct `scen_central_pv65` (same model on the previous, steeper learning curve, called "steep" below). The TIMES side comes from the `.vd` (`scen_central_v1_3gw_261009_0910.vd`, fetched from NIC6).
The effect of the cost assumptions themselves (steep / central / flat) is analysed in §11 of the flat log, [`2026-10-17_scen_central_flat_res_costs_2010_1h.md`](2026-10-17_scen_central_flat_res_costs_2010_1h.md). This section reviews the run.

**Headline counts:** 197 PASS · 30 INFO · 14 WARN · 11 FAIL (`--full`). The 11 FAILs are the nine known foreign-nuclear rows (F11 of the 10 Oct log), the deliberate 2040 NumericFocus overlay (provenance, §9.1), and one false positive of the `--full` sweep: BEWAL `H2` in 2025, "residual −0.0000 TWh on 0.0 TWh gross (0.65 %)" (a relative test on an empty bus). The office review without `--full` counted 170 / 30 / 14 / 10. The counts are the same apart from the extra bus balances.

| Level | Verdict |
|---|---|
| 0 provenance | pass with caveat: the 2040 snapshot carries `NumericFocus 3` / `ScaleFlag 2` (deliberate); the cost update is invisible in `configs/` (R4) |
| 0b commit intent | pass |
| 1 solve | pass with caveat: 2040 needed NumericFocus after two identical sub-optimal stalls; 2025 took 617 barrier iterations against 514 for the flat run on identical 2025 cost tables (R4) |
| 2 TIMES soft link | pass: every transferred carrier matches to ±0.00 %, heat load closes to 2.7e-6 TWh; known 2050 biomass-boiler shortfall, 0.87 TWh_th (44 % of the pinned 2.0 TWh_th) |
| 3 accounting identities | pass (H2 2025 false positive) |
| 4 constraint compliance | pass: potentials, NTCs, import cap (binds on the net balance in 2040 and 2050), capture cap; foreign-nuclear FAILs are F11 |
| 5 realism | pass with caveats: build rates (known), Walloon PV and wind volumes are set by constraints, not by costs (R2) |
| 6 prices / costs | pass with caveats: one 13 943 EUR/MWh hour in 2040 (R6); 2050 onshore curtailment abroad 18–32 % (R7) |
| 7 TIMES consistency | **caveat, main finding:** the TIMES export has no learning on PV, onshore wind or biogas, while this run applies the DEA-2026 slope (R1); gas-CCS still far below TIMES (R3) |
| 8 robustness | caveats: 2040 ground PV, 2050 rooftop, BEWAL batteries and CCGT CC move with the cost path (R2, R3) |

### Commit intent (level 0b)

Previous production log with a review: [`2026-10-13_scen_central_net_import_cap_2010_1h.md`](2026-10-13_scen_central_net_import_cap_2010_1h.md), HEAD `c31a96f1` + uncommitted net-cap edits. This run: `fba412b7` (an ancestor of HEAD). `git log c31a96f1..fba412b7`:

| commit | class | intended behaviour | observable in this tree | |
|---|---|---|---|---|
| `ad3ddc2a` pypsa2html reports with scenario and comparison outputs | postprocess / report | hub and comparison pages from `rules/pypsa2html.smk` | the hub target now pulls the report into `postprocess` (§9.2 of the flat log) and `summary.json` is declared one level above where pypsa2html `26305ed` writes it; both worked around in the driver scripts, not in the repo | pass, with a repo defect (follow-up 3) |
| `52860c9f` central re-run with updated import limit | physics (already in the 13 Oct run, then uncommitted) | `self_sufficiency.measure: net_annual` | `import_limit_BEWAL` binds on the annual net balance: +6.47 / +10.00 TWh (2040 / 2050), μ −2.91 / −12.73 EUR/MWh; slack in 2030 (−1.08 TWh) | pass |
| `442f437b` new learning curves (DEA Aug 2026) | physics / data | 2025 levels unchanged; 2030+ PV, onshore and biogas-upgrading investment follow the flatter DEA-2026 slope; 2035/2045 rows added (inert on the 10-year grid) | `costs_<y>_processed.csv` against the 16 Oct tree: 2025 identical (2025 objective identical to 4e-8); 2050 investment solar-utility 325.2 → 407.2, rooftop 548.8 → 681.2, hsat 364.2 → 443.9, onwind 1 296 → 1 335 EUR/kW; offshore, biogas plant and every other technology unchanged; network annuity of the BEWAL 2050 vintage 56.0 → 65.4 (ground PV), 66.1 → 80.1 (rooftop), 150.2 → 154.0 k EUR/MW/yr (onwind). The capital-cost difference against the 16 Oct networks sits entirely on these carriers | pass |
| `9e6988ed` BEWAL ground PV cap 13 → 6.5 GW, every scenario | physics / data | total BEWAL `solar` ≤ 6 500 MW | 2040 extendable `p_nom_max` 6 103.9 = 6 500 − 396.1 (2025 vintage); 2050 total **6.50 GW**, binding, rent 11.7 k EUR/MW/yr | pass |
| `fba412b7` flat-cost scenario | config (other scenario) | central untouched | `costs.custom_cost_fn: data/walloon/custom_costs.csv` in all four snapshots; central and flat snapshots differ only in that key and `run` | pass |
| `6dbb26be`, `74f9f44f`, merges | docs / ops | | n/a | n/a |

TIMES_PyPSA and pypsa2html versions used on the office computer are not recorded in §1 (the 13 Oct log had `c6f93e2` / `c306378`; the local checkouts are still there). The `.vd` and the hand-extracted side files (`times_pv_rooftop_share_scen_central.csv`, `times_industrial_capture_scen_central.csv`) are the 13 Oct ones; their headers name the same `.vd`.

### Findings

**R1. The cost slope of PV, onshore wind and biogas now differs between the two coupled models: TIMES has none.**
*Observed.* In the TIMES export this run is coupled with, the unit investment cost of each new vintage (`Cap_New` LUMPINV / INSTCAP, region RW) is **flat**:

| EUR/kW (TIMES LUMPINV / INSTCAP) | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---:|---:|---:|---:|---:|---:|
| `ERNW_PV-GreenField_SOL_N` (ground PV) | | 586.9 | 586.9 | 586.9 | | |
| `ERNW_PV-Buildings_SOL_N`, `ERNW_PV-RES_Homes_SOL_N` (rooftop) | | 1 027.1 | 1 027.1 | 1 027.1 | 1 027.1 | |
| `ERNW_WINON_WIN_N` (onshore) | | 1 702.1 | 1 702.1 | 1 702.1 | 1 702.1 | |
| `BWBIOGAZ100` (biogas) | 1 765.9 | 1 765.9 | 1 765.9 | 1 765.9 | 1 765.9 | 1 765.9 |

(blank: no new capacity in that vintage, so no row). The same attribute does vary by vintage for 13 other processes (electrolyser `SELCH2EC02` 1 646 → 1 110, home batteries 530 → 465, vehicles), so the flat values are real model data, not a property of the attribute.
The master CSV rows say "Learning curve (2026-10-17): the literature figure is the 2025 anchor, shared with TIMES", and this run applies that slope: 2050 against 2025, utility PV −23 %, rooftop −26 %, onshore −8 %, biogas plant −21 % (investment).
The levels also differ: TIMES's flat value is 1.116 × the CSV 2025 figure for both PV families, 1.174 × for onshore and 1.141 × for biogas. LUMPINV may include interest during construction, which would explain level ratios that differ by technology; not checked.
*Why it matters.* The export predates the 17 Oct change (`442f437b`) by eight days, but it also has no slope from the earlier, steeper curve. The "shared with TIMES" learning was therefore not in TIMES. On cost slope, TIMES's central is the **flat** PyPSA run, not this one. Each model's PV/wind trajectory answers a different cost question, and some of the gap in ground PV (R3 below, level 7) comes from that.
*To do.* Ask ICEDD whether `NCAP_COST` is meant to be flat for these processes, and re-export or document the deviation (follow-up 1). Until then, compare PyPSA and TIMES VRE results with the flat run beside the central.

**R2. In Wallonia, constraints set the PV and wind volumes; the cost assumptions only move what is left.**
Per horizon, the binding limit of each Walloon VRE carrier (from the solved bounds; "rent" is the newest vintage's market revenue minus VOM and annuity, per MW: positive means an upper bound binds, negative means a floor binds):

| BEWAL | 2030 | 2040 | 2050 |
|---|---|---|---|
| onshore wind | **build-rate limit**: 2 509 MW new = 2 × 250.9 MW/yr record × 5 yr (rent 54.7 k EUR/MW/yr) | **potential cap** 6.5 GW (3 378 MW new = `p_nom_max`; rent 10.0) | **cap** (613 MW replacement = `p_nom_max`; rent 68.4) |
| ground PV | no new build (interior) | **interior**: 5 490 MW new, rent 0.0; the PV build-rate limit (`solar-all`, 2 × 658.5 × 10 = 13 170 MW new, ground + rooftop) is slack by 506 MW | **potential cap** 6.5 GW (1 010 MW new; rent 11.7) |
| rooftop PV | **TIMES floor** 4.71 GW (rent −25.3) | **TIMES floor** 11.10 GW (rent −15.4) | **interior** 13.05 GW, above the 11.98 GW floor (rent 0.0) |

So only two Walloon VRE numbers are free: 2040 ground PV and 2050 rooftop. They are exactly the two that moved with the cost update (steep → central: 6.39 → 5.89 GW and 14.06 → 13.05 GW). Onshore wind (1.57 / 3.97 / 6.50 / 6.50 GW) is identical in the steep, central and flat runs.
Capacity factors pass (onshore 25.2–26.3 %, PV 11.0–11.1 %, BEWAL curtailment 0 %). The negative rooftop rents in 2030–2040 measure what the TIMES floor costs: 25 and 15 k EUR per floor MW and year. Total: 74 MEUR/yr in 2030 and 110 MEUR/yr in 2040 on the floor-driven tranches (2 940 and 7 174 MW).

**R3. CCGT with CC is back in 2050, at 0.18 GW_e; it is still a marginal technology and still far below TIMES.**
BEWAL `CCGT CC`: 2040 **0**; 2050 **0.31 GW (gas input) = 0.18 GW_e, 0.47 TWh, 0.15 Mt captured**. It was 0 in the 13 Oct and 16 Oct runs and is 0.47 GW_e / 1.25 TWh / 0.40 Mt in the flat run. The 2050 capture cap (8 Mt) is slack (6.79 Mt captured: process 3.67, solid-biomass industry 1.82, gas industry 0.58, CHP CC 0.57, CCGT CC 0.15). The 2040 cap (6.00 Mt) binds, as before, with no CCGT CC in it.
TIMES runs 5.61 TWh of CCGT-CCS in 2050 (13 Oct review). Model-wide, CCGT CC capacity is 2.3 / 6.9 / 8.9 GW in the steep / central / flat runs: it rises as renewables get dearer. R1 of the 13 Oct review stands: do not publish a CCGT CC number from a single run.

BEWAL electricity balance, TWh (TIMES rows copied from the 13 Oct review, same `.vd`; PyPSA rows from this review's extraction, with CHP = urban central gas CHP ± CC + solid-biomass CHP):

| TWh/a | TIMES 2040 | PyPSA 2040 | TIMES 2050 | PyPSA 2050 | 2050 − TIMES |
|---|---:|---:|---:|---:|---:|
| Nuclear | 7.41 | 7.88 | 23.01 | 22.55 | −0.46 |
| Onshore wind | 13.74 | 14.96 | 13.59 | 14.97 | +1.38 |
| PV ground | 4.24 | 5.71 | 4.18 | 6.31 | **+2.13** |
| PV rooftop (+ on-site PV in TIMES) | 12.24 | 10.77 | 12.54 | 12.66 | +0.12 |
| Hydro / other RES | 0.49 | 0.29 | 0.49 | 0.29 | −0.20 |
| Gas CCGT with CCS | 5.68 | 0.00 | 5.61 | 0.47 | **−5.14** |
| Gas CCGT unabated, OCGT | 3.87 | 8.47 | 0.37 | 2.40 | +2.03 |
| CHP | 0.96 | 1.04 | 0.91 | 1.39 | +0.48 |
| **Domestic production** | 48.63 | 49.12 | 60.70 | 61.04 | +0.34 |
| Net imports | 6.47 | 6.47 | 10.00 | 10.00 | 0.00 |

With the 6.5 GW cap the 2050 ground-PV gap to TIMES is +2.13 TWh, down from +6.62 on 13 Oct. TIMES builds 4.27 GW of ground PV against the same 13 GW `PAR_CapUP` and the cost of R1. The rest of the bridge is the 13 Oct one: the CCS gas that PyPSA does not build (R1/R2 of that review) and heating electricity (R5 there).

**R4. Provenance: two changes leave no trace in `configs/`, and 2040 mixes solver settings.**
(a) `442f437b` changed `custom_costs.csv` in place: the steep (16 Oct) and central snapshots are byte-identical on every cost key (`costs.custom_cost_fn` is the same path in both). Only `resources/.../costs_<y>_processed.csv` records the change. Same class as R3(a) of the 13 Oct review.
(b) The 2040 horizon was solved with `NumericFocus 3` + `ScaleFlag 2` after two plain attempts stalled at iteration 400 (§9.1). Both settings certify to `BarConvTol 1e-5` with `Crossover 0`, so the objective is comparable (1.1e-6). But 2040 BEWAL ground PV is interior with zero rent (R2), which is exactly the kind of variable that can land elsewhere on another interior point. Both neighbouring runs solved 2040 on plain settings and sit on the build-rate limit (6.39 GW). Not tested.
(c) The 2025 solve took 617 iterations / 93 min here against 514 / 74 min in the flat run, whose 2025 cost tables are identical. Cost-only differences swing iteration counts (known). No effect on results.

**R5. Base-network generators read their marginal cost from the `costs.year` (2050) table in every horizon.** Found by the operator (flat log §3) and confirmed here: in this run the existing onshore fleet carries the learned 2050 VOM (1.623 EUR/MWh) from 2025 onwards, against 1.9035 for the 2025 table. Small (≈ 0.1 bn EUR/yr model-wide between the two cost cases), and it applies to every run, not only to the comparison.

**R6. One scarcity hour at 13 943 EUR/MWh in 2040** (2010-12-21 16:00), 55 hours above 500 EUR/MWh, 225 above 200. It was 8 593 in the 16 Oct run: the same hour, with a different height, in all three runs (flat 11 809). 2050 maximum 368 EUR/MWh. BEWAL mean / load-weighted AC price: 119.5 / 129.7 (2030), 100.1 / 107.9 (2040), 129.5 / 139.5 EUR/MWh (2050), +10.7 EUR/MWh mean in 2050 against the steep run. These are shadow prices of a model without load shedding, with a 673 EUR/t CO2 dual in 2050, and are not comparable with TIMES's.

**R7. Onshore wind abroad is heavily curtailed in 2050:** NL 32 %, GB 26 %, DE 18 %, LU 18 %, BEBRU 12 %, BEVLG 13 % (BEWAL 0 %); 19.5 % model-wide, above the 5–15 % band of the checklist. Offshore and PV curtail < 2 %. Onshore is curtailed against an offshore fleet of 306 GW. In the flat run, with 23 GW less offshore, onshore curtailment falls to 14 %. Not a Walloon number, but it shows the onshore/offshore split abroad is weakly determined (flat log R2).

### What passed cleanly

* 4/4 horizons `Optimal objective`, `Crossover 0`, no infeasibility; 2025 identical to the 16 Oct run to 4e-8 (the cost update starts in 2030). Peak `MaxRSS` 55–61 GB of 73 GiB.
* `configs/`: all four snapshots identical apart from `planning_horizons` and the 2040 solver overlay; weather 2010, 1 h, the 9 Oct `.vd`.
* Soft link: EV grid draw, industry electricity, gas, naphtha, solid biomass, coal, kerosene and total BEWAL electric load match TIMES to ±0.00 % in every horizon (2050 industry 24.385, EV 17.313 TWh, the TIMES figures quoted in the 13 Oct review). Heat load closes to 2.7e-6 TWh; heat-pump capacity non-decreasing (1.04 / 1.52 / 4.82 / 6.14 GW).
* Every BEWAL bus (AC, LV, EV battery, H2, gas, solid biomass, biogas, three heat buses) and the Belgian AC + LV balance close to < 1e-4 TWh; biogas and solid-biomass `e_sum_max` respected (biogas 1.22 / 4.67 / 6.93 TWh at the cap).
* BEWAL potentials: onshore 6 500 MW and ground PV 6 500 MW on the total, not the tranche; NTCs within limits; import cap binding on the net balance with the documented measure; 2040 capture cap 6.00 Mt binding (μ −15.4 EUR/t), national cap binding (μ −27.2 EUR/t, effective BEWAL carbon value 143 EUR/t).

### Numbers that must not be published as-is

* **2040 BEWAL ground PV (5.89 GW)** as a point value. It is interior with zero rent; the steep and flat runs both give 6.39 GW (build-rate limit). Quote 5.9–6.4 GW.
* **2050 BEWAL rooftop (13.05 GW)** without the cost assumption: 14.06 (steep), 13.05 (central), 11.98 (flat = TIMES floor).
* **CCGT CC** (any horizon, any tonnage): 0 / 0.18 / 0.47 GW_e across the three cost paths, 0 a week ago, 1.0 GW in TIMES.
* **BEWAL batteries**: 2040 3.46 / 3.30 / 2.27 GW, 2050 4.89 / 4.57 / 4.07 GW across the three cost paths.
* The 2040 maximum price (13 943 EUR/MWh) and the mean BEWAL price next to TIMES's.
* Objectives or costs of this tree next to any tree solved before 17 Oct without naming the cost update (+1.57 / +0.84 / +3.73 bn on the 2030 / 2040 / 2050 objective).
* Any sentence saying the renewable learning is "shared with TIMES" (R1).

### Review follow-ups

| # | Action | Owner |
|---|---|---|
| 1 | Ask ICEDD about the flat `NCAP_COST` of `ERNW_PV-*`, `ERNW_WINON_WIN_N` and `BWBIOGAZ100` in `scen_central_v1_3gw_261009_0910` (R1), and about the 1.12–1.17 level ratio; re-export with the 17 Oct slope or record the deviation in `common_parameters.md` | modeller / data |
| 2 | `review_run.py` `--full`: skip the relative residual on a bus with < 1e-3 TWh gross (H2 2025 false FAIL); add a known-failures list for F11 | code |
| 3 | `rules/pypsa2html.smk` declares `html/pypsa/summary.json`, pypsa2html `26305ed` writes `summaries/<scenario>/`; and the hub target pulls the report into `postprocess`. Fix in the repo instead of the driver scripts | code |
| 4 | Base-network marginal costs from the `costs.year` table (R5): read them from the horizon's table | code |
| 5 | Optional: re-solve 2040 on plain settings with a perturbed seed, or with crossover, to see whether 5.89 GW of ground PV is stable (R4b) | ops |
| 6 | Record the cost update in the effective config (e.g. a hash of the cost file in `configs/` or `run.json`) so level 0 sees it (R4a) | code |
