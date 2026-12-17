# Solve log — multinodal Belgium, first prototype (`scen_central_zones`)

## 1. Identification

| Field | Value |
|---|---|
| Date of run (start → end) | 2026-12-14 01:40 → 07:30 (both NIC6 chains complete, 14/14 steps) |
| Operator | Claude (desktop agent), autonomous session for S. Quoilin |
| Run name (`run.name`) | `scen_central_zones` (prototype) and `scen_central` (three-region reference, re-prepared with the same code) |
| Run prefix (`run.prefix`) | `walloon` |
| Config file(s) | `config/config.walloon.yaml` + `config/config.walloon_zones_test.yaml` (run.name only); NIC6 overlay `cluster/config_cluster_nic6_zones.yaml` (46 cores, 87 000 MB, Gurobi 32 threads) |
| Code version | `27ec8743` + uncommitted working tree (files in §9) |
| Outcome | success: zonal and reference chains solved at 1 h for 2025–2050 on NIC6; HV-corridor variant solved for 2025 and stopped on purpose (§7.3) |

## 2. Goal of the run

First working prototype of the plan in
[`docs/transmission-granularity-plan.md`](../transmission-granularity-plan.md) §4.4
(L2, "hub-and-spoke"): split the **electricity layer** of BEWAL and BEVLG into zones
inside the sector-coupled optimisation, keep the sector stack (heat, gas, H₂,
transport, TIMES demands) on the three regional nodes, and measure the cost on NIC6.
Questions: (1) does the split run through the whole myopic chain without breaking
the regional Walloon logic? (2) how much larger and slower is the LP? (3) first look
at where the Walloon grid binds.

## 3. Main parameters

| Parameter | Value |
|---|---|
| Scenario (TIMES vd file) | `data/walloon/scen_central_v1_3gw_261019_1910.vd` (as `scen_central`) |
| Weather year / cutout | 2010, `europe-2010-sarah3-era5` |
| Sector time resolution | `1h` (NIC6); local tests on a 168 h slice (1–7 Jan 2010) |
| Planning horizons / foresight | 2025–2030–2040–2050, myopic |
| Spatial clustering | `adm` (3 Belgian regions) + `walloon_zones` split: 5 Walloon + 5 Flemish zones, BEBRU one node |
| Solver | Gurobi barrier, 32 threads (NIC6); HiGHS IPM, 4 threads (local slice tests) |
| Key overrides | `walloon_zones.enable: true`; everything else = `scen_central` |

### 3.1 What the zonal network looks like

| Zone | Region | NUTS3 | 380/220 kV nodes (JAO) | EHV/HV MVA (Elia 2018) | hub key (EIGL) |
|---|---|---|---|---|---|
| `BEWAL_HAI` Hainaut | BEWAL | 7 arr. | Courcelles, Gouy, Tergnée, Monceau, St-Amand tee | 1 820 | 0.322 |
| `BEWAL_NBW` Namur, Brabant wallon, Dinant | BEWAL | 4 arr. | Champion, Achêne | 660 | 0.328 |
| `BEWAL_LIE` Liège, Huy, Waremme | BEWAL | 3 arr. | Gramme, Tihange, Lixhe, Rimière, Awirs, Seraing, Jupille … | 2 780 | 0.217 |
| `BEWAL_VER` Verviers, Ostbelgien | BEWAL | 2 arr. | Brume, Coo | 200 | 0.067 |
| `BEWAL_LUX` Luxembourg | BEWAL | 5 arr. | Aubange, Villeroux, Heinsch, Marcourt … | 500 | 0.066 |
| `BEVLG_WVL` / `OVL` / `ANT` / `VBR` / `LIM` | BEVLG | provinces (Waasland with Antwerpen) | | 3 065 / 900 / 4 525 / 2 615 / none | 0.155 / 0.170 / 0.440 / 0.132 / 0.103 |
| `BEBRU` | BEBRU | BE100 | none (fed from Vlaams-Brabant HV) | — | 1 |

Each zone has an EHV bus `<zone>` and an HV bus `<zone> HV`, joined by the
existing EHV/HV transformation (N-1: total minus the largest unit, bounded to
50–90 %) plus one extendable vintage per horizon (20 kEUR/MVA, 40 y, 3.5 %,
FOM 1.5 %). The regional bus (`BEWAL`, `BEVLG`) stays as the **hub** of everything
that has no site (distribution link to LV, industry electricity load, CHPs,
electrolysers, batteries, new thermal plants); hub → zone links carry the load key
as their `p_nom` and a solve-time constraint ties the flows to that key every hour.

Moved to the zones: VRE (existing by fleet key, potential by eligible area), ror
(by plant), existing thermal and all nuclear (to the site zone: Tihange → LIE,
Doel → ANT), PHS (Coo → VER), offshore wind and Nemo (→ WVL), ALEGrO (→ LIE).
Lines: the 7 regional AC lines touching Belgium are replaced by 12 internal zone
corridors and 7 zone-to-neighbour ties built from the JAO model (aggregated
circuits). Border NTC ceilings are re-applied to the ties (same usable MW as the
regional model, per border); the intra-Belgian region-pair NTC rows no longer
apply, as the plan intends; the Boucle du Hainaut is a candidate corridor
WVL–HAI from 2035 with the 6 GW usable floor. In committed horizons (≤ 2030)
internal corridors cost ×10 (built only where the committed grid cannot cope);
transformers keep their normal cost (see §9).

## 4. Execution — where and how

| Phase | Where | Notes |
|---|---|---|
| Source scouting / download | office (four haiku sub-agents) | raw files under `/sylvain/mount/pypsa-wal-data/grid_be/sources/`; `data/walloon/grid_be/SOURCES.md` |
| Zone data build | office | `build_belgian_zones_data.py`, seconds, 0.1 GB |
| Local tests | office, `cluster/capped.sh` | split of the 2025 brownfield; real `add_brownfield.py` on a zonal pseudo-solved 2025 → 2030; 168 h LP built and solved (HiGHS) both ways; `test/test_belgian_zones.py` (6 tests) |
| Prepare | NIC6, `prepare-remote` in the clone `/scratch/ulg/thermlab/squoilin/pypsa-wal-zones` | 105 jobs for both scenarios; the old `scen_central` sector networks moved to `resources/walloon/_old_scen_central_networks/` so that the reference uses the same code |
| Solve | NIC6 `batch`, 46 cores / 87 GB (`cluster/config_cluster_nic6_zones.yaml`), 6 h limit | `scen_central_zones` + `scen_central` in one orchestrator (pid 1826274 on the login node), `scen_central_zones_hv` in a second clone `pypsa-wal-zones-hv` (pid 1848801); all jobs started without queue wait at 02:50 / 04:05 |
| Zone report | NIC6, 4 cores / 7.6 GB, ~15 s | `cluster/logs/zones_report.sh [ref]` in the run directory → `results/walloon/scen_central_zones/csvs/zones/` |
| OSM extraction | NIC6 login node (download) + 4-core job (GDAL, 1 min) | `/scratch/ulg/thermlab/squoilin/osm_be/` |

## 5. Timings

### 5.1 Local 168 h slice (2025, 1–7 Jan 2010, HiGHS IPM 4 threads, no crossover)

| | three-region | zonal, radial HV | zonal + HV corridors |
|---|---|---|---|
| LP rows | 526 967 | 580 960 (+10.2 %) | 602 296 (+14.3 %) |
| LP columns | 247 571 | 268 776 (+8.6 %) | 274 488 (+10.9 %) |
| HiGHS time | 438 s | 504 s (+15 %) | 589 s (+34 %) |
| Objective (week × 52) | 3.04565e12 | 3.05435e12 (+0.29 %) | 3.05260e12 (+0.23 %) |
| Peak RAM | 0.5 GB | 1.3 GB | 1.3 GB |

### 5.2 NIC6 1 h chain (Gurobi barrier, 32 threads, crossover off)

| Horizon | | three-region (`scen_central`) | zonal, radial HV (`scen_central_zones`) | Δ |
|---|---|---|---|---|
| 2025 | LP rows / cols / nnz | 27.51 M / 12.87 M / 63.07 M | 30.32 M / 13.97 M / 68.81 M | +10.2 % / +8.6 % / +9.1 % |
| 2025 | presolved rows / cols / nnz | 7.20 M / 9.75 M / 35.80 M | 8.31 M / 10.68 M / 39.52 M | +15.3 % / +9.6 % / +10.4 % |
| 2025 | barrier objective at ~1 480 s | 3.32626e11 | 3.32708e11 | +0.025 % |
| 2025 | barrier iterations / time | 515 / 5 957 s (NumericFocus hint from ~66 min) | 370 / 3 318 s | −44 % time |
| 2025 | job elapsed / MaxRSS (`sacct`, step .0) | 1 h 42 min / 50.9 GiB | 58 min 40 s / 52.1 GiB | +2.4 % memory |
| 2025 | optimal objective | 3.32628131e11 | 3.32707850e11 | +0.024 % (+80 MEUR/a) |
| 2025 (HV corridors) | LP rows / cols / nnz | | 31.43 M / 14.27 M / 71.56 M (`scen_central_zones_hv`) | +14.3 % / +10.9 % / +13.5 % |
| 2030 | LP rows / cols / nnz | 28.40 M / 13.37 M / 68.71 M | 31.35 M / 14.54 M / 74.74 M | +10.4 % / +8.8 % / +8.8 % |
| 2030 | barrier iterations / time | 237 / 2 954 s | 329 / 4 605 s | +56 % time |
| 2030 | job elapsed / MaxRSS | | 1 h 21 min / 53.3 GiB | |
| 2030 | optimal objective | 3.74259114e11 | 3.74793487e11 | +0.143 % (+534 MEUR/a) |
| 2040 | LP rows / cols / nnz | 26.82 M / 12.70 M / 64.44 M | 29.38 M / 13.66 M / 69.86 M | +9.5 % / +7.5 % / +8.4 % |
| 2040 | barrier iterations / time | 225 / 2 405 s | 201 / 2 532 s | +5 % time |
| 2040 | job elapsed / MaxRSS | | 46 min / 48.8 GiB | |
| 2040 | optimal objective | 2.62006440e11 | 2.63499186e11 | +0.570 % (+1.49 bn EUR/a) |
| 2040 (reference) | job elapsed / MaxRSS | 43 min / 50.8 GiB | | |
| 2050 | LP rows / cols / nnz | 26.61 M / 12.69 M / 64.14 M | 29.15 M / 13.64 M / 69.59 M | +9.6 % / +7.5 % / +8.5 % |
| 2050 | barrier iterations / time | 180 / 2 059 s | 214 / 2 148 s | +4 % time |
| 2050 | job elapsed / MaxRSS | 38 min / 53.3 GiB | 39 min / 49.0 GiB | |
| 2050 | optimal objective | 2.85259525e11 | 2.85168309e11 | −0.032 % (−91 MEUR/a) |
| 2030 (reference) | job elapsed / MaxRSS | 53 min / 54.4 GiB | | |
| **chain** | **barrier time, sum of 4 horizons** | **13 375 s (3.7 h)** | **12 603 s (3.5 h)** | **−6 %** |
| **chain** | **job wall time, sum** | **3 h 56 min** | **3 h 44 min** | |
| **chain** | **peak MaxRSS** | **54.4 GiB** | **53.3 GiB** | |

