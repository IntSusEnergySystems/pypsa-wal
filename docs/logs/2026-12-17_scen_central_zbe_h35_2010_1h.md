# Solve log — `scen_central_zbe_h35` (Belgium in zones, 2035 horizon)

Status on 17 Dec 2026, 11:55: **running**. 2025, 2030 and 2035 are solved, 2040 is solving and 2050
follows. §§5-7 are filled up to 2035, and §11 is not written yet. The setup is described in
`2026-12-14_belgian_zones_prototype.md` §15. The **corrections to make before the next run** are in §10.

## 1. Identification

| Field | Value |
|---|---|
| Date of run (start → end) | 2026-12-17 07:55 → pending (2050 expected around 14:00) |
| Operator | Claude (agent) for S. Quoilin |
| Run name (`run.name`) | `scen_central_zbe_h35` |
| Run prefix (`run.prefix`) | `walloon` |
| Config file(s) | `config/config.walloon.yaml config/config.walloon_5y.yaml config/config.walloon_zbe_h35.yaml`, scenario block `scen_central_zbe_h35` in `config/scenarios.walloon.yaml`, `cluster/config_cluster_nic6.yaml` |
| Code version | pypsa-wal `belgian-zones` at `613d2c93`, synced by content to `/scratch/ulg/thermlab/squoilin/pypsa-wal-zones`. **Later commits are not in this run**: `b533206c` (landing / pypsa2html) and `4b7b841a` (neighbouring nuclear, §10) |
| Outcome | pending |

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
| Post-processing (CSVs, plots) | NIC6, landing clone `pypsa-wal-zones-land` | **queued automatically**: `p2h-zones/h35_after.sh` on the login node waits for the chain, then submits `zones_land_job.sh` (guard + postprocess) and `p2h_job.sh build` |
| HTML report (pypsa2html) | NIC6 | pypsa2html `main` at `a2f6b86` (grid congestion and price maps), test config `p2h-zones/config/pypsa2html.yaml` |
| Explorer CSV extraction (ClimAct) | not planned | prototype run, not published |

There was no queue wait: every solve started within a minute of submission.

## 5. Timings

| Step | Duration |
|---|---|
| Prepare (network build) | 14 min 57 s (07:55 → 08:10) |
| Solve 2025 | job 1 h 15 min 38 s, Gurobi 4 275 s (320 barrier iterations) |
| Brownfield 2030 | 26 s |
| Solve 2030 | job 1 h 00 min 58 s, Gurobi 3 366 s (244 iterations) |
| Brownfield 2035 | 24 s |
| Solve 2035 | job 47 min 46 s, Gurobi 2 586 s (221 iterations) |
| Solve 2040 | running since 11:33 |
| Solve 2050 | pending |

The new 2035 horizon solved without trouble. It was the fastest of the three so far, and no
NumericFocus or other non-default setting was needed.

## 6. Resource usage

| Metric | Value |
|---|---|
| LP size 2025 | 37.24 M rows, 16.27 M columns, 83.7 M nonzeros |
| LP size 2030 | 38.22 M rows, 16.81 M columns, 89.7 M nonzeros |
| LP size 2035 | 39.18 M rows, 17.35 M columns, 92.0 M nonzeros |
| LP size 2040 | 38.78 M rows, 17.26 M columns, 91.7 M nonzeros |
| Peak RAM per solve (`MaxRSS` of the `.0` step) | 2025 55.9 GiB, 2030 50.5 GiB, 2035 52.6 GiB of a 71.5 GiB request (78 % at most) |

## 7. Results

| Horizon | Status | Objective (EUR/a) |
|---|---|---|
| 2025 | optimal | 3.32669695e11 |
| 2030 | optimal | 3.74801934e11 |
| 2035 | optimal | 2.49238101e11 |
| 2040 | running | |
| 2050 | pending | |

**Reading the objectives (do not compare them across horizons).** A myopic horizon's objective holds
only the investment made in that horizon plus that year's running costs. Earlier vintages are fixed and
drop out. Split by `pypsa-wal-data/tmp/zones_test/p2h/objective_split.py`; the parts add up exactly to
the solver values (bn EUR/a, all six countries):

| Horizon | New investment | Running costs | Objective | All-asset capex + running costs (comparable) |
|---|---|---|---|---|
| 2025 | 38.7 | 294.0 | 332.7 | 547 |
| 2030 | 150.5 | 224.3 | 374.8 | 548 |
| 2035 | 56.5 | 192.8 | 249.2 | 508 |

* **2030 carries the whole 2025→2030 build-out.** It includes 45.1 bn of French nuclear (see §10, item 1),
  27 bn of offshore wind, 16 bn of onshore wind and 15 bn of solar.
* **2035 carries five years of additions.** Its fuel bill is 31 bn lower (oil −21, bioliquids −6,
  gas −3, coal −3).
* The same 2030 peak is in every chain, including the three-region `scen_central` (374 → 262 bn from
  2030 to 2040).
* There is also a constant "gas" item of 14.3 bn of new investment in every horizon. It is the
  existing underground gas storage, charged again as if it were new each horizon (§10, item 4).

Result folders (NIC6): `pypsa-wal-zones/results/walloon/scen_central_zbe_h35/`. After the automatic
landing, they are also in `pypsa-wal-zones-land/results/walloon/scen_central_zbe_h35/`, with the report in
`p2h-zones/out/scen_central_zbe_h35/`. Nothing is pulled to the office computer (disk at 99 %).

## 8. Publication

n/a: prototype run, not published.

## 9. Issues encountered and fixes

* **Solve:** none so far.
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
6. **After 2050:**
   * check the landing and the report built by `h35_after.sh` (the Maps page with 2035);
   * write the results (offshore build against the new ceiling, island hub use, Boucle du Hainaut and
     Ventilus from 2035, 2035 congestion);
   * compare with `scen_central_zbe`, keeping in mind that 2040 differs by the offshore ceiling and
     2035 has no counterpart;
   * fill §11.

## 11. Critical review

Not yet: the run is incomplete. Until it is reviewed, these numbers must not be cited outside the team:

* every objective and system-cost figure (§7 and §10, item 1);
* French, British and Dutch nuclear investment;
* the French nuclear fleet in 2050.
