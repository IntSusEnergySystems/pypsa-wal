# Solve log — `scen_central_zbe_h35` (Belgium in zones, 2035 horizon)

Status on 17 Dec 2026, 15:40: **completed, reviewed (§11) and published (§8)**. All five horizons solved at the first attempt, and the
landing and the pypsa2html report ran automatically. Several results are biased by defects found in
this run, so it tests the 2035 horizon and the island; it is not a reference run (§11). The setup is
described in `2026-12-14_belgian_zones_prototype.md` §15. The **corrections to make before the next
run** are in §10.

## 1. Identification

| Field | Value |
|---|---|
| Date of run (start → end) | 2026-12-17 07:55 → 13:29 (solves); landing 13:36, report 14:20 |
| Operator | Claude (agent) for S. Quoilin |
| Run name (`run.name`) | `scen_central_zbe_h35` |
| Run prefix (`run.prefix`) | `walloon` |
| Config file(s) | `config/config.walloon.yaml config/config.walloon_5y.yaml config/config.walloon_zbe_h35.yaml`, scenario block `scen_central_zbe_h35` in `config/scenarios.walloon.yaml`, `cluster/config_cluster_nic6.yaml` |
| Code version | pypsa-wal `belgian-zones` at `613d2c93`, synced by content to `/scratch/ulg/thermlab/squoilin/pypsa-wal-zones`. **Later commits are not in this run**: `b533206c` (landing / pypsa2html) and `4b7b841a` (neighbouring nuclear, §10) |
| Outcome | all five horizons optimal, plain solver settings; 2050 Belgian offshore above its ceiling (§10, item 7) |

## 2. Goal of the run

This is the Belgium-wide zonal run (`walloon_zones: zbe`, with Ventilus) with a **2035 horizon and no
2045**. It differs from `scen_central_zbe` (§13.7 of the prototype log) in four ways:

* the planning grid is 2025 / 2030 / 2035 / 2040 / 2050;
* the Belgian offshore potential is set per horizon: 4 362 / 5 800 / 6 267 MW in 2035 / 2040 / 2050
  instead of 8 000 (`docs/renewable-potentials.md` §2.1);
* the Princess Elisabeth Island hub has a 3.5 GW export link from 2035;
* the Boucle du Hainaut is available from 2033.

The question is what Belgium's grid and offshore build look like when 2035 is solved explicitly.
The Wallonia import cap for 2035 is 4.54 TWh, from the same TIMES export.

## 3. Main parameters

| Parameter | Value |
|---|---|
| Scenario (TIMES vd file) | `scen_central_v1_3gw_261019_1910.vd` |
| Weather year / cutout | 2010, `europe-2010-sarah3-era5` |
| Snapshots | 2010, 8 760 h |
| Sector time resolution | 1h |
| Planning horizons / foresight | 2025, 2030, 2035, 2040, 2050, myopic. Weights are the gap to the next horizon (5, 5, 5, 10, 10 = 35 years, as on the 10-year grid) |
| Spatial clustering | `adm` (BEWAL, BEVLG, BEBRU + DE, FR, GB, LU, NL), electricity layer of BEWAL and BEVLG split into the 26 `zbe` zones (45 Belgian AC buses, 380/150 kV levels, EHV/HV transformers); sector stack on the three regional buses |
| Countries | BE FR GB NL DE LU |
| Solver + options | Gurobi barrier, 32 threads (40 cores, 75 000 MB per solve), plain settings (no NumericFocus) |
| Key scenario overrides | `walloon_zones: zbe` with Ventilus, offshore hub, `self_sufficiency` absolute BEWAL cap (2.94 / 4.54 / 6.47 / 10.0 TWh), `budget_national` 2035 0.35 and 2040 BEWAL 0.15 (re-synced from the master table, §15 of the prototype log) |

## 4. Execution — where and how

