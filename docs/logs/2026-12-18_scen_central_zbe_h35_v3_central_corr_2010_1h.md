# Solve log — `scen_central_zbe_h35_v3` (zonal) and `scen_central_corr` (published central, corrected)

Status (19 Dec 2026, 03:20): central `scen_central_corr` **done and published** (§7.A, erratum); zonal v3 **solved**
(§7, read as the x1 case after the H1 bug D-K); `scen_central_zbe_h35_v3_hv2` (x2) **solving** since 03:09.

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
| D-I | **H4 outcome: the other 11 runs of the 19 Oct batch are not re-run now**; `scen_central_corr` is published as an erratum next to the published central, with the list of published numbers to read with care (§7.A) | Wallonia's 2030–2050 results, the purpose of the batch, move by less than 1 EUR/MWh and 0.1 GW of PV (§7.A). What moves (2025 around Belgium, system costs, neighbours' nuclear, Belgian offshore from 2040) is the same in every run of the batch and is documented once. A full re-run (about 44 solves) belongs with the next TIMES export |
| D-J | The published central's report was **rebuilt from its landing tree** (`pypsa-wal-land`) with today's pypsa2html for the comparison, not taken from the 19 Oct site | The 19 Oct report was made by an older pypsa2html (different KPI set); a first rebuild from `pypsa-wal` skipped 91 sections because the landing CSVs live in `pypsa-wal-land` |
| D-K | **H1 bug found and fixed; one more zonal run, `scen_central_zbe_h35_v3_hv2`** (19 Dec, 02:50). `add_brownfield`'s `update_transmission_costs` resets every line to `length x HVAC overhead` (about 29 EUR/MW/km/a) before the zone rules run, so the x2 of the HV corridors, set only at creation, was lost from 2030: **v3 priced the 150/70 kV corridors at x1 from 2030** (x2 x10 in 2025 only). Fix `4a84d1f7`: `_apply_line_rules` prices them from the 380 kV corridors' cost per MW·km in every horizon (regression test). v3 is kept and read as the x1 sensitivity; the decided x2 runs as `..._v3_hv2` in NIC6's `pypsa-wal` directory (free after the central), in parallel with v3's last horizon | Found by `hv_builds.py` on v3 2030–2040 (DEN–HVV: 294 MW built for 0.2 MEUR/a, i.e. 29 EUR/MW/km/a). The x1 case was planned anyway as a sensitivity; launching x2 at once keeps the decided configuration without waiting for v3 to finish. x3 is run only if x1 and x2 differ materially (the HV annuities are 4 MEUR/a at x1 in 2040) |
| D-L | **No x3 run.** x1 (v3) and x2 (v3_hv2) give the same system: objectives within 0.01 bn in every horizon, prices within 0.3 EUR/MWh, the same fleets; x2 builds 6.89 GVA of HV corridors by 2050 against 7.13 for 11 MEUR/a against 6 | Doubling the HV cost again would move an 11 MEUR/a item in a 300 bn objective. The HV cost factor is not a driver of the results; the cap (3x) is, where it binds (4 corridors in 2050) |
| D-M | `v3_hv2` landed a second time after syncing the landing clone | The first landing ran before `config.walloon_h35_v3_hv2.yaml` existed in `pypsa-wal-zones-land`; `nic5.sh` then read the 5-year overlay's horizons (2045) and the postprocess stopped, so the first report skipped 91 sections. Memory note added |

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

## 7.A `scen_central_corr` against the published central (H4)

Chain: 2025 (job 196813), 2030, 2040, 2050 solved 21:42 → 00:54, all optimal at the first attempt with plain settings;
the 2040 horizon, which stalled on 17 Oct, solved without a stall. Landing 1 min 54 s, report 75 s, comparison
`out/compare_corr` (reference: the published `scen_central`, rebuilt from `pypsa-wal-land`, D-J). Checks by
`v2_checks.py` (job 199116) and the comparison CSV.