**Tractability verdict.** The zonal LP is 9.5–10.4 % larger in rows and 7.5–8.8 %
in columns; per-horizon solve time moves both ways (−44 % to +56 %, the barrier
path dominates) and the chain total is the same; peak memory is the same. It fits
the production NIC6 overlay (40 cores, 75 000 MB, 73 GiB): a batch of zonal
scenarios costs what a batch of three-region ones does. The `add_brownfield` steps
stay at ~15 s and 2 GB.

**Neutral when off.** The three-region reference, re-prepared and solved with this
code (`walloon_zones.enable: false`), reproduces the 19 Oct `scen_central` 2025
solve exactly: same LP (27 507 527 rows, 12 869 224 columns, 63 073 378 nonzeros)
and same objective (3.32628131e11).

The zonal 2025 solve was **faster** than the three-region one on the same node type
(barrier time varies with the path; the reference stalled in its tail as several
October solves did), so the split did not make the LP numerically harder.

The real `add_brownfield.py` then ran on NIC6 for the zonal 2030 network (9 cores,
seconds), and the zonal 2030 solve started.


## 6. Resource usage

In §5.2 (`sacct` MaxRSS of the solve steps, solver logs). Disk: four solved zonal
networks ~230 MB each on NIC6 scratch, not pulled (3.7 GB free on
`/sylvain/mount`); zone tables 0.1 MB pulled to
`/sylvain/mount/pypsa-wal-data/tmp/zones_test/nic6_zones/`.

## 7. Results

> **The 168 h slices of §5.1 test the mechanics only.** They squeeze the annual
> constraints (TIMES energy pins, biomass, CO₂, import cap) into one week weighted
> ×52, which distorts demand: the Walloon hub drew up to ~6.7 GW there against
> 3.5 GW in the full-year 2025 solve, and the transformer and corridor builds were
> several times the full-year ones. None of their quantities is a result.

### 7.1 2025, zonal (`scen_central_zones`, radial HV), full year 1 h

Zone tables: `results/walloon/scen_central_zones/csvs/zones/` on NIC6 (copy in
`/sylvain/mount/pypsa-wal-data/tmp/zones_test/nic6_zones/`), from
`scripts/walloon_scripts/zones_report.py`.

* **Hub.** The Walloon hub draws 19.4 TWh from the zones over the year, with a
  coincident peak of 3.5 GW (shares fixed by the key, so zone peaks coincide):
  HAI 1.14, NBW 1.16, LIE 0.77, VER 0.24, LUX 0.23 GW.
* **Internal corridors** (committed grid, ×10 cost): one build, Liège–Luxembourg
  (Rimière–Marcourt 220 kV, 332 MVA) +193 MW, at its limit 104 h. At their limit a
  few hours only: VBR–HAI (Bruegel/Mekingen–Courcelles) 11 h, LIM–LIE (Van Eyck /
  Zutendaal–Gramme / Lixhe) 5 h, LIE–VER 4 h, HAI–LIE 3 h. Mean loading of the
  Walloon corridors 16–36 %.
* **Borders.** The NTC ceilings are split over the ties in proportion to their
  rating, so the small Aubange ties carry their share of BE–FR and BE–LU: LUX–FR
  at its limit 3 404 h, LUX–LU 6 036 h. The three-region model has one BEWAL–FR line
  and cannot show this; whether it is real (PSTs at Aubange) or an artefact of the
  proportional split is open.
* **EHV/HV transformation** (normal cost in 2025): built NBW +731 MVA (at limit
  101 h), VER +137 MVA (73 h), OVL +913 MVA (147 h); none in HAI, LIE, LUX. NBW and
  OVL are where the 2018 list gives little transformation for the load key
  (660 MVA for 33 % of the Walloon hub; Namur–Brabant wallon is fed through 150 kV
  from Hainaut and Flanders in reality) — the `scen_central_zones_hv` run tests that.
* **VRE.** Curtailment is negligible in 2025 (≤ 2.4 %, Luxembourg PV).
* **Against the three-region run** (`zone_vs_regional.csv`): every regional VRE
  capacity and generation within 0.01 TWh; Walloon CCGT output +0.42 TWh
  (8.77 vs 8.35 TWh), Flemish gas CHP −0.16 TWh (138 vs 205 MW_in). The committed
  2025 grid hosts the dispatch with a little redispatch; the cost is +80 MEUR/a,
  of which the ×10 corridor build and the transformer builds are part.

### 7.2 2030, zonal (radial HV) against the three-region run

* **Objective** +0.143 % (+534 MEUR/a), against +0.024 % in 2025: the committed
  2030 grid binds.
* **Flanders → Wallonia.** The two 380 kV corridors between the regions sit at
  their limit for over 1 000 h and are reinforced despite the ×10 committed-grid
  cost: Vlaams-Brabant → Hainaut (Bruegel / Mekingen – Courcelles) 1 434 h, +418 MW;
  Limburg → Liège (Van Eyck / Zutendaal – Gramme / Lixhe) 1 141 h, +370 MW. Inside
  Wallonia: HAI–LIE 589 h, LIE–LUX 404 h, LIE–VER 118 h, HAI–NBW 70 h at the limit.
* **Gas moves into Wallonia.** Walloon CCGT capacity +1 175 MW_in (4 544 vs
  3 369) and output +2.42 TWh (11.18 vs 8.76 TWh); Flemish CCGT +0.64 TWh. Caveat:
  in this chain the 2025 CCGT build was moved to Hainaut in 2030 (§9), which
  changes where that capacity injects; `scen_central_zones_hv` (fixed) will show
  how much of the shift remains.
* **Luxembourg province is export-limited.** Curtailment of the zone's VRE:
  onwind 13.8 %, PV 12.7 % (Verviers onwind 7.9 %, Liège 4.6 %, Hainaut and
  Namur–BW ≤ 2.7 %), behind the Liège–Luxembourg 220 kV corridor (372 MW usable)
  and the Aubange ties (LUX–FR at its NTC share 2 132 h, LUX–LU 7 265 h).
* **Where new wind goes.** Same regional total as the three-region run (pinned),
  but placed by the grid, not by potential: Namur–BW +1 134 MW, Luxembourg +445,
  Hainaut +319, Verviers +317, Liège +295 MW — although Luxembourg holds 43 % of
  the eligible area. (All zones share the regional capacity-factor profile, so
  weather plays no part in this choice yet.)
* **EHV/HV transformation**, cumulated 2025–2030: Namur–BW +776 MVA, Verviers
  +142 MVA, Oost-Vlaanderen +1 360 MVA, Vlaams-Brabant +416 MVA; Antwerpen at its
  limit 167 h.

### 7.4 2040 (open grid), zonal against the three-region run

* **Objective** +0.570 % (+1.49 bn EUR/a). Same solve time (42 vs 40 min).
* **Corridors built** (normal cost, about 6.6 GW in total): Limburg–Liège +1 253 MW,
  Oost-Vlaanderen–West-Vlaanderen +1 375, Vlaams-Brabant–Hainaut +832,
  Hainaut–Liège +815, Hainaut–Namur/BW +691, Liège–Luxembourg +422, OVL–VBR +276,
  Liège–Namur/BW +191 MW; borders ANT–NL +501, LIM–NL +240 MW.
* **Boucle du Hainaut** (WVL–HAI candidate held at its 6 GW usable floor): mean
  loading 14 %, maximum 44 %, 7.4 TWh. At this resolution the corridor that binds
  is Flanders → Liège / Hainaut through Brabant and Limburg, not the coast → Hainaut
  one; the Boucle's other roles (Avelgem–Horta–coast offshore evacuation, N-1
  around Courcelles) are not represented.
* **EHV/HV transformation built in 2040 alone**: Wallonia +4.5 GVA (Luxembourg
  +1.74 GVA to export its wind, Namur–BW +1.26, Hainaut +1.01, Verviers +0.48),
  Flanders +2.4 GVA (Antwerpen +1.19, Vlaams-Brabant +0.82, OVL +0.39). These are
  the quantities the transformer supply-chain cap (plan §6.2) would act on.
* **Siting shifts.** PV moves from Flanders to Wallonia: BEVLG −1.09 GW, BEWAL
  +1.38 GW (5.46 vs 4.08 GW); Walloon onwind generation −0.59 TWh (Luxembourg
  curtailment 11 % onwind, 10 % PV; elsewhere < 5 %). Walloon CCGT +741 MW_in, OCGT
  +381 MW_in; Flemish gas CHP +0.70 TWh; Walloon nuclear output −0.24 TWh.

### 7.5 2050, zonal against the three-region run

* **Objective** −0.032 % (−91 MEUR/a): the zonal chain reaches 2050 with the grid
  it built in 2040 and builds less in 2050 than the reference's NTC-ceiling path.
  Per horizon: +0.024 % (2025), +0.143 % (2030), +0.570 % (2040), −0.032 % (2050).
* **Walloon internal corridors, 2025 → 2050** (nominal MVA): Liège–Namur/BW
  2 259 → 4 640, Limburg–Liège 2 158 → 5 410, Hainaut–Liège 1 079 → 3 000,
  Hainaut–Namur/BW 1 180 → 2 735, Vlaams-Brabant–Hainaut 2 259 → 3 599,
  Liège–Luxembourg 332 → 1 347, Liège–Verviers 2 332 → 2 951, Luxembourg–Verviers
  1 569 → 2 115, plus the Boucle du Hainaut at its 8 571 MVA floor (mean loading
  19 %, maximum 60 %).
* **Walloon EHV/HV transformation** grows from 5 960 MVA (Elia 2018) to about
  14 500 MVA in 2050 (×2.4): Hainaut 4 260, Namur–BW 4 061, Liège 2 840,
  Luxembourg 2 457, Verviers 841 MVA. Built per horizon in Wallonia: +0.87 GVA
  (2025), +0.05 (2030), +4.50 (2040), +3.09 GVA (2050).
* **Siting.** Flemish PV +3.99 GW against the reference (35.0 vs 31.0 GW) — the
  2040 shift towards Wallonia reverses; Walloon onwind generation −0.54 TWh
  (Luxembourg curtailment 10 % onwind, 7 % PV); Walloon CCGT +741 MW_in and OCGT
  +381 MW_in (both carried from 2040), CCGT output +0.51 TWh.

### 7.3 `scen_central_zones_hv` (OSM 150/70 kV corridors): 2025 only, then stopped

* 2025: LP 31.43 M rows (+14.3 % on the three-region one), barrier 423 iterations
  in 6 369 s, objective 3.32693049e11 (+0.020 % on the reference, against +0.024 %
  radial). Internal EHV corridors relieved (at the limit 20–68 h instead of 3–11 h,
  no build except LIE–LUX +126 MW).