| Phase | Where | Notes |
|---|---|---|
| Prepare | NIC6 compute node | `prepare-remote`, job 164783, 32 cores, 123 jobs, MaxRSS 13.9 GB |
| LP solve | NIC6 `batch` | orchestrator on the login node (pid 223105), gated launcher (stops unless the dry run lists 4 `add_brownfield` and 5 solves); `SOLVE_RUNTIME=240` |
| Post-processing (CSVs, plots) | NIC6, landing clone `pypsa-wal-zones-land` | submitted automatically by `p2h-zones/h35_after.sh` at 13:32: `zones_land_job.sh` (guard + postprocess), job 177021, 13:32–13:36 |
| HTML report (pypsa2html) | NIC6 | pypsa2html `main` at `a2f6b86` (grid congestion and price maps), test config `p2h-zones/config/pypsa2html.yaml`; job 177022, 13:36–14:20, 0 errors, 23 warnings, peak 5.3 GB. Output: `p2h-zones/out/scen_central_zbe_h35/`; the Maps page has all five horizons |
| Result extraction | NIC6 | `p2h-zones/results_h35.py` (offshore, island, named corridors, builds, prices, congestion, nuclear, Wallonia's net import), `solar_rate.py`, `objective_gap.py`; also run on `scen_central_zbe` 2040/2050 for comparison |
| Explorer CSV extraction (ClimAct) | not planned | prototype run, not published |

Queue waits were short: the 2025 and 2030 solves started within a minute of submission, and the 2035,
2040 and 2050 solves after 6, 3 and 4 min.

## 5. Timings

| Step | Duration |
|---|---|
| Prepare (network build) | 14 min 57 s (07:55 → 08:10) |
| Solve 2025 | job 1 h 15 min 38 s, Gurobi 4 275 s (320 barrier iterations) |
| Brownfield 2030 | 26 s |
| Solve 2030 | job 1 h 00 min 58 s, Gurobi 3 366 s (244 iterations) |
| Brownfield 2035 | 24 s |
| Solve 2035 | job 47 min 46 s, Gurobi 2 586 s (221 iterations) |
| Brownfield 2040 | 24 s |
| Solve 2040 | job 59 min 03 s, Gurobi 3 267 s (240 iterations) |
| Brownfield 2050 | 33 s |
| Solve 2050 | job 51 min 00 s, Gurobi 2 791 s (203 iterations) |
| Whole chain | 5 h 34 min (07:55 → 13:29) |

Every horizon solved at the first attempt with plain settings: no NumericFocus or other non-default
setting was needed. The new 2035 horizon was the fastest barrier of the chain.

## 6. Resource usage

| Metric | Value |
|---|---|
| LP size 2025 | 37.24 M rows, 16.27 M columns, 83.7 M nonzeros |
| LP size 2030 | 38.22 M rows, 16.81 M columns, 89.7 M nonzeros |
| LP size 2035 | 39.18 M rows, 17.35 M columns, 92.0 M nonzeros |
| LP size 2040 | 38.78 M rows, 17.26 M columns, 91.7 M nonzeros |
| LP size 2050 | 37.04 M rows, 16.46 M columns, 88.3 M nonzeros |
| Peak RAM per solve (`MaxRSS` of the `.0` step) | 2025 55.9, 2030 50.5, 2035 52.6, 2040 50.6, 2050 52.5 GiB, of a 71.5 GiB request (78 % at most) |

## 7. Results

| Horizon | Status | Objective (EUR/a) |
|---|---|---|
| 2025 | optimal | 3.32669695e11 |
| 2030 | optimal | 3.74801934e11 |
| 2035 | optimal | 2.49238101e11 |
| 2040 | optimal | 2.23642931e11 |
| 2050 | optimal | 2.86986155e11 |

**Reading the objectives (do not compare them across horizons).** A myopic horizon's objective holds
only the investment made in that horizon plus that year's running costs. Earlier vintages are fixed and
drop out. Split by `pypsa-wal-data/tmp/zones_test/p2h/objective_split.py` (bn EUR/a, all six countries).
Up to 2040 the parts add up exactly to the solver values. In 2050, 0.95 bn (0.3 %) is not attributed by
the statistics split; `scen_central_zbe` has the same 0.9 bn gap. It was not investigated.

| Horizon | New investment | Running costs | Objective | All-asset capex + running costs (comparable) |
|---|---|---|---|---|
| 2025 | 38.7 | 294.0 | 332.7 | 547 |
| 2030 | 150.5 | 224.3 | 374.8 | 548 |
| 2035 | 56.5 | 192.8 | 249.2 | 508 |
| 2040 | 65.8 | 157.8 | 223.6 | 481 |
| 2050 | 202.7 | 83.4 | 287.0 | 528 |

* **2030 carries the whole 2025→2030 build-out.** It includes 45.1 bn of French nuclear (see §10, item 1),
  27 bn of offshore wind, 16 bn of onshore wind and 15 bn of solar.
* **2035 carries five years of additions.** Its fuel bill is 31 bn lower (oil −21, bioliquids −6,
  gas −3, coal −3).
* The same 2030 peak is in every chain, including the three-region `scen_central` (374 → 262 bn from
  2030 to 2040).
* **2040** carries five years again: 11.2 bn of nuclear (GB, NL, BE and FR, §7.5) and 9.3 bn of
  offshore wind (DC).
* **2050** carries ten years: offshore wind 47 bn (DC 32.9, AC 14.1, which includes the Belgian
  excess of §7.1), solar 24.9, heat pumps 38, electrolysis 15.4, onshore wind 14.6, nuclear 12.5.
* There is also a constant "gas" item of 14.3 bn of new investment in every horizon. It is the
  existing underground gas storage, charged again as if it were new each horizon (§10, item 4).
* The EHV/HV transformers keep their 2018 `s_nom` and carry later builds as `s_nom_min`, so each
  horizon pays again for the earlier expansion. This is 6 M EUR in 2040 and 10 M EUR in 2050:
  negligible.

**Against `scen_central_zbe`** (10-year grid, 8 GW offshore ceiling, no island, Boucle from 2035):

| bn EUR/a | 2040 | 2050 |
|---|---|---|
| Objective, this run | 223.6 | 287.0 |
| Objective, `scen_central_zbe` | 263.6 | 286.1 |
| All-asset capex + running costs, this run | 481.0 | 527.9 |
| All-asset capex + running costs, `scen_central_zbe` | 478.9 | 525.9 |

* The 2040 objectives are not comparable: they hold 5 and 10 years of investment.
* On the all-asset measure this run costs 2.1 bn (0.4 %) more in 2040 and 2.0 bn more in 2050.
  The inputs differ (offshore ceiling, island, Walloon solar §7.4, the 2050 excess), so this is not
  the cost of the 5-year steps alone.

### 7.1 Belgian offshore wind and the island

| GW unless noted | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| Ceiling (all Belgian offshore) | pinned 2.26 | pinned 2.26 | 4.36 | 5.80 | 6.27 |
| Island (`BEVLG PEI`) | 0 | 0 | 2.09 | 3.50 | 3.50 |
| Coast (Stevin) | 2.27 | 2.27 | 2.27 | 2.30 | 6.27 |
| **Total** | 2.27 | 2.27 | 4.36 | 5.80 | **9.77** |
| Generation / curtailment (TWh) | 9.2 / 0.00 | 9.2 / 0.02 | 17.7 / 0.01 | 23.4 / 0.06 | 38.4 / 1.16 |
| Captured / mean price at the coast (EUR/MWh) | 102 / 105 | 100 / 117 | 86 / 105 | 76 / 96 | 73 / 104 |
| `scen_central_zbe` total (8 GW ceiling) | | | – | 7.33 | 8.00 |

* **The ceiling binds in 2035 and 2040**: every MW allowed is built. In 2040, `scen_central_zbe` built
  7.33 GW under the 8 GW ceiling, so the per-year ceiling removes 1.5 GW and 6.2 TWh.
* **2035:** all new capacity goes to the island (2.09 GW, the whole headroom 4 362 − 2 274). The coast
  vintage gets none. **2040:** the island fills to 3.5 GW (+1.41) and the coast gets +0.22.
* **The island's export link** (3.5 GW from 2035) carries 8.5 / 14.2 / 13.4 TWh in 2035 / 2040 / 2050,
  at 28 / 46 / 44 % mean loading. It never reaches its rating, because the island's capacity equals the
  rating, and it never carries power towards the island. In 2030 it is rated 2.1 GW but idle: the
  envelope pins 2030 offshore at the standing fleet, as expected in §14.3 of the prototype log.
* **2050 is 3.5 GW above the ceiling (bug, §10 item 7).** The coast vintage gets 6.03 GW of headroom on
  top of the island's 3.5 GW. The 2050 Belgian results (offshore, the coast's grid builds, the
  Belgian balance and prices) are therefore not usable. 2025–2040 are not affected.

