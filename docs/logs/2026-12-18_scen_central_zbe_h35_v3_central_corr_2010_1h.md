# Solve log — `scen_central_zbe_h35_v3` (zonal) and `scen_central_corr` (published central, corrected)

Status (18 Dec 2026, 21:20): **solving**. Both prepares done and gated; chains launched 21:15 (central) and
21:19 (zonal); the 2025 solves wait for nodes (Slurm estimate 22:05 and 22:30).

Follows the review of `scen_central_zbe_h35_v2` (`2026-12-18_scen_central_zbe_h35_v2_2010_1h.md` §11–§12).
From this run on the user asked Claude to work autonomously and to document its decisions here (18 Dec,
evening); the table below lists them with their reason.

## 0. Decisions

### 0.1 Taken by the user (18 Dec, after a pros/cons review; v2 log §12)

| # | Decision |
|---|---|
| H1 | 150/70 kV corridors extendable up to a ceiling (3x the zone-data rating), at the 380 kV cost per MW·km x 2; sensitivity x1 / x3 later; no transformer option in the HV-only zones for now |
| H2 | Check the Brussels corridor's rating, then expand through H1 (taken back, D-B below) |
| H3 | One nuclear new-build link per horizon |
| H4 | Re-run the published central alone on its 10-year grid first, compare, then decide on the other 11 runs of the 19 Oct batch |
| H5 | All four `review_run.py` fixes |
| Account | `ulg` as the new NIC6 default Slurm account |

### 0.2 Taken by Claude (autonomy, 18 Dec evening)

| # | Decision | Reason |
|---|---|---|
| D-A | H1 implemented as options `walloon_zones.lines.hv_extendable / hv_max_factor / hv_cost_factor`, default off in the code, **on in `config.walloon.yaml`** (3.0, 2.0). The HV corridors keep what earlier horizons built (`s_nom`, carried by brownfield) and get `s_nom_max = max(3 x zone-data rating, s_nom)`. In committed horizons (≤ 2030) the inner HV corridors carry the x10 deterrent like the 380 kV ones | The decision is a model design change for the zonal model; it must not reach non-zonal runs (`walloon_zones.enable` is off there). The deterrent keeps 2025/2030 at the committed grid, as for the EHV corridors. Before H1 the HV corridors had `capital_cost = 0`: an extendable corridor must get a cost |
| D-B | **H2: no code change.** The 850 MVA corridor `BEZHV BEBRU-BEVLG_HVV` is not in the model: `_add_hv_lines` skips every corridor touching BEBRU, and Brussels hangs on the Halle-Vilvoorde HV bus through an unlimited link (100 GW). In 2050 (v2) that HV bus was 160 EUR/MWh against 110 at Halle-Vilvoorde EHV, with the EHV/HV transformer never at its limit and the 150 kV corridors Dendermonde–Halle-Vilvoorde (4 825 h) and Halle-Vilvoorde–Brabant wallon (3 899 h) at theirs (`brussels_check.py`, NIC6 job 196030) | The v2 review blamed the wrong element (corrected in the v2 log and on the published review). What binds is what H1 makes extendable |
| D-C | H3: in the base year the seed `<node> nuclear-2025` itself stays the new-build option (Flamanville 3 kept as `p_nom_min`); from the next horizon `add_BEWAL_nuclear` adds `<node> nuclear-<horizon>` (a copy of the seed with that build year). The LTO sizing counts neither the seed nor the per-horizon links as standing; brownfield drops an unbuilt per-horizon link like any other asset and still keeps the seed | Same pattern as every other myopic technology. The LTO exclusion keeps the existing rule that new build never displaces life extension; dropping unbuilt per-horizon links avoids carrying 1e-7 MW dust (the reason the seed has its own exemption) |
| D-D | H4: the corrected central is **`scen_central_corr`**, an exact copy of the `scen_central` block, run in NIC6's batch directory `pypsa-wal` (10-year config: `config.walloon.yaml` + `config.walloon_corr.yaml`) | A new name keeps the published `scen_central` networks untouched. A second orchestrator cannot share `pypsa-wal-zones` (one `orchestrate.pid` / log per directory) |
| D-E | H5 fix 4: the Walloon ground-PV row is a **fleet cap** (the land-use constraint subtracts what stands), so the FAIL of 2025/2030 (200 MW against 897 MW standing) is a real data inconsistency, not a script error. The check now reports a cap below the standing fleet as a **data WARN** ("no new build possible") and keeps the FAIL for a real breach. The data row is not changed | Checked on the v2 networks (`pv_check.py`, job 196088): prepared 2025 vintage `p_nom_min` 381.9 against `p_nom_max` 200 (the solve lifts the max to the min); 2030 vintage `p_nom_max` 0. So the model allows no new ground PV in 2025–2030. Whether 200 MW means "new sites" (then the rows should read standing + 200) is a data question for the user (§10) |
| D-F | `ulg` default on NIC6 only (`cluster/config.sh`); NIC5 stays `ceci` | The user's login has no `ulg` association on NIC5 (`sacctmgr`) |
| D-G | Code sync to NIC6 by content (`rsync -rc`, no `-t`, `*.vd` and symlinks skipped) into both run directories | Copying local timestamps would move Snakemake's mtime triggers; `.vd` files are symlinks locally (the 17 Dec incident) |
| D-H | The three-region twin is **not** re-run | H1 changes the zones only; H3 changes link names and vintages, not decisions (checked by the gate and §7 on the zonal run); the v2 twin stays the like-for-like reference |

