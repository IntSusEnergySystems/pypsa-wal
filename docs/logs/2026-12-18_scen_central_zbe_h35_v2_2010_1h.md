# Solve log — `scen_central_zbe_h35_v2` and its three-region twin `scen_central_h35_v2`

Status (18 Dec 2026, 10:25): **solving**. Launched 08:28 after the NIC6 maintenance (17 Dec 13:56 → 18 Dec about 07:40). Twin 2025 done 10:04; zonal 2025 and twin 2030 queued (estimated start 13:43, half the nodes draining), moved to the `ulg` account.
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
| Date of run (start → end) | 2026-12-18 07:43 (prepare) → pending |
| Operator | Claude (agent) for S. Quoilin |
| Run names (`run.name`) | `scen_central_zbe_h35_v2`, `scen_central_h35_v2` |
| Run prefix (`run.prefix`) | `walloon` |
| Config file(s) | `config/config.walloon.yaml config/config.walloon_5y.yaml config/config.walloon_h35_v2.yaml`, blocks `scen_central_zbe_h35_v2` and `scen_central_h35_v2` in `config/scenarios.walloon.yaml`, `cluster/config_cluster_nic6.yaml` |
| Code version | pending (the commit of §0) |
| Outcome | pending |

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

## 5.–11.

Pending.