### 7.2 Boucle du Hainaut and Ventilus

Both are in from 2035, at their 6 GW usable floors (8.57 GVA). Flows in TWh/a (main direction /
opposite) and mean loading:

| Corridor | 2035 | 2040 | 2050 | zbe 2040 | zbe 2050 |
|---|---|---|---|---|---|
| Boucle du Hainaut, Avelgem → Courcelles | 3.3 / 0.8, 8 % | 5.2 / 0.8, 11 % | 6.7 / 1.3, 15 % | 5.8 / 0.9, 13 % | 6.0 / 1.4, 14 % |
| Ventilus, Stevin → Izegem | 5.3 / 0.1, 10 % | 7.6 / 0.4, 15 % | 10.4 / 0.7, 21 % | 8.8 / 0.3, 18 % | 9.4 / 0.8, 19 % |
| Izegem → Avelgem (Ventilus floor) | 3.1 / 0.5, 7 % | 4.4 / 0.6, 10 % | 6.2 / 1.0, 14 % | 5.1 / 0.6, 11 % | 5.5 / 1.1, 13 % |

* None of the three reaches its limit in any hour, in any horizon.
* In 2035 the Boucle already carries 3.3 TWh from Flanders into Hainaut.
* The 2040 flows are below `scen_central_zbe`'s because less offshore lands at the coast (5.8 against
  7.3 GW). The 2050 flows are above, inflated by the offshore excess.

### 7.3 Grid builds, congestion and prices

**Builds.**
* Belgian corridors and ties, new per horizon: 0.13 / 0.25 / 1.25 / 4.21 / 15.93 GVA from 2025 to 2050
  (`scen_central_zbe`: 7.22 in 2040, 13.66 in 2050).
  * 2035: small Walloon reinforcements (North Ardenne–Verviers +0.36, North Ardenne–Liège +0.31,
    Limburg South–Huy-Waremme +0.23, Limburg North–Liège +0.17).
  * 2040: Gent–Coast +2.0 (`scen_central_zbe` +3.1), Gent–Waasland +0.64.
  * 2050: Gent–Coast +2.8, Antwerpen–NL +2.3, Limburg North–NL +1.5, Gent–Waasland +1.4. Gent–Coast is
    inflated by the offshore excess.
* EHV/HV transformation: 17.8 / 19.5 / 21.7 / 25.3 / 32.3 GVA (`scen_central_zbe` 25.6 and 31.9).

**Congestion in 2035** (the new horizon):
* Three Belgian lines are at their limit at least 1 000 h:
  * South Ardenne–LU (240 MW usable), 6 355 h;
  * South Ardenne–FR (371 MW), 2 586 h;
  * Dendermonde–Halle-Vilvoorde 150 kV (665 MW), 1 634 h.
* Next come the 150 kV corridors Leuven–Huy-Waremme (578 h), Liège–Verviers (537 h) and
  Halle-Vilvoorde–Brabant wallon (383 h).
* The most loaded 380 kV corridor, Gent–Coast (3.65 GW usable), reaches its limit 71 h and carries
  14.4 TWh towards Gent.
* As in the other zonal runs, the fixed 150/70 kV corridors bind, not the 380 kV grid.

**Rents and prices.**
* Congestion rent on lines touching Belgium: 0.09 / 0.89 / 0.66 / 0.65 / 3.37 bn EUR/a.
* Zonal spread, the time mean of max − min over the 43 zone buses (EHV and HV, Brussels included;
  the regional hub buses and the island are left out): 8 / 49 / 40 / 72 / 242 EUR/MWh. EHV buses
  alone: 7 / 45 / 34 / 56 / 107. `scen_central_zbe`: 55 (EHV 34) in 2040, 231 (105) in 2050.