| Corrected / published | 2025 | 2030 | 2040 | 2050 |
|---|---|---|---|---|
| Objective (bn EUR/a) | 311.36 / 332.63 | 327.69 / 374.26 | 259.85 / 262.01 | 298.70 / 285.26 |
| FR nuclear (GW_e) | 62.9 / 39.4 | 63.5 / 62.9 | 66.0 / 66.0 | 54.0 / 59.8 |
| GB nuclear (GW_e) | 5.2 / 8.7 | 2.8 / 4.7 | 9.1 / 9.1 | 14.0 / 14.0 |
| NL nuclear (GW_e) | 0.5 / 0.5 | 0.5 / 0.5 | 0.5 / 2.1 | 7.0 / 7.0 |
| Gas-store new capex (bn) | 0.00 / 14.33 | 0.00 / 14.33 | 0.00 / 14.33 | 0.00 / 14.33 |
| Belgian offshore (GW) | 2.3 / 2.3 | 2.3 / 2.3 | 5.8 / 8.0 | 6.3 / 8.0 |
| BE price, load-weighted (EUR/MWh) | 92.0 / 105.2 | 118.5 / 118.1 | 97.5 / 96.6 | 117.7 / 117.6 |
| BE net electricity import (TWh) | 2.0 / −4.3 | 32.1 / 33.2 | 30.2 / 32.9 | 38.4 / 34.8 |
| BE gas-fired generation (TWh) | 27.4 / 35.2 | 17.5 / 17.6 | 32.9 / 24.9 | 16.3 / 14.1 |
| BE wind generation (TWh) | 17.2 / 17.2 | 28.4 / 28.5 | 48.9 / 57.8 | 50.0 / 56.9 |
| BE gas plants (GW) | 5.6 / 5.6 | 5.6 / 5.5 | 6.5 / 4.9 | 5.6 / 4.0 |
| BE net GHG (Mt) | 98.4 / 103.3 | 58.6 / 59.0 | 30.2 / 30.2 | 6.0 / 5.8 |
| WAL price (EUR/MWh) | 91.1 / 104.5 | 118.9 / 119.0 | 99.1 / 98.6 | 124.1 / 123.7 |
| WAL gas-fired generation (TWh) | 4.6 / 8.4 | 9.4 / 9.3 | 9.4 / 9.5 | 3.1 / 3.2 |
| WAL net import (TWh) | −4.8 / −8.7 | −1.5 / −1.4 | 6.5 / 6.5 | 10.0 / 10.0 |
| WAL solar, ground + rooftop (GW) | 2.7 / 2.7 | 5.9 / 5.9 | 16.4 / 16.3 | 20.4 / 20.4 |
| WAL gas plants (GW) | 1.9 / 1.9 | 2.2 / 2.1 | 3.2 / 2.7 | 2.7 / 2.2 |
| WAL import-cap dual (EUR/MWh) | – | 0 / 0 | 2.1 / 2.8 | 5.9 / 5.4 |
| WAL annual cost in the region (bn EUR/a) | 5.64 / 5.98 | 5.67 / 5.91 | 7.02 / 7.13 | 9.34 / 9.31 |

* **Attribution.** The inputs differ by every shared change since 19 Oct (`940fd473`): neighbour nuclear (life
  extension `4b7b841a`, base year D2, NL D4), gas storage D6, the per-year Belgian offshore ceiling `7f9e75eb`
  (2040/2050), the cumulative solar allowance D5, Walloon PV vintages P1, Brussels ground PV 0 (`c651eb94`), and
  H3 (labels). 2025 and 2030 differences are the nuclear and gas-storage corrections; the 2040/2050 Belgian
  differences are mostly the offshore ceiling.
* **2025 and 2030 equal the v2 three-region twin** to six digits (311.356, 327.688 against 327.687): the base
  year and the first step do not depend on the 5- or 10-year grid.
* **French new build** under H3: `FR nuclear-2040` +1.45 GW_e and `FR nuclear-2050` +10.9 GW_e, with life-extension
  tranches of 56.7 GW_e (2040, no 2035 tranche on this grid) and 40 GW_e (2050). Confirmed on the networks
  (`fr_nuclear.py`, job 199169): in 2050 `FR nuclear-2040` (1 450 MW_e) is a fixed vintage with build year 2040,
  `FR nuclear-2025` keeps Flamanville 3 only. H3 works through the solved chain.
* **Reporting artefact, Flemish final energy (−18 to −20 TWh in every horizon).** Ammonia is one EU bus
  (`EU NH3`, load 44.9 TWh in both runs). pypsa2html attributes it to nodes by production: Haber-Bosch ran in
  BEVLG (3.6 TWh_el) and GB (6.5) in the published run, in FR (9.2) in the corrected one (`nh3_check.py`, job
  199156). Not a demand change; a pypsa2html follow-up (§10).