* **But the EHV/HV transformation saturates**: Oost-Vlaanderen 7 496 h at its
  limit, Namur–BW 3 522 h, Verviers 2 083 h, Hainaut 823 h; Namur–BW builds
  +968 MVA (radial: +731). Cause: the transformers are *links*, i.e. controllable.
  With HV lines between zones, power can go EHV → HV in one zone, along the HV
  corridor and back HV → EHV in another, at no cost, so the optimiser uses the
  HV level as a phase-shifter around the congested EHV corridors. Physically the
  split between the two levels follows the impedances. The plan's design
  (§6.2: a PyPSA `Transformer`, so that KVL holds across voltage levels) is needed
  before the HV mesh is meaningful; it also needs a carry-forward of transformer
  capacity in `add_brownfield` (today only lines and DC links are carried).
* The run was stopped after 2025 (orchestrator terminated at ~05:45, no job lost on
  the other chain): its later horizons would have cost ~4 h × 46 cores for numbers
  that carry this artefact. The radial run is the prototype's reference.

## 8. Publication (Wallonie Explorer / S3)

n/a — prototype, nothing published.

## 9. Issues encountered and fixes

* **Name-based Walloon logic.** The potentials (`update_BEWAL_potentials`), the
  nuclear helpers and the TIMES pins address assets by regional name and bus
  (`BEWAL 0 onwind-2030`, `BEWAL CCGT-…`). Fix: two phases — zone grid at the end of
  `prepare_sector_network`, asset placement at the very end of
  `add_existing_baseyear` / `add_brownfield`, after that logic has run. Nuclear,
  thermal fleets and DC links keep their names and only change bus; only VRE are
  split (zone prefix `BEWAL_HAI 0 onwind-2030`, which the land-use constraint's
  name grouping handles per zone).
* **Signed VRE headroom.** BEWAL ground PV in 2025 has a regional `p_nom_max` (200 MW)
  below its fleet (515 MW); the solve falls back on `p_nom_min`. Each zone gets its
  fleet plus its key share of the *signed* regional headroom, so the zonal sum
  reproduces the regional behaviour exactly.
* **`reversed` column.** New links had NaN in PyPSA-Eur's custom `reversed` column;
  `add_lossy_bidirectional_link_constraints` masks with it. Filled with `False`,
  dtype bool.
* **Missing HV mesh (partly addressed, see §7.3).** No public 150/70 kV topology with parameters was
  downloadable here (OSM Overpass refused; the Belgian extract is too big for this
  disk). Without it each zone's HV load must enter through its own EHV/HV
  transformers and the 380/220 kV corridors, which overstates both needs
  (Namur–Brabant wallon draws 33 % of the Walloon hub with 660 MVA of local
  transformation). Transformer builds therefore keep their normal cost in
  committed horizons and are read as upper bounds.
* **Model-built thermal carried to the majority zone (radial chain only).** In
  `scen_central_zones`, a thermal link the model built on the Walloon hub in 2025
  (`BEWAL CCGT-2025`, the forced 2025 build) was moved in 2030 to the zone with the
  most existing CCGT (Hainaut) when `add_brownfield` carried it as a fixed link: the
  thermal placement also ran in later horizons. Fixed at 04:05 (thermal links are
  placed by plant data in the base year only; `test_model_built_thermal_stays_on_hub`)
  and shipped to the `scen_central_zones_hv` run before its 2030 step; the radial
  chain was left as it started, so its 2030+ CCGT-2025 sits in Hainaut.
* **NIC6 clone.** `rsync -a` of the main run directory took ~25 min on BeeGFS. A
  `pgrep -f "<rsync pattern>"` sent through ssh matched its own command line and
  reported a finished clone as running (the trap of run_from_office_computer.md
  §3c): use `pgrep -u $USER rsync` or `[r]sync`.
* **OSM download.** Geofabrik served ~0.35 MB/s to NIC6 (compute and login nodes)
  on 14 Dec; `download.openstreetmap.fr` gave the 828 MB extract in < 30 s.

Working-tree files of this run: `scripts/walloon_scripts/belgian_zones.py`,
`build_belgian_zones_data.py`, `zones_report.py`; hooks in
`scripts/prepare_sector_network.py`, `add_existing_baseyear.py`, `add_brownfield.py`,
`solve_network.py`; `rules/common.smk` (`input_belgian_zones`), `build_sector.smk`,
`solve_myopic.smk`; `config/config.walloon.yaml` (`walloon_zones`),
`config/scenarios.walloon.yaml` (`scen_central_zones`),
`config/config.walloon_zones_test.yaml`, `cluster/config_cluster_nic6_zones.yaml`;
`data/walloon/grid_be/`; `test/test_belgian_zones.py`.

## 10. Follow-ups / pending

In order of value for the plan's questions:

1. **EHV/HV as PyPSA `Transformer`s** (KVL across levels) with a carry-forward of
   their `s_nom_opt` in `add_brownfield` (extend `built_grid` /
   `carry_forward_built_grid`), then switch the OSM HV corridors back on (§7.3).
2. **Zone-specific weather.** VRE profiles are the regional ones, so the siting of
   new wind/PV between zones is driven by the grid only. Run `build_renewable_profiles`
   on the zone shapes (or weight the `adm` availability matrix per zone with atlite)
   and give each zone generator its own `p_max_pu`.
3. **Utility batteries and electrolysers per zone** (plan §4.4 step 2): per-zone
   battery bus/store/charger/discharger and per-zone electrolyser links to the
   regional H₂ bus; today they sit on the hub.
4. **Data.** Post-2018 EHV/HV units (Elia request §11 item 2–4); real 150/70 kV
   ratings instead of the assumed ones; the JRC storage inventory and the Walloon
   PV per commune (by hand, see `data/walloon/grid_be/SOURCES.md`).
5. **Border split.** The NTC ceilings are spread over the ties by rating, which
   saturates the small Aubange ties for thousands of hours (§7.1–7.2). Either cap
   the border as a group (one constraint on the sum) or model the Aubange PSTs.
6. **Hainaut split and the constrained clustering** of plan §4.4 (needs the HV
   topology), and a hosting-capacity validation of the zone results (plan §5.4).
7. **Post-processing.** pypsa2html, `review_run.py`, `network_cost_report.py` and
   the ClimAct extraction were not run on the zonal trees. They group by
   `location` and should survive; check before any publication.
8. **Batch sizing.** The zonal LP fits the production NIC6 overlay (40 cores,
   75 000 MB): zonal peaks 48.8–53.3 GiB here, same as the three-region ones.
   Solve time per horizon: −44 % to +56 % (path-dependent), chain total of the
   same order.

Nothing is committed: the working-tree files are listed at the end of §9.

---

## 12. Second iteration: 11 Walloon zones (`scen_central_z11`)

Asked for after the first run ("5 Walloon zones seems very few"). Launched
2026-12-14 09:03 on NIC6, same directory and reference (`scen_central`) as §1–§10.

### 12.1 What changed

| | first run (`scen_central_zones`, `z5`) | this run (`scen_central_z11`, `z11`) |
|---|---|---|
| Walloon zones | 5 (each with a 380/220 kV node) | **11** on the 150 kV feeding areas: Hainaut West, Mons–Soignies–La Louvière, Charleroi–Thuin, Brabant wallon, Namur–Philippeville, Dinant–Condroz, Huy–Waremme, Liège, Verviers–Ostbelgien, North Ardenne, South Ardenne |
| HV-only zones | none | Hainaut West, Mons–Soignies–La Louvière, Brabant wallon: no 380/220 kV node, one HV bus reached only through 150/70 kV corridors |
| EHV/HV transformation | links (controllable) | **PyPSA `Transformer`s** (KVL across levels, u_k 0.13 p.u.), one per two-level zone, extendable, carried forward like the lines (`carry_forward_transformers` in `add_brownfield`) |
| 150/70 kV corridors | off (radial HV) | **20 OSM corridors** (19.6 GVA, assumed ratings), fixed; six single 70 kV stubs < 150 MVA dropped |
| Limburg (EHV, no transformer data) | unconstrained link | one bus for both levels |
| Wind and PV weather | regional profile in every zone | **zone profiles** (rule `build_belgian_zone_profiles`, atlite on the zone shapes with the `adm` eligibility), applied as deviations from the regional profile |
| Hub key | all electricity (`load`) | households, services, agriculture (`load_oth`): the raster's industry layer is implausible below the province level (Nivelles 30 % of Walloon industrial electricity, Charleroi 3.7 %, La Louvière 0.4 %) |
| Roles | configured by zone id | from the data: ALEGrO's zone (Liège), Nemo's (Gezelle, WVL), Stevin's (offshore, WVL), nuclear by plant zone (Tihange → Huy–Waremme, Doel → Antwerpen), Boucle du Hainaut = Avelgem's zone – Courcelles' zone (WVL–Charleroi) |
| Numerics | — | minimum corridor reactance 1 Ω (EHV) / 0.5 Ω (HV): the 6-circuit Huy–Liège corridor came out at 0.6 Ω |