* Hours of negative prices:
  * 2035: South Ardenne 587, North Ardenne 401, Verviers 260; minimum −683 EUR/MWh.
  * 2040: Dendermonde 361, Waasland 284, Antwerpen 218; minimum −1 910.
  * 2050: Dendermonde 1 869, Waasland 1 557, Antwerpen 1 454, South Ardenne 1 284.

### 7.4 Wallonia: import cap, and the 2040 price gap

| TWh | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| BEWAL net import (the cap's definition: border lines + DC links) | −9.5 | −3.8 | −6.6 | 6.47 | 2.1 |
| Cap | – | 2.94 | 4.54 | 6.47 | 10.0 |

* The cap binds only in 2040, as in `scen_central_zbe` (6.47 in 2040, 1.7 in 2050).
* **In 2040, Walloon prices are about 30 EUR/MWh above `scen_central_zbe`.**
  * The regional bus averages 138 EUR/MWh against 108; the Walloon HV zones 139–142 against 109–113.
  * Flanders is unchanged at 100.
* **The cause is the renewable build-rate limit**, checked with `solar_rate.py`.
  * New solar (ground and rooftop) per horizon is capped at 2 × the IRENA record × the step length:
    for BEWAL, 2 × 658.5 MW/a, i.e. 6.6 GW per 5-year step and 13.2 GW for the 2030 → 2040 step of
    `scen_central_zbe`.
  * The cap binds in 2040 in both runs: 6 585 and 13 170 MW of new build.
  * This run used only 3.5 GW of its 2035 allowance, all rooftop: ground PV did not pay yet. Myopic
    foresight cannot carry the unused 3.1 GW forward.
  * In 2040 the rooftop floor (12.2 GW, as in `scen_central_zbe`) takes 4.6 GW of the 6.6 GW, leaving
    2.0 GW of ground PV (`scen_central_zbe` 5.2).
* **Effect on Wallonia's 2040 fleet** (against `scen_central_zbe`):
  * ground PV 2.4 GW against 5.5;
  * batteries 6.2 GWh against 11.9;
  * CCGT 5.45 GW against 4.62, built in 2035.
* With the import cap binding, the energy missing locally is priced at the cap's shadow price.
  §10 item 9 proposes a fix.

### 7.5 Nuclear (this run does not have the life-extension fix)

| GW_e | 2025 | 2030 | 2035 | 2040 | 2050 |
|---|---|---|---|---|---|
| FR | 39.4 | 62.9 | 62.9 | 66.0 | 59.8 |
| GB | 8.7 | 4.7 | 4.7 | 9.1 | 14.0 |
| NL | 0.5 | 0.5 | 0.5 | 2.1 | 7.0 |
| BE (BEVLG + BEWAL) | 3.9 | 2.0 | 2.0 | 2.0 | 6.0 |

* New build:
  * FR: +49.8 in 2030, +6.8 in 2035, +3.1 in 2040 (item 1);
  * GB: +5.7 in 2040, +4.9 in 2050;
  * NL: +0.5 in 2035 (Borssele rebuilt), +1.6 in 2040, +4.9 in 2050;
  * BE: +2.0 in 2040 (after Doel 4 / Tihange 3), +4.0 in 2050.
* `scen_central_zbe` has the same fleets in 2040 and 2050.
* **The 2025 column is wrong for France and Great Britain** (§10 item 8):
  * France has 39.4 GW_e against about 63 GW in reality;
  * Great Britain already counts Hinkley Point C;
  * the model scraps Flamanville 3.

Result folders (NIC6): `pypsa-wal-zones/results/walloon/scen_central_zbe_h35/`. After the automatic
landing, they are also in `pypsa-wal-zones-land/results/walloon/scen_central_zbe_h35/`, with the report in
`p2h-zones/out/scen_central_zbe_h35/`. Nothing is pulled to the office computer (disk at 99 %).

## 8. Publication

| Item | Value |
|---|---|
| Raw results / Explorer (S3) | not published: prototype run, no ClimAct extraction |
| HTML report | `https://pypsa.squoilin.eu/scen_central_zbe_h35_20261217/`, published 17 Dec on the user's request. Hub page with a banner (internal prototype test, read the review first), the pypsa2html report (`pypsa/`), the review and next steps (`review.html`), a comparison with `scen_central_zbe` (`compare/`), and links to the TIMES Sankeys and indicators of the published `scen_central_20261019` (same TIMES export) |
| How | report built on NIC6 (job 177022, repo `config/pypsa2html.yaml` apart from the scenario list and output folders); comparison built on the NIC6 login node from the two summary files (`pypsa2html compare`, 16 s); hub, banner and review page written by hand with the `write_html_hub` template; rsync from the office computer with the `publish_html` options (`--delete --chmod=D755,F644`, key `rsa_labothap`), staging folder `pypsa-wal-data/tmp/zones_test/p2h/publish/scen_central_zbe_h35/html/`. The Snakemake rules were not used: the networks are not on the office computer |
| Known link defect | the report's "Compare scenarios" header link points to `/compare/index.html` at the site root, which does not exist (the same in every published report). The comparison is linked from the hub instead |

## 9. Issues encountered and fixes

* **Solve:** none. No horizon needed a re-solve or a non-default solver setting.
* **Landing and report:** none. The landing took 4 min and the report 44 min.
* **NIC6 maintenance:** the batch nodes were drained from 13:56, after the chain and the landing had
  finished. The report build (started 13:36) ran to its end. The last two checks (`solar_rate.py`,
  `objective_gap.py`, about 25 s each) ran on the login node at `nice 19`.
* **Island bus price in 2025:** its export link is rated 0 in 2025, so the bus is isolated and its
  price is 0. It is left out of the price statistics of §7.3. In the report's price map it shows as a
  0 EUR/MWh disc in 2025 (cosmetic).
* **Landing of a zonal tree** (found on `scen_central_zbe`, needed for this run):
  * `make_summary` crashed on the EHV/HV `Transformer`s, which have no carrier. They are now booked as
    `AC` (`b533206c`).
  * The landing clone already has the fix.
* **pypsa2html on zonal networks** (found on `scen_central_zbe`; fixed in pypsa2html `a2f6b86`, merged
  into `main`):
  * the dispatch charts crashed on transformers;
  * the static maps were empty (the regions file is a shared resource);
  * the AC dispatch of every report stacked the exchange twice;
  * Brussels' import through its AC link showed as a technology.

  Details are in §16 of the prototype log.

## 10. Follow-ups / pending — corrections before the next run

To be reviewed together before the next run (user, 17 Dec 2026). Item 1 is already committed on
`belgian-zones`, so the next run will include it unless it is changed.

1. **Neighbouring nuclear fleets rebuilt instead of kept** (committed in `4b7b841a`, not in this run).
   * **The problem in this run.** The plant data retires the French reactors at 38-41 years. To meet the
     national-plan floor of 62.9 GW, the model rebuilds 49.8 GW_e on the new-build link in 2030, at EPR
     cost (9 500 EUR/kW_e) and with a 50-60-year life: 45.1 bn EUR/a of the 2030 objective.
       * In 2035 it adds 6.8 GW_e more (the 1995 cohort).
       * On a smaller scale, Borssele is rebuilt in 2035 (1.49 GW_th) and Sizewell B from 2040.
       * In reality, the existing fleet runs on: PPE3 plans no closure, and ASN/ASNR allow operation
         beyond the 4th periodic review. The first EPR2 (Penly) is expected in 2038, possibly 2040.
   * **The fix, committed but not in this run.**
     * `electricity.nuclear_lto` offers life-extension tranches up to the fleet the plans keep:
       * FR 62.9 GW to 2040, 48 GW in 2045, 40 GW in 2050;
       * GB Sizewell B plus Hinkley Point C;
       * NL Borssele.
     * They are priced at the `nuclear retrofit` cost (1 200 EUR/kW_e + 183 EUR/kW_e/a over 10 years).
     * French new build opens only in 2040.
     * The capacities do not change.
   * **Expected effect.**
     * The 2030 objective falls by about 27 bn.
     * From 2040, France's fleet can shrink to its 2045/2050 plan, where this run keeps it near 60 GW.
   * Details and sources: `docs/nuclear-alignment-20260816.md` §8 and §17 of the prototype log.
2. **Dutch 2040 nuclear corridor (2.1 GW of new units) looks optimistic.** The preferred site is
   Terneuzen (12/2026), no vendor has been chosen, and the press puts commissioning in the late 2030s to
   2040s. Unchanged, to be decided.
3. **Committed-grid cost factor in the cost tables.** In 2025 and 2030 the internal zone lines carry the
   10x `committed_cost_factor`, a deterrent, and `make_summary` books it as real annuities. Flemish line
   capex reads 345 / 439 M EUR in 2025 / 2030 against 120 M EUR in 2040 (seen on `scen_central_zbe`).
   Either report lines at their base cost, or move the deterrent out of `capital_cost`.
4. **Existing gas storage is charged as new in every horizon (14.33 bn EUR/a).** Identified on the
   2030 and 2035 networks (`p2h-zones/gas_capex.py`).
   * **Where it is.** All of the 14.33 bn is on the `<country> gas Store` stores:

     | Store | Working gas (TWh) | bn EUR/a |
     |---|---|---|
     | DE | 320 | 7.66 |
     | FR | 116 | 2.78 |
     | NL | 104 | 2.48 |
     | GB | 51 | 1.21 |
     | BEVLG (Loenhout) | 8.2 | 0.20 |
     | LU + BEBRU | 0.1 (built by the model) | small |

   * **Why it repeats.** `prepare_sector_network` (upstream PyPSA-Eur logic) creates each store
     extendable from `e_nom = 0`, with the existing working gas as `e_nom_min`, at the "gas storage"
     cost: 297 EUR/MWh over 100 years, i.e. 23.92 EUR/MWh/a. PyPSA charges the whole forced floor; only
     a preset `e_nom` would be subtracted as `objective_constant`. The store has an infinite lifetime,
     so `add_brownfield` drops it and every horizon re-creates and re-pays it. Fossil gas generators
     have no capital cost.
   * **Already known.** `docs/gas-storage-20260829.md` notes the "greenfield annuity against stores
     built decades ago" as a caveat.
   * **Consequence.** Decisions and dispatch are not affected: the floor is a constant, and expansion
     beyond it is priced the same either way. But every objective, and every system-cost figure built
     from the new investment, is 14.3 bn too high. Belgium carries 0.2 bn for Loenhout.
   * **Fix to decide.** Set `e_nom = e_nom_min` for the existing floors, so only an expansion enters the
     objective. That removes 14.3 bn from every horizon's objective and changes no decision. The
     all-asset cost tables (`make_summary`) would still value the existing storage at replacement cost,
     as they do every existing asset.
5. **Sankey electricity imbalances** of +8 to +16 TWh at the Belgian nodes. They were already in the
   three-region reports, so they are not caused by the zones. pypsa2html warns about them; not
   investigated yet.
6. *(Done: landing, report, results in §7, comparison with `scen_central_zbe`, §11.)*
7. **The offshore ceiling is lost once the island is full (bug in `belgian_zones._split_offshore_hub`).**
   * **What happens.** The function moves the island's share of a new offshore vintage to the island
     and lowers the coast vintage's `p_nom_max` by the island total (E_hub + h). When the island is
     already full (h = 0, from 2050 here), it `continue`s before that line. The coast then keeps the
     whole regional ceiling, and the solve's land-use constraint subtracts only the coast's own
     vintages, because it groups by name prefix.
   * **Effect.** The 2050 coast headroom is 6 267 − 235 = 6 032 MW instead of 2 532, and the model builds
     all of it: 9.77 GW in total, 3.5 GW above the 6 267 MW ceiling, and 38.4 TWh. 2025–2040 are correct.
     Only runs with the island are affected (this is the first).
   * **Fix to decide.** Lower the coast vintage's `p_nom_max` by E_hub + h even when h = 0, i.e. move
     that line before the `continue`. Add a test: island full, coast headroom = R − E_coast − E_hub.
8. **The neighbours' nuclear fleets in the base year (2025)** (`nuclear_check.py`, 2025 network):
   * **France: 39.4 GW_e instead of about 63 GW.** No vintage older than 1985 remains: with the
     38–41-year lifetimes of item 1, the early 900 MW units have already left the network before 2025.
     The life-extension fix (`nuclear_lto`) starts in 2030 and only runs in `add_brownfield`, so it does
     not cover the base year.
   * **Flamanville 3 is scrapped.** It sits as the preset `p_nom` (5 061 MW_th, 1.65 GW_e) of the
     extendable `FR nuclear-2025` new-build link, whose `p_nom_min` is 0. The model removes it and books
     −1.5 bn EUR/a in the 2025 objective.
   * **Great Britain: 8.7 GW_e instead of about 5.9.** Hinkley Point C (`GB nuclear-2030`, 3.44 GW_e)
     is a fixed asset of the 2025 network: the base year does not filter plants by commissioning date.
   * **Effect.** French and British supply in 2025 is wrong by about −23 and +3 GW_e, and so are the 2025
     flows and prices around Belgium. It is not specific to the zones: the three-region runs share
     the base year.
   * **Fix to decide.**
     * Add a 2025 entry to `nuclear_lto.fleet_mw_e` and call `add_nuclear_lto` in
       `add_existing_baseyear`, or give FR a 2025 `nuclear-all` floor.
     * Set `p_nom_min = p_nom` on the seeded new-build link.
     * Leave plants commissioned after the base year out of it.
9. **Renewable build-rate allowance on a 5-year grid** (§7.4).
   * **What happens.** The allowance is per step (2 × record × years since the previous horizon). In a
     myopic chain, what one step leaves unused is lost. The rooftop floor is inside the same group, so
     it takes a fixed share first.
   * **Effect.** On the 5-year grid, Wallonia ends 2040 with 3.1 GW less ground PV than the 10-year
     chain, and Walloon prices are about 30 EUR/MWh higher while the import cap binds.
   * **Fix to decide:**
     * a cumulative allowance: new build since the base year ≤ multiplier × record × years since the
       base year, minus what earlier horizons built;
     * or carry each step's unused allowance forward;
     * or leave it as is, and accept that the grid's step length changes the Walloon build-out.

## 11. Critical review

**Reviewed by / date:** Claude (agent), 17 Dec 2026, against `docs/run-review-checklist.md`. The scripted half
ran on NIC6 in the landing clone, one horizon at a time because the batch nodes were in maintenance
(`review_run.py results/walloon/scen_central_zbe_h35 --horizons <y>`, 16 s and 4.5 GB each; outputs in
`p2h-zones/logs/review_<y>.txt`). For comparison, the same checks ran on `scen_central_zbe` (2040, 2050) and
on the three-region `scen_central` (2030, 2050).

**Headline counts** (`review_run.py`, PASS · WARN · FAIL):
* 2025: 52 · 4 · 5
* 2030: 35 · 4 · 5
* 2035: 38 · 5 · 3
* 2040: 41 · 5 · 1
* 2050: 38 · 5 · 2

All but one of the FAILs are either pre-existing (the three-region `scen_central` shows the same ones) or
a limit of the script on a zonal network (table below). The script does not check the Belgian offshore
ceiling, so it misses the main defect of this run (R1).

| Level | Verdict |
|---|---|
| 0 provenance | **pass**. The five horizon configs are identical apart from `planning_horizons`; TIMES export `scen_central_v1_3gw_261019_1910.vd`, 1 h, weather 2010. The code is `613d2c93`; later commits are not in the run (§1) |
| 0b commit intent | **fail**: one mechanism does not do what its commit said (R1); the others pass (table below) |
| 1 solve | **pass**: five `Optimal objective`, crossover off (interior points), the usual "large bounds" warnings |
| 2 TIMES soft link | **pass with caveats**. Pre-existing: in 2050, the biomass boilers deliver 48 % of their pinned heat (0.95 TWh_th; heat pumps take the rest), as in every run since August. Coal for industry 2035 is 0.000 vs 0.000 TWh (a −23 % artefact on zero) |
| 3 accounting | **pass with caveats**. Pre-existing: the Sankey node `enc_pe` has an inflow gap of +6 to +10 TWh (§10 item 5). In 2050, 0.95 bn of the objective is not attributed by the statistics split |
| 4 constraint compliance | **fail** on the offshore ceiling in 2050 (R1). Script FAILs, all explained in the table below |
| 5 realism | **caveats**: the 2025 neighbours' nuclear (R2), Walloon 2040 solar (R4). BEWAL capacity factors are within the expected ranges in every horizon |
| 6 prices / costs | **caveats**: inflated objectives (R5); the Walloon 2040 shadow prices (R4); 2050 shadow prices on biomass and CO₂ (R6); negative zone prices (R7) |
| 7 TIMES consistency | not assessed beyond level 2. The zones do not change the TIMES side, so it is the central's |
| 8 robustness | one weather year, interior-point solutions, no sensitivity. The 5- against 10-year grid is a sensitivity in itself, and it moves Wallonia's 2040 mix (R4) |

**Script FAILs explained:**

| FAIL | Horizons | Explanation | Status |
|---|---|---|---|
| GB nuclear above its corridor max (8 664 vs 5 900 MW_e; 4 690 vs 2 800; 4 690 vs 4 500) | 2025, 2030, 2035 | Hinkley Point C is a fixed asset from the base year (R2); the max cannot remove fixed capacity | pre-existing, the same in `scen_central` |
| NL nuclear 515 vs 485 MW_e | 2025, 2030 | Borssele's plant-data capacity is 6 % above the corridor's net rating | pre-existing |
| FR nuclear 59 758 vs 54 000 MW_e | 2050 | the 2030 rebuild (60-year life) is still standing in 2050 (R3) | pre-existing, fixed in code (`4b7b841a`) |
| DE nuclear "0 vs 0" | all | false positive of the script (a zero total against a zero max) | script |
| BEWAL ground PV 897 MW vs agri-PV potential 200 MW | 2025, 2030 | the standing ground PV fleet is compared with the potential for *new* agri-PV | pre-existing |
| BEWAL–BEVLG usable capacity above its NTC (5.5 vs 3.6 GW; 11.9 vs 9.6 GW) | 2025, 2030, 2035 | by design: in the zonal model the zone corridors replace the regional-pair NTC rows (§3.1 of the prototype log). The script does not know | zonal |

### Commit intent (level 0b)

Previous run of the same model: `scen_central_zbe` (with Ventilus), code `b19921e5`. Commits since then
that are in this run:

| Commit | Class | Intended behaviour | Observed in this tree | Verdict |
|---|---|---|---|---|
| `278431d9` | physics | Island bus with an export link of 0 / 2 100 / 3 500 MW from 2025 / 2030 / 2035. New `offwind-ac` vintages go to the island up to min(3 500, export), and the coast keeps the rest of the regional ceiling. Boucle du Hainaut from 2033 | Link 0 / 2 100 / 3 500 / 3 500 / 3 500 MW. Island vintages of 2.09 GW (2035) and 1.41 GW (2040). Boucle at 8.57 GVA from 2035. **Once the island is full (2050) the coast keeps the whole regional ceiling** | **fail** (R1) |
| `7f9e75eb` | data | Belgian offshore `p_nom_max` per horizon: 4 362 / 5 800 / 6 000 / 6 267 MW | 4.36 GW (2035) and 5.80 GW (2040) built, the ceiling binding; 2050 9.77 GW through R1 | pass for the inputs; fail in effect in 2050 |
| `613d2c93` | config | Horizons 2025/30/35/40/50 with weights 5/5/5/10/10; 2035 import cap of 4.54 TWh; 5-year overlay re-synced (`budget_national`) | Five networks, configs identical apart from horizons. Import cap present 2030–2050 (2035 slack, −6.6 TWh net). Walloon CO₂ budget binding 2030–2040 | pass |
| `84768e87`, `4dd54e1e` | docs | – | – | n/a |
| pypsa2html `a2f6b86` | report | Grid congestion and price maps; AC dispatch without double counting | Report built, 0 errors; the Maps page has all five horizons | pass |

### Findings

**R1. The Belgian offshore ceiling is lost once the island is full (2050: 9.77 GW against 6.27 GW).**
* **Cause.** A bug in `belgian_zones._split_offshore_hub` (§10 item 7).
* **Effect.**
  * Belgian offshore is 3.5 GW and about 14 TWh above the ceiling.
  * Gent–Coast is built +2.8 GVA.
  * The Belgian 2050 balance and prices are biased.
* **2025–2040 are correct.**
* **To do:** the one-line fix and a test.

**R2. The neighbours' nuclear fleets in 2025.**
* **France:** 39.4 GW_e instead of about 63 GW.
* **Flamanville 3:** scrapped, which takes −1.5 bn off the 2025 objective.
* **Great Britain:** 8.7 GW_e instead of about 5.9, because it already counts Hinkley Point C.
* **Effect:** the 2025 flows and prices around Belgium are wrong. This is common to every run that uses this
  base year, including the published central batch.
* **To do:** §10 item 8.

**R3. The French fleet is rebuilt at EPR cost** (2030 +49.8 GW_e, 2035 +6.8, 2040 +3.1). As a consequence
it stays at 59.8 GW_e in 2050, against a 54 GW maximum.
* **Effect:** 45 bn in the 2030 objective, and a French fleet too large in 2050.
* **Already fixed in code** (`4b7b841a`, §10 item 1). Not in this run.

**R4. Wallonia in 2040 is shaped by the solar build-rate limit of the 5-year grid.**
* **The limit binds.** New solar (ground and rooftop) is capped at 6.6 GW per 5-year step. This run used
  3.5 GW in 2035, and the unused allowance is lost.
* **The rooftop floor takes 4.6 GW of 2040's 6.6.**
* **Result, against `scen_central_zbe`:** ground PV 2.4 GW against 5.5, batteries 6.2 against 11.9 GWh, CCGT
  5.45 against 4.62 GW.
* **Duals:**
  * the import cap's shadow price is −36.4 EUR/MWh against −6.0;
  * the Walloon CO₂ budget's dual is 143 against 47 EUR/t (BEWAL effective CO₂ price 261 against
    168 EUR/t);
  * Walloon prices are about 30 EUR/MWh higher.
