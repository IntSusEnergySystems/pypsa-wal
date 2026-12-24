# A finer Belgian transmission grid in PyPSA-Wal — plan

*25 Nov 2026. Replaces the plan in §8 of
[`network-representation-analysis.md`](network-representation-analysis.md) (the
diagnosis in §1–§7 of that note still holds). Distribution-grid bottlenecks are **out
of scope** here: §9 of that note and §12 of
[`network-costs-review-20260928.md`](network-costs-review-20260928.md) cover them.*

**Goal.** Represent the Belgian and especially the Walloon transmission grid well enough
to (1) find where it congests, (2) cost the reinforcements each scenario needs and (3)
check that they can be delivered, HV transformers included, without losing the
sector-coupled TIMES soft-link or making a scenario batch too slow to run on NIC6.

## Status, 17 Dec 2026

*Where the plan stands. Measurements and results are in the run log
[`logs/2026-12-14_belgian_zones_prototype.md`](logs/2026-12-14_belgian_zones_prototype.md)
(§1–§10: 5-zone run; §12: 11-zone run; §13: Belgium-wide run). Committed on branch
`belgian-zones` (not pushed).*

The work did not follow the order of §10. An L2 prototype (P3) came first, built on
public data only (part of P1). L0 (P0) and L1 (P2) have not started.

### Done

**Data (part of P1).**
* Belgian zone dataset built by `scripts/walloon_scripts/build_belgian_zones_data.py`
  into `data/walloon/grid_be/{z5,z11,zbe}/`: zones, inter-zone corridors, EHV/HV
  transformers, hub keys, plant sites, 150/70 kV corridors, shapes. Sources: JAO grid
  model (≥ 220 kV lines and ratings), Elia 2018 static grid data (transformer MVA per
  substation), Elia hosting-capacity map, Elia open data (PV and wind fleets), JRC EIGL
  demand rasters (keys), OSM 150/70 kV lines (extracted on NIC6), powerplantmatching.
  The builder checks that every zone is connected.
* Zone wind and PV weather: rule `build_belgian_zone_profiles` (atlite on the zone
  shapes with the `adm` eligibility).
* Not obtained, needs a person: JRC storage inventory, Elia's voltage note and 2023
  grid map, Purchala et al. 2005, Walloon and Brussels PV per commune, Elia `ods090`.
  What to do for each: `data/walloon/grid_be/SOURCES.md`.

**L2 hub-and-spoke model (P3).** `scripts/walloon_scripts/belgian_zones.py`, config
block `walloon_zones` (off by default), hooks in `prepare_sector_network`,
`add_existing_baseyear`, `add_brownfield` and `solve_network`; 21 tests in
`test/test_belgian_zones.py` (on z11 and zbe); report script `zones_report.py`.
Against §4.4:

| §4.4 item | State |
|---|---|
| Zones | `zbe` (current): 26. **11 Walloon** on the 150 kV feeding areas (Hainaut West, Mons–Soignies, Charleroi–Thuin, Brabant wallon, Namur, Dinant, Huy–Waremme, Liège, Verviers, North Ardenne, South Ardenne; the first three are HV-only), **14 Flemish** on the same principle (Antwerpen, Mechelen, Kempen, Limburg North and South, Leuven, Halle-Vilvoorde, Dendermonde–Aalst, Waasland, Gent–Eeklo, Kortrijk–Oudenaarde, Roeselare–Tielt, Coast, Westhoek; Leuven and the Westhoek HV-only), **Brussels as one node** attached to Halle-Vilvoorde. `z11` keeps Flanders by province. They replace the illustrative 6-zone table of §4.4. They are NUTS3 groups, not the constrained clustering of the L1 graph. |
| Step 1, zone buses | done: zone buses carry `location` = region, so everything that groups by region is unchanged |
| Step 2, sited assets | done for VRE (incl. brownfield, split with signed headroom), thermal and nuclear existing at the base year (by plant site), interconnectors (ALEGrO → Liège, Nemo → the coast zone). Offshore wind: the existing zone on the coast zone; new fixed-bottom capacity on an offshore bus for the **Princess Elisabeth Island**, with a radial export link to the coast rated 2.1 GW from 2030 (HVAC part) and 3.5 GW from 2035 (third lot, assumed date); the rest of the 8 GW ceiling on the coast (log §14). **Not done**: utility batteries and electrolysers stay on the hub; Nautilus and TritonLink are not attached to the island |
| Step 3, fixed loads by key | **not done**: industry is spread with the hub key. The JRC industry layer is not credible below province level |
| Step 4, hub with share constraint | done: one hub per region, one key (households, services, agriculture) |
| Step 5, inter-zone lines | done: aggregated JAO corridors, plus 20 fixed OSM 150/70 kV corridors (ratings assumed). **Not done**: derating to L1 transfer capacities (no L1) |
| Transformers (§6.2) | done: one PyPSA `Transformer` per zone with both levels, extendable (20 k€/MVA), carried forward between horizons. The national supply cap is coded (`transformers.supply_cap_mva_per_year`) but has not been run |
| Committed regime (§3) | internal corridors cost 10× until 2030 (a penalty, not a ban). Projects as 6 GW usable floors: the Boucle du Hainaut from 2033 (Elia: 2032–2033), and in zbe Ventilus from 2031 (a new Coast–Roeselare corridor, plus a floor on the existing Roeselare–Kortrijk one). Both act from the 2040 horizon |

**Runs** (NIC6, 1 h, 2025–2050, each against `scen_central` solved with the same code):
* `scen_central_zones` (5 Walloon zones, radial HV): full chain. LP +10 %, same chain
  time (3.5 vs 3.7 h of barrier) and memory (53 vs 54 GiB). Objective +0.02 / +0.14 /
  +0.57 / −0.03 % per horizon. In 2030 the two Flanders → Wallonia corridors bind for
  more than 1 000 h, 2.4 TWh of gas generation moves into Wallonia, and Luxembourg wind
  and PV lose 13–14 % to curtailment. Walloon EHV/HV transformation grows from 6 to
  about 14.5 GVA by 2050.
* `scen_central_zones_hv` (5 zones plus the HV mesh, transformers as links): stopped
  after 2025, because the links acted as controllable bypasses. This led to the PyPSA
  `Transformer`s.
* `scen_central_z11` (11 zones), **the current reference zonal run**: full chain
  with a lossless zone grid (log §12.4–12.5).
  * Compute: 2.6 h of barrier for 4 horizons (three-region: 3.7 h), peak
    53.1 GiB, plain solver settings.
  * Objective: +0.021 / +0.141 / +0.580 / +0.048 % per horizon.
  * 2030: Limburg → Huy/Liège bind about 930 h, the Aubange ties for most of
    the year; Walloon CCGT +2.4 TWh; Ardenne curtailment 11–14 %.
  * 2040–2050: 2.7 then 7.6 GW of internal corridors, 4.9 GW on the ties in
    2050. Walloon EHV/HV transformation 6.0 → 12.6 GVA (×2.1). Walloon onwind
    −2.8 TWh in 2050, Ardenne curtailment 23–25 %.
  * Its first chain had a loss-dumping artefact. Negative nodal prices at
    Aubange (from loop flows) made the LP burn energy in the loss variables of
    zone corridors and transformers, and build capacity to burn more: 0.69 TWh
    and a never-loaded 3.1 GVA transformer in 2050. Fixed by
    `walloon_zones.internal_losses: false` (r = 0 inside the zone grid; border
    ties keep their losses). That chain is kept as `scen_central_z11_lossy`.
* `scen_central_zbe` (Belgium-wide, 11 + 14 zones), **the Belgium-wide reference
  zonal run**, with Ventilus (log §13.7):
  * Ventilus only acts from 2040, so the second chain reused the first one's 2025
    and 2030 results and solved 2040 and 2050 (2 h 07 from the prepare, 53.5 GiB).
  * Objective: +0.012 / +0.146 / +0.626 / +0.302 % per horizon.
  * Offshore wind, 2040: 7.33 GW and 29.6 TWh (three-region 8.0 GW, 32.4 TWh;
    without Ventilus 6.27 GW, 25.3 TWh). The rest of the gap is capacity the
    model does not build: offshore earns 73.6 €/MWh at the coast against a mean
    price of 95.4 €/MWh there. 2050: 8.0 GW, −0.6 TWh.
  * Ventilus carries 9–10 TWh a year at 18–19 % mean loading, never at its
    limit. Gent–Coast is built +3.1 GW in 2040 (+4.8 without Ventilus).
  * The objective falls by 36 / 138 M€ in 2040 / 2050. Ventilus costs at most
    15–17 M€/a at the model's line cost, which is not in the objective (preset
    capacity).
  * Fixed 150/70 kV corridors saturate in 2050: Dendermonde–Halle-Vilvoorde
    5 100 h, Halle-Vilvoorde–Brabant wallon 4 111 h, Huy–Waremme–Namur 3 078 h.
* `scen_central_zbe_noventilus`, the first zbe chain **without Ventilus** (log
  §13.5):
  * Compute: LP +30 to +35 % rows on the three-region one (+11 % on z11); 3.5 h
    of barrier (three-region 3.7 h), peak 53.5 GiB. It fits the production
    overlay.
  * Objective: +0.012 / +0.146 / +0.640 / +0.351 % per horizon.
  * Flemish congestion appears from 2030, e.g. the Dendermonde–Halle-Vilvoorde
    150/70 kV corridor at its limit 1 708 h.
  * Without Ventilus the coast cannot evacuate offshore wind in 2040: −7.1 TWh,
    even after +4.8 GW on Gent–Coast. Hence the second chain.
  * Flemish EHV/HV transformation reaches 20.1 GVA in 2050 (z11 17.8).
  * The Brussels PV cap works: no Brussels ground PV.