Published: `https://pypsa.squoilin.eu/scen_central_corr_20261219/` (hub, erratum page `review.html`, report,
comparison), 19 Dec.

## 5. Timings and resources

| Horizon | Zonal v3: job, barrier | Corrected central: job, barrier |
|---|---|---|
| 2025 | 1 h 07 min 39 s, 3 821 s (411 iterations, slow tail) | 51 min 52 s, 2 933 s (382) |
| 2030 | 46 min 18 s, 2 545 s (225) | 35 min 57 s, 1 960 s (228) |
| 2035 | 49 min 45 s, 2 703 s (223) | – |
| 2040 | 1 h 18 min 56 s, 4 465 s (322, slow tail) | 36 min 01 s, 1 974 s (205) |
| 2050 | 36 min 14 s, 1 933 s (210) | 34 min 08 s, 1 868 s (224) |
| Chain (first solve start → last solve end) | 21:42 → 03:07 (5 h 25) | 21:42 → 00:48 (3 h 06) |
| Peak RAM per solve (GiB) | 52.3 / 55.9 / 53.4 / 49.3 / 55.9 | 51.1 / 52.1 / 52.2 / 54.5 |

All nine solves optimal at the first attempt with plain settings; two slow barrier tails (zonal 2025 and
2040), waited out. Request 40 cores / 75 000 MB (71.5 GiB): 78 % at most. Both 2025 solves waited about 25 min
for nodes on `ulg`.

## 7. Results — zonal v3 (150/70 kV corridors extendable, priced x1 from 2030, D-K)

Checks: `v2_checks.py` (job 199468, against v2 zonal and the v2 twin), `results_h35.py` (199469),
`hv_builds.py` (199470), `brussels_check.py` (199471), `review_run.py` (199472).

| | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| Objective v3 (bn EUR/a) | 311.402 | 328.141 | 238.585 | 216.978 | 300.089 |
| Objective v2 zonal | 311.402 | 328.149 | 238.621 | 217.100 | 300.996 |
| Objective twin (three regions) | 311.356 | 327.687 | 238.378 | 215.593 | 299.808 |
| Zonal − twin, v3 (v2) | +0.05 (+0.05) | +0.45 (+0.46) | +0.21 (+0.24) | +1.39 (+1.51) | **+0.28 (+1.19)** |
| HV corridors built (GVA, cumulative) | 0 | 0.33 | 1.83 | 3.87 | 7.13 |
| All Belgian zone corridors built (GVA) | 0.10 | 0.51 | 3.77 | 11.42 | 29.50 (v2 14.67) |
| WAL price, load-weighted (EUR/MWh), v3 / v2 / twin | 90.9 / 90.9 / 90.9 | 127.2 / 127.4 / 118.4 | 107.9 / 107.2 / 106.0 | 103.0 / 104.0 / 99.7 | 125.8 / 131.2 / 121.8 |
| BRU price, v3 / v2 / twin | 92.0 / 92.0 / 92.1 | 122.8 / 126.6 / 119.3 | 106.4 / 112.5 / 107.3 | 98.6 / 105.4 / 97.8 | **116.7 / 160.0 / 116.1** |
| WAL rooftop PV (GW), v3 / v2 / twin | | | | 12.2 / 12.2 / 12.2 | 13.9 / 17.8 / 13.9 |
| WAL ground PV (GW), v3 / v2 / twin | | | | 4.78 / 4.92 / 4.84 | 6.50 / 5.95 / 6.50 |
| WAL import-cap dual (EUR/MWh), v3 / v2 / twin | | 0 / 0 / 0 | 0 / 0 / 0 | 3.7 / 3.3 / 2.4 | 5.3 / 0 / 5.0 |

* **The 2050 artefact of v2 is gone.** The 150 kV-only zones are at 122–125 EUR/MWh (v2: Brabant wallon 208,
  Namur 173); Brussels equals Halle-Vilvoorde (116.6 / 116.4) and the twin (116.1); Brussels has no gas plant
  with capture (v2: 1.3 GW of CCGT CC); Walloon rooftop and ground PV equal the twin's. The zonal − twin cost
  gap of 2050 falls from 1.19 to 0.28 bn.