* **To do:** §10 item 9 (a design decision).

**R5. The objectives are inflated without any effect on decisions.**
* Existing gas storage is charged as new in every horizon (14.3 bn/a, §10 item 4).
* The ×10 committed-grid factor appears in the 2025/2030 cost tables (§10 item 3).
* EHV/HV transformers are re-charged, but only for 6–19 M EUR/a (negligible).

**R6. Model-wide 2050 values (pre-existing, not zonal).**
* The EU biomass limit has a shadow price of about −1 000 EUR/MWh.
* The 2050 CO₂ price is about 675 EUR/t.
* The three-region `scen_central` shows the same (−991 EUR/MWh, 673 EUR/t).
* **To do:** worth a look in the next general review of the central, not here.

**R7. Zonal artefacts already known from the prototype.**
* Negative prices at Flemish nodes in 2050 (Dendermonde 1 869 h, Waasland 1 557 h, Antwerpen 1 454 h),
  caused by the single hub key.
* The fixed 150 kV corridors bind on assumed MVA ratings.
* Zero-cost capacities must not be plotted: 100 GW of hub links, and the Brussels link drawn as a 100 GW
  branch on the congestion map.

### What passed cleanly

* The solves: five horizons at the first attempt with plain settings, 5 h 34 min, at most 56 GiB per solve.
* Provenance: configs, TIMES export, resolution, weather year.
* The island and the per-year ceiling through 2040; Boucle du Hainaut and Ventilus present from 2035 and
  never at their limits.
