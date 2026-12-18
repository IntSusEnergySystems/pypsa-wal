# Solve log — `scen_central_zbe_h35_v2` and its three-region twin `scen_central_h35_v2`

Status (18 Dec 2026, 16:00): **solved**, both runs optimal at every horizon (chains 08:27 → 15:38). Reports building on NIC6; review and publication pending.
This run follows the review of `scen_central_zbe_h35`
(`2026-12-17_scen_central_zbe_h35_2010_1h.md` §10–§12).

## 0. Decisions taken before this run (17 Dec 2026)

The user asked for the corrections to be decided autonomously, reported here, and run all together, with
no test run between decisions. Each decision is in the code or the config, with a unit test where it is
code. Item numbers refer to the previous run log (§10 items, §11 findings R1–R7, §12 decisions D1–D8).

### 0.1 Model corrections

| # | Problem (previous run) | Decision | Where | Test |
|---|---|---|---|---|
| D1 | R1: once the island is full (2050), the coast keeps the whole offshore ceiling (9.77 GW against 6.27) | The coast vintage loses the island's fleet from the regional ceiling even when no new island vintage is offered | `belgian_zones._split_offshore_hub` | `test_full_island_still_counts_against_the_regional_ceiling` |
| D2 | R2: 2025 neighbours' nuclear (FR 39.4 GW_e instead of about 63; Flamanville 3 scrapped; GB counts Hinkley Point C) | (a) France: a **fixed** life-extension tranche in the base year, up to 61.27 GW_e (the 2025 corridor maximum of 62.9 GW_e minus Flamanville 3, 1.63 GW_e; the 56 older reactors are 61.4 GW_e), carried like any vintage (10-year life). (b) Standing capacity on a new-build link is kept (`p_nom_min = p_nom`), which keeps Flamanville 3 in 2025 and any reactor built in an earlier horizon. (c) Nuclear plants commissioned after the base year are left out of it (`existing_capacities.drop_future_plants: [nuclear]`): Hinkley Point C no longer runs from 2025. GB 2025 then has 5.2 GW_e (real about 5.9). No GB 2025 tranche: a 10-year tranche would keep AGRs that close in 2027–2030 running until 2035. NL: plant data 515 MW_e against Borssele's 485, left as is | `nuclear_helper.add_nuclear_lto(fixed=)`, `add_BEWAL_nuclear`, `add_existing_baseyear`, `config.walloon.yaml` (`nuclear_lto.fleet_mw_e.FR[2025]`) | `test_base_year_tranche_is_fixed_at_its_full_size`, `test_standing_capacity_on_the_new_build_link_is_kept`, `test_config_base_year_fleet_and_future_plants` |
| D3 | R3: French fleet rebuilt at EPR cost in 2030 | Keep the life-extension fix of `4b7b841a` (life extension 2030+, French new build from 2040) | already committed | `test_nuclear_lto.py` |
| D4 | §10 item 2: Dutch 2040 corridor of 2.1 GW (1.6 GW of new units) optimistic | **2040 = Borssele only (485 MW)**; 2045 (3.7 GW) and 2050 (7 GW) unchanged. No vendor, site decision or licence yet; the press puts the first new units in the late 2030s to 2040s | `input_parameters_for_models.csv`, regenerated into every `agg_p_nom_minmax*.csv` (only that row changed) | `build_common_parameters.py --check` |
| D5 | R4: the solar build-rate allowance is per step, and a myopic step loses what it leaves unused (Wallonia 2040: 6.6 GW instead of 13.2 on the 10-year grid) | **Cumulative allowance**: new build ≤ 2 × IRENA record × (year − 2025) − what earlier horizons built and still stands. All countries and carriers of the rate table. On the 10-year grid this only adds the carry-over | `solve_network.res_growth_allowance`, `solving.agg_p_nom_limits.growth_mode: cumulative` | `test_res_growth_allowance.py` |
| D6 | §10 item 4: existing gas storage charged as new in every horizon (14.3 bn EUR/a) | The existing working gas is the store's preset `e_nom`, so only an expansion enters the objective. No decision changes; every objective falls by about 14.3 bn | `prepare_sector_network.add_h2_gas_infrastructure` | checked on the prepared networks (§9) |
| D7 | §10 item 3: the ×10 committed-grid deterrent booked as real annuities in the 2025/2030 cost tables | The factor is recorded per line (`committed_cost_factor` column) and divided out of `capital_cost` after the solve, before export. The LP is unchanged; reports and pypsa2html book the real annuity. `n.objective` still contains the deterrent, so in 2025/2030 the statistics split no longer adds up to the objective by that amount | `belgian_zones.restore_committed_costs`, `solve_network` | `test_committed_deterrent_is_recorded_and_removed_after_the_solve` |
| D8 | Scope of the re-run | **Two runs on the same 5-year grid, in one Snakemake call**: `scen_central_zbe_h35_v2` (zonal) and `scen_central_h35_v2` (three regions, the like-for-like reference). The published 10-year cabinet batch is not re-run now: its 2025 neighbour nuclear and its 2030 French rebuild remain, to be decided after comparing the twin with the published `scen_central` | `config/config.walloon_h35_v2.yaml`, two blocks in `config/scenarios.walloon.yaml` | `build_common_parameters.py --config … --check` |