* **HV builds are cheap**: 7.1 GVA on 20 of the 35 corridors by 2050 for 6 MEUR/a of new annuity (x1); four
  corridors reach their 3x cap in 2050 (Hainaut West–Mons, Gent–Waasland, and two more), two already in 2040
  (Gent–Coast, Roeselare–Westhoek). Largest: Antwerpen–Waasland +1.54 GVA, Hainaut West–Mons +0.79,
  Kortrijk–Hainaut West +0.78, Dendermonde–Halle-Vilvoorde +0.62.
* **EHV/HV transformation**: 40.5 GVA in 2050, 23.5 GVA built (v2: 31.5 / 14.4); Halle-Vilvoorde 2 615 → 3 178 MVA.
* **Congestion 2050**: zone spread 48 EUR/MWh on average (v2 215); no Belgian line at its limit 1 000 h or more
  (v2: 6); rent 1.85 bn (v2 3.17); negative prices at most 809 h (South Ardenne), minimum −84 EUR/MWh (v2:
  Dendermonde 1 622 h, −1 266).
* **What the zones still change in 2050** (comparison `out/compare_v3`, twin / v2 / v3):

  | 2050 | Belgium | Wallonia | Brussels |
  |---|---|---|---|
  | Net electricity import (TWh) | 38.1 / 24.7 / 35.3 | 10.0 / 1.6 / 10.0 | 13.5 / 5.0 / 14.2 |
  | Gas-fired generation (TWh) | 16.5 / 27.1 / 18.2 | 3.2 / 11.2 / 3.9 | 1.9 / 7.4 / 1.3 |
  | of which CCGT with capture (TWh) | 4.2 / 14.3 / 4.6 | 0 / 7.1 / 0 | 0.3 / 5.2 / 0 |
  | Curtailment (%) | 1.1 / 4.7 / 2.0 | 0 / 7.4 / 1.6 | 10.3 / 0.9 / 12.3 |
  | Gas power plants (GW) | 5.7 / 8.7 / 6.3 | 2.3 / 4.6 / 2.7 | 0.4 / 1.6 / 0.2 |
  | Annual cost in the region (bn EUR/a) | 25.83 / 28.23 / 27.05 | 9.39 / 10.87 / 10.13 | 0.85 / 1.54 / 0.79 |
  | Price, load-weighted (EUR/MWh) | 117.4 / 120.7 / 119.8 | 123.2 / 132.7 / 127.1 | 115.4 / 159.7 / 115.9 |

  The zonal run is now close to the twin: Brussels matches it, Wallonia keeps a 4 EUR/MWh premium and
  0.75 bn of regional cost (0.7 GW more gas plants, 1.6 % curtailment), from the remaining internal
  congestion (South and North Ardenne, the zones with negative prices).
* **Before 2035** v3 equals v2 (x10 deterrent; 0.33 GVA of HV in 2030).
* **Nuclear (H3)**: fleets identical to v2 in every horizon; `FR nuclear-2025` stays at Flamanville 3
  (1 650 MW_e) and the new build is on `FR nuclear-2040` / `-2050` (v2 had it on the seed: 3 100 / 14 000 MW_e).

**Review script** (`review_run.py`, fixed version): 2025 61 · 6 · 1, 2030 44 · 6 · 1, 2035 47 · 6 · 0,
2040 47 · 5 · 1, 2050 44 · 5 · 3 (PASS · WARN · FAIL). The zonal NTC, "0 vs 0" and agri-PV false FAILs are gone
(the agri-PV item is now a data WARN, D-E). Remaining FAILs:
* NL nuclear 515 against 485 MW_e (2025, 2030): plant data, pre-existing.
* **Neighbours' offshore above their ceilings** (new check, real, pre-existing): DE 72.2 GW against 70 in 2040
  and 115.9 against 70 in 2050, FR 50.8 against 45 and GB 82.7 against 80 in 2050. The published central has the
  same (DE 110.3, FR 48.2, GB 93.1 in 2050). Cause: `BEWAL_potentials` writes an `offwind` row onto each of
  `offwind-ac`, `offwind-dc` and `offwind-float` separately, so a country can build up to three times its
  ceiling (§10).

### 7.B `scen_central_zbe_h35_v3_hv2` (x2) against v3 (x1)