Zone data: `data/walloon/grid_be/z11/` (the first run's in `z5/`). The builder
checks that every zone is reachable through lines, transformers and corridors.

**Mean capacity factor per zone, 2010 weather** (onwind / PV): Hainaut West
0.241 / 0.114, Mons–Soignies 0.261, Charleroi 0.274, Brabant wallon 0.259,
Namur 0.264, Dinant 0.261, Huy–Waremme 0.262, Liège 0.264, Verviers 0.270,
North Ardenne 0.264, South Ardenne 0.256; West-Vlaanderen 0.299 / 0.117,
Antwerpen 0.232, Limburg 0.225. PV varies only between 0.109 and 0.117.
Consequence: the existing Flemish onshore fleet, which sits mostly in Antwerpen
and Limburg, yields 7 % less than with the regional profile (−0.17 TWh/a at
2025 capacity); Walloon onwind −0.2 %.

### 12.2 Tests before the NIC6 run

* `test/test_belgian_zones.py`: 11 tests (three zone kinds, HV-only zones need the
  corridors, transformer carry-forward, Boucle candidate from 2040, model-built
  thermal stays on the hub, zone profiles keep the key-weighted regional mean,
  totals, names, border NTC).
* Real 2025 network split into 16 zones: all 28 zone buses in one AC sub-network,
  capacities preserved.
* Real `add_brownfield.py` for 2030 on a zonal pseudo-solved 2025: runs, nothing
  dangling.
* One-week LP (2025): HiGHS IPX stalled ("no progress") before the stub/reactance
  fix and solved after it (634 s, optimal). **Gurobi on NIC6** (8 threads):
  three-region 527 k rows, 212 iterations, 75 s; 11 zones 644 k rows (+22 %),
  397 iterations, 170 s; transformer builds ≤ 100 MVA, no saturation (the link
  artefact of §7.3 is gone).
* The first NIC6 prepare failed on `from __future__ import annotations` in a
  Snakemake `script:` (Snakemake puts its preamble before the file); removed.

### 12.3 NIC6 run

Same NIC6 directory and overlay as §4 (46 cores, 87 000 MB, Gurobi 32 threads,
plain settings: no NumericFocus). Prepare (102 jobs, including the two zone
profile builds) 15 min. Reference: the `scen_central` chain of §5.2.

| Horizon | | three-region | 5 zones (§5.2) | 11 zones |
|---|---|---|---|---|
| 2025 | LP rows / cols / nnz | 27.51 M / 12.87 M / 63.07 M | 30.32 M / 13.97 M / 68.81 M | 33.60 M / 14.98 M / 77.36 M (+22 % / +16 % / +23 %) |
| 2025 | presolved rows | 7.20 M | 8.31 M | 10.35 M (+44 %) |
| 2025 | barrier iterations / time | 515 / 5 957 s | 370 / 3 318 s | 424 / 9 185 s (2 h 33 min; slow tail from iteration ~120, NumericFocus hint, converged plain) |
| 2025 | job elapsed / MaxRSS | 1 h 42 min / 50.9 GiB | 59 min / 52.1 GiB | 2 h 37 min / 48.8 GiB |
| 2025 | objective | 3.32628131e11 | 3.32707850e11 (+0.024 %) | 3.32702705e11 (+0.022 %) |
| 2030 | LP rows / cols / nnz | 28.40 M / 13.37 M / 68.71 M | 31.35 M / 14.54 M / 74.74 M | 34.56 M / 15.51 M / 83.27 M (+22 % / +16 % / +21 %) |
| 2030 | presolved rows | | | 10.51 M |
| 2030 | barrier iterations / time | 237 / 2 954 s | 329 / 4 605 s | 303 / 3 078 s (+4 %; NumericFocus hint, converged plain) |
| 2030 | job elapsed / MaxRSS | 53 min / 54.4 GiB | 1 h 21 min / 53.3 GiB | 55 min / 49.8 GiB |
| 2030 | objective | 3.74259114e11 | 3.74793487e11 (+0.143 %) | 3.74810946e11 (+0.147 %, +552 MEUR/a) |
| 2040 | LP rows / cols / nnz | 26.82 M / 12.70 M / 64.44 M | 29.38 M / 13.66 M / 69.86 M | 32.19 M / 14.44 M / 77.77 M (+20 % / +14 % / +21 %) |
| 2040 | presolved rows | | | 10.76 M |
| 2040 | barrier iterations / time | 225 / 2 405 s | 201 / 2 532 s | 203 / 3 170 s (+32 %; NumericFocus hint, converged plain) |
| 2040 | job elapsed / MaxRSS | 43 min / 50.8 GiB | 46 min / 48.8 GiB | 57 min / 46.4 GiB |
| 2040 | objective | 2.62006440e11 | 2.63499186e11 (+0.570 %) | 2.63544798e11 (+0.587 %, +1.54 bn EUR/a) |
| 2050 | LP rows / cols / nnz | 26.61 M / 12.69 M / 64.14 M | 29.15 M / 13.64 M / 69.59 M | 31.89 M / 14.38 M / 77.42 M (+20 % / +13 % / +21 %) |
| 2050 | presolved rows | | | 10.77 M |
| 2050 | barrier iterations / time | 180 / 2 059 s | 214 / 2 148 s | 201 / 2 919 s (+42 %) |
| 2050 | job elapsed / MaxRSS | 38 min / 53.3 GiB | 39 min / 49.0 GiB | 53 min / 48.0 GiB |
| 2050 | objective | 2.85259525e11 | 2.85168309e11 (−0.032 %) | 2.85402436e11 (+0.050 %, +143 MEUR/a) |
| chain | barrier time, 4 horizons | 13 375 s (3.7 h) | 12 603 s (3.5 h) | 18 352 s (5.1 h, +37 %; 2025 alone 2.6 h) |
| chain | peak MaxRSS | 54.4 GiB | 53.3 GiB | 49.8 GiB |

**Queue, 2030.** The 2030 solve (submitted 11:44, 46 cores / 87 000 MB / 6 h) sat
PENDING for "Priority" with a planned start of 23:00: NIC6 full (124 jobs pending,
one user with 200 running). Lowered in place to 40 cores / 75 000 MB / 5 h
(`scontrol update … NumCPUs=40 MinCPUsNode=40 MinMemoryNode=75000 TimeLimit=05:00:00`;
the 2025 solve peaked at 48.8 GiB in 2 h 37 min): planned start 14:18.
**That broke the job.** It started at 13:09 on a 40-core allocation, but the
Snakemake job step inside it still asked `srun --cpus-per-task 46`, so the step
was never created ("step creation still disabled, retrying (Requested nodes are
busy)" for 3 h 24 min) and Gurobi never ran. Found at 16:33; the shrink loop
(`shrink_z11_pending.sh`) stopped, the job cancelled, the orchestrator killed
(it waited forever on the cancelled job), locks cleared, and the chain relaunched
at 16:50 with `CLUSTER_CONFIG=cluster/config_cluster_nic6.yaml` (40 cores,
75 000 MB, Gurobi 32 threads) and `SOLVE_RUNTIME=300`. Snakemake resumed at the
2030 solve (5 steps left). NIC6 was full again: planned start about 22:00.
**Rule: on a pending Snakemake job, lower only `TimeLimit` and `MinMemoryNode`
(run_from_office_computer.md §3b), never the CPU count.**

**Bug in 2030: extendable HV corridors.** The 16:50 relaunch got a node at once but
the solve failed after 16 s: `ValueError: Loss approximation requires finite
's_nom_max' for extendable branches` on the 20 `BEZHV` lines. `add_brownfield`'s
`set_transmission_limit` (vopt) makes every line extendable, and the HV corridors
keep `s_nom_max = inf`; 2025 escaped because `add_existing_baseyear` does not call
it. Fixed in `_apply_line_rules` (phase 2 puts the corridors back to fixed,
`test_hv_corridors_fixed_after_brownfield_limits`); verified locally by running the
real `add_brownfield.py` for 2030 and building the 2030 LP (190 k rows for 48 h,
14 hub constraints). The local tests of §12.2 had run `add_brownfield` for 2030 but
built the LP for 2025 only.

**Deleted prepared networks.** The 16:57 relaunch with the fixed module re-planned
the whole chain: `belgian_zones.py` is a declared input of every step (so that a
code change re-runs them), and it was newer than the outputs. The re-planned
`prepare_sector_network` jobs were submitted to Slurm with the default 1 core ×
16 GB, which NIC6 rejects, and Snakemake then removed their outputs: the four
prepared `scen_central_z11` networks. The solved 2025 network, the 2025 brownfield,
the zone data and profiles were untouched. Recovery (job 157639,
`cluster/logs/recover_z11.sh`): rebuild the four prepared networks with local
cores, then `snakemake --touch` the 2025 brownfield and the 2025 solve (their code
is unchanged: the fix only acts on lines made extendable by `add_brownfield`), and
dry-run the solve targets. **Lesson: after editing `belgian_zones.py` mid-chain,
dry-run before relaunching; reset the module's mtime if only later horizons are
affected.**

Recovery outcome: the four prepared networks were back by 17:11, the two touches went through, and the dry run listed only
`add_brownfield` ×3 and `solve_sector_network_myopic` ×3. The chain was relaunched
at about 17:20 (`config_cluster_nic6.yaml`, 40 cores / 75 000 MB, `SOLVE_RUNTIME=360`,
a margin over the 2 h 37 min of 2025). The 2030 brownfield (Slurm 157649) was
rebuilt with the fixed module: 20 `BEZHV` corridors, none extendable, no infinite
`s_nom_max` among the 28 extendable lines, 12 extendable EHV/HV transformers with
820 MVA carried from the 2025 builds. The 2030 solve (157652) then waited for a
node ("Resources").

2030 solved 17:35–18:30. The 2040 solve (157730, 6 h limit) then sat PENDING for
priority with a planned start drifting from 19:52 to 04:21 (115 jobs pending).
`sbatch --test-only` gave 22:31 for a 2 h limit and 00:01 for 3 h; the time limit
was lowered in place to 3 h (expected about 1 h: three-region 2040 43 min, z11 2030
55 min) and the job started at once (21:50).

**2025 results (11 zones).**
* Internal corridors barely bind: one build, North Ardenne–Liège (Rimière–Marcourt
  220 kV) +137 MW, 85 h at the limit; Huy–Verviers 6 h, everything else ≤ 2 h. The
  150/70 kV corridors carry 0.2–3.5 TWh each and never reach their limit.
* EHV/HV builds are small: South Ardenne +160 MVA, Namur +102, Verviers +88,
  Dinant +50; Oost-Vlaanderen +419 MVA (all ≤ 40 h at the limit). With the 150 kV
  mesh and the PyPSA transformers, the 5-zone run's Namur–Brabant wallon +731 MVA
  disappears: Brabant wallon draws through the Charleroi corridor (2.3 TWh).
* The Aubange ties remain the bottleneck: South Ardenne–FR at its NTC share
  3 161 h, –LU 5 854 h (§10 item 5).
* Against the three-region run: Walloon CCGT +0.81 TWh (9.16 vs 8.35), Brussels
  CCGT +0.37 TWh, Flemish CCGT −0.12 TWh; regional VRE unchanged.
* Hub (households, services, agriculture key): Liège 17.6 %, Charleroi 14.1 %,
  Brabant wallon 13.9 %, Mons–Soignies 12.3 %, Namur 11.3 % … Dinant 3.2 %.

**2030–2050 (first chain, lossy zone grid; superseded, see 12.4).** Zone report in
`results/walloon/scen_central_z11_lossy/csvs/zones/` on NIC6, copied locally to
`/sylvain/mount/pypsa-wal-data/tmp/zones_test/nic6_z11_lossy/`.
* 2030 (committed grid): the two Limburg → Huy–Waremme / Liège 380 kV corridors at
  their limit 953 h and 911 h (+47 / +122 MW built at 10× cost); the Ardenne ring
  (North Ardenne–South Ardenne/Liège/Verviers) 150–340 h; Aubange ties at their
  share of the NTC: South Ardenne–LU 7 213 h, –FR 1 979 h.
* 2040: 2.8 GW of internal corridors built (Limburg → Huy/Liège +1.0 GW, Ardenne
  ring +1.3 GW, Charleroi–Huy +0.4 GW). The Boucle du Hainaut (WVL–Charleroi,
  8.6 GVA at its floor) is used at 11.5 % on average. The 150/70 kV Huy–Namur
  corridor (270 MVA, assumed rating) is at its limit 974 h.
* 2050: 10.8 GW internal plus 4.9 GW on the ties; EHV/HV transformation in
  Wallonia 6.0 → 16.2 GVA, in Flanders 11.1 → 17.8 GVA.
* The South Ardenne numbers of 2050 (transformer +3.1 GVA, North–South Ardenne
  +2.1 GW) are artefacts: next section.

### 12.4 Loss dumping in the zone grid, and the lossless re-run

**Symptom.** In 2050 the South Ardenne EHV/HV transformer is built from 2.5 to
5.6 GVA but its flow never exceeds 56 % of its usable rating. The North–South
Ardenne corridor gets +2.1 GW and peaks at 90 %. An LP does not buy capacity
it does not use at 1 237 €/MVA/a.

**Mechanism.** `transmission_losses: 2` is PyPSA's tangent mode. The loss of a
passive branch is bounded below by two tangents of r·s², placed at ½ and 1 ×
s_max_pu·s_nom_max, and above by r·(s_max_pu·s_nom_max)². The flow limit is
|s| + loss ≤ s_max_pu·s_nom (`constraints.py`, PyPSA 1.2.1). With
s_nom_max = s_nom + 20 GW, the tangents give no loss at realistic flows, and the
upper bound is large: about 1.7 GW for the South Ardenne transformer.
* So the loss variable is a free energy sink, and adding capacity lets the model
  burn more.
* PyPSA writes line losses into `p0`/`p1` but not transformer losses
  (`optimize.py`, "line losses"). Transformer dumping is therefore invisible in
  the solved network.

**Why only in the zonal run.** The meshed zone grid gives nodal prices that the
three-region model cannot have. Prices at the South Ardenne nodes (Aubange):
* 2050: below zero in 882 h (minimum −41.8 €/MWh);
* 2030: below zero in 388 h;
* North Ardenne: 33 h (2050) and 41 h (2030);
* the Walloon hub: never.

In those hours South Ardenne curtails all its wind and PV and still sends its hub
share (331 MW on average). The pressure is loop flow from France and Luxembourg
into Aubange behind the congested Ardenne corridors: consuming energy at Aubange
relieves them. Loss above the tangent lower bound:

| | 11 zones, 2030 | 3 regions, 2030 | 11 zones, 2050 | 3 regions, 2050 |
|---|---|---|---|---|
| BE lines | 0.13 TWh (South Ardenne–Verviers 98 GWh, North–South Ardenne 30 GWh) | 0.00 TWh | 0.69 TWh (North–South Ardenne 586 GWh, 13 % of its flow) | 0.02 TWh |

The import cap is not the cause: its dual is −1.0 €/MWh in the 2050 zonal run,
against −5.4 €/MWh in the reference.

**Fix** (`walloon_zones.internal_losses`, default `false`). `_apply_line_rules`
sets r = 0 on every corridor with both ends in Belgian zones (380/220 kV, 150/70 kV
and the Boucle candidate) and on the EHV/HV transformers. Border ties keep their
r, as in the three-region model.
* The internal corridors lose little physics: the tangent lower bound was zero on
  all internal EHV corridors. The fixed 150/70 kV corridors had about 35 GWh of
  tangent-bound loss in 2050.
* New test `test_zone_grid_lossless_border_ties_lossy` (13 tests pass).

**Re-run.** The first chain's results were copied to
`results/walloon/scen_central_z11_lossy` on NIC6. The module and the config were
pushed. The four prepared networks were touched (the fix acts in phase 2 only),
and the dry run listed `add_existing_baseyear` ×1, `add_brownfield` ×3 and
solves ×4.
* **First launch, 00:04: failed in 1 min.** `nic5.sh solve` sets Slurm resources
  only for the solve and `add_brownfield`. `add_existing_baseyear` went out with
  1 core × 3 000 MB, which NIC6 rejects (1 900 MB per core). In the first chain
  this step had run inside the remote prepare job.
* **Fix.** It was run as its own 4-core job (`cluster/logs/baseyear_z11.sh`,
  00:08). Check: 37 internal corridors and 12 transformers with r = 0; 7 border
  ties with r > 0.
* **Relaunch, 00:10.** 40 cores / 75 000 MB, Gurobi 32 threads. The 2025 solve
  was lowered to 3 h 30 min: estimated start 04:21 with 5 h, 02:39 with 3.5 h,
  against 2 h 37 min the first time. It started at once (00:11). 2030–2050 are
  shortened to 3 h if they wait in the queue.

The 5-zone run (`scen_central_zones`, §7) used the same loss settings. Its
Luxembourg zone (13–14 % curtailment, §7.2) is probably affected in the same way;
not checked.

### 12.5 Lossless chain (`scen_central_z11`, 15 Dec): timings and results

Solved 00:11–03:13, plain Gurobi settings, no NumericFocus. Zone report in
`results/walloon/scen_central_z11/csvs/zones/`, copied locally to
`/sylvain/mount/pypsa-wal-data/tmp/zones_test/nic6_z11/`.

| Horizon | LP rows | presolved rows | barrier iterations / time | job elapsed / MaxRSS | objective (vs three-region) |
|---|---|---|---|---|---|
| 2025 | 33.60 M | 8.36 M (lossy 10.35 M; three-region 7.20 M) | 165 / 1 993 s (lossy 424 / 9 185 s) | 37 min / 51.1 GiB | 3.32698971e11 (+0.021 %) |
| 2030 | 34.56 M | 8.53 M | 238 / 2 495 s | 46 min / 53.1 GiB | 3.74785024e11 (+0.141 %) |
| 2040 | 32.18 M | 8.68 M | 217 / 2 667 s | 48 min / 48.1 GiB | 2.63525095e11 (+0.580 %) |
| 2050 | 31.82 M | 8.74 M | 195 / 2 097 s | 39 min / 48.8 GiB | 2.85395878e11 (+0.048 %) |
| chain | | | 9 252 s = 2.6 h (three-region 3.7 h, 5 zones 3.5 h, lossy 11 zones 5.1 h) | 2 h 51 min / peak 53.1 GiB | |

With r = 0, the loss variables and tangent rows of 37 corridors and 12
transformers are fixed at zero, presumably removed in presolve: about 2 M fewer
presolved rows. The slow 2025
tail of the lossy chain is gone. Being faster than the three-region chain is
path-dependent and should not be taken as a rule. Objectives moved by less than
0.01 % against the lossy chain.

**Check.** Loss above the tangent lower bound on Belgian lines is now 0.00 TWh
(2030) and 0.02 TWh (2050, all on the South Ardenne–LU tie), against 0.13 and
0.69 TWh. Every internal corridor that is built is at its limit for some hours.

**Results against the three-region run.**

* **2030 (committed grid).**
  * Congestion: the Limburg → Huy–Waremme / Liège 380 kV corridors are at their
    limit 947 h and 911 h (+53 / +128 MW at 10× cost). The Aubange ties sit at
    their NTC share: South Ardenne–LU 7 142 h, –FR 1 995 h.
  * Generation: Walloon CCGT +2.4 TWh (11.2 vs 8.8 TWh), Flemish CCGT +0.45 TWh.
  * VRE curtailment by zone: South Ardenne 14 %, North Ardenne 11 %, Verviers 6 %,
    the rest 2–3 %.
  * Prices: below zero in 496 h at South Ardenne and 338 h at North Ardenne.
* **2040.**
  * Builds: 2.7 GW of internal corridors (Limburg → Huy/Liège, the Ardenne ring,
    Charleroi–Huy) and 0.24 GW on the ties.
  * Transformation: Walloon EHV/HV 6.0 → 10.9 GVA.
  * Generation: Walloon onwind −1.0 TWh and Walloon solar +1.3 TWh.
* **2050.**
  * Internal corridors: 7.6 GW built. Oost-Vlaanderen–Vlaams-Brabant +1.4 GW,
    Oost-Vlaanderen–West-Vlaanderen +1.3, Limburg → Huy/Liège +1.4, Huy–Verviers
    +0.8, North–South Ardenne +0.7, Charleroi–Huy +0.6, Huy–Namur +0.4.
  * Ties: 4.9 GW built (Antwerpen–NL +2.3, Limburg–NL +1.5, Aubange +0.9, Charleroi–FR +0.2).
  * Transformation: Walloon EHV/HV **6.0 → 12.6 GVA (×2.1)**; Flemish 11.1 → 17.8 GVA.
  * Generation: Walloon onwind −2.8 TWh (12.2 vs 15.0), Walloon solar −0.8 TWh.
  * Curtailment: South Ardenne 25 %, North Ardenne 23 %, Huy–Waremme 19 %,
    Verviers 15 %, Charleroi 13 %.
  * Prices: below zero in 1 288 h at South Ardenne (down to −84 €/MWh) and 946 h
    at North Ardenne. With no loss sink left, the Aubange loop flow shows as
    deeper negative prices. This is the border-split issue (§10 item 5).
* **Brussels PV (open issue).** The zonal run builds Brussels ground-mounted PV up
  to its full potential: 0.78 GW in 2040 and 7.07 GW by 2050 (6.9 TWh), against 0
  in the three-region and 5-zone runs.
  * The 7 070 MW potential is in the input data of both runs. It comes from the
    `BEBRU` Voronoi region, which is larger than the Brussels-Capital Region
    (plan §4.2, L0).
  * Zone weather and zone prices make it competitive: value 67.1 €/MWh at Brussels,
    67.8 at Antwerpen, 66.1 at Oost-Vlaanderen, capacity factors 0.110–0.117.
  * Brussels is attached to the Vlaams-Brabant HV bus by an unconstrained link.
  * Fix: cap Brussels ground PV at a Brussels-sized potential (an
    `agg_p_nom_minmax` row, or L0).

## 13. Belgium-wide zoning (`scen_central_zbe`, 15 Dec 2026)

Asked for on 15 Dec: "split the rest of belgium as we did for wallonia". Two
commits came first on branch `belgian-zones`: the prototype as it stood
(`da308f7b`), then the Brussels PV cap (`c651eb94`, committed untested on request).

### 13.1 Brussels PV cap

`data/walloon/custom_potentials.csv`: `BEBRU,solar,p_nom_max,0,MW` for 2030–2050.
* Brussels-Capital has no land for ground-mounted PV; its PV is rooftop (carrier
  `solar rooftop`, not capped).
* The 7.07 GW potential the 11-zone run used (§12.5) comes from the `BEBRU`
  Voronoi region, which is larger than the Brussels-Capital Region (plan §4.2).
* The three-region runs never build it, so the cap does not change them.
* Only the central potentials file has the rows. The per-scenario copies do not,
  since no zonal scenario uses them.

### 13.2 Zoning `zbe`

Same method as Wallonia: arrondissements grouped around their 380/220 kV nodes,
i.e. the 150 kV feeding areas. The zones were chosen after listing, per Flemish
arrondissement:
* its JAO nodes, its 2018 EHV/HV transformers and its OSM 150/70 kV corridors;
* its EIGL load.

The Walloon part is the 11 zones of `z11`, unchanged: identical corridors, HV
corridors and transformers.

| Zone | Arrondissements | 380/220 kV nodes | Kind | Transformers 2018 |
|---|---|---|---|---|
| BEVLG_ANT | Antwerpen | Zandvliet, Lillo, Massenhoven | two levels | 1 505 MVA |
| BEVLG_MEC | Mechelen | Lint | two levels | 900 |
| BEVLG_KEM | Turnhout | Meerhout | two levels | 965 |
| BEVLG_LIN | Maaseik | Van Eyck | one bus | none in the list |
| BEVLG_LIS | Hasselt, Tongeren | André Dumont, Zutendaal | one bus | none in the list |
| BEVLG_LEU | Leuven | — | HV only | — |
| BEVLG_HVV | Halle-Vilvoorde | Bruegel, Verbrande Brug, Drogenbos, Mekingen | two levels | 2 615 |
| BEVLG_DEN | Dendermonde, Aalst | Buggenhout | one bus | none in the list |
| BEVLG_WAS | Sint-Niklaas | Doel, Kallo, Liefkenshoek, Mercator | two levels | 1 155 |
| BEVLG_GNT | Gent, Eeklo | Rodenhuize, Horta, Eeklo Noord | two levels | 900 |
| BEVLG_KOR | Kortrijk, Oudenaarde | Avelgem | two levels | 1 005 |
| BEVLG_ROE | Roeselare, Tielt | Izegem | two levels | 950 |
| BEVLG_KUS | Brugge, Oostende | Stevin, Gezelle, Maerlant | two levels | 1 110 |
| BEVLG_WHK | Ieper, Diksmuide, Veurne | — | HV only | — |

* **Roles from the data.**
  * Nemo and offshore wind land in the coast zone (Gezelle, Stevin).
  * Doel (2.8 GW) is in Waasland.
  * The Boucle du Hainaut joins Kortrijk (Avelgem) to Charleroi (Courcelles).
* **Brussels** stays one node. It is a single arrondissement, and OSM maps only
  850 MVA of 150/36 kV links into it (mostly underground cable), far below what it
  draws. Its node is linked to the HV bus of Halle-Vilvoorde, the zone of the
  380/150 kV stations around it; in `z5`/`z11` it was Vlaams-Brabant. The
  attachment is now data: column `attach` of `zones.csv`, read by
  `belgian_zones.brussels_zone`; `walloon_zones.brussels.zone` still overrides it.
* **150/70 kV corridors.** 26 Flemish or Flemish–Walloon corridors are used; the
  Brussels one is not, since Brussels is linked. 7 Flemish ones below 150 MVA
  were dropped, as were the 6 Walloon ones in z11.
* **Hub key** `load_oth`, as for Wallonia. Industry is therefore spread like
  households. Antwerpen holds 28.5 % of the raster's Flemish industrial electricity
  but gets 17.2 % of the Flemish hub. This is the known industry-key gap (plan
  pending item 3), now larger.
* **Not modelled: Ventilus** (Stevin–Izegem–Avelgem). There is no sourced floor
  or date in the repo, and a zero-capacity candidate line would still tie the
  angles of its two ends. The coast zone can extend its existing 380 kV corridors
  to Gent and Eeklo (5.2 GVA, about 3.6 GW usable) at the normal cost, so the
  need shows as builds there.

### 13.3 Code and tests

* `build_belgian_zones_data.py --zoning zbe` writes `data/walloon/grid_be/zbe/`.
* Rule `build_belgian_zone_profiles`: the wildcard `zoning="z[0-9]+"` did not
  match `zbe`, and the first remote prepare stopped on the missing profiles. It
  is now `z[0-9a-z]+`.
* Scenario `scen_central_zbe` = `scen_central_z11` with `zoning: zbe`; overlay
  `config/config.walloon_zbe_test.yaml`.
* `test/test_belgian_zones.py`: the general tests run on both z11 and zbe, plus
  `test_zbe_brussels_and_boucle`. 20 pass.

### 13.4 NIC6: prepare, real-network checks, chain

* **Prepare** (`nic5.sh prepare-remote`, one 32-core job): 102 steps in 14 min,
  10 GB peak. The first attempt (job 158836) stopped on the profile wildcard
  (13.3).
* **Mean onshore capacity factor of the Flemish zones** (2010 weather):
  Coast 0.360, Gent–Eeklo and Westhoek 0.280, Roeselare 0.267; the rest
  0.21–0.26, with Maaseik lowest at 0.212.
* **Checks on the real 2025 base-year network** (`cluster/logs/check_zbe.py`),
  against the three-region `scen_central`:
  * Regional totals: 88 compared (VRE capacity and potential, nuclear, CCGT, OCGT,
    CHP, storage), 0 differ.
  * Buses and connectivity: no dangling bus; the 42 zone buses form one AC
    sub-network, and the three regional hubs are reached only through links.
  * Lines and transformers: 60 internal corridors and 17 transformers with r = 0,
    7 border ties with r > 0.
  * Hubs and nuclear: hub links BEWAL 11, BEVLG 14; Doel in Waasland, Tihange in
    Huy–Waremme.
* **Brussels PV cap.** It is not in the prepared 2030 network (7 070 MW potential
  there). In a myopic run `update_BEWAL_potentials` runs in
  `add_existing_baseyear` and `add_brownfield`; the `prepare_sector_network` call
  is for overnight runs only. It is checked on the 2030–2050 brownfield networks
  of the chain.
* **One-week LP of 2025** (Gurobi, 8 threads; numerics check only): 713 k rows,
  +11 % on z11's week. Optimal in 328 barrier iterations, 130 s (z11's week:
  397 iterations, 170 s). 7 of 67 Belgian corridors are at their limit.