### 0.2 Corrections from the review of the report (user, 17 Dec)

| # | Problem | Decision | Where | Test |
|---|---|---|---|---|
| P1 | Walloon ground PV falls 2030 → 2035 (−351 MW). Same cliff as in the 9 Sep 5-year run (R7 there), hidden on the 10-year grid | The base-year split takes rooftop from the **oldest** vintages first (the 2008–2012 residential boom); ground PV keeps the newest. The cliff moves to rooftop, which the TIMES rooftop floor refills. Option `electricity.baseyear_pv_split.rooftop_vintages: oldest` (`newest` restores the old rule) | `baseyear_pv_split.py`, `config.walloon.yaml` | `test_split_relabels_oldest_first_on_low_voltage`, `test_split_newest_first_on_request` |
| P2 | Phase-shifting transformers not shown, not modelled | **Drawn, not modelled.** Five Belgian ties carry a PST in the sources found (table in `data/walloon/grid_be/SOURCES.md`): Zandvliet–Rilland, Van Eyck–Maasbracht, Monceau–Chooz (220 kV), Aubange–Luxembourg (220 kV), Achêne–Lonny (delivered Nov 2025, commissioning unconfirmed). Modelling a PST makes a tie partly controllable. In PyPSA that means a controllable link in series with the line or an angle variable, and either one changes how the border NTC ceilings and Wallonia's import cap (which counts AC lines and DC links) see the tie. To be designed on its own | `config/pypsa2html.yaml` (`maps.grid.phase_shifters`) | – |
| P3 | Lines carry no voltage of their own: a 150 kV corridor on a one-bus zone (Limburg) reads 380 kV | Each zone corridor gets `v_nom_line` (kV) from the zone data (`kv` column, highest level of the corridor) | `belgian_zones.corridor_kv`, `LINE_VOLTAGE` | `test_zone_corridors_carry_their_own_voltage` |
| V1–V6 | pypsa2html: `zone hub` (100 GW) among the generation capacities; producers and consumers mixed; no heat capacity chart; zone polygons look like provinces; AC/DC and 380/150 kV not distinguished; parallel corridors shifted, not bent; neighbour ties end in the sea (Nemo) | Capacity charts: producers positive, consumers negative, no electricity-to-electricity links, a separate heat capacity chart. Grid maps: the three Belgian regions in light colours, no zone polygons, own line voltage, 380 kV solid / 150 kV dashed / DC distinct, PST markers, bent parallel corridors, neighbour ties ending inside the neighbour country | pypsa2html branch `viz-zonal-2` (to be merged before the report), `config/pypsa2html.yaml` | pypsa2html test suite |