* Wallonia's import cap: respected in every horizon, binding only in 2040.
* BEWAL capacity factors (onshore wind, ground PV, rooftop, run-of-river) within the expected ranges in
  every horizon.
* The TIMES transfers (EV and the other carriers), apart from the pre-existing 2050 biomass-boiler item.
* Landing and pypsa2html on a five-horizon zonal tree, with no error.

### Numbers that must not be cited outside the team

* Every objective and system-cost figure (R3, R5).
* 2025 results around Belgium: flows, prices, French and British supply (R2).
* The neighbours' nuclear fleets and investment (R2, R3).
* 2050 Belgian offshore, the coast's grid builds, Belgian 2050 prices and balance (R1).
* Wallonia's 2040 prices and mix (R4).

## 12. Next steps

Agreed on 17 Dec: corrections are decided **together** before the next run, and no run is launched before
that. NIC6's batch nodes are in maintenance (from 13:56 on 17 Dec): check `sinfo` before planning a run.

**Step 1: decisions (user, with Claude).** One answer per line, in this order:

| # | Item | Decision needed | Proposal |
|---|---|---|---|
| D1 | R1 offshore ceiling (§10 item 7) | confirm | apply the one-line fix and its test |
| D2 | R2 2025 nuclear (§10 item 8) | which mechanism, which values | add FR 2025 to `nuclear_lto` (62.9 GW) and call it in the base year; keep Flamanville 3 (`p_nom_min = p_nom`); leave plants commissioned after 2025 (Hinkley Point C) out of the base year |
| D3 | R3 French nuclear (§10 item 1) | keep or revise `4b7b841a` | keep (already committed) |
| D4 | Dutch 2040 corridor (§10 item 2) | keep 2.1 GW in 2040, or delay it | to discuss |
| D5 | R4 build-rate allowance (§10 item 9) | cumulative, carry-forward, or as is | cumulative allowance since the base year |
| D6 | Gas storage (§10 item 4) | apply | `e_nom = e_nom_min` for the existing floors (no decision changes; −14.3 bn on every objective) |
| D7 | Committed-grid factor in the cost tables (§10 item 3) | where to correct | report lines at their base cost in `make_summary` |
| D8 | Scope of the re-run | which runs | see step 3 |

**Step 2: implementation (Claude, after step 1).**
* Code and tests on `belgian-zones` for D1, D2, D5, D6 and D7.
* `review_run.py`:
  * skip the region-pair NTC check when `walloon_zones` is on;
  * drop the "0 vs 0" false positive;
  * add a Belgian offshore ceiling check, so that R1 would fail loudly.
* Dry runs before any launch.

**Step 3: re-runs (after step 2, when NIC6 is back).**
* `scen_central_zbe_h35` again: about 5.5 h on NIC6, plus landing, report, review and publication.
* R2 and R3 (and D6) are not zonal. They change every run that uses this base year, including the published
  three-region central batch.
* So D8 decides whether the three-region `scen_central` is re-run too. That gives a like-for-like reference,
  and the cabinet batch's 2025 and nuclear results would be corrected.

**Step 4: after the re-run.**
* Review against this checklist.
* Publish.
* Compare with `scen_central_zbe` and `scen_central`.
* Decide whether the 5-year zonal run replaces `scen_central_zbe` as the Belgium-wide reference.

**Not blocking:** the Sankey imbalance (§10 item 5), the 2050 biomass shadow price (R6), and the report's broken
"Compare scenarios" link (§8).