Chain 03:11 → 10:40 (2025 at 03:11; 2050 waited 1 h 25 for nodes on a busy Saturday morning). All five horizons
optimal at the first attempt with plain settings. 2035 had a barrier restart around iteration 80 (objective
back to 1e17) and re-converged (357 iterations, 1 h 02); 2040 had a slow tail (1 h 55). Checks: jobs 200411
(`v2_checks.py`), 200413 (`hv_builds.py`), 200414 (`review_run.py`), 200415 (`results_h35.py`).

| x2 / x1 | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| Objective (bn EUR/a) | 311.402 / 311.402 | 328.142 / 328.141 | 238.590 / 238.585 | 216.987 / 216.978 | 300.091 / 300.089 |
| HV corridors built (GVA) | 0 / 0 | 0.12 / 0.33 | 1.34 / 1.83 | 3.38 / 3.87 | 6.89 / 7.13 |
| HV new annuity (MEUR/a) | 0 / 0 | 0 / 0 | 3 / 2 | 7 / 4 | 11 / 6 |
| HV corridors at their 3x cap | 0 / 0 | 0 / 0 | 0 / 0 | 1 / 2 | 4 / 4 |
| WAL price (EUR/MWh) | 90.9 / 90.9 | 127.3 / 127.2 | 107.9 / 107.9 | 103.1 / 103.0 | 125.7 / 125.8 |
| BRU price (EUR/MWh) | 92.0 / 92.0 | 123.1 / 122.8 | 106.5 / 106.4 | 98.7 / 98.6 | 116.7 / 116.7 |