### 0.3 Not changed

* Sankey electricity imbalance (+6 to +10 TWh at `enc_pe`, previous §10 item 5): investigated separately.
* 2050 EU biomass shadow price of about 1 000 EUR/MWh (R6): model-wide, for the next general review.
* Limburg has no EHV/HV transformer data: still one bus per zone, no transformation limit.

### 0.4 What to check in the results

* 2025: French nuclear 62.9 GW_e (corridor maximum), GB about 5.2, Flamanville 3 standing. The 2025 objective changes:
  no −1.5 bn Flamanville 3 credit, gas storage −14.3 bn, more French supply.
* 2030: no French rebuild. The objective falls by about 27 bn (LTO) and 14.3 bn (gas).
* 2050: Belgian offshore ≤ 6.27 GW.
* Walloon ground PV non-decreasing from 2025 on.
* Wallonia 2040: more solar than in the previous run (cumulative allowance), and a lower import-cap
  shadow price.
* NL nuclear 0.485 GW in 2040.
* Cost tables of 2025/2030: zone-line capex at the real annuity.
* Zonal against three-region on identical inputs: costs, Belgian flows, Walloon prices, offshore.

## 1. Identification

| Field | Value |
|---|---|
| Date of run (start → end) | 2026-12-18 07:43 (prepare) → 15:38 (last solve) |
| Operator | Claude (agent) for S. Quoilin |
| Run names (`run.name`) | `scen_central_zbe_h35_v2`, `scen_central_h35_v2` |
| Run prefix (`run.prefix`) | `walloon` |
| Config file(s) | `config/config.walloon.yaml config/config.walloon_5y.yaml config/config.walloon_h35_v2.yaml`, blocks `scen_central_zbe_h35_v2` and `scen_central_h35_v2` in `config/scenarios.walloon.yaml`, `cluster/config_cluster_nic6.yaml` |
| Code version | `a0c73905` (corrections of §0) with the report config of `1abae643`, synced 17 Dec |
| Outcome | Both runs optimal at every horizon, first attempt, plain settings. All checks of §0.4 pass (§7.1) |

## 2. Goal of the run

Re-run the Belgium-wide zonal run on the 5-year grid with the corrections of §0, and give it a three-region
twin with identical inputs. Questions: do the corrections remove the defects of the previous run, and what
do the zones change against three regions on the same grid?

## 3. Main parameters

As `scen_central_zbe_h35` (previous log §3), with the changes of §0. TIMES export
`scen_central_v1_3gw_261019_1910.vd`, weather 2010, 1 h, horizons 2025/2030/2035/2040/2050 (weights
5/5/5/10/10), BEWAL import cap 2.94 / 4.54 / 6.47 / 10.0 TWh.

## 4. Execution — where and how

