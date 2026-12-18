# Solve log — `scen_central_zbe_h35_v2` and its three-region twin `scen_central_h35_v2`

Status (18 Dec 2026, evening): **complete**. Both runs optimal at every horizon (chains 08:27 → 15:38), every check of §0.4 passes, reviewed (§11), published (§8). Main finding: in 2050 the fixed 150/70 kV corridors shape Wallonia and Brussels (R1); decisions H1–H5 in §12.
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
  one bus, attached to the Halle-Vilvoorde HV bus by an unlimited link (`BEBRU-BEVLG_HVV HV`,
  100 GW), so it takes that bus's price: 160.1 EUR/MWh time-mean in 2050, against 110.5 at
  Halle-Vilvoorde EHV. The EHV/HV transformer between them is never at its limit; the fixed 150 kV
  corridors meshed with it are (Dendermonde–Halle-Vilvoorde 4 825 h, Halle-Vilvoorde–Brabant wallon
  3 899 h), and through the meshed flows they set the HV price (`brussels_check.py`, NIC6 job 196030).
  *Corrected 18 Dec evening: the first version blamed a single 850 MVA Brussels corridor, which the
  model does not have (`_add_hv_lines` skips every corridor touching BEBRU).*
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

### 7.5 What the zones change in 2050

From the comparison report (`compare_v2`, reference the three-region twin):

| 2050, zonal / three-region | Belgium | Wallonia | Brussels |
|---|---|---|---|
| Net electricity import (TWh) | 24.7 / 38.1 | 1.6 / 10.0 | 5.0 / 13.5 |
| Gas-fired generation (TWh) | 27.1 / 16.5 | 11.2 / 3.2 | 7.4 / 1.9 |
| of which CCGT with capture (TWh) | 14.3 / 4.2 | 7.1 / 0 | 5.2 / 0.3 |
| Gas power plants (GW) | 8.7 / 5.7 | 4.6 / 2.3 | 1.6 / 0.4 |
| Batteries (GW) | 14.4 / 11.2 | 6.1 / 5.1 | 2.3 / 0.1 |
| Curtailment of variable renewables (%) | 4.7 / 1.1 | 7.4 / 0 | 0.9 / 10.3 |
| Annual cost in the region (bn EUR/a) | 28.2 / 25.8 | 10.9 / 9.4 | 1.54 / 0.85 |
| Electricity price, load-weighted (EUR/MWh) | 120.7 / 117.4 | 132.7 / 123.2 | 159.7 / 115.4 |

* Where the 150/70 kV corridors saturate (§7.3), the zonal model replaces imports with local supply:
  gas plants with capture, batteries and rooftop PV in Wallonia and Brussels. At the same time it
  curtails 7.4 % of Walloon wind and solar that cannot leave the zones.
* Belgium costs 2.4 bn EUR/a more in 2050 (Wallonia +1.5, Brussels +0.7). The whole model costs only
  1.2 bn more: part of the Belgian cost moves out of the neighbours' bills.
* Brussels already diverges in 2035 and 2040. Its gas generation is 4.2 and 8.2 TWh against 1.9 and
  3.1, and its cost is 0.80 and 0.95 bn against 0.71 and 0.72.
* 2025–2030 the two runs are close (Belgian cost within 0.4 bn, the same fleets).

## 8. Publication

| Item | Value |
|---|---|
| Raw results / Explorer (S3) | not published: prototype run, no ClimAct extraction |
| HTML report | `https://pypsa.squoilin.eu/scen_central_zbe_h35_v2_20261218/`, published 18 Dec (standing authorisation). Hub page with a banner (internal prototype test, read the review first), the zonal report (`pypsa/`), the three-region twin (`twin/`), the comparison zonal against three regions (`compare/`), the review and next steps (`review.html`), and links to the TIMES Sankeys and indicators of the published `scen_central_20261019` (same TIMES export) |
| How | reports built on NIC6 (jobs 192852 and 192857, 33 and 36 min, 0 errors, pypsa2html `main` `2a8e6e5`); comparison on the NIC6 login node (16 s, §9); staging `pypsa-wal-data/tmp/zones_test/p2h/publish/scen_central_zbe_h35_v2/html/` (82 MB); every page answers 200, rsync with `--delete --chmod=D755,F644`, key `rsa_labothap` |
| Report checks before publishing | Capacities: producers above zero, consumers below, no `zone hub`, a separate heat chart (V1–V3). Costs: Walloon transmission lines 53 / 69 M EUR in 2025 / 2030 against 195 / 242 M in the previous run, the same from 2035 (D7). Maps: the three regions coloured, Nemo ending in Great Britain |
| Known link defect | the report's "Compare scenarios" header link points to `/compare/index.html` at the site root (as in every published report); the comparison is linked from the hub |