* **Chain.** The dry run listed `add_brownfield` ×3 and solves ×4. Launched
  15 Dec 08:13: 40 cores / 75 000 MB, `SOLVE_RUNTIME=300`. The 2025 solve's
  planned start is 10:03.

### 13.5 First chain (no Ventilus): timings and results

Solved 15 Dec 09:02–15:36, plain settings. The 2030–2050 solves waited 1–2 h
each for a node, even with 3 h limits. Kept on NIC6 as
`results/walloon/scen_central_zbe_noventilus`. Zone report copied to
`/sylvain/mount/pypsa-wal-data/tmp/zones_test/nic6_zbe/`.

| Horizon | LP rows (vs three-region) | presolved rows | barrier iterations / time | job / MaxRSS | objective (vs three-region; z11) |
|---|---|---|---|---|---|
| 2025 | 37.21 M (+35 %) | 9.00 M | 373 / 5 163 s | 1 h 31 / 53.5 GiB | 3.32669532e11 (+0.012 %; z11 +0.021 %) |
| 2030 | 38.18 M (+34 %) | 9.16 M | 272 / 3 271 s | 59 min / 51.9 GiB | 3.74804469e11 (+0.146 %; +0.141 %) |
| 2040 | 35.39 M (+32 %) | 9.33 M | 187 / 2 041 s | 38 min / 52.6 GiB | 2.63683802e11 (+0.640 %; +0.580 %) |
| 2050 | 34.67 M (+30 %) | 9.37 M | 200 / 2 171 s | 41 min / 51.8 GiB | 2.86259887e11 (+0.351 %; +0.048 %) |
| chain | | | 12 646 s = 3.5 h (three-region 3.7 h, z11 2.6 h) | peak 53.5 GiB | |