| Phase | Where | Status (17 Dec 2026, evening) |
|---|---|---|
| Code sync | `pypsa-wal-zones` and the landing clone `pypsa-wal-zones-land`, content-only | Done. **Incident:** the first sync replaced 30 real TIMES `.vd` files in `pypsa-wal-zones/data/walloon/` with dangling links (they are symlinks on the office computer). They were restored with `cp -p` from the landing clone, which has the same checksum (`05ef2919…` for the export of this run) and the original mtime. The landing-clone sync excluded `*.vd` |
| Prepare | NIC6 compute node, `prepare-remote`, job **178115** (32 cores, 60 800 MB, 180 min), 244 jobs for both runs | Queued 17 Dec 17:14; ran 18 Dec 07:43–07:59 (16 min), `PREPARE_REMOTE_EXIT=0` |
| Gate and launch | `pypsa-wal-data/tmp/zones_test/p2h/v2_chain.sh` (office computer, background, one ssh every 10 min) | Waits for 178115. Then: `PREPARE_REMOTE_EXIT=0`; `v2_prepared_check.py` on the 2025 networks (fixed French tranche, French fixed fleet 61.27 GW_e, Flamanville 3 kept, GB < 6 GW_e, no nuclear built after 2025, gas storage preset, `v_nom_line`, committed-grid factor recorded); dry run = 8 `add_brownfield` + 10 solves; then `nic5.sh solve` (40 cores / 75 000 MB, `SOLVE_RUNTIME=240`) |
| Gate result (18 Dec 08:25) | login node | All checks OK for both runs: fixed French tranche, French fixed fleet 61.27 GW_e, Flamanville 3 kept (1 650 MW_e, `p_nom_min = p_nom`), GB 5.22 GW_e, no nuclear built after 2025, gas storage preset on 5 stores (DE 320 TWh), `v_nom_line` and 25 lines at ×10 (zonal). Walloon standing ground PV: the 2020 vintage only (515 MW), so no ground-PV retirement before 2045. Dry run 8 `add_brownfield` + 10 solves. **Launcher bug:** it waited for `squeue -j` to return nothing, but `squeue` errors out once Slurm has purged a finished job, so it looped from 07:59 to 08:25; fixed to `sacct` and re-run |
| Chains | NIC6 `batch`, orchestrator pid 957642 | Launched 08:28: `scen_central_h35_v2` 2025 (job 180006) started 08:27, `scen_central_zbe_h35_v2` 2025 (180007) queued. Twin 2025 done 10:04 (1 h 35, barrier with a slow tail from about iteration 470, peak 45.8 GB of 75 GB). Then 180007 and the twin 2030 (182589) queued with an estimated start of 13:43: 8 of the 12 `batch` nodes were draining for maintenance |
| Slurm account (18 Dec 10:20, user-approved) | NIC6 | Fair share on `ceci` was 0.0099 (used up), on `ulg` 0.9996. The pending jobs were moved with `scontrol update JobId=… Account=ulg`; `p2h-zones/v2_ulg.sh` (login node, one `squeue` every 2 min) moves every later pending job (horizons, landing, reports, comparison) until `v2_after.sh` has submitted and nothing is pending. Effect is limited: priority 0.35 M → 0.75 M, because the `JOBSIZE` factor (weight 10⁹, small jobs favoured) gives 1-core jobs 4–28 M; it now ranks above the other multi-core jobs only |
| Landing, reports, comparison | `p2h-zones/v2_after.sh` (NIC6 login node, pid 698670, one check every 10 min) | When the 10 networks exist and the orchestrator has stopped: landing of each run (`zones_land_job.sh`, one after the other), pypsa2html build of each (`p2h_job.sh build`), comparison zonal vs twin (`out/compare_v2`, reference `scen_central_h35_v2`) |
| HTML report | pypsa2html `main` at `2a8e6e5` (new capacity charts and grid maps, §0.2), copied to `/scratch/users/s/q/squoilin/pypsa2html`; config `p2h-zones/config/pypsa2html.yaml` generated from the repo config (root, scenarios, output) | Checked on `scen_central_zbe_h35` (Maps and Capacities pages rebuilt on the login node, 4.4 GB, 4 min): the three regions with their real outlines, `zone hub` gone, producers positive and consumers negative |

## 5. Timings

| Step | Zonal `scen_central_zbe_h35_v2` | Three-region `scen_central_h35_v2` |
|---|---|---|
| Prepare (both runs, one job) | 16 min (18 Dec 07:43 → 07:59) | same job |
| Solve 2025 | 40 min 18 s, Gurobi 2 146 s (177 barrier iterations) | 1 h 35 min 15 s, Gurobi 5 521 s (624 iterations, slow tail from about 470) |
| Solve 2030 | 1 h 01 min 03 s, 3 390 s (226) | 38 min 54 s, 2 115 s (192) |
| Solve 2035 | 57 min 30 s, 3 164 s (220) | 32 min 25 s, 1 738 s (193) |
| Solve 2040 | 57 min 50 s, 3 205 s (286) | 50 min 23 s, 2 801 s (241) |
| Solve 2050 | 47 min 51 s, 2 639 s (291) | 39 min 46 s, 2 157 s (182) |
| Brownfield steps | 19–24 s each | 19–24 s each |
| Chain, first solve start → last solve end | 10:21 → 15:38 (5 h 17, of which about 50 min queued between horizons) | 08:27 → 14:04 (5 h 37, of which about 1 h 20 queued) |
| Landing (`zones_land_job.sh`) | 2 min 05 s | 1 min 52 s |