**P3 gate.** "LP within +25 %": met (11 zones: +20 to +22 % rows; the chain
solves faster than the three-region one). "Regional results within tolerance where
no grid constraint binds": the objective is within +0.6 % in every horizon. The
differences sit where the zone grid binds: gas generation moves into Wallonia in
2030 (+2.4 TWh), and Walloon wind is curtailed in 2050 (−2.8 TWh). There is one
artefact of the input data: Brussels PV, pending item 4. The gate is met for a
prototype.

### Ongoing

* `scen_central_zbe_h35`: the Belgium-wide zoning on 2025, 2030, 2035, 2040,
  2050, with the offshore potential per horizon (log §15). Prepare job on NIC6
  on 17 Dec, then the five solves.

### Pending

Roughly in order of value:

1. **Border split.** NTC ceilings are spread over the ties by rating, which saturates
   the small Aubange ties (South Ardenne–FR 3 161 h, –LU 5 854 h in 2025). The loop
   flow through Aubange also gives South Ardenne negative prices in 1 288 h of 2050
   (down to −84 €/MWh), and drives the Ardenne curtailment. Options:
   cap each border as a group (one constraint on the sum), or model the Aubange PSTs.
2. **Batteries and electrolysers per zone** (§4.4 step 2).
3. **Industrial load per site** (§4.4 step 3): a site-based key (ETS / E-PRTR sites,
   or ICEDD and Fluvius commune data) instead of the hub key.
4. **L0 (P0), not started.** The regional totals that the zones split still inherit
   the Voronoi mismatch (western Hainaut counted in `BEVLG`).
   * The `BEBRU` region is also larger than Brussels: it holds 7.07 GW of
     ground-PV potential.
   * The 11-zone run builds all of it by 2050 (0 in the three-region run): zone
     weather and zone prices make Brussels PV as valuable as Antwerpen's.
   * Done as a stopgap (15 Dec): `BEBRU,solar,p_nom_max,0` from 2030 in
     `custom_potentials.csv`. L0 should replace it.
5. **L1 grid check (P2), not started.** It should supply the zone-to-zone transfer
   capacities, the zone cost adders (P4) and the constrained clustering of the zones.
6. **Data.**
   * The Elia, ICEDD and DSO requests (§11) have not been sent, and the `ods091`
     collector has not started.
   * Still missing: post-2018 EHV/HV transformers, real 150/70 kV ratings, and the
     hand downloads in `SOURCES.md`.
   * The 150/70 kV ratings matter more in zbe: several fixed corridors are at
     their assumed limit for 3 000–5 100 h in 2050.
   * Validation not done: the P1 gate (border flows within ±15 %, `ods124` line
     ranking) and the hosting-capacity check of zone results (§5.4).
7. **Post-processing of zonal trees.** pypsa2html, `review_run.py`,
   `network_cost_report.py` and the ClimAct extraction have not been run on them.
   Check before any publication.