In 2050 the x2 run equals x1 on every Belgian, Walloon and Brussels indicator of the comparison to the first
decimal (Belgian import 35.1 against 35.3 TWh, gas 18.2 / 18.2, CCGT with capture 4.7 / 4.6, curtailment
2.0 / 2.0 %). The reading of §7 (v3) holds for the decided configuration. Review counts identical to v3; the
same FAILs (NL plant data; neighbours' offshore, §10 item 1).

## 11. Critical review

**Reviewed by / date:** Claude (agent), 19 Dec 2026, against `docs/run-review-checklist.md`; scripted half with
the fixed `review_run.py` (H5) on every horizon of v3 and v3_hv2; the central against the published one (§7.A).

| Level | Verdict |
|---|---|
| 0 provenance | **pass**. Code `2569acc4` (v3, central) and `4a84d1f7` (v3_hv2), synced by content; configs per run (§1); TIMES export `scen_central_v1_3gw_261019_1910.vd`, 1 h, weather 2010 |
| 0b commit intent | **pass after one fix**: H1 did not hold its cost factor from 2030 (D-K, fixed and re-run); H3 verified on two chains (§4.1, §7.A); H5 removes every false FAIL and adds two real checks (zone corridors, offshore ceilings) |
| 1 solve | **pass**: 14 horizons optimal at the first attempt, plain settings; slow tails and one barrier restart waited out |
| 2 TIMES soft link | **pass with caveat** (pre-existing): 2050 biomass boilers about 1 TWh_th short |
| 3 accounting | **pass with caveats** (pre-existing): `enc_pe` Sankey gap; ammonia attributed to nodes by production in the reports (§7.A) |
| 4 constraint compliance | **fail, pre-existing, not zonal**: the neighbours' offshore exceeds the potentials-file ceilings (DE 115.9 against 70 GW in 2050), the same in the published batch (§10 item 1). Everything else passes: Belgian offshore ceiling, nuclear corridors, the Walloon import cap, the zone corridors within their bounds |
| 5 realism | **improved**: the v2 artefact (2050 gas with capture in Wallonia and Brussels) is gone; four HV corridors reach their 3x cap in 2050 (the cap is an assumption) |
| 6 prices / costs | **pass with caveats**: Wallonia keeps a 4 EUR/MWh premium over the twin in 2050 from the Ardenne zones (negative prices up to 809 h); 2050 CO2 and biomass duals as before |
| 7 TIMES consistency | as level 2 |
| 8 robustness | one weather year; the HV cost factor is not a driver (D-L); the HV cap is |

### Findings

**R1. Neighbours' offshore ceilings are applied per sub-carrier** (new check, pre-existing, every run): up to
three times the national ceiling (DE 115.9 GW in 2050 against 70). Affects imports into Belgium in every run,
the published batch included.

**R2. The Walloon ground-PV rows of 2025/2030 are below the standing fleet** (D-E): no new ground PV before
2035.

**R3. Remaining zonal premium in Wallonia (2050, 4 EUR/MWh, 0.75 bn of regional cost)** from the South and North
Ardenne zones (negative prices 809 h and 515 h): the next congestion after the 150 kV corridors.

**R4. Four HV corridors at their 3x cap in 2050** (Hainaut West–Mons, Gent–Waasland, Gent–Coast,
Roeselare–Westhoek): the cap, not the cost, limits them.

### What passed cleanly

* H1 (after D-K), H3, H5 and the corrected central; the H2 correction (Brussels follows Halle-Vilvoorde).
* The zonal 2050 now matches the three-region twin within 0.3 bn of system cost; Brussels exactly.
* The corrected central: Wallonia's 2030–2050 results robust to the corrections; erratum published.

### Numbers that must not be cited outside the team

* Every number of the zonal prototype (it is not yet the reference).
* Imports into Belgium and neighbour supply in any run until R1 is fixed (the published batch included).

## 12. Next steps (Claude's proposal; decisions to the user)

1. **R1, neighbours' offshore ceilings**: one `offwind-all` limit per country. A model fix that changes every run;
   it should go in before the next batch.
2. **R2, Walloon ground PV 2025/2030**: confirm the meaning of the 200 MW rows (new sites, or the fleet).
3. **Zonal reference**: with H1 the zonal model reproduces the twin in 2050 except the Ardenne; propose
   `scen_central_zbe_h35_v3_hv2` as the Belgium-wide zonal reference in place of `scen_central_zbe`.
4. **Next zonal step** (if wanted): the Ardenne congestion (R3) and the four capped HV corridors (R4); a 4x or
   uncapped sensitivity on those corridors would show whether the cap matters.
5. **Batch**: re-run the 19 Oct batch with R1 fixed and the corrections, at the next TIMES export (D-I).

## 10. Follow-ups

1. **Neighbours' offshore ceilings are per sub-carrier** (found by the new H5 check). Proposal: one aggregate
   `offwind-all` limit per country (the CCL corridors already group `offwind-ac/dc` as `offwind-all`), or split
   the ceiling across the sub-carriers. Affects every run, including the published batch (DE 110 GW in 2050
   against 70). To decide before the next batch.
2. **Walloon ground PV 2025/2030 row** (D-E): 200 MW against 897 MW standing allows no new ground PV before
   2035. Data question: is 200 MW the potential of new sites (then the rows should read standing + 200)?
3. pypsa2html: attribution of EU-bus carriers (ammonia) to nodes by production location (§7.A).
4. `v3_hv2` (x2) running; x3 only if x1 and x2 differ materially (D-K).
5. `v3_hv2` 2035 (job 199824): the barrier destabilised around iteration 80 (objective back to 1e17) and
   re-converged from there (iteration 115 at 676 / −34 bn, 19 Dec 05:45). Waited out per the solver rule
   (plain settings; a 16-thread plain re-solve next if it ends sub-optimal; NumericFocus only with the
   user's agreement).

## 8. Publication

| Site | Content |
|---|---|
| `https://pypsa.squoilin.eu/scen_central_corr_20261219/` (19 Dec, 01:30) | Erratum to the 19 Oct central: hub, `review.html` (what changed, which published numbers to read with care), report of `scen_central_corr`, comparison with the published central (rebuilt, D-J) |
| `https://pypsa.squoilin.eu/scen_central_zbe_h35_v3_20261219/` (19 Dec, 12:30) | Zonal v3: hub, `review.html`, report of `v3_hv2` (x2, `pypsa/`), report of v3 (x1, `x1/`), comparison twin / v2 / v3 x1 / v3 x2 (`compare/`, reference the twin); links to the v2 site's twin report and to the corrected central |

Built on NIC6 (pypsa2html `2a8e6e5`), staged in `pypsa-wal-data/tmp/zones_test/p2h/publish/<site>/html/` (35 and 86 MB),
rsync `--delete --chmod=D755,F644` with `rsa_labothap`; every page answers 200. The v2 site's review page was corrected
for the Brussels explanation (18 Dec evening). Nothing pulled to the office computer apart from the HTML.