Every horizon of both runs solved at the first attempt with plain settings (no NumericFocus, no
re-solve). The zonal 2040, which stalled in earlier runs, solved in 286 iterations. The zonal 2025 waited
2 h in the queue (8 of the 12 `batch` nodes draining for maintenance); it started 10:21, a few minutes
after the move to the `ulg` account (§4).

## 6. Resource usage

| Metric | Zonal | Three-region |
|---|---|---|
| LP size 2025 | 37.06 M rows, 16.18 M columns, 83.5 M nonzeros | 27.51 M rows, 12.87 M columns, 63.1 M nonzeros |
| LP size 2035 (largest) | 39.06 M rows, 17.28 M columns, 91.5 M nonzeros | 29.47 M rows, 13.97 M columns, 70.7 M nonzeros |
| LP size 2050 | 36.77 M rows, 16.29 M columns, 87.9 M nonzeros | 28.36 M rows, 13.60 M columns, 68.7 M nonzeros |
| Peak RAM per solve (`MaxRSS` of the `.0` step, GiB) | 47.7 / 45.8 / 49.5 / 51.5 / 50.4 | 43.7 / 50.0 / 56.4 / 49.2 / 50.3 |
| Request | 40 cores, 75 000 MB (71.5 GiB); 79 % at most | same |

The zones add about 35 % to the LP (9.6 M rows in 2025) and take 1.1 to 1.8 times the three-region
barrier time, except in 2025 (0.4: the three-region barrier had a slow tail).

## 7. Results

Both runs, all horizons: status `ok`, termination `optimal`. Checks by
`pypsa-wal-data/tmp/zones_test/p2h/v2_checks.py` (both runs and the previous `scen_central_zbe_h35`),
zone details by `results_h35.py`, French nuclear by `fr_nuclear.py` (NIC6 jobs, `p2h-zones/logs/`).

| Objective, bn EUR/a | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| Zonal v2 | 311.40 | 328.15 | 238.62 | 217.10 | 301.00 |
| Three-region v2 | 311.36 | 327.69 | 238.38 | 215.59 | 299.81 |
| Zonal, previous run (`scen_central_zbe_h35`) | 332.67 | 374.80 | 249.24 | 223.64 | 286.99 |
| New investment, zonal v2 | 23.8 | 104.0 | 46.1 | 59.6 | 217.2 |
| Running costs, zonal v2 | 287.6 | 224.1 | 192.5 | 157.5 | 82.9 |

A myopic objective holds the investment of its own horizon plus that year's running costs; do not compare
it across horizons.

### 7.1 Checks of §0.4