### 0.3 What to check in the results

* Zonal 2050: Walloon HV-zone and Brussels prices close to the twin's; less gas with capture in Wallonia
  and Brussels; which HV corridors are built, and their cost; zonal − twin cost gap below v2's 1.2 bn.
* Committed horizons: HV builds in 2025/2030 near zero (x10 deterrent).
* Nuclear: `<node> nuclear-2030/2035/2040/2050` links carry the new build; fleets per country equal to
  v2 (FR 62.9 / 63.5 / 63.5 / 66.0 / 54.0 GW_e).
* `scen_central_corr` against the published `scen_central` (19 Oct): 2025 French fleet 62.9 (was 39.4),
  no 2030 French rebuild, objectives −14 bn per horizon (gas storage), and the Belgian / Walloon
  indicators that decide H4's next step.
* `review_run.py`: no false FAIL left; the offshore ceiling and zone-corridor checks pass.

## 1. Identification

| Field | Value |
|---|---|
| Date of run | 2026-12-18 (prepare queued ~20:30) → pending |
| Operator | Claude (agent) for S. Quoilin, autonomous from 18 Dec evening |
| Run names | `scen_central_zbe_h35_v3` (NIC6 `pypsa-wal-zones`), `scen_central_corr` (NIC6 `pypsa-wal`) |
| Config files | zonal: `config/config.walloon.yaml config/config.walloon_5y.yaml config/config.walloon_h35_v3.yaml`; central: `config/config.walloon.yaml config/config.walloon_corr.yaml`; blocks in `config/scenarios.walloon.yaml`; `cluster/config_cluster_nic6.yaml` |
| Code version | `2569acc4` (H1, H3, H5, configs), synced by content |
| Tests | full suite 853 passed (local, capped) |

## 4. Execution

| Phase | Where | Status |
|---|---|---|
| Code sync | both NIC6 directories, `rsync -rc` | Done: 10 files into `pypsa-wal-zones`; `pypsa-wal` received the current code (it held the 19 Oct batch code) |
| Prepare | `nic5.sh prepare-remote`, 32 cores / 60 800 MB / 180 min, account `ulg` | zonal job 196695 (5 horizons), central job 196696 (2025, 2030, 2040, 2050) |
| Gate and launch | `pypsa-wal-data/tmp/zones_test/p2h/v3_chain.sh` (one per run, office computer, background) | Waits for the prepare; `PREPARE_REMOTE_EXIT=0`; `v3_prepared_check.py` (v2 checks + H1: HV corridors extendable, finite cap, cost > 0, x10 in 2025; H3: no per-horizon link in the base year); dry run = 4 + 5 jobs (zonal), 3 + 4 (central); then `nic5.sh solve` |
| Prepare result | NIC6 | Central 196696: 3 min 11 s (shared resources existed), `PREPARE_REMOTE_EXIT=0`. Zonal 196695: 14 min 57 s, 123 steps, `PREPARE_REMOTE_EXIT=0` |
| Gate result | login node | Both: fixed French tranche, French fixed fleet 61.27 GW_e, Flamanville 3 kept (1 650 MW_e), GB 5.22 GW_e, no nuclear built after 2025, no per-horizon new-build link in 2025, gas storage preset (DE 320 TWh), Walloon standing ground PV 2020 vintage only (515 MW). Zonal: `v_nom_line` set, 60 lines at x10; **H1: 35 HV corridors extendable, `s_nom_max` = 3.00 x rating, 460 EUR/MW/km/a against 230 for the 380 kV corridors, x10 on all 35 in 2025**. Dry runs: 3 + 4 (central), 4 + 5 (zonal) |
| Chains | NIC6, orchestrators: central pid 1473939 (`pypsa-wal`), zonal pid 1477414 (`pypsa-wal-zones`) | Launched 21:15 and 21:19; 2025 jobs 196813 (central) and 196855 (zonal) queued on `ulg` |
| Landing, reports, comparisons | `p2h-zones/v3_after.sh` (NIC6 login node, one per run, one check every 10 min) | When a chain ends: landing into `pypsa-wal-zones-land` (`zones_land_job.sh`, `SRC` = its run directory), pypsa2html build, then the comparison: zonal v3 against the v2 twin and v2 zonal (`out/compare_v3`, reference `scen_central_h35_v2`); corrected central against the published central (`out/compare_corr`, reference `scen_central`, whose report was rebuilt from its 19 Oct networks with today's pypsa2html, job 196712) |

### 4.1 H3 in the first carried horizon (central, 2030 brownfield network, `h3_check.py`, login node)

`GB nuclear-2030`, `NL nuclear-2030` and `LU nuclear-2030` exist, extendable, `p_nom` 0, build year 2030, at the
new-build annuity (905 kEUR/MW_e/a), as listed for 2030 in `extendable_nuclear_links`. Every seed
`<node> nuclear-2025` is fixed; `FR nuclear-2025` keeps Flamanville 3 (1 650 MW_e). The French and British
life-extension tranches of 2030 are extendable (FR up to 27 964 MW_e, GB up to 3 440 MW_e) at 358 kEUR/MW_e/a.
No `FR nuclear-2030` (France opens new build from 2040). As designed (D-C).

## 5.–12.

Pending.