The Belgium-wide zoning fits the production overlay (40 cores, 75 000 MB) with
the same peak memory as the three-region chain, and its barrier time is of the
same order.

**Results against the three-region run.**

* **2030 (committed grid).** Besides the Aubange ties (South Ardenne–LU 7 137 h,
  –FR 1 968 h), the Flemish split shows its own congestion:

  | Corridor | Hours at limit |
  |---|---|
  | Dendermonde–Halle-Vilvoorde, 150/70 kV (950 MVA) | 1 708 |
  | Limburg North–Liège (+205 MW at 10× cost) | 562 |
  | Halle-Vilvoorde–Charleroi | 466 |
  | Roeselare–Westhoek, 150/70 kV | 459 |
  | Limburg South–Huy | 427 |
  | Leuven–Huy, 150/70 kV | 353 |

  Walloon CCGT +2.4 TWh, Flemish CCGT +0.34 TWh.
* **2040: the coast cannot evacuate offshore wind.**
  * The Gent–Coast corridor is built from 5.2 to 10.0 GVA (+4.8 GW), and Flemish
    internal builds total 5.9 GW.
  * Offshore generation is still 7.1 TWh below the three-region run (25.3 vs
    32.4 TWh), because the only route out of the coast zone is Gent: Ventilus is
    missing (13.6).
  * Flemish EHV/HV transformation 15.5 GVA (z11 13.2), Walloon 10.0 (z11 10.9).
* **2050.**
  * Builds: Flemish internal corridors +3.0 GW, Walloon +3.2 GW, Flemish–Walloon
    +1.6 GW, ties +4.9 GW.
  * Generation: offshore −1.6 TWh, Walloon onwind −2.1 TWh.
  * Transformation: Flemish 20.1 GVA (z11 17.8), Walloon 11.5 GVA (z11 12.6).
  * Curtailment: Huy–Waremme and South Ardenne 23 %, Verviers 19 %, Westhoek 11 %,
    coast 5 %.
* **Brussels PV cap:** `BEBRU 0 solar-<year>` has `p_nom_max` 0 in the 2030, 2040
  and 2050 brownfield networks. No Brussels ground PV is built.
* **Negative nodal prices spread to Flanders** (2050, hours below zero):
  * Dendermonde 1 780, Huy–Waremme HV 1 463, Waasland 1 458, Antwerpen 1 355,
    South Ardenne 1 249, Mechelen 1 181, coast HV 811.
  * A few HV buses reach extreme values (coast HV −1 372 €/MWh, Waasland HV
    −954 €/MWh). The hub share is the likely cause. Its equality distributes the
    hub's flow by the load key in both directions, so a congested zone must also
    absorb its share when the hub pushes power out. Plan §4.4 lists this as a
    known approximation ("one key per hub").
* **Residual loss dumping on a border tie.** Border ties keep their losses. In
  2050 the Antwerpen–NL tie loses 344 GWh more than the tangent lower bound, in
  the 1 180 h when Antwerpen's price is negative (0 in 2030).
  * The excess is capped by the tie's physical full-load loss, about 400 MW: r of
    the regional BE–NL border, over its 147 km length, at the NTC-bounded
    `s_nom_max` of 8.3 GVA.
  * It does not drive builds: the +2.4 GW on this tie is the same in z11.
  * Options: lossless ties, or a key per flow direction on the hub (fewer
    negative prices).

### 13.6 Ventilus, and the second chain

Sourced from Elia: the project page, and the Ventilus press release of 30 Oct
2025.
* 380 kV, 82 km, Zeebrugge (Stevin)–Izegem–Avelgem, 6 GW.
* Planned in service "in the course of 2029–2030"; permits were still under
  public consultation in Nov 2025.

Modelled like the Boucle du Hainaut: a 6 GW usable floor from 2031, so from the
2040 horizon.
* `BEZ BEVLG_KUS-BEVLG_ROE` (Stevin–Izegem, 55 km) is a new candidate corridor.
* Izegem–Avelgem already exists at 380 kV in the JAO model (2.4 GVA), so
  `BEZ BEVLG_KOR-BEVLG_ROE` gets the floor. `build_belgian_zones_data.roles` now
  writes floors onto existing corridors (columns `from_year`,
  `floor_usable_mw`). It skips a project whose two ends fall in one zone, so z5
  and z11 are unchanged. `belgian_zones._apply_line_rules` applies every floor.
* New test `test_zbe_ventilus_from_2031`; 21 tests pass.

**Second chain.** The first chain was copied to `scen_central_zbe_noventilus`.
* Ventilus only acts from 2031, so the 2025 and 2030 networks are identical to
  the first chain's. After the remote prepare (job 164067), the 2025 and 2030
  results are touched, not re-solved, and only 2040 and 2050 are solved.
* The launch is gated on a dry run listing exactly 2 `add_brownfield` and 2
  solves.