| Check | Expected | Zonal v2 | Verdict |
|---|---|---|---|
| French nuclear 2025 | 62.9 GW_e | 62.92 (fixed tranche 21.86 + vintages 1985–2005 39.41 + Flamanville 3 1.65) | OK (previous 39.4) |
| GB nuclear 2025 | about 5.2 | 5.22 | OK (previous 8.66) |
| Flamanville 3 standing | 1.65 GW_e on `FR nuclear-2025` | 1 650 MW_e, `p_nom_min = p_nom` | OK |
| 2025 objective | no −1.5 bn FL3 credit, gas −14.3 bn, more French supply | −21.3 bn: new investment −14.8 (gas store −14.33), running costs −6.4 (France 62.9 GW instead of 39.4) | OK |
| No French rebuild in 2030 | life extension only | `FR nuclear LTO-2030` 26.94 GW_e of 27.96 allowed, at the life-extension annuity (358 k EUR/MW_e·a against 905 k for new build); no new build | OK |
| 2030 objective | about −27 (nuclear) −14.3 (gas) bn | −46.7 bn, all in new investment (150.5 → 104.0): nuclear about −35.5 (45.1 bn of new build replaced by 9.6 bn of extension), gas −14.3, the rest +3.3 | OK, larger than expected |
| Belgian offshore 2050 | ≤ 6.27 GW | 6.27 (island 3.50, coast 2.77) | OK (previous 9.77) |
| Walloon ground PV non-decreasing | from 2025 on | 0.90 / 0.90 / 0.90 / 4.92 / 5.95 GW. Standing vintages: 2020 (515 MW) and 2025 (382 MW) until 2040 | OK (previous 0.90 → 0.55 in 2035) |
| Wallonia 2040: more solar | above 14.6 GW | 17.1 GW (ground 4.9, rooftop 12.2) | OK |
| Wallonia 2040: lower import-cap shadow price | below 36 EUR/MWh | 3.3 EUR/MWh (cap 6.47 TWh, binding) | OK |
| NL nuclear 2040 | 0.485 GW | 0.485 | OK (previous 2.1) |
| Committed-grid factor out of the cost tables | 1 on every zone line after the solve | 0 lines with a factor ≠ 1 in 2025 and 2030 (column absent from 2035, no committed line left) | OK in the networks; report tables checked in §8 |
| Gas storage not charged again | no 14.3 bn item | 0.001–0.006 bn per horizon, 599 TWh of working gas preset | OK |

**2050 rises by 14.0 bn against the previous run** (301.0 against 287.0). This follows from D1: the
3.5 GW of extra Belgian offshore that the previous run built in 2050 are replaced by more expensive
supply, and the French fleet is 54.0 GW_e (previous 59.8).

### 7.2 Zonal against three regions (identical inputs)

| | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| Objective, zonal − three-region (bn EUR/a) | +0.05 | +0.46 | +0.24 | +1.51 | +1.19 |
| Walloon price, load-weighted (EUR/MWh), zonal / three-region | 90.9 / 90.9 | 127.4 / 118.4 | 107.2 / 106.0 | 104.0 / 99.7 | 131.2 / 121.8 |
| Flemish price | 88.4 / 92.3 | 121.8 / 118.9 | 106.3 / 107.0 | 98.1 / 97.2 | 114.6 / 114.3 |
| Brussels price | 92.0 / 92.1 | 126.6 / 119.3 | 112.5 / 107.3 | 105.4 / 97.8 | 160.0 / 116.1 |
| Walloon solar (ground + rooftop, GW) | 2.7 / 2.7 | 5.9 / 5.9 | 9.3 / 9.3 | 17.1 / 17.0 | 23.7 / 20.4 |
| Walloon import-cap shadow price (EUR/MWh) | – | 0 / 0 | 0 / 0 | 3.3 / 2.4 | 0 / 5.0 |
| Belgian offshore (GW) | identical: 2.27 / 2.27 / 4.36 / 5.80 / 6.27 | | | | |
| Nuclear, all countries | identical except BEWAL 2040 (1.00 against 1.03 GW_e) | | | | |

* The zones cost 0.05 to 1.5 bn EUR/a, at most 0.7 % of the objective.
* The zonal prices are those of the zone buses weighted by their load. Wallonia is 4 to 9 EUR/MWh dearer
  in 2030, 2040 and 2050. **Brussels is 44 EUR/MWh dearer in 2050.** The zonal model has Brussels as
  one bus, tied to the grid by a single fixed 150 kV corridor to Halle-Vilvoorde (850 MVA, about
  600 MW usable). Brussels' time-mean price is below 160, so the gap sits in the high-load hours.