8. **P4 variants**: transformer supply cap and slip.
9. **Hub key per flow direction.** Zonal nodal prices are often negative: in
   2050 of zbe, Dendermonde 1 767 h, Waasland 1 470 h, Antwerpen 1 315 h, and a
   few HV buses down to −1 516 €/MWh. Ventilus did not change this. The single-key hub forces each zone to
   absorb its load share of any hub surplus (plan §4.4, "one key per hub").
   * Needed: a formulation with an export key (rooftop PV) that still prevents
     the hub from bypassing the grid.
   * Side effect to remove: the border ties, which keep their losses, dump
     energy at negative-price nodes (Antwerpen–NL 0.38 TWh in 2050, capped by
     the tie's full-load loss). Alternative: lossless ties.
   * Industry key (item 3) is more pressing in Flanders: Antwerpen holds 28.5 %
     of Flemish industrial electricity but gets 17.2 % of the hub.
10. **Check the 5-zone run for the same loss dumping** (its Luxembourg zone), or
    retire it in favour of the 11-zone run.
11. **Offshore** (log §14.4).
    * Done 17 Dec: the 8 GW Belgian ceiling was the 2040 political target
      (Esbjerg, Ostend), not a sea potential. It is now the upper estimate of
      Belgian waters per horizon: 4 362 / 5 800 / 6 000 / 6 267 MW in
      2035 / 2040 / 2045 / 2050 (`renewable-potentials.md` §2.1). This
      applies to every scenario; no run has used it yet.
    * Attach Nautilus or TritonLink to the island once the replacement of its
      HVDC part is decided.
    * The island and the new Boucle date do not change the current results, so
      they were not re-run. The next zonal run re-plans the whole chain, because
      `belgian_zones.py` changed.
12. **Push / merge** branch `belgian-zones` (when asked).

### Decisions of §12, where they stand

1. *Scope*: an L2 prototype was built first. Still open: L1 next (the go/no-go) or
   more L2 (items 1–3, 9).
2. *All of Belgium at zone level*: yes. Flanders at the Walloon granularity
   (zbe, 14 zones); Brussels one node.
3. to 5. Open.

---

## 0. Summary

* **Two time regimes.** Up to 2030 (and largely to 2035) the grid is what Elia has
  already committed. The question is **what does not fit** in it: curtailment,
  redispatch, connections that wait. From 2040 on the grid is a decision variable. The
  questions become **what to build, at what cost, and whether it can be delivered**.
  The model treats the two regimes differently (§3).
* **Three layers on one Belgian grid dataset** (§4):
  * **L0 — fix the current three-region model.** The regions follow administrative
    borders, not Voronoi cells. No new resolution.
  * **L1 — "grid check".** A nodal, electricity-only model of the Belgian
    380/220/150 kV grid with its transformers. It is fed with the hourly results of
    every solved scenario and horizon. It finds bottlenecks, redispatch, reinforcement
    needs and transformer counts. It runs locally in minutes and needs no change to
    the main model.
  * **L2 — zonal Belgium in the optimisation.** About 12 Belgian zones (≈ 6 in
    Wallonia), each with an EHV and an HV bus and an extendable transformation between
    them. Only the electricity layer is split; the sector stack stays on the three
    regions ("hub-and-spoke", §4.4). That keeps the TIMES soft-link and about 100
    name-based references intact, and adds an estimated 10–20 % to the LP.
  * **Feedback.** L1 calibrates the inter-zone capacities and the zone-specific
    connection costs of L2. L2 hands back the zonal dispatch that L1 checks.
* **HV transformers** enter in two places (§6). In L2, the EHV/HV transformation of
  each zone is an extendable PyPSA `Transformer` (€/MVA), and a national cap on new MVA
  per period mimics the supply chain. In post-processing, unit counts (EHV/HV and the
  Elia HV/MV units feeding the DSOs) are compared with what Elia can install per year.
* **Nodal load** (§5.2). Elia does publish a measured nodal quantity: the **net infeed
  at each of its 360 injection stations into the DSO grids** (139 in Wallonia, open
  dataset `ods091`, every 5 minutes). Its per-minute monthly archive (`ods090`) is
  currently unreachable (403; Elia's dataset page acknowledges the broken links). So:
  * start collecting `ods091` ourselves now;
  * ask Elia for the archive;
  * keep Hernandez's (2024) public proxy as the fallback and for the HV-connected
    industry, which the DSO infeed does not see. Her proxy is one national load shape,
    shared by each node's installed "load-feeder" transformer MVA.
  Commune-level consumption by sector (DSOs, ICEDD) gives the sector split.
* **Elia's hosting-capacity map** (§5.4) gives per-substation headroom, now for 2029
  and 2033. In Wallonia every saturated node is at ≤ 70 kV; no node at ≥ 150 kV is at
  zero. The map cannot be summed over substations, so it is not a zone capacity. It
  serves to validate L1, to flag saturated substations in the 2030 keys, and to site
  new loads. The additive zone caps for 2030 come from L1.
* **Compute** (§8). L1 runs locally. L2 hub-and-spoke stays inside today's NIC6
  envelope (75–90 GB, 0.5–5 h per horizon). A full sector stack per zone (L2a) would
  double to quadruple the LP. That still fits NIC6's 365 GB per job, but a 14-scenario
  batch would take days, so it is not the default.
* **Effort** (§10): about 15–20 person-days to the first useful result (L0 + L1 on
  2030), about 35–55 for the whole plan. There is a go/no-go after L1. Two things should
  start on day 1 because they take calendar time, not effort: the `ods091` collector
  and the data requests to Elia, ICEDD and the DSOs.

---

## 1. Questions the finer grid must answer

| # | Question | Horizon | Layer | Main output |
|---|---|---|---|---|
| Q1 | Does the **committed** 2030 grid host each scenario's PV, wind, batteries, heat pumps, EVs and new large loads (data centres, electrolysers, e-boilers)? Where not, how many MWh are curtailed or redispatched, and how many MW of connections wait? | 2025, 2030 | L1 (+ L2 caps) | element loading, hours at limit, redispatch MWh and €, unhostable MW per zone |
| Q2 | How many transformers and km does the committed pipeline need against what Elia can deliver, and what happens if it slips? | 2030–2035 | L1 + post-processing | units per type and year against the delivery cap; slip sensitivity |
| Q3 | What reinforcement does each scenario need, where, and at what cost? | 2040–2050 | L2 (+ L1 check) | km and MVA per zone and corridor, M€/a, tariff-view €/MWh |
| Q4 | How much do grid costs move wind, PV, batteries, electrolysers and data centres between zones, and what does that do to the Walloon results (import cap, VRE volumes, prices)? | 2040–2050 | L2 | siting per zone, against the three-region run |
| Q5 | Does the finer grid change any headline result of the three-region model? | all | L1 → go/no-go | delta table on the headline indicators |
| Q6 | If transformer supply is capped, what is the cheapest adaptation: flexible connections, storage, curtailment or slower electrification? | 2030–2040 | L2 with supply cap | cost of the cap, mix shift |

Q5 matters most for the project. The three-region model already answers the energy
questions. The finer grid is worth its cost only if it moves the results or answers
Q1–Q3, which the current model cannot.

---

## 2. Starting point

Measured on the current code and `resources/networks/*.nc` (25 Nov 2026):

| Item | Today |
|---|---|
| Base network | OSM prebuilt 0.7, **≥ 220 kV only**. Belgian buses: 41 at 380, 25 at 220, 5 at 400, 2 at 225 kV; **no 150 or 70 kV** |
| After `simplify_network` | 43 Belgian substations, all mapped to a 380 kV equivalent (22 → BEWAL, 19 → BEVLG, 2 → BEBRU); 55 internal lines (Σ s_nom 120.7 GW); **0 transformers** (12 in `base.nc`) |
| After clustering (`adm`) | 3 Belgian nodes and 5 neighbour nodes. Inter-region lines BEBRU–BEVLG 3.4 GW, BEBRU–BEWAL 3.4 GW, BEVLG–BEWAL 5.1 GW (`s_nom`); ALEGrO and Nemo as DC links |
| Region geometry | Voronoi around substations, so `BEWAL` covers **89.6 %** of Wallonia (2 191 km² of western Hainaut sit in `BEVLG`) |
| Corridor limits | NTC ceilings per border and per Belgian region pair (`data/walloon/ntc_<y>.csv`); Boucle du Hainaut floor of 9.6 GW usable from 2035 (`ntc_floors.csv`) |
| Belgian projects in `transmission_projects` | one, `TYNDP2020_77`, internal to Flanders, so invisible at three nodes. Boucle du Hainaut, Ventilus and Nautilus exist only as NTC ceilings or floors |
| Costs | AC lines 450 / 408 / 372 €/MW/km (2030 / 2040 / 2050) × length × 1.25; no substation or transformer cost item; 3.5 % real for regulated grid assets |
| Elia data in the workflow | none for topology. Elia sources set the NTC ceilings, the EV profiles and the solar caps |
| Public Elia data not yet used | JAO Core static grid model (≥ 220 kV, R/X/B, ratings); Elia static grid data 2018 (transformer MVA, incl. 380/150 and 220/70 kV); `ods091` DSO infeed per station; `ods124` 15-min flows on 380 kV lines; `ods121` 380 kV sites; `ods183` congestion-risk zones; hosting-capacity map. Details in §5 |

The `elif mode == "custom_busmap" or …` bug listed in §8 of the analysis note is
already fixed (`scripts/cluster_network.py:670`).

---

## 3. Two time regimes: committed grid vs open grid

The model runs myopically through 2025 → 2030 → 2040 → 2050, with 2035 and 2045 added
by the overlay in `config.walloon_5y.yaml`. Each horizon falls in one of two regimes.

| | **Committed grid** (2025, 2030; 2035 partly) | **Open grid** (2040, 2050; 2045) |
|---|---|---|
| What is known | Elia's project list with dates (§5.5):<br/>• FDP 2024–2034 and its April 2025 follow-up report<br/>• the draft **FDP 2028–2038** (public consultation 13 Oct – 14 Dec 2026, about 24 bn€)<br/>• the Walloon local-transmission plan 2026–2036: CWaPE took note of it on 30 Jul 2026 without approving it; 691 M€ and 122 projects for 2026–30<br/>• the hosting-capacity map (2029, 2033) | TYNDP 2024 (to 2040), the 2035–2040 tail of FDP 2028–2038, Elia's long-term studies, and our own scenarios |
| Internal Belgian lines | **fixed**: built in 2025 + committed projects in service by the horizon. Not extendable | **extendable** above a floor (committed + permitted projects), priced, with a build-rate cap |
| EHV/HV transformers | **fixed**: existing + units already ordered | extendable (€/MVA), national cap on new MVA per period (§6) |
| New connections (VRE, batteries, large loads) | capped per zone by Elia's hosting capacity and connection queue (§5.4) | limited only by the grid the model chooses to build |
| Question the model answers | **what does not fit** (curtailment, redispatch, connections that wait) and what that costs | **what must be built**, what it costs, and whether it can be delivered |
| Main layer | L1, with L2 for the caps | L2, checked by L1 |
| Key sensitivity | **delivery slip**: committed projects delayed (Boucle du Hainaut has already moved from 2029–30 to 2032–33; Elia spent 48 % of its announced Walloon local-transmission budget over 11 years, 78 % in the current plan) | **supply-chain cap**: low / central / high MVA per year (§6) |

**Rules for dates in the myopic chain.**
* A project counts in a horizon only if its commissioning date is **≤ that horizon's
  year** in Elia's latest plan. In the 10-year chain, a 2032 project therefore enters
  in 2040, as the Boucle du Hainaut floor does today.
* "Committed" means under construction, or permitted with a date ≤ 2030. Everything
  else in the FDP is "planned". It is a floor in the central case and an option in a
  "slip" variant.
* The 2030 horizon must not build internal Belgian lines or transformers
  endogenously. At three regions this already holds: the 2030 region-pair NTC rows
  equal the clustered base. With zones it would not, because an intra-region corridor
  has no NTC row and is bounded only by `lines.max_extension` (20 GW). The zone lines
  and transformers must therefore be set non-extendable explicitly in the
  committed-grid horizons.

---

## 4. Architecture

### 4.1 Why not simply more nodes

The obvious route is a finer `custom_busmap_BE` (say 12–25 Belgian nodes) with the full
PyPSA-Eur stack on every node. Two things argue against making that the default:

1. **Compute.** Each node of the current network carries about 29 buses, 105 links, 20
   generators, 17 stores and 24 loads, which is about **3.2 M LP rows per node** at
   1 h. Twelve Belgian nodes instead of three roughly double the LP; 25 nodes multiply
   it by about 3.5 (§8).
2. **Code.** About 100 references in the TIMES soft-link, the regional potentials, the
   heat profiles, the CO₂ budgets and the post-processing find Wallonia by **bus or
   load name** (`BEWAL urban central heat`, `.loc[wallon_node]`, `potential:BEWAL`, …).
   Splitting `BEWAL` breaks some of them (KeyError) and silently empties others: CCL
   pins dropped, NTC rows skipped, potentials not applied. The constraint functions
   (CCL, import cap, national CO₂) group by `location` and would survive a region
   column; the name-based code would not.

The finer grid is needed for the **electricity transmission layer**. Heat, gas, H₂, CO₂,
transport and the TIMES demand can stay regional without losing what the grid study
needs. The design below follows from that.

### 4.2 L0 — fix the three-region model (do first, whatever comes next)

* **Administrative regions.** Build the Belgian onshore regions as Voronoi cells
  **intersected with the administrative regions**, and assign each piece to its
  region's node. This fixes the 2 191 km² of western Hainaut counted in `BEVLG`, and
  with it the Walloon VRE potentials. Also drop the rule that forces every substation
  within 0.1° of Brussels into `BEBRU` (`custom_busmap_for_BE.py:58-64`) and use the
  polygon instead.
* **Plant mapping.** Repair `ppl_by_subregion` (`custom_clustering.py:11-31`: label vs
  position indexing, bare `except`). Use coordinates throughout, not NUTS codes
  (`create_custom_powerplants.py:37-46` defaults to BEWAL).
* **Committed-grid check.** Assert in a test that no internal Belgian corridor can
  grow in 2025 and 2030. Today the region-pair NTC rows equal the clustered base, but
  nothing guards it.
* **Dead code.** Delete the unused copy of `build_custom_BE_busmap` in
  `rules/walloon.smk:5-21`, and update §8 of the analysis note.

Effort 2–4 days. It changes Walloon land potentials, so it needs a central re-run and a
log.

### 4.3 L1 — the grid check (post-processing, electricity only)

**What it is.** A standalone PyPSA network of the Belgian transmission grid:

* 380/220/150 kV substations as buses, lines with ratings and reactances, and
  380/220, 380/150 and 220/150 kV transformers as `Transformer` components;
* the phase-shifting transformers at Van Eyck and Zandvliet (NL border) and at Aubange
  and Monceau (FR/LU border);
* border equivalents (§5.6);
* 70 kV in Wallonia, as a second step. It is where the Walloon connection saturation
  sits (§5.4). Until it is in, each 70 kV pocket is a capacity-limited link to its
  150 kV feeding point.

Size: about 70–80 buses at ≥ 220 kV, plus about 150–250 with 150 kV (to be confirmed
once the data are in). The hosting-capacity map lists 109–137 Belgian rows at 150 kV
and 120–148 at 70 kV.

**What it is fed.** For one solved scenario and horizon, the hourly output of every
regional component is disaggregated to substations with keys:

| Regional quantity | Key to substations |
|---|---|
| conventional plants, nuclear, CCGT/OCGT, large CHP | their own coordinates (powerplantmatching + Elia lists) |
| onshore wind | existing parks (SPW per-commune CSV, OSM turbines), then new capacity by the commune-level potential of `workflow_onwind_wal` |
| ground PV | existing by commune (SPW), new by the `workflow_pv_wal` potential |
| rooftop PV, heat pumps, EVs, residential and tertiary load | load proxy (§5.2), via the HV/MV substation each commune hangs on |
| HV industry (70 % of industry electricity) | industrial sites (ETS / E-PRTR / ICEDD sites) |
| electrolysers, utility batteries, data centres | siting scenario (§5.3) |
| interconnector flows | hourly border flows of the solved run (§5.6) |

**What it solves.**
1. **Dispatch check (8 760 h).** Injections are fixed and only redispatch is optimised
   (up and down on flexible units, curtailment as a last resort), subject to a DC power
   flow and thermal limits (`s_max_pu` 0.7 as the N-1 proxy). With storage fixed from
   the solved run, the hours are independent, so the year splits into 52 weekly LPs
   that run in parallel.
2. **Reinforcement (stressed hours).** On about 300–500 snapshots (k-medoids on
   nodal-injection patterns, plus the extremes), lines and transformers are extendable
   at their unit costs. This gives the cheapest reinforcement that removes the
   overloads.
3. **N-1 validation (optional).** Security-constrained LOPF on the 50 worst hours for
   380/220 kV contingencies, to check that the 0.7 proxy is neither too loose nor too
   tight.

**Outputs.** Loading-duration curves per element, hours at limit, redispatch MWh and €,
grid-induced curtailment, reinforcement in km × MW and MVA per corridor and substation,
transformer units per type, and per-zone headroom for new connections, compared with
the hosting-capacity map. A `grid_check/` folder per run, alongside `csvs/`.

**Why first.**
* It answers Q1, Q2 and Q5 without touching the optimisation.
* It runs on every existing result tree.
* It is robust to data gaps, because a rough nodal model is still informative as a
  check.
* It is where the dataset and the load proxy get validated before they go into the
  optimisation.

### 4.4 L2 — zonal Belgium inside the sector-coupled optimisation ("hub-and-spoke")

**Zones.** About 12 Belgian zones: about 6 in Wallonia, 5 in Flanders and Brussels on
its own. Each zone has two buses, **EHV** (380/220 kV) and **HV** (150/70 kV), linked by
a `Transformer` that holds the zone's EHV/HV transformation capacity. The zones come
from a constrained clustering of the L1 graph:

* zones never cross a regional border;
* each of Elia's congestion-risk pockets (`ods183`) stays inside one zone, so that L2
  can see it. The Walloon pockets are Hainaut West, Hainaut East and Liège; the Flemish
  ones are Langerbrugge East/West, Merksem, Ruien and Stalen, plus Schaerbeek/Brussels
  and the 380 kV backbone. The pockets are not a partition: Namur, Luxembourg and
  Brabant wallon belong to none, so they cannot be the zones themselves;
* they are cut where the inter-zone capacity is smallest.

The zone HV level changes over time. Elia's Walloon voltage strategy moves 70 kV to
150 kV in Hainaut, part of Liège and western Brabant wallon, and to 110 kV in Namur and
Luxembourg (Walloon plan 2026–2036). The zone definitions must therefore not depend on
a 70 kV topology that is being phased out.

An illustrative Walloon split, to be confirmed by that clustering:

| Zone | Contents |
|---|---|
| Hainaut West | Tournai–Mouscron–Ath, the Avelgem side of the Boucle du Hainaut |
| Hainaut Centre | Charleroi, Courcelles, Monceau, the Chooz tie |
| Brabant wallon–Namur | |
| Liège | Gramme, Lixhe/ALEGrO, Rimière, Tihange, heavy industry |
| Luxembourg–Ardennes | Aubange (FR, LU ties), Achêne (Lonny tie), wind-rich and weakly meshed |
| Ostbelgien/Verviers or Entre-Sambre-et-Meuse | whichever the clustering isolates |

**Hub-and-spoke.** `prepare_sector_network` runs **unchanged at three Belgian regions**.
A new step, `split_belgian_zones` (the last step of `prepare_sector_network`, before
`add_brownfield`), then rebuilds the Belgian electricity layer:

1. It adds the zone buses with `location` = their region (`BEWAL`, …) and a new column
   `zone`. Everything that groups by `location` (CCL, import cap, national CO₂,
   pypsa2html, ClimAct extraction) therefore keeps seeing three regions without
   change.
2. It moves every component with a **site** from the regional AC bus to its zone, as
   generators with zone-specific potentials and profiles:
   * VRE (onshore wind, ground PV, run-of-river), including their brownfield
     capacities;
   * thermal and nuclear links (`bus1`);
   * interconnectors (to the border zone). The region-pair lines (BEWAL–BEVLG, …) are
     replaced by the zone lines of step 5;
   * utility batteries and electrolysers (`bus0`; their H₂ bus stays regional). These
     are extendable per zone, so the optimiser chooses where to put them within the
     region.
3. It splits **fixed** electricity loads across zones with fixed keys: HV industry,
   rail, and data centres once they are a separate load, by siting scenario. No
   constraint is needed, because they are parameters.
4. It keeps the regional AC bus as a **hub** for everything endogenous that has no
   site: the distribution link to the LV bus (residential, tertiary, heat pumps, EVs,
   rooftop PV, home batteries), central heat pumps and e-boilers, CHP output, DAC and
   so on. The hub exchanges with each zone's HV bus through a lossless link, and the
   flows are tied to fixed shares:

   `p(hub→z, t) = k(z) · Σ_z′ p(hub→z′, t)` for every hour `t`,

   with `k(z)` from the load proxy. If needed, there is one hub per key family: LV,
   district heat, industry. This is about 12 × 8 760 extra rows per hub. Without the
   share constraint the hub would be a copper plate that bypasses the grid.
5. It adds the inter-zone lines: the L1 lines that cross zone borders, aggregated
   (Σ s_nom, equivalent reactance). They are **derated to the zone-to-zone transfer
   capacity computed in L1**, because the sum of thermal ratings across a meshed
   boundary overstates what it can carry.

**Known approximations.**
* One key per hub mixes load and rooftop-PV export: an hour of LV export is spread
  like load.
* Sector assets that stay on the hub (central heat pumps, CHP) cannot choose their
  zone.
* Both are acceptable for a transmission study. The large, flexible assets
  (electrolysers, batteries) are moved to the zones and do choose. Data centres are
  placed by scenario.

**Myopic carry-forward.** The split runs identically in every horizon, so component
names match. `add_brownfield` must carry the zone lines and transformers forward like
the current branches (`carry_forward_built_grid`). The Boucle du Hainaut floor becomes a
line floor between Hainaut West and Hainaut Centre, not a region-pair NTC.

**L2a — full sector stack per zone (not the default).** A finer `custom_busmap_BE` with
regional totals spread over zones would make heat-pump, CHP and DAC siting endogenous
too. It costs a 2–3.5× larger LP and reworking the ~100 name-based references. Revisit
it only if L2 shows that siting those assets matters.

### 4.5 How the layers feed each other

```mermaid
flowchart LR
    DB[(Belgian grid dataset<br/>topology, ratings, transformers,<br/>projects + dates, keys)]
    L0[L0: 3 regions,<br/>admin borders]
    L2[L2: ~12 zones,<br/>hub-and-spoke]
    L1[L1: nodal grid check<br/>380/220/150 kV]
    PP[Post-processing:<br/>transformer units vs<br/>delivery cap]
    DB --> L1
    DB --> L2
    L0 -- hourly regional dispatch --> L1
    L2 -- hourly zonal dispatch --> L1
    L1 -- zone-to-zone transfer capacity,<br/>zone connection-cost adders --> L2
    L1 --> PP
    L2 --> PP
```

* **L1 → L2.** It gives (a) the inter-zone transfer capacities and (b) a deep-connection
  cost per zone (€/MW of new injection or offtake). The cost adder is taken from the
  reinforcement L1 needs when a zone's injection grows, and it covers the part of the
  grid L2 does not see: 150 kV and 70 kV inside a zone.
* **L2 → L1.** It gives the zonal dispatch. L1 checks it nodally and reports what L2
  misses.
* **Stop rule.** Iterate once, or twice at most. Stop when the reinforcement cost moves
  by less than 10 %.

---

## 5. Data

### 5.1 Topology, ratings and transformers

**No public Elia source gives the 150/70 kV topology with electrical parameters.** The
≥ 220 kV grid is well covered; below that, OSM is the base.

| Source | Content | Use in the plan | Caveats |
|---|---|---|---|
| **JAO Core static grid model**, 9th release (data of Mar 2026, zip with xlsx and handbook, jao.eu/static-grid-model) | Elia: 130 internal lines (79 at 380 kV, 51 at 220 kV) with R/X/B, length and DLR min/max ratings; 16 tie-lines (ALEGrO and Nemo included); 19 transformers (380/220 kV and the PSTs at Van Eyck, Zandvliet, Aubange, Monceau); 26 remedial actions (bus splits at Courcelles, Avelgem, Horta, Doel, Bruegel, Aubange) | **L1 ≥ 220 kV**: lines, ratings, 380/220 kV transformers, PSTs | no 150 kV lines, no 380/150 kV transformers |
| **Elia static grid data**, 31 Dec 2018, the last edition (now only on the Wayback Machine; Elia's page points to JAO instead) | 93 lines at 220/380 kV with U, length, I_nom, R, X, ωC; **67 transformers whose primary is 220/380 kV**, including 380/150, 220/70 and 380/70/36 kV, with MVA and short-circuit impedance | **EHV/HV transformer MVA** per substation (the load-feeder key, §5.2; existing transformation in L2, §6) | 2018 state; later units come from the project lists |
| **OSM**, custom extraction (PyPSA-Eur's OSM network keeps ≥ 220 kV only) | 150 and 70 kV geometry. About 85 % of the official circuit length at 132–219 kV and at 52–131 kV (OpenInfraMap vs Synergrid end-2024); 1 468 km of Belgian lines have no voltage tag; the 220 kV band at 117 % points to wrong tags | **L1 150 kV** geometry and lengths | no ratings (derive from voltage, conductor and circuits); voltage tags and substation attachment to check by hand |
| **Elia grid map** (PDF, 2016–2023 editions) | topology by voltage, including 150 and 70 kV | checking OSM, missing elements | digitising by hand |
| **Hosting-capacity map** (§5.4) | 399 substation × voltage rows with lon/lat, 30–380 kV (149 in Wallonia) | node list and coordinates for 150/70 kV; validation | not a topology |
| **`ods091`** DSO infeed stations | 360 stations (139 Walloon) with EAN, town, DSO and MV voltage | the DSO interface nodes (§5.2) | no coordinates: match by town or name to the hosting-capacity sites |
| **`ods121`** | 38 sites at 380 kV with coordinates | checking the EHV node list | — |

The ≥ 220 kV part is enough for a first L1 (Hernandez had 47 nodes and 93 branches;
JAO now gives 130 lines). 150 kV is what makes L1 useful for Wallonia, since most Walloon
load and almost all wind connect at 150 kV or below. Hernandez left it out because
"there are too many" elements. The middle way is to cluster the 150 kV level onto its
380/220 kV injection points, keeping the 150 kV lines that cross between them.

### 5.2 Load allocation

Elia publishes no *gross* load per substation. It does publish the **net infeed into the
DSO grids per injection station**, which is the quantity the transmission grid sees at
its interface with the DSOs. The plan uses it where it exists and falls back on proxies
elsewhere.

**Step 0 — measured DSO infeed (`ods091` / `ods090`).**
*24 Dec 2026: obtained. Monthly archives from February 2025 are in the Export tab of `ods091`; no collector is needed. Analysis and integration proposal: [`elia-dso-demand-plan.md`](elia-dso-demand-plan.md).*
* `ods091` gives the last value, in MW, for each of 360 injection stations, refreshed
  every 5 minutes: EAN, region, town, station, DSO (ORES, RESA, …), MV voltage. 139
  stations are Walloon. Checked live on 25 Nov 2026.
* `ods090` should list monthly per-minute archive files for the last 13 months. The
  files return **403**, and Elia's dataset page acknowledges the broken links.
* **Action on day 1:** a small collector that stores `ods091` every 15 minutes, for
  example a cron job on pypsa.squoilin.eu. A full year of nodal interface load then
  exists by end 2027, whatever Elia decides. In parallel, ask Elia to restore or send
  the archive (§11).
* It is a **net** quantity: offtake minus DSO-connected generation (rooftop and ground
  PV, about 91 % of Walloon wind, small CHP). To recover gross load, add an estimate of
  the embedded generation per station, using SPW per-commune capacities and the cutout
  weather. That also separates the load key from the PV key.
* **It does not see** customers connected directly to Elia at 30–380 kV: large
  industry, and some wind and PV parks. The HV industry key below fills that gap.
* Mapping: stations to hosting-capacity substations by town and name (lon/lat), then up
  the L1 topology to their 150 kV or 380/220 kV feeding point.

**Step 1 — the Hernandez proxy (public, reproducible), as fallback.** Each 380/220 kV
node gets a share of the "traditional" national load equal to its installed
**load-feeder MVA**:
transformers with a 380/220 kV primary and a ≤ 150 kV secondary, from Elia's static grid
data (thesis §B.6.2, p.160). One national hourly shape (Elia total load) is scaled per
node. Stevin is excluded: its transformers serve offshore wind, not load.

**Its limits:**
* it was never validated against measured nodal loads or flows;
* installed MVA reflects past peak load and N-1 redundancy, not energy;
* it gives no sector split;
* it stops at 220 kV.

On this key the nodes in the Walloon provinces carry 38.9 % of the national load (our
sum over her Tables B.1/B.2). That is a first plausibility check against the regional
consumption balances.

**Step 2 — sector keys from commune data (recommended).**
* Annual electricity consumption per commune and sector:
  * ORES / RESA / AIEG / AIESH / REW open data and ICEDD's communal balances (Wallonia);
  * Fluvius open data (Flanders);
  * Sibelga (Brussels).
* Industry from site lists (ETS / E-PRTR, ICEDD's industrial balance where shareable).
* Communes are attached to the nearest HV/MV substation (Voronoi on the
  hosting-capacity substations), and HV/MV substations to their 150 kV or 380/220 kV
  feeding point through the L1 topology.
* Each sector keeps its own profile: residential, tertiary and industry SLPs, Elia's
  EV and heat-pump curves (already in `data/walloon/`), and the solved run's hourly heat
  pump and EV behaviour.

**Step 3 — reconcile.**
* Scale the key so that the regional totals match the solved run (BEWAL, BEVLG, BEBRU).
* Check the Hernandez MVA share and the commune-based share against the measured
  `ods091` share per feeding point, once collected data exist. A gap above ±30 % flags
  a node to inspect.
* Check that no substation's key-based peak exceeds its hosting-capacity load headroom
  plus today's measured infeed. That is a weak but independent check.

**Summary of the key per load component:**

| Component | 2025 key | Future key |
|---|---|---|
| DSO-connected load (residential, tertiary, small industry) | measured gross infeed per station (Step 0); Hernandez MVA until it exists | commune key by sector (Step 2), so that growth follows population, jobs and electrification rather than today's pattern |
| heat pumps, EVs, rooftop PV | commune data (SPW for PV; Statbel for households and cars) | same, shaped by the solved run |
| Elia-connected industry | sites (ETS / E-PRTR / ICEDD) | sites + the siting scenarios (§5.3) |

### 5.3 Generation and large loads

* **Existing.**
  * Thermal plants from powerplantmatching coordinates.
  * Wind by park (SPW per-commune CSVs, OSM turbines; 648 Walloon turbines in OSM).
  * PV by commune (SPW carte dynamique).
  * About 91 % of Walloon wind is DSO-connected (Elia `ods031`). It reaches the
    transmission grid through the HV/MV substation of its commune.
* **New VRE.** Use the commune-level potentials of `workflow_onwind_wal` (central
  6 252 MW) and `workflow_pv_wal`. The regional total of the solved run is spread in
  proportion to the remaining potential per commune.
* **New large loads.** Their location is the largest unknown. Use explicit **siting
  scenarios**:
  * (a) at existing industrial hubs (Liège, Charleroi, Feluy–Seneffe, Ghlin–Baudour);
  * (b) where hosting capacity remains in 2033 (the map's `Datacenter` and `Storage`
    columns);
  * (c) where the model puts them (L2).

  **Volumes to bracket.** Capacity already *reserved* on the Belgian grid at end Sept
  2025, per the hosting-capacity page: data centres 3.2 TWh existing + 14.9 TWh
  reserved, against 7.6 TWh in Elia's 2034 reference; batteries 0.4 GW existing +
  10.6 GW reserved, against 3.3 GW. Requests are larger still: about 30 GW of batteries
  and 70 TWh of data centres (Elia, Apr 2026), and about 280 transmission connection
  studies in 2025. Reservations are not projects. The spread between reference,
  reserved and requested is the siting uncertainty L1 must bracket.

### 5.4 Elia's hosting-capacity map

**What it is.** For each substation and voltage level from 30 to 380 kV, the map gives
the additional MW that can be connected **at that one location**, without new grid
investment.
* Six profiles (load, data centre, generation, PV, wind, storage), each at four
  flexibility levels: 0, 5, 10 or 20 % of yearly energy curtailable.
* It includes the infrastructure of the federal and regional plans, and it counts every
  reserved or allocated capacity as taken. So it is the headroom **after** the
  connection queue.
* Limits: projects under 300 MW only; short-circuit, voltage and space constraints
  excluded; non-binding; updated monthly. The values "cannot be summed".
* Page: elia.be/en/customers/connection/grid-hosting-capacity (updated 14 Nov 2025,
  situation end Sept 2025).
* Full export: `https://griddata.elia.be/eliabecontrols.prod/interface/HostingCapacityMap/v2/download`,
  a plain GET.

**The file of 25 Nov 2026.**
* Sheets **2029** and **2033**. The copy of 8 Oct 2026 in
  `workflow_onwind_wal/data/communes_probe/` had 2027 and 2031, with no data-centre
  column and "Battery" for "Storage". The target years move with the updates, so every
  copy must be archived with its download date.
* 399 rows per sheet, on 328 / 324 sites.
* Caps per voltage level, so a value at the cap means "at least": 60 MW at ≤ 70 kV (50
  usual at 70 kV), 100 at 110, 300 at 150 (175 common), 175 at 220 and 300 at 380 kV.
* Data errors to correct: BAEKE has lon/lat swapped; DOEDK150 and MAISH 70 sit at
  (0, 0).

| Walloon rows (point-in-polygon on BE3) | 2029 | 2033 |
|---|---:|---:|
| rows / sites | 149 / 122 | 143 / 114 |
| rows by kV | 70: 86 · 150: 27 · 220: 15 · 380: 9 · 36: 7 · 30: 4 · 110: 1 | 70: 72 · 150: 36 · 220: 15 · 380: 9 · 36: 7 · 30: 2 · 110: 2 |
| load headroom = 0 at 0 % / 20 % flexibility | 72 / 37 | 52 / 22 |
| generation headroom = 0 at 0 % / 20 % flexibility | 80 / 43 | 58 / 24 |
| PV · wind · storage = 0 (0 % flexibility) | 79 · 81 · 88 | 54 · 57 · 70 |
| zero in every column | 37 | 22 |

**What it says about Wallonia.**
* **Every zero is at ≤ 70 kV**: 63 of 86 Walloon 70 kV rows have no load headroom
  in 2029, and all seven Brabant-wallon 36 kV rows are zero in every column.
* **No Walloon node at ≥ 150 kV is at zero.**
* Between 2029 and 2033 the zeros fall by about a third, as the 70 → 150 kV conversions
  arrive. Auvelais, Herstal, Neuville, Pré-Chêne and Stembert reappear at 150 kV, and
  new 150 kV nodes appear (Isnes, Quévy, Eupen, Thimister).
* This is consistent with the 125 saturated substations reported by the UVCW in June
  2026 (§6.1).
* The near-term Walloon bottleneck is therefore the **local transmission grid
  (70/36 kV) and its transformers**, which today's model and a 150 kV+ L1 do not see.
  Hence the 70 kV pockets in §4.3.
* Flexibility matters a lot: allowing 20 % curtailment halves the number of saturated
  rows. That supports the flexible-access option in Q6.

**How the plan uses it.**
1. **Validating L1.** On the 2029 grid, L1 computes the one-location-at-a-time headroom
   at each ≥ 150 kV node. It then compares with the map: rank correlation, and
   agreement on which nodes are saturated. This is the best public check of the L1
   topology and keys available.
2. **Flags in the 2030 keys.** A substation with zero headroom for a profile receives no
   new 2030 capacity of that profile beyond projects already reserved. The capacity
   goes to the next feeding point with headroom, or is reported as "waiting".
3. **Additive zone caps for L2 in 2030** come from L1, not from summing the map. L1
   raises injection (or offtake) at all of a zone's substations together until an
   element overloads. A plain sum of the map is kept as an upper-bound sensitivity
   only.
4. **Siting** of new loads and batteries (scenario b, §5.3).

### 5.5 Committed and planned projects

A new file, `data/walloon/grid_projects_BE.csv`, holds one row per project, with these
columns:

* identification: id, name, from_substation, to_substation, voltage, type (`line`,
  `cable`, `HTLS`, `transformer`, `PST`, `HVDC`), ΔMVA, length;
* status: `in_service`, `under_construction`, `permitted`, `planned`, `option`;
* dates: commissioning_year in the latest plan, and first_announced_year, so that slip
  can be measured;
* cost: cost_M€ and its source.

**Sources:**
* FDP 2024–2034 and its follow-up report (status April 2025, published June 2025);
* the draft FDP 2028–2038 (consultation until 14 Dec 2026; behind Elia's Cloudflare
  check, so it must be downloaded in a browser);
* the Walloon plan 2026–2036 with CWaPE's decision. Its 122 projects for 2026–30 are 45
  in execution, 9 decided, 22 planned and 46 in study, and 130 more come after 2030;
* TYNDP 2024.

**Walloon 380 kV projects, status in the April 2025 follow-up report.** This list must
be updated with the FDP 2028–2038 draft.

| Regime | Project | Date |
|---|---|---|
| committed | Gramme–Rimière second circuit, new Rimière 380 kV substation, third 380/220 kV transformer | 2025 |
| committed | Avelgem renewal (Flemish side of the border) | 2026 |
| committed | Achêne phase 1: PST and second 380/70 kV transformer | 2026 |
| committed | Courcelles 380 kV switchyard rebuilt as GIS | 2027 |
| committed | Gramme–Van Eyck HTLS (works started Jan 2026) | 2030 |
| planned, ≤ 2030 (slip risk) | Tergnée–St-Amand second circuit; new Tergnée 380 kV substation | 2028; 2029 |
| planned | Achêne–Lonny HTLS | 2030–32 |
| planned | Gramme 380/150 kV transformer replacement | 2031 |
| planned | **Boucle du Hainaut**, Avelgem–Courcelles new 380 kV (still at the land-planning stage) | 2032–33 |
| planned | Gramme–Courcelles HTLS; Brume–Gramme HTLS | 2033–35 |
| planned | Bruegel–Courcelles HTLS | 2036–38 |
| planned | Aubange–Villeroux 380 kV; Villeroux–Brume 220 → 380 kV | 2035–40 |
| planned | PSTs in the Mercator–Van Eyck–Gramme–Courcelles loop | 2040 |

The list shows the regime split of §3 concretely:
* up to 2030 the Walloon 380 kV grid gains reconductoring, substations and transformers,
  but **no new corridor**;
* the Boucle du Hainaut is the first new one, in 2032–33;
* the HTLS programme runs to 2038.

**Uses.** The file feeds L1 and L2 directly. It replaces the region-pair NTC rows and
the floor for internal corridors once L2 exists; the cross-border NTC rows stay.

### 5.6 The boundary with the neighbours

* **L2** keeps one node per neighbour, with the NTC ceilings as today.
* **L1** needs boundary conditions:
  * The hourly net exchange per border, from the solved run, is imposed at the border
    substations. Avelgem/Achêne/Monceau/Aubange face FR, Zandvliet/Van Eyck face NL,
    Aubange faces LU; ALEGrO (Lixhe) and Nemo (Herdersbrug) are DC links.
  * The split across the AC ties is left to the DC power flow, with the PSTs (Van Eyck,
    Zandvliet, Aubange, Monceau) as controllable links within their angle range.
  * Loop flows through Belgium (FR → NL/DE) are only as good as the single-node
    neighbours allow. This is a known limit; flag it, and do not try to fix it in this
    plan.
* **Validation, three public series:**
  * **border flows**: Elia/ENTSO-E physical flows (`ods026`).
    `make_cross_border_flows.py` already does this at three nodes;
  * **internal 380 kV lines**: `ods124` gives 15-minute flows and loading per 380 kV
    line and interconnector, with line geometries. This is the direct check of L1 on
    the backbone, which Hernandez did not have;
  * **where congestion actually binds**: the JAO Core flow-based publication. One hour
    on 20 Nov 2026 had 41 Elia elements, including the Walloon 380 kV lines
    Champion–Courcelles, Courcelles–Gramme–Tergnée, Gramme–Champion, Lixhe–Gramme and
    Lixhe–Van Eyck, and the 380/150 kV transformers at Izegem and Avelgem. A year of
    CNECs ranked by RAM is a list of the elements L1 must find loaded.

---

## 6. HV transformers

### 6.1 Why they matter

| Fact | Source |
|---|---|
| Large power transformers take up to **4 years**, about twice 2021; prices are about **+75 %** since 2019 | IEA, *Building the Future Transmission Grid*, Feb 2025 |
| Average lead time went from 50 weeks (2021) to 120 weeks (2024), and 80–210 weeks for large units; prices are +60–80 % since 2020 | Wood Mackenzie, Apr 2024 |
| 27 European TSOs need **2 820 transformers by 2035** on a fleet of 5 649, peaking in 2030. At 245–420 kV the lead time is **≥ 36 months**, so a 2028 delivery had to be ordered in 2025. PSTs take more than 4 years | ENTSO-E supply-chain assessment, 3 Nov 2026 |
| Elia + 50Hertz framework "FA 2024": about **60 units ≥ 200 MVA, ≤ 420 kV**, plus a 100 % option, over 36 months | TED 493760-2023 |
| Elia announced that **transformers to the distribution grids** installed per year would go **from 12 to 45**. CWaPE does not see that ramp-up in the Walloon plan. The units cited are 150/MV, 70/MV and 220/15 kV, 20–50 MVA | CWaPE CD-26g30-CWaPE-1283, 30 Jul 2026, p.8. Whether the figure is Walloon or Belgian is not stated |
| Elia spent **48 %** of its announced Walloon local-transmission budget over 11 years, 78 % in the current plan. Delays are attributed to "market saturation for materials and services" | same decision |
| End May 2026, Wallonia: **125 saturated substations, about 800 projects blocked**, 5–10 years before some free up | UVCW, 16 Jun 2026 |
| Flanders: 16 of 235 transmission–distribution substations short of capacity; causes are permitting and supply-market shortage | Elia–Fluvius, 27 Mar 2025 |
| Belgian connection queue about 56 GW in mid-2025 (about 4.5 × peak load); 64 % of 2025 transmission requests can only get a flexible connection | Elia slides Apr 2026 (citing BCG); VRT, 11 Dec 2025 |

Most of these figures come from press or search excerpts rather than Elia's own pages
(they sit behind Cloudflare). The two CWaPE figures were read in the full decision.
Each must be re-checked at the source before it is quoted externally.

### 6.2 In the optimisation (L2)

* **EHV/HV transformation per zone.** A PyPSA `Transformer` between the zone's EHV and
  HV buses, so that KVL holds across voltage levels:
  * `s_nom_min` = existing MVA in the zone (2018 static grid data + units commissioned
    since, from the project lists);
  * extendable in the open-grid regime;
  * capital cost from §7;
  * `s_max_pu` 0.7 as the N-1 proxy, as for lines.
* **Supply-chain cap.** One `GlobalConstraint` per horizon in `extra_functionality`:

  `Σ_zones (s_nom − s_nom_prev) ≤ C × years_in_period`  [MVA]

  * Variants: *pipeline only* (2030: C = 0 beyond ordered units), *low*, *central*,
    *high*.
  * With no Belgian figure published, C must be derived. One route: Elia's share of the
    FA 2024 framework, 60–120 units ≥ 200 MVA over 3 years for Elia + 50Hertz, which
    gives a few GVA per year for Belgium.
  * That derivation is **ours, not a sourced figure**. It must be confirmed with Elia
    (§11) before any result built on it leaves the team.
  * The constraint's shadow price is the value of one more MVA delivered, reported per
    horizon.
* **The same cap on km** (optional): a REPEAT-style growth limit on line volume
  (GW-km/yr) for the open regime. Today only the NTC ceilings limit growth.

### 6.3 In post-processing (L1 and the three-region runs)

The check needs no L2 and can start right away on today's runs.

1. **EHV/HV units.** L1's reinforcement MVA per substation → number of standard units
   (380/150 kV 555 MVA as at Baekeland; 380/220, 220/70 and 380/70 kV sizes from the
   2018 static grid data; 150/70 kV from the project lists) → units per year per
   horizon, against the delivery cap and lead times. Units needed before the year
   *horizon + 3* are flagged as already late.
2. **HV/MV units (the DSO interface).** Distribution itself is out of scope, but these
   transformers are planned and, as far as the CWaPE decision implies, owned by Elia.
   They also compete for the same factories. Convert the growth of the distribution
   link (`{node} electricity distribution grid`) between horizons into 20–50 MVA units
   per year, with a diversity factor, and compare with the 12 → 45 per year
   announcement.
3. **Report.** `grid_check/transformers.csv`, with units needed, units deliverable and
   the gap per type and horizon, plus one chart.

### 6.4 Parameters to settle

| Parameter | First value | Source / to do |
|---|---|---|
| Existing EHV/HV MVA per substation | 2018 static grid data (67 transformers with a 220/380 kV primary) + later projects | §5.1, D3 |
| Unit sizes | 380/150 kV 555 MVA; HV/MV 20–50 MVA | FDP follow-up May 2025; CWaPE |
| Unit cost, transformer + bays | **10–35 k€/MVA**, central about 20 | ACER UIC 2026: 380/130 kV €2.34 M per unit (median, n = 14), 400/220 kV €6.96 M, substation of 6–9 bays €11.3 M. DEA 2025: 380/110 kV 300 MVA €25.9 k/MVA, 380/220 kV 600 MVA €19.9 k/MVA (€2020). Calibrate on FDP project budgets |
| Lifetime, FOM, discount rate | 40 y, 1.5 %, 3.5 % real | as for lines (network-costs review §3) |
| Delivery cap C | to derive (§6.2) | Elia request |
| Lead time | 3–4 years (EHV), more than 4 for PSTs | ENTSO-E 2026, IEA 2025 |

---

## 7. Costs

* **Lines by type, not one €/MW/km.** Today one figure, 450 / 408 / 372 €/MW/km × 1.25,
  covers every AC branch. L2 and L1 need at least:
  * new 380 kV overhead (the current figure, calibrated on ACER);
  * **HTLS reconductoring** of existing 380 kV and 150 kV corridors, a cheaper option
    that adds capacity without new routes and is the core of Elia's 380 kV programme
    (TR3 in the cost review);
  * new 150 kV, mostly underground cable in Belgium, at a much higher €/MW/km;
  * the substation and bay cost of each new connection point.
  Calibrate on the FDP project budgets (`grid_projects_BE.csv`, cost column).
* **No double counting.** The existing grid is in the *tariff view*, calibrated on
  Elia's 2025 revenue (1 552 M€) times the Walloon offtake share. Endogenous
  reinforcement adds annuities on top. The committed pipeline must be counted **once**:
  * either as an exogenous capex block inside the tariff view, consistent with Elia's
    8.7–9.4 bn€ for 2024–28 (Elia slides Apr 2026; Belga) and 1.5–2 bn€/yr afterwards,
    and with the about 24 bn€ of the draft FDP 2028–2038;
  * or as fixed model assets with their annuities;
  * never both. Decide this before L2's first run.
* **Regional cost.** With zones, the direct view becomes the sum over Walloon zone
  branches plus half of each branch crossing the regional border, replacing today's
  50/50 per inter-region line. The tariff view (postage stamp) is unchanged for bills.
* **Zone connection-cost adders** from L1 (§4.5) replace the uniform
  `electricity grid connection` for utility VRE in Belgium. They are kept separate in
  reporting.

---

## 8. Computation

| Variant | Belgian electricity buses | LP at 1 h | Peak RAM | Time per horizon | Where |
|---|---|---|---|---|---|
| Today, 3 + 5 nodes | 3 | 27–31 M rows, 13–15 M columns, 63–69 M nonzeros | 48–61 GB (NIC6, 32 threads) | 0.5–4 h; 2040 sometimes needs `NumericFocus` | NIC6 `batch`, 40 cores / 75 GB |
| **L2 hub-and-spoke**, 12 zones × 2 levels | 24 + 3 hubs | +3–5 M rows (+10–20 %), estimated | 60–80 GB | +20–60 %, estimated | NIC6, 48 cores / 90 GB |
| L2a, full stack, 12 zones | 12 | about 2× (55–60 M rows) | 110–130 GB | 2–4× (1–15 h) | NIC6, ≥ 64 cores |
| L2a, full stack, 25 zones | 25 | about 3.5× | 200–220 GB | 4–8× | NIC6 near its 365 GB/job ceiling; batches impractical |
| L1 dispatch check, ≥ 220 kV (≈ 75 buses) | — | 52 weekly LPs of about 0.1 M rows | < 4 GB | minutes | local |
| L1 dispatch check, with 150 kV (≈ 250–350 buses) | — | 52 weekly LPs of about 0.5 M rows | < 8 GB | < 30 min | local |
| L1 reinforcement, 300–500 stressed hours | — | 1–3 M rows | < 10 GB | minutes | local |

**How the estimates were made.**
* L2 adds per hour about 24 bus balances, about 30 inter-zone lines (flow, bounds and
  loss rows), 12 transformers, about 36 extra VRE generators and 12 share rows per hub.
  That is about 450 rows per hour, or 4 M rows over 8 760 h.
* L2a: about 3.2 M rows per additional full node.
* Barrier time grows faster than size, and the 2040 stalls suggest the 1 h LP is
  already near its numerical comfort zone. The time figures are therefore ranges, to be
  measured on a 6 h prototype first.

**Constraints and mitigations.**
* **NIC6** allows 1 900 MB per core (memory is bought with cores), 384 GB per node and
  2 days per job, and has no `hmem`. NIC5 is being merged into NIC6 and its storage
  will not be migrated, so plan only on NIC6.
* **Numerics.** Short 150 kV lines have small reactances, which widen the coefficient
  range and multiply KVL cycles. Mitigations:
  * merge parallel circuits and drop stubs;
  * a minimum reactance;
  * no loss linearisation on intra-zone lines (keep `transmission_losses` on
    cross-border and inter-region lines only);
  * keep the `NumericFocus` overlay ready;
  * test on the 2040 network, the one that already stalls.
* **Develop small.** Prototype L2 at 6 h on one horizon locally, then 1 h on NIC6.
  L1 saves its disaggregated hourly injections, so re-runs with other keys skip the
  solve.
* **Batch size.** With L2 at about 90 GB, a 14-scenario batch is 14 × 48 cores = 672
  cores, under a third of NIC6, so it still runs overnight if the queue allows. L2a at
  130 GB and 2–4× time would push it to two or three days.

---

## 9. Anticipated difficulties

| # | Difficulty | Likelihood | Consequence | Mitigation |
|---|---|---|---|---|
| D1 | No gross nodal load; the DSO-infeed archive (`ods090`) is broken, and the live feed (`ods091`) is net and blind to Elia-connected industry | high | unvalidated keys until a year of data is collected | start the `ods091` collector on day 1; ask Elia for the archive; Hernandez proxy + commune data meanwhile (§5.2); validate on the hosting-capacity map, `ods124` and border flows; report at zone level, where key errors average out |
| D2 | No public 150/70 kV topology with parameters: the 2018 static grid data is discontinued and stops at 220/380 kV lines, JAO stops at 220 kV, OSM has about 85 % of the circuit length and 1 468 km untagged | certain | gaps and wrong attachments in L1's 150 kV layer | JAO for ≥ 220 kV; OSM custom extraction + Elia map PDFs for 150 kV; ratings from voltage and circuits; inspect node by node in Wallonia only; 70 kV as capacity-limited pockets |
| D3 | Transformer MVA per substation public only in the 2018 file | high | uncertain existing MVA, and the post-2018 units missing | 2018 data + project lists (e.g. Rimière's third 380/220 kV, Achêne's second 380/70 kV) + JAO's 380/220 kV units; sensitivity ±20 %; Elia request |
| D4 | Hosting-capacity values cannot be summed; target years shift with each update (2027/2031 in Oct, 2029/2033 in Nov 2026); values censored at voltage caps | certain | no zone capacity from them; non-reproducible if not archived | per-substation flags and L1 validation only; additive caps from L1 (§5.4); archive each copy with its date |
| D5 | Location of new large loads unknown, and scenario-dependent | certain | bottlenecks move with siting | siting scenarios (§5.3); let L2 choose; report the spread |
| D6 | Data obtained from Elia under NDA | medium | substation-level results not publishable | publish at zone level only; keep NDA data outside the repo and S3 |
| D7 | Single-node neighbours misrepresent loop flows through Belgium | certain | biased north–south flows in L1 | border-flow boundary conditions + PSTs; validate on 2025; state the limit |
| D8 | Name-based code breaks on new buses | high for L2a, low for L2 | silent mis-aggregation | hub-and-spoke keeps names; zone buses carry `location` = region; add tests on CCL, import cap and the TIMES totals before and after the split |
| D9 | Code that assumes one AC bus per `location` | medium | KeyError or duplicates in post-processing | audit `pypsa2html`, `review_run.py`, `network_cost_report.py`, ClimAct extraction; add a zone-level output instead of changing the regional ones |
| D10 | 2040 numerical stalls get worse | medium | failed batch nights | §8 mitigations; 6 h prototype; NumericFocus overlay pre-staged |
| D11 | Committed pipeline counted twice (tariff view + model assets) | medium | inflated bills | one rule (§7), with a test in `network_cost_report.py` |
| D12 | Project dates keep slipping | high | 2030 regime too optimistic | `first_announced_year` column; slip variant at 48–78 % realisation |
| D13 | NIC5 retirement mid-project | high | lost files and scripts | NIC6 only; nothing on NIC5 storage |
| D14 | TIMES-WAL is one node | certain | TIMES cannot use zonal results | keep the TIMES interface regional; zonal results feed only the grid-cost components of the bills |
| D15 | Over-reading L1 precision | medium | false confidence in substation numbers | present L1 as a screening tool; quote zone-level results and orders of magnitude |
| D16 | Elia pages and the FDP 2028–2038 sit behind a Cloudflare check | certain | scripts cannot fetch them | download in a browser by hand; keep the copies in `data/walloon/grid_be/sources/` with the date; use griddata.elia.be, opendata.elia.be and jao.eu, which answer scripts |
| D17 | Most transformer-market figures come from press and search excerpts | high | a wrong number quoted to the cabinet | re-read each at its source before it leaves the team; prefer CWaPE, ENTSO-E, ACER and IEA, which were read in full |

---

## 10. Work plan

Effort in person-days at the project's usual AI-assisted pace. Each phase ends with a
log in `docs/logs/` and an update of this plan. Progress against this table: the
status section at the top.

| Phase | Content | Effort | Compute | Deliverable | Gate |
|---|---|---|---|---|---|
| **P0** | L0 fixes (§4.2); central re-run | 2–4 d | 1 NIC6 run | admin-consistent BEWAL, log | — |
| **P1** | **Day 1: `ods091` collector and data requests (§11).** Belgian grid dataset: JAO ≥ 220 kV + 2018 transformer MVA + OSM 150 kV + grid map; hosting-capacity and `ods091` node matching; `grid_projects_BE.csv` with dates and costs; load keys (Hernandez, then commune); generation keys | 8–12 d | local | `data/walloon/grid_be/`, a validation note | 2025 border flows within ±15 % of the measured annual values; `ods124` 380 kV line loadings: right ranking of the most loaded lines; key plausibility checks pass |
| **P2** | L1 grid check: build, boundary conditions, dispatch check, reinforcement on stressed hours, transformer post-processing; run on `scen_central` 2025/2030/2040/2050 | 8–12 d | local | `grid_check/` per run; 2030 bottleneck list; transformer gap table | **go/no-go for L2:** does L1 change any headline? Is the reinforcement cost material against the 560–800 M€/a Transport segment? |
| **P3** | L2 hub-and-spoke: zones, `split_belgian_zones`, share constraints, transformers, supply cap, carry-forward, tests; 6 h prototype, then 1 h | 12–20 d | local 6 h, then NIC6 | zonal central run + log | LP within +25 %; regional results within tolerance of the three-region run where no grid constraint binds |
| **P4** | L1 ↔ L2 calibration (transfer capacities, zone cost adders); supply-cap and slip variants; documentation | 5–8 d | 3–5 NIC6 runs | variant logs; update of the network-costs review | — |
| **Total** | | **35–55 d** | | | |

**Minimum useful path.** P0 + P1 (≥ 220 kV only, Hernandez keys) + P2 on 2030, about
15–20 days. It answers Q1, Q2 and Q5 for the committed grid and gives the go/no-go for
the rest.

**Order of data work.** Start the Elia, ICEDD and DSO requests (§11) on day 1. They have
the longest lead time, and P1 can proceed on public data in the meantime.

---

## 11. Data requests

**Elia** (each item makes a step exact; none is a blocker):
1. *(Partly answered, Dec 2026: archives from February 2025 are in the Export tab of `ods091`. Still open: earlier years, 15–30 April 2026, direct customers per substation.)* Restoring the `ods090` archive, or sending one year of per-minute (or 15-minute)
   infeed per DSO station, plus the annual offtake of Elia-connected customers
   aggregated per substation → replaces the load proxy (§5.2).
2. The current static grid data with 150 kV and 70 kV lines and transformer MVA per
   substation, i.e. the 2018 workbook brought up to date → L1 topology (§5.1).
3. The list of committed projects with dates and budgets, and the transformer orders
   already placed (units, MVA, delivery years) → the 2030 regime and the cap C (§6.2).
4. Their realistic transformer installation capacity per year by type, for Belgium and
   for Wallonia → C, and the scope of the 12 → 45 figure.
5. The method behind the hosting-capacity map and the congestion-risk indicator
   (ods183) → correct use in §5.4.
6. Whether the phase-shifter settings and the Belgian internal CNECs can be shared → L1
   validation.

**ICEDD.** The communal electricity balances by sector and the industrial sites with
electricity use, under the existing collaboration.

**ORES / RESA.** Consumption and injection per HV/MV substation (cabine de tête), or per
commune where substations are not shareable.

---

## 12. Decisions needed

1. **Scope of the first round.** The minimum path (P0–P2, 2030 first), or commit to L2
   now?
2. **Wallonia only or all of Belgium at zone level.** The plan assumes all of Belgium,
   because Flemish corridors (Ventilus, the Avelgem–Horta axis) set Walloon flows.
   Wallonia-only would save 2–4 days in P1.
3. **Committed pipeline in the costs.** Tariff-view capex block or fixed model assets
   (§7)?
4. **Hosting-capacity caps in 2030.** Hard caps or a penalty? Hard caps make "what does
   not fit" explicit; a penalty keeps the solve feasible when a scenario's 2030 targets
   exceed them.
5. **Approaching Elia.** Directly, through the cabinet, or through ICEDD? This decides
   whether D1 and D3 are solved or worked around.

---

## References

* Hernandez, A. (2024). PhD thesis, ULiège: 47-node 220/380 kV Belgian model, load
  allocation by load-feeder transformer MVA (§B.6), Elia static grid data 2018. No
  socio-economic proxy, no validation of the allocation against measured data.
* Elia, hosting-capacity map and export
  (`griddata.elia.be/eliabecontrols.prod/interface/HostingCapacityMap/v2/download`),
  page updated 14 Nov 2025; file of 25 Nov 2026 (sheets 2029, 2033).
* Elia open data (opendata.elia.be): `ods091`/`ods090` DSO infeed, `ods124` 380 kV line
  flows, `ods121` 380 kV sites, `ods183` congestion-risk indicator, `ods026` border
  flows, `ods031` wind by region.
* Elia, static grid data, 31 Dec 2018 (Wayback Machine copy of
  `20181231-grid-static-data-.xlsx`).
* JAO, Core static grid model, 9th release (data of Mar 2026); Core flow-based
  publication tool (CNECs).
* Elia, follow-up report of the Federal Development Plan 2024–2034 (status April 2025);
  draft Federal Development Plan 2028–2038 (consultation 13 Oct – 14 Dec 2026).
* OpenInfraMap statistics for Belgium (25 Nov 2026) against Synergrid technical
  statistics 2022–2024 (OSM coverage of 150 and 70 kV).
* CWaPE, CD-26g30-CWaPE-1283, decision on Elia's Walloon plan 2026–2036 (30 Jul 2026).
* ENTSO-E, *Investment supply chain assessment* (3 Nov 2026).
* IEA, *Building the Future Transmission Grid* (Feb 2025).
* ACER, *Unit Investment Cost Indicators* (24 Apr 2026).
* Danish Energy Agency, technology catalogue for energy transport, ch. 1 (Jul 2025).
* TED 493760-2023, Elia–50Hertz transformer framework agreement FA 2024.
* UVCW, opinion on energy and network access (16 Jun 2026).
* Internal: [`network-representation-analysis.md`](network-representation-analysis.md),
  [`network-costs-review-20260928.md`](network-costs-review-20260928.md),
  `workflow_onwind_wal/` (commune potentials, hosting-capacity probe).