## 9. Issues encountered and fixes

* **Solves:** none. Every horizon of both runs at the first attempt, plain settings.
* **Launcher** (§4): the wait loop used `squeue -j`, which errors once Slurm purges a finished job. It
  looped 26 min before the launch; it now uses `sacct`.
* **Queue:** 8 of the 12 `batch` nodes were draining for maintenance in the morning, and the fair share
  on `ceci` was used up. The pending jobs moved to `ulg` (user's approval, §4); the zonal 2025 started
  within minutes.
* **Comparison job:** `v2_after.sh` submitted it with `sbatch --wrap`, which runs under `sh`; sourcing
  conda failed and the job died in 1 s. Built by hand on the login node (16 s). For the next run, use a
  script file.
* **`review_run.py`** needs `PYTHONPATH=.` (it imports `scripts.walloon_scripts`); the first submission
  failed on the import and was re-run.

## 10. Follow-ups / pending

1. **The 150/70 kV corridors are fixed** (`_apply_line_rules`), and the HV-only zones (Hainaut West,
   Mons, Brabant wallon, Leuven, Westhoek) have no EHV transformer. In 2050 they set the Walloon and
   Brussels supply (§7.3, §7.5). A design decision (§12).
2. **Brussels** is attached to the Halle-Vilvoorde HV bus by an unlimited link; the 850 MVA corridor
   of the zone data (`BEZHV BEBRU-BEVLG_HVV`) is not in the model. Its 2050 price is that HV bus's,
   set by the saturated fixed 150 kV corridors around Halle-Vilvoorde (item 1). *Corrected 18 Dec
   evening (the first version said Brussels hung on that 850 MVA corridor).*
3. **French new build is booked on `FR nuclear-2025`** (Flamanville 3's link), which `add_BEWAL_nuclear`
   makes extendable again from 2040. Costs and capacities are right, the build year is not: charts by
   vintage show 12.4 GW_e of new reactors as 2025. Fix: a new-build link per horizon.
4. **`review_run.py`** (carried over from the previous log, §12 step 2): skip the region-pair NTC check
   when `walloon_zones` is on; drop the "0 vs 0" false positive (DE, LU); add a Belgian offshore
   ceiling check. Also: the agri-PV potential check compares the standing ground PV with the potential
   for new agri-PV (FAIL in 2025/2030, pre-existing).
5. **`v2_after.sh`-style waiters:** submit the comparison as a script, not `--wrap`.
6. Pre-existing, unchanged: Sankey `enc_pe` inflow gap of +6 to +10 TWh; 2050 biomass boilers deliver
   0.94 TWh_th less than their pinned heat; 2050 EU biomass dual about 1 000 EUR/MWh and CO₂ price
   about 670 EUR/t (both runs); NL plant data 515 MW_e against Borssele's 485.

## 11. Critical review

**Reviewed by / date:** Claude (agent), 18 Dec 2026, against `docs/run-review-checklist.md`. Scripted
half: `review_run.py` on every horizon of both runs in the landing clone (NIC6 job 193310, outputs
`p2h-zones/logs/review_v2_<run>_<year>.txt`).

**Headline counts** (PASS · WARN · FAIL):

| | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| Zonal | 52 · 5 · 5 | 35 · 5 · 5 | 38 · 6 · 3 | 40 · 5 · 2 | 38 · 6 · 2 |
| Three-region | 55 · 5 · 4 | 38 · 5 · 4 | 41 · 6 · 2 | 42 · 5 · 2 | 41 · 5 · 2 |
| Previous zonal run | 52 · 4 · 5 | 35 · 4 · 5 | 38 · 5 · 3 | 41 · 5 · 1 | 38 · 5 · 2 |

Every FAIL is a script limit or pre-existing: the "0 vs 0" nuclear false positive (DE, LU, all
horizons), NL 515 against 485 MW_e (2025, 2030), the Walloon agri-PV potential check (2025, 2030), and in
the zonal run the region-pair NTC check (2025–2035), which the zone corridors replace by design. The
previous run's FAILs on GB nuclear (Hinkley Point C) and French 2050 nuclear are gone. WARNs: Gurobi
conditioning messages, zero-cost capacities (hub links), the `enc_pe` gap, the NL 2050 corridor of
7 GW flagged as suspicious, and (zonal, 2050) the Walloon–Flemish zone corridors taken together at a
limit 61 % of the hours.

| Level | Verdict |
|---|---|
| 0 provenance | **pass**. Both runs from one Snakemake call, same configs apart from `walloon_zones`; TIMES export `scen_central_v1_3gw_261019_1910.vd`, 1 h, weather 2010; code `a0c73905` (§1) |
| 0b commit intent | **pass**: every decision of §0 does what it said (§7.1) |
| 1 solve | **pass**: ten `optimal`, interior point, the usual conditioning warnings |
| 2 TIMES soft link | **pass with caveat** (pre-existing): 2050 biomass boilers 0.94 TWh_th short |
| 3 accounting | **pass with caveat** (pre-existing): the `enc_pe` gap. The objective split adds up in every horizon, 2025/2030 included (the committed deterrent is not used) |
| 4 constraint compliance | **pass**: offshore ceiling 6.27 GW in 2050, nuclear corridors (FR 62.9 in 2025, life-extension tranches at or below their maxima, NL 0.485 in 2040), the Walloon import cap (binding in 2040 in both runs, in 2050 in the three-region twin) |
| 5 realism | **caveats**: 2050 zonal supply of Wallonia and Brussels (R1); French vintage labels (R2) |
| 6 prices / costs | **caveats**: 2050 HV-zone and Brussels prices (R1); model-wide 2050 biomass and CO₂ duals (R3) |
| 7 TIMES consistency | as level 2; the zones do not change the TIMES side |
| 8 robustness | one weather year, interior-point solutions; the twin is the sensitivity to the zones |

### Findings

**R1. In 2050 the fixed 150/70 kV grid shapes Wallonia and Brussels.**
* Brabant wallon 208, Namur 173, Charleroi 162 EUR/MWh on time average; Brussels 160 load-weighted
  against 115 in the twin.
* Belgium imports 13.4 TWh less and burns 10.6 TWh more gas, mostly in new CCGTs with capture in
  Wallonia (7.1 TWh) and Brussels (5.2 TWh). Walloon curtailment is 7.4 % against 0.
* Belgian cost +2.4 bn EUR/a (Wallonia +1.5, Brussels +0.7).
* **Cause:** the HV corridors are fixed by design. Brussels, attached without limit to the
  Halle-Vilvoorde HV bus, takes the price that the saturated corridors around Halle-Vilvoorde set there
  (Dendermonde–Halle-Vilvoorde 4 825 h at the limit, Halle-Vilvoorde–Brabant wallon 3 899 h; the
  EHV/HV transformer never). In reality Elia reinforces the 150 kV grid; the model cannot.
  *Corrected 18 Dec evening: the first version said Brussels hung on one 850 MVA corridor.*
* **To do:** §12, decision H1/H2 before the zonal 2050 results are used.

**R2. French new reactors carry build year 2025** (§10 item 3): +1.45 GW_e in 2040 and +10.9 in 2050
on Flamanville 3's link. No effect on costs or decisions up to 2050; vintage charts are wrong.

**R3. Model-wide 2050 values** (pre-existing, both runs): EU biomass dual about 1 000 EUR/MWh, CO₂ price
668–674 EUR/t.

**R4. Zonal artefacts already known:** negative prices at Flemish nodes in 2050 (Dendermonde 1 622 h,
minimum −1 266 EUR/MWh); hub links of zero cost must not be plotted (the report already drops them).

### What passed cleanly

* All corrections of §0: the 2025 French and British nuclear fleets, Flamanville 3, no 2030 French
  rebuild, gas storage, the 2050 offshore ceiling, Walloon ground PV, the cumulative solar allowance
  (Wallonia 2040 17.1 GW, import-cap dual 3 EUR/MWh instead of 36), the Dutch 2040 corridor, the real
  line annuities in the reports.
* Ten solves at the first attempt with plain settings, at most 56 GiB per solve.
* Landing, two reports and the comparison with no error; the new capacity charts and grid maps.
* The zonal and three-region runs agree to 0.2 % on system cost up to 2035, with the same nuclear and
  offshore fleets in every horizon.

### Numbers that must not be cited outside the team

* Zonal 2050 results for Wallonia and Brussels: prices, gas generation, curtailment, costs (R1), and the
  zonal-against-three-region cost gap from 2040 (R1).
* Build-year breakdowns of French nuclear (R2).
* 2050 biomass and CO₂ shadow prices (R3).
* Every number of this prototype stays internal until the zonal model is accepted as a reference.

## 12. Next steps

**Step 1: decisions (user, with Claude).**

| # | Item | Decision needed | Proposal |
|---|---|---|---|
| H1 | HV corridors fixed (R1, §10 item 1) | make the 150/70 kV corridors extendable, or keep them fixed | extendable, with a finite `s_nom_max` (the loss approximation needs it), for example 3 × today's rating, at a 150 kV cost per MVA·km; and an EHV/HV transformer option in the HV-only zones |
| H2 | Brussels' single corridor (§10 item 2) | check the rating, and whether Brussels gets its own EHV connection | check the 850 MVA and the 36 kV circuits against the source first; then decide |
| H3 | French new-build vintage (R2) | confirm | a new-build link per horizon in `add_BEWAL_nuclear` |
| H4 | Published 10-year central batch | re-run with D2/D3/D6, or not | compare the twin with the published `scen_central` first (2025 France 62.9 against 39.4 GW_e; 2030 objective) and decide |
| H5 | `review_run.py` (§10 item 4) | confirm | the four script fixes |

**Decisions (user, 18 Dec 2026, evening), one by one after a pros/cons review:**

| # | Decision | Notes |
|---|---|---|
| H1 | **A: 150/70 kV corridors extendable, with a ceiling** | `s_nom_max` finite (loss approximation), e.g. today's rating + 2x; cost = the 380 kV corridors' cost per MW·km x a 150 kV factor, ×2 (an estimate, no source yet), with a sensitivity at ×1 and ×3. No transformer option in the HV-only zones for now (option B, if A leaves them congested) |
| H2 | **A: check the Brussels corridor's rating, then expand through H1** | Verify the 850 MVA and the 36 kV share against the OSM extract (NIC6) and Elia's 2018 static data; correct the rating if needed. No 380 kV bus inside Brussels, no merge with Halle-Vilvoorde |
| H2 (correction) | **No code change** | Taken back while implementing (18 Dec evening): the 850 MVA corridor H2 was about is not in the model; Brussels hangs on the Halle-Vilvoorde HV bus through an unlimited link, and what binds there are the 150 kV corridors that H1 makes extendable. Recorded in the v3 run log |
| H3 | **A: one new-build nuclear link per horizon** | `<country> nuclear-<horizon>` extendable at the horizon's cost; the 2025 link stays fixed (Flamanville 3, earlier builds). Audit the name lookups (`nuclear-2025`), tests, and check that the nuclear fleets are unchanged |
| H4 | **B: re-run `scen_central` alone on the 10-year grid first** | With H3 in the code; compare with the published `scen_central_20261019` on Belgian and Walloon indicators, then decide on the other 11 runs of the 19 Oct batch |
| H5 | **A: all four `review_run.py` fixes** | Zonal-aware NTC check, no "0 vs 0" false positive, Belgian offshore ceiling check, agri-PV potential item checked first, then fixed |

**Step 2: implementation (Claude, after step 1).** Code and tests for H1–H3 and H5; dry runs.

**Step 3: re-run.** The zonal run only (`scen_central_zbe_h35_v3`, about 5.5 h on NIC6). The twin does
not change with H1/H2, so the comparison can reuse this one.

**Step 4.** Review, publish, compare with this run; then decide whether the 5-year zonal run replaces
`scen_central_zbe` as the Belgium-wide reference.

**Not blocking:** the Sankey imbalance, the 2050 biomass shadow price (R3), the report's "Compare
scenarios" link, phase-shifting transformers in the model (P2).