* In 2050 the zonal run builds 3.8 GW more Walloon rooftop PV (17.8 against 13.9 GW) and 0.6 GW less
  ground PV. Local generation replaces imports that the fixed 150/70 kV corridors cannot carry. With that,
  Wallonia stays under its 2050 import cap, while the three-region twin hits it (5.0 EUR/MWh).

### 7.3 Belgian grid, congestion and prices (zonal)

* Belgian corridors and ties built per horizon: 0.10 / 0.18 / 1.21 / 4.41 / 14.67 GVA (previous run 0.13 /
  0.25 / 1.25 / 4.21 / 15.93). EHV/HV transformation 17.7 / 19.0 / 21.4 / 24.8 / 31.5 GVA.
* 2050 builds: Antwerpen–NL +2.3, Limburg North–NL +1.5, Gent–Coast +1.5 (previous run 2.8, inflated
  by the offshore excess), Gent–Waasland +1.2, South Ardenne–North Ardenne +0.9.
* Boucle du Hainaut and Ventilus: 6 GW usable each, at most 17 % mean load in 2050 and never at
  their limit. They are floors, not choices.
* Congestion rent on Belgian lines: 0.06 / 0.88 / 0.66 / 0.73 / 3.17 bn EUR/a.
* Zonal spread (time mean of max − min over the 43 zone buses): 7 / 46 / 40 / 51 / 215 EUR/MWh; EHV buses
  only 7 / 42 / 34 / 32 / 101.
* **2050: the fixed 150/70 kV corridors set the Walloon and Brussels prices.**
  * Time-mean prices of the most expensive Walloon HV buses: Brabant wallon 208, Namur HV 173,
    Charleroi HV 162, Mons HV 160 EUR/MWh, against 92 at Huy HV.
  * Corridors at their limit: Dendermonde–Halle-Vilvoorde 4 825 h, Halle-Vilvoorde–Brabant wallon
    (189 MW usable) 3 899 h, Huy–Namur (189 MW) 3 144 h, Leuven–Huy 1 723 h,
    Gent–Coast 150 kV 1 212 h, Hainaut West–Mons 1 016 h.
  * These corridors are fixed by design (`_apply_line_rules`: no `s_nom_max` for the loss
    approximation), and the HV-only zones have no EHV transformer to fall back on.
* Negative prices: 1 622 h at Dendermonde, 1 483 at Huy HV, 1 325 at Waasland in 2050; minimum
  −1 266 EUR/MWh. Same pattern as the previous run (Dendermonde 1 869 h).

### 7.4 Nuclear

| GW_e | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| FR | 62.9 | 63.5 | 63.5 | 66.0 | 54.0 |
| of which life extension (tranche of the horizon) | 21.9 | 26.9 | 28.7 | 28.0 (max) | 40.0 (max) |
| GB | 5.2 | 2.8 | 4.5 | 9.1 | 14.0 |
| NL | 0.5 | 0.5 | 0.5 | 0.5 | 7.0 |
| BE (BEVLG + BEWAL) | 3.9 | 2.0 | 2.0 | 2.0 | 6.0 |

* French new build: +1.45 GW_e in 2040 and +10.9 in 2050. **It is booked on the link
  `FR nuclear-2025`** (Flamanville 3's), which `add_BEWAL_nuclear` makes extendable again from 2040, so
  the new reactors carry build year 2025 (§10).
* GB 2030 falls to 2.8 GW_e (AGR closures) before the 2035–2050 new build.

Result folders (NIC6): `pypsa-wal-zones/results/walloon/scen_central_{zbe_,}h35_v2/`, landed in
`pypsa-wal-zones-land/results/walloon/`, reports in `p2h-zones/out/scen_central_{zbe_,}h35_v2/` and the
comparison in `p2h-zones/out/compare_v2/`. Nothing is pulled to the office computer.

## 8.–12.

Pending (publication, review, next steps).