* Queue on 16 Dec at 22:50: the 32-core prepare had a planned start at 00:28.
  * Fewer cores (8 or 16) or a 30–45 min limit gave no earlier start.
  * A move to NIC5 would mean syncing the run and redoing its prepare, which is
    longer than the wait.

### 13.7 Second chain (with Ventilus, 17 Dec): timings and results

The prepare job (164067) started at 23:22 on 16 Dec, an hour before its planned
00:28, and took 40 s. The gated dry run listed 2 `add_brownfield` and 2 solves, as
expected. The 2040 solve ran 23:31–00:37 and the 2050 solve 00:41–01:29: the
re-run took 2 h 07 min from the prepare, against 6.5 h for the first chain's four
horizons. Plain settings, no numerical trouble. Report:
`/sylvain/mount/pypsa-wal-data/tmp/zones_test/nic6_zbe/`. The first chain's report
was copied to `nic6_zbe_noventilus/` next to it.

| Horizon | LP rows | presolved rows | barrier iterations / time | job / MaxRSS | objective (vs three-region; vs no Ventilus) |
|---|---|---|---|---|---|
| 2040 | 35.46 M | 9.36 M | 203 / 3 716 s | 1 h 06 / 48.3 GiB | 2.63647823e11 (+0.626 %; −0.014 %) |
| 2050 | 34.69 M | 9.40 M | 197 / 2 598 s | 48 min / 53.5 GiB | 2.86121656e11 (+0.302 %; −0.048 %) |

The 2040 barrier took 1.8× as long as in the first chain (2 041 s), with a similar
number of iterations (203 vs 187). Peak memory is unchanged.

**Offshore wind evacuation.** Offshore capacity (GW) and generation (TWh):

| | 2040 | 2050 |
|---|---|---|
| Three-region run | 8.00 / 32.4 | 8.00 / 32.4 |
| zbe without Ventilus | 6.27 / 25.3 | 7.88 / 30.8 |
| zbe with Ventilus | 7.33 / 29.6 | 8.00 / 31.8 |

* In 2040 Ventilus cuts the gap from −7.1 to −2.8 TWh. In 2050 the gap falls from
  −1.6 to −0.6 TWh, and offshore capacity reaches its 8 GW limit.
* The remaining 2040 gap is in capacity, not curtailment, which is only 0.10 TWh.
  The 2040 vintage builds 5.26 of its 5.92 GW. At the coast bus, offshore earns
  73.6 €/MWh, against a mean price of 95.4 €/MWh there, so the last 0.7 GW does
  not pay for itself. Gent–Coast is still at its limit 222 h a year.
* Ventilus use:
  * Stevin–Izegem carries 9.2 TWh in 2040 and 10.1 TWh in 2050, at 18–19 % mean
    loading. It never reaches its limit.
  * Izegem–Avelgem carries 5.8 and 6.6 TWh (2.7 and 3.2 TWh without Ventilus).
  * So the 6 GW floor is far above what the model would build. Its value is the
    second route out of the coast, not its rating.

**Grid builds.**

| Builds (GW) | without Ventilus | with Ventilus |
|---|---|---|
| Gent–Coast, 2040 | +4.8 (to 10.0 GVA) | +3.1 (to 8.3 GVA) |
| Flemish internal corridors, 2040 | 5.9 | 4.4 |
| Flemish internal corridors, 2050 | 3.0 | 3.3 |
| Walloon internal corridors, 2050 | 3.2 | 3.8 |
| All Belgian corridors and ties, 2040 + 2050 | 21.5 | 20.9 |

* In 2050 Gent–Coast reaches 9.6 GVA (10.6 without Ventilus).
* The extra Walloon builds in 2050 are around South Ardenne: Ardenne North–South
  +0.87 GW (0.65), South Ardenne–Verviers +0.21 GW (0.07).
* EHV/HV transformation hardly changes: Flemish 15.6 / 20.3 GVA in 2040 / 2050,
  against 15.5 / 20.1.

**Objective and Ventilus cost.**
* The objective falls by 36 M€ in 2040 (−0.014 %) and by 138 M€ in 2050
  (−0.048 %).
* That saving does not include Ventilus itself. Its floor is set as the corridor's
  `s_nom`, and PyPSA subtracts the capex of preset `s_nom` from the objective, as
  it does for the Boucle du Hainaut. On the model's median line cost, both
  segments at 8.57 GVA cost about 17 M€/a (2040 costs) and 15 M€/a (2050).
  This is an upper bound, since 2.36 GVA of Izegem–Avelgem already exists.
* On this cost basis, Ventilus pays for itself in both horizons. The model's line
  cost is the median of existing Belgian corridors, not a project estimate.

**Unchanged artefacts.**
* Negative prices, 2050, hours below zero (first chain in brackets): Dendermonde
  1 767 (1 780), Waasland 1 470 (1 458), Huy–Waremme HV 1 370, Antwerpen 1 315
  (1 355), South Ardenne 1 271, Mechelen 1 205 (1 181).
* The coast HV bus has fewer negative hours, 423 (811), but its minimum is lower:
  −1 516 €/MWh (−1 372).
* Loss dumping on the Antwerpen–NL tie: 379 GWh above the tangent lower bound in
  2050 (344), 8 GWh in 2040. All other excess is below 20 GWh.
* Fixed 150/70 kV corridors saturate in 2050 in both chains:
  * Dendermonde–Halle-Vilvoorde 5 100 h;
  * Halle-Vilvoorde–Brabant wallon 4 111 h;
  * Huy–Waremme–Namur 3 078 h;
  * Leuven–Huy–Waremme 1 619 h.

  These corridors are not extendable (assumed ratings, §12.1), so these hours
  depend on the assumed MVA.

**Status.** `scen_central_zbe` (with Ventilus) is now the Belgium-wide reference
zonal run.

## 14. Offshore representation, Princess Elisabeth Island, Boucle du Hainaut (17 Dec 2026)

### 14.1 How offshore wind was represented (both zbe chains)

Checked on the solved zbe networks (2030, 2040, 2050) on NIC6.
* **No offshore bus.** All Belgian offshore wind sits on the coast zone's EHV bus
  (Brugge–Oostende, which holds Stevin and Gezelle). PyPSA-Eur's offshore cost
  includes the connection to shore, so there was no separate export limit.
  * The existing Belgian Offshore Zone (2.27 GW, vintages 2010–2025) is
    connected at Stevin through the Modular Offshore Grid, so its place is right.
  * Nemo (BE–GB) lands at Gezelle, also right. Under the NTC ceilings its
    capacity grows from 1.0 GW (2030) to 2.4 GW (2040) and 3.8 GW (2050). That
    growth stands in for Nautilus and later BE–GB links, at the coast rather
    than at the island.
  * There is no BE–DK link (TritonLink).
* **Potential.** `p_nom_max` is 8 GW (`custom_potentials.csv`, a "long-run
  technical ceiling"). The envelope (`agg_p_nom_minmax_demande_haute.csv`)
  pins 2025 and 2030 at 2 262 MW, and sets minima of 4 362 MW in 2040 (Princess
  Elisabeth Zone lots I and II) and 5 800 MW in 2050 (the full zone), with no
  maximum.
  * zbe builds 5.26 GW of new capacity in 2040, for 7.33 GW in total (the
    three-region run builds 8.0 GW). That is 1.5–2.2 GW more than the two
    designated zones can hold (2.26 + 3.5 GW). The excess has no designated area
    in Belgian waters. The model connects it like a coastal farm, at the generic
    connection cost.
  * `offwind-float` also has 8 GW of Belgian potential. It is never built
    (fixed-bottom water, 20–40 m), so it does no harm.
* **What was missing:** the island itself, its export limit (2.1 GW over AC
  until the third lot is connected) and its possible role as a hybrid
  interconnector node.

### 14.2 What the public sources say

Details and links: `data/walloon/grid_be/SOURCES.md`, "Grid projects and the
offshore hub". Several elia.be pages refuse scripted requests, so these facts
come from search results and the press.
* **Princess Elisabeth Island.**
  * The zone holds 3.5 GW in three lots: 700 + 1 400 + 1 400 MW.
  * The HVAC part connects the first two lots (about 2.1 GW). It uses six
    220 kV export cables (2 × 165 km) that land at Blankenberge/Zeebrugge and
    run to Gezelle, which is in the coast zone. Cable laying starts in January
    2027, and the electrical installation on the island runs 2029–2031.
  * The government dropped the HVDC part in June 2025. The third lot waits for
    a cheaper replacement concept (Elia with CREG), which includes a second
    BE–UK link, possibly a point-to-point Nautilus. No date has been announced.
  * The first 700 MW tender was scrapped in July 2025. Its new framework was
    approved in July 2026.
* **Boucle du Hainaut.**
  * 380 kV, 6 GW, about 85 km between Avelgem and Courcelles.
  * Elia targets 2032–2033 (May 2026). Its first target was 2029–2030.
  * The Walloon government provisionally adopted the corridor (plan de secteur
    revision) on 12 Oct 2026. A public inquiry follows in early 2027, final
    adoption at the end of 2027, then the building permit.
* **Ventilus.**
  * Works start in September 2026 or spring 2027.
  * The permit of the underground Zeebrugge–Brugge section is suspended by the
    Raad voor Vergunningsbetwistingen.
  * From 2031 is kept (2040 horizon).
* **Nautilus** is no longer a hybrid project at the island. **TritonLink**
  (BE–DK, hybrid) is aimed at 2036 and is on the EU list of projects of mutual
  interest.

### 14.3 Model changes

* **Offshore hub** (`belgian_zones.DEFAULTS["offshore_hub"]`, on by default):
  * Bus `BEVLG PEI` (220 kV, 51.51 N, 2.49 E, location `BEVLG`), present in
    every horizon so carried vintages always find it.
  * Radial link `BEVLG PEI export` to the coast zone's EHV bus, both
    directions. It is rated 0 before 2030, **2 100 MW from 2030** (HVAC part),
    and **3 500 MW from 2035** (third lot; this year is an assumption).
  * Like the hub links, the export link is re-added in each horizon
    (lifetime inf) and is not in the objective.
* **Placement of offshore vintages:**
  * New `offwind-ac` vintages go to the island up to min(3 500 MW, the export
    rating of the horizon) in total, under the prefix `BEVLG PEI 0`. The coast
    vintage keeps the rest of the regional `p_nom_max`.
  * The solve's land-use constraint subtracts existing vintages per name
    prefix, so the two totals are set so that the coast and island headrooms
    sum to the regional one.
  * Existing vintages (Belgian Offshore Zone) and `offwind-float` stay on the
    coast.
* **Not at the island:**
  * Nautilus: BE–GB growth stays on Nemo's landing.
  * TritonLink: no BE–DK link in the network.
* **Boucle du Hainaut from 2033** (was 2035), in the builder's `CANDIDATES` and
  in the three `zone_lines.csv`. It still first counts in the 2040 horizon.
* **Tests:** `test_boucle_candidate_from_2033`;
  `test_offshore_hub_export_stages` (z11 and zbe: 0 / 2 100 / 3 500 MW in
  2025 / 2030 / 2040, landing on the coast zone);
  `test_offshore_hub_takes_new_vintages_up_to_its_rating` (including a
  2.1 GW island vintage carried from 2030 to 2040);
  `test_offshore_hub_can_be_disabled`. 25 tests pass.

**Effect on the zbe results.** None expected, so the chain was not re-run.
* In 2030 the envelope pins Belgian offshore at the standing 2 262 MW, so
  nothing new is built and the island is idle.
* From 2040 the export rating equals the zone's 3.5 GW, so the link cannot bind.
  The coast keeps the rest of the 8 GW headroom, as before.
* The 2.1 GW stage would bind only in a horizon between 2030 and 2034 that
  builds more than 2.1 GW of new offshore. That would need a 5-year chain
  (2035) or a 2030 envelope that is not pinned.
* `belgian_zones.py` is an input of every chain step, so the next zbe or z11
  run re-plans the whole chain.

### 14.4 Open

* **Ceiling beyond the Princess Elisabeth Zone (settled).** The 8 GW is the 2040 target of
  the Esbjerg and Ostend declarations, not a sea potential. Belgian waters hold
  5.8 GW until the eastern zone is repowered (+0.5 to +1.1 GW, in the 2040s).
  The rest of the 8 GW would be capacity abroad.
  * Applied on 17 Dec (upper estimate, `docs/renewable-potentials.md` §2.1):
    a per-horizon ceiling of 4 362 / 5 800 / 6 000 / 6 267 MW in
    2035 / 2040 / 2045 / 2050. The 2050 value is the PEZ plus the repowered
    eastern zone at 2 767 MW, the maximum of the FPS Economy repowering study.
  * With the current ceiling, the 2040 zbe run puts 1.5 GW beyond the designated
    zones on the coast bus (the three-region run 2.2 GW).
* **Island as an interconnector node:** attach Nautilus or TritonLink once the
  replacement concept is decided.

## 15. Belgium-wide run with a 2035 horizon (`scen_central_zbe_h35`, 17 Dec 2026)

Run log: `docs/logs/2026-12-17_scen_central_zbe_h35_2010_1h.md`.

**Grid.** 2025, 2030, 2035, 2040, 2050: 2035 is added and 2045 left out.
PyPSA-Eur's myopic chain takes any increasing list; each horizon's brownfield
is the previous one.
* Weights (gap to the next horizon; the last repeats the previous gap):
  5, 5, 5, 10, 10. That spans 35 years, the same as the 10-year grid, so
  cumulative totals remain comparable with the other runs
  (`docs/five_year_periods.md` §5).
* No 6-horizon chain has been solved on this model yet. This is the first solve
  of a 2035 horizon.

**Config.** `CONFIGFILE="config/config.walloon.yaml config/config.walloon_5y.yaml
config/config.walloon_zbe_h35.yaml"`.
* The 5-year overlay brings every 2035-keyed setting: `co2_budget` 0.35,
  `budget_national`, transport shares, nuclear extendability,
  `transmission_limit_myopic`.
* The new overlay sets the five horizons, run name `scen_central_zbe_h35` and
  prefix `walloon`, and carries the `budget_national` block that
  `build_common_parameters.py --config … --check` validates.
* **Stale value found and fixed:** the 5-year overlay had BEWAL 2040 = 0.25,
  but the master table says 0.15 (as in the 10-year config). `--write` re-synced
  both overlays, and both grids now pass `--check`.
* Scenario block `scen_central_zbe_h35` = `scen_central_zbe` plus the 2035
  import cap: **4.54 TWh**, TIMES `Transfo_Imp` of the same export
  (`extract_times_softlink_values.py --horizons`, which reproduces 2.94 / 6.47 /
  10.0 for the other years). Without it the 2035 cap would be inactive.
* TIMES side files (rooftop floor, industrial capture) and `ntc_2035.csv`
  already carry 2035.

**Inputs that differ from the zbe chain of §13.7.**
* **Belgian offshore potential** per horizon (`renewable-potentials.md` §2.1):
  4 362 / 5 800 / 6 000 / 6 267 MW in 2035 / 2040 / 2045 / 2050, instead of
  8 000. Each year's row has its own reference in
  `config/input_parameters_for_models.csv`, materialised into all potentials
  files.
* **Offshore hub** (§14): export 3 500 MW from 2035. The 2035 vintage can put
  at most min(3 500, 4 362 − existing ≈ 2 090) MW on the island.
* **Boucle du Hainaut from 2033**, so it is in from the 2035 horizon. Ventilus
  (2031) is also in from 2035. The committed-grid cost factor stops after 2030.

**Launch.**
* The code and inputs were synced to `/scratch/ulg/thermlab/squoilin/pypsa-wal-zones`
  by content only, so the other runs' mtimes are untouched.
* The prepare dry run planned 123 jobs: a fresh tree for the run, using the
  shared weather resources.
* Prepare job 164783 (32 cores, 60.8 GB, 90 min) started at 07:55.
* The chain is then launched by a gated script: it stops unless the dry run
  lists 4 `add_brownfield` and 5 solves.
* Chain settings: `cluster/config_cluster_nic6.yaml`, `SOLVE_RUNTIME=240`,
  plain solver settings.

## 16. Reports of the zonal runs: landing and pypsa2html (17 Dec 2026)

Done while the 2035 chain (§15) solved, on the Ventilus zbe tree (§13.7), which
has the same grid as the 2035 run without its 2035 horizon.

### 16.1 The landing of a zonal tree

`nic5.sh postprocess` failed in `make_summary` on the first zonal tree:
`share_across_endpoints` reads `static["carrier"]` of every component with a capex, and the
EHV/HV `Transformer`s have none (KeyError). `make_summary.assign_carriers` now books them as
`AC`, with the lines. After the fix the whole landing runs: guard ok, 7 of 7 steps, the 19 CSVs
including the network-cost and bill files.

* Transformer capex in `nodal_costs.csv`: BEVLG 14 to 25 M€/a, BEWAL 8 to 14 M€/a
  (2025 to 2050).
* **Reporting artefact, not fixed.** In 2025 and 2030 the internal zone lines carry the
  10x `committed_cost_factor`, which is a deterrent against building on the committed grid.
  `make_summary` books it as real annuities: BEVLG line capex reads 345 / 439 M€ in 2025 / 2030
  against 120 M€ in 2040. A cost chart of a zonal run shows that jump. To fix it, either report
  the line capex at the base cost or move the deterrent out of `capital_cost`.

The landing was tested in a clone, `/scratch/ulg/thermlab/squoilin/pypsa-wal-zones-land`, because
the 2035 orchestrator occupies `pypsa-wal-zones`. Driver: `pypsa-wal-data/tmp/zones_test/p2h/`
(`zones_land_job.sh`, `p2h_job.sh`, test config `config/pypsa2html.yaml`).

### 16.2 What the congestion probe showed (`congestion_probe.py`, zbe 2040 / 2050)

* **The 150/70 kV corridors bind, not the 380 kV ones.** In 2040 the HV corridors HVV–BWA,
  DEN–HVV and GNT–KUS are at their usable capacity 2 200 / 2 000 / 1 800 h a year. The most
  loaded 380 kV corridor (GNT–KUS, expanded by 3.1 GW) reaches its limit 131 h.
* **Interconnectors**: ALEGrO (DE→LGE) is at its limit about 6 100 h and Nemo (GB→KUS) about
  5 600 h. On the FR border, ASU–FR runs at 90 % or more of its capacity for 7 200 h.
* **Prices**: the time-averaged spread between Belgian buses is 55 €/MWh (max − min, 2040).
  In 2050 the 150 kV buses of several Walloon zones sit well above their 380 kV buses
  (Charleroi 163 vs 124, Brabant wallon HV 211), i.e. the EHV/HV transformers bind.
* Line rents, BE-touching lines, 2040: 805 M€/a, of which 12 lines negative (loop flows).

### 16.3 pypsa2html

On the `grid-maps` branch of `../pypsa2html` (commit `a2f6b86`, not merged, not pushed); design
note D26:

* Four new sections at the top of the Maps page:
  * a congestion map: width = usable capacity, colour = share of hours at the limit, arrow =
    net flow, transformers as rings, the 380 / 150 kV corridors side by side, border lines as
    stubs labelled with the neighbour;
  * a nodal-price map: concentric discs per voltage level;
  * the branches most often at their limit;
  * their loading-duration curves.
* Configured in `config/pypsa2html.yaml` `maps:`: the map zooms on Belgium, draws the zone
  outlines of the zbe / z11 runs and hides the `zone hub` links.
* Three bugs fixed:
  * The static PNG maps were empty in every recent report (the regions file is a shared
    resource one level up).
  * The AC dispatch and balance crashed on transformers.
  * **The AC dispatch of every published report stacked the exchange twice**:
    "transmission lines" and `Imports_Exports` are identical series. Brussels' import through
    its AC link is now counted as an import.
* The full zbe report builds without errors: about 1.5 min and 6.5 GB on a NIC6 node. The Maps
  page is 1 MB.

## 17. Why the 2030 objective is high, and neighbouring nuclear as life extension (17 Dec 2026)

**Question.** The 2035 objective (249.2 bn EUR/a) is far below 2030's (374.8 bn). Why?

**Answer: accounting.** A myopic horizon's objective holds only the new build of that horizon plus the
running costs of the year; earlier vintages are fixed. Split (`objective_split.py`, bn EUR/a):

| Horizon | New capex | Running costs | Objective | All-asset capex + running costs |
|---|---|---|---|---|
| 2025 | 38.7 | 294.0 | 332.7 | 547 |
| 2030 | 150.5 | 224.3 | 374.8 | 548 |
| 2035 | 56.5 | 192.8 | 249.2 | 508 |
| 2040 (10-year chain) | 106.6 | 157.0 | 263.6 | 479 |

The pattern is in every chain, the three-region central included (374 → 262 bn from 2030 to 2040). It
is not caused by the zones or by the 2035 horizon.

* The 2030 new capex holds 45.1 bn of French nuclear: 49.8 GW_e rebuilt at EPR cost because the plant
  data retires the French fleet at 38-41 years while the national-plan floor keeps 62.9 GW.
* It also holds 27 bn of offshore, 16 bn of onshore wind and 15 bn of solar.
* The all-asset column is the comparable yearly cost.

**Fix (user, 17 Dec: "something realistic there").** Neighbouring fleets are now kept by life-extension
tranches at the `nuclear retrofit` cost (`electricity.nuclear_lto`), and French new build opens in 2040
only. Details and sources: `docs/nuclear-alignment-20260816.md` §8.

* The capacities do not change; the corridors already followed the plans.
* What changes: about 50 GW_e of French reactors are no longer new builds in 2030.
* Expected effects:
  * the 2030 objective drops by about 27 bn;
  * from 2040, France's fleet can shrink to its 2045/2050 plan (the old ratchet held it at about 59.8 GW);
  * Sizewell B (2040) and Borssele (2035) are extended rather than rebuilt.
* **Not in any solved run yet**: the 2035 chain running now (§15) has the old representation. The
  run log `2026-12-17_scen_central_zbe_h35_2010_1h.md` §10 lists this and the other corrections, to
  be reviewed together before the next run.
* Open: the NL 2040 corridor (2.1 GW of new units) is optimistic against the latest timelines.
