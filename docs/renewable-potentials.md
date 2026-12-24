# Renewable capacity limits: decisions and justification

**Decided 2026-08-27.** Supersedes the ad-hoc `agg_p_nom_minmax` overrides that
produced a flat 6 500 MW Walloon onshore-wind trajectory and an infeasible 2050
horizon in [`logs/2026-08-26_scen_demande_haute_2010_1h.md`](logs/2026-08-26_scen_demande_haute_2010_1h.md).

This scenario is a **techno-economic optimum**, not a simulation of stated
policy. The limits below exist to keep that optimum inside what is physically
and industrially achievable — not to prescribe the answer.

---

## 1. Three limits, three different jobs

| Limit | Encodes | Where it comes from | Written in a CSV? |
|---|---|---|---|
| **Land / sea potential** | what the resource could physically host | **calculated** by atlite, per node and technology | no — only where the calculation is unusable (§2) |
| **Max growth rate** | how fast an industry can actually build | **calculated** from IRENA annual statistics × a multiplier | no — only the multiplier |
| **2030 corridor** | near-term commitments already in motion | national targets | yes — this is the only routine override |

The previous design confused these. A *policy minimum* was being used to repair
a broken *potential maximum*, and once a minimum has to exceed a maximum the LP
is empty — which is exactly how the 2050 horizon was lost.

**Design rule: minimise stored overrides.** Potentials and growth caps are
computed at run time. The CSV carries only the 2025 base year, the 2030
corridor, and the offshore potentials of §2.

## 2. Offshore potential comes from marine spatial plans, not atlite

PyPSA-Eur's offshore potential is unusable in the southern North Sea. It returns
**less than the capacity already standing**:

| node | atlite potential | installed 2024 |
|---|---:|---:|
| BE (BEVLG) | 689 MW | **2 262 MW** |
| NL | 4 504 MW | **4 748 MW** |
| DE | 5 154 MW | **9 215 MW** |

The cause is a single parameter: `capacity_per_sqkm: 2` MW/km², set deliberately
upstream ([PR #280](https://github.com/PyPSA/pypsa-eur/pull/280),
[issue #210](https://github.com/PyPSA/pypsa-eur/issues/210)) as a conservative
*deployment* prior, haircutting the ~10 MW/km² technical density of its own cited
reference. The offshore regions and exclusions are fine — BEVLG covers the full
3 492 km² Belgian EEZ, and the eligible area that survives is the same order as
what national plans actually designate.

That prior is reasonable for continental scenario exploration, where the model
picks sites out of an ocean. It fails for a Belgium-focused study, because for
these three countries the question it hedges — *how much of the sea gets
developed?* — is already answered by policy. Belgium's Princess Elisabeth Zone
alone is **285 km² designated for 3 500 MW** (12.3 MW/km²), on 83 % of the area
atlite deems eligible in the entire Belgian EEZ.

**Decision.** Override offshore `p_nom_max` per coastal node from national
marine spatial plans, in `custom_potentials.csv`. Leave PyPSA-Eur's global
`capacity_per_sqkm` untouched — raising it would give GB 586 GW and FR 184 GW,
no more meaningful than 2 MW/km² was.

| node | offshore potential | source |
|---|---:|---|
| BEVLG | 8 000 → **per horizon since 2026-12-17**: 4 362 / 5 800 / 6 000 / 6 267 in 2035–2050 (2025 and 2030 kept at 8 000) | 8 000 was the 2040 target of the Esbjerg and Ostend declarations, which Belgian waters cannot hold (§2.1); now the upper estimate of what they can, from the FPS Economy repowering study |
| DE | 70 000 | WindSeeG (30 GW 2030 / 40 GW 2035 / 70 GW 2045) |
| NL | 50 000 | North Sea Wind Energy Infrastructure Plan, Jul 2025 |
| GB | 80 000 | Clean Power 2030 trajectory extended |
| FR | 45 000 | PPE3 / SNBC long-run |

These replace four *undocumented* `BEVLG,offwind,p_nom_max,inf` rows that carried
no source at all.

**These are fleet totals, and the solve enforces them as such since 2026-12-24.** Until then an
`offwind` row was written on each of `offwind-ac`, `-dc` and `-float`, and the land-use step subtracts
the standing fleet per sub-technology, so nothing bounded their sum: DE reached 115.9 GW in 2050
against 70, FR 50.8 / 45, GB 82.7 / 80 (published 19 Oct central: 110.3 / 48.2 / 93.1). Now
`update_BEWAL_potentials` also keeps the total on the bus (`offwind_fleet_max`) and
`solve_network.add_offshore_fleet_ceiling` bounds new build of every sub-technology and every bus of
the location (coast zone and energy island in a zonal Belgium) by the total minus what stands.
Belgium never exceeded its row: it only builds `offwind-ac`. Tests: `test/test_offshore_fleet_ceiling.py`.

### 2.1 The Belgian 8 GW: where it comes from, and when it can be unlocked

**Reviewed 2026-12-17, implemented the same day (upper estimate).** Several elia.be and belgium.be pages refuse scripted
requests, so the facts below come from search results, the press and the
documents listed. Check them on the original pages before any publication.

**Origin: a political target, not a sea potential.** Belgium committed to
"5.8 GW by 2030 and 8 GW by 2040" in the Esbjerg declaration (May 2022). The
Ostend declaration (April 2023) restated it as "6 GW by 2030 and 8 GW by 2040".
The old table entry ("NECP 5.8 GW + PEZ repowering headroom") was wrong on two
counts:
* the 5.8 GW is the existing zone plus the Princess Elisabeth Zone (PEZ);
* repowering concerns the *existing* (eastern) zone, not the PEZ.

The October 2025 NECP restates the 2030 ambition as generation (8 TWh), not
capacity. EnergyVille's PATHS2050 reference (2025) uses the declaration
trajectory: 2.3 / 5.8 / 5.8 / 8 / 8 / 8 GW for 2025–2050.

**What Belgian waters can hold.** Two areas are designated, and the marine
spatial plan 2026–2034 (in force 20 Mar 2026) adds no new wind zone:

| area | km² | MW | MW/km² | status |
|---|---:|---:|---:|---|
| Eastern zone (9 concessions, 2009–2020) | 225 | 2 262 | 10.1 | in operation |
| Princess Elisabeth Zone (3 lots) | 285 | 3 150–3 500 | 11.1–12.3 | lots I+II (2.1 GW) on the island's HVAC part; lot III waits for the replacement of the dropped HVDC part |
| Reserve for "optimisation" of the eastern zone (MSP 2026–2034) | not found | — | — | reserved for repowering, no capacity assigned |

* **Without repowering**, the designated total is 5.8 GW.
* **Repowering the eastern zone.** The FPS Economy study (3E and DLA Piper,
  *Repowering the Eastern offshore wind zones*, final, 1 Mar 2024; raw PDF in
  `pypsa-wal-data/grid_be/sources/fps_repowering_eastern_zone/`) compares 11
  repowering scenarios at two densities, 10 and 12.5 MW/km² (12.5 being the
  PEZ target).
  * At 10 MW/km² the repowered zone holds 1 676–2 207 MW: **no more than
    today's 2 261 MW**. Repowering raises energy (capacity factor 41–45 %
    against 34 %), not capacity.
  * At 12.5 MW/km² it holds 2 102–2 767 MW. The maximum, **2 767 MW** (119
    turbines of 17–25 MW, 9.7 TWh/a), is reached in scenarios S3B/S3C. These
    merge the concessions into four new zones and add the 41.5 km² extension
    of the eastern zone. That extension is the "optimisation" reserve of the
    marine spatial plan, still a hypothesis at the time of the study.
  * The study prefers 12.5 MW/km²: +22 % energy for +3.5 % LCOE (wake
    losses). It does not look at higher densities, so **+0.5 GW is the upper
    estimate**. The 15 MW/km² variant proposed earlier in this section has no
    basis and is dropped.
* **The rest of the 8 GW is outside Belgian waters.** The government's April
  2026 plan names three routes to secure supply from 2035: the PEZ, repowering
  the eastern zone, and capacity "beyond Belgian territorial waters"
  (far-offshore or hybrid projects: TritonLink with Denmark, aimed at 2036,
  and the Danish–Belgian agreement on shares of Danish renewables). In this
  model that would be imports through a link, not Belgian sea potential.

**When each part can be unlocked.**
* **PEZ I + II (2.1 GW).** The relaunched lot-I tender (framework of July
  2026; 60-month construction window) gives first power around 2031–32 at the
  earliest. Elia's draft federal development plan has 4.4 GW in total by 2035;
  Elia's adequacy study 2026–2036 has 4.4 GW in 2032 and 5.8 GW in 2036.
* **PEZ III (1.4 GW).** It is gated by the replacement concept for the island's
  HVDC part, not yet decided. So late 2030s, and 2040 at the latest for the
  5.8 GW (the 2040 horizon of this model).
* **Repowering the eastern zone.**
  * C-Power's domain concession ends on 31 Dec 2034 (one extension possible),
    and decommissioning must be finished by mid-2039.
  * Most of the zone's concessions were extended (grid-connection delays):
    Norther up to 22 years, Mermaid-Seastar and Northwester 2 up to 25.
  * In the study's preferred scenario (S3C, which needs concession terms
    extended beyond the 30-year legal maximum), the farms are repowered in
    stages: Belwind and Nobelwind 2037–39, C-Power and Norther 2040–42,
    Seastar, Northwind and Rentel 2044–46, Mermaid and Northwester 2 2048–49.
    The full 2 767 MW is therefore reached only around 2050.
* **Beyond 6.27 GW:** only from capacity abroad.

**Implemented 2026-12-17: per-horizon ceiling, upper estimate.** The target is
`potential:BEVLG:offwind:p_nom_max` in `config/input_parameters_for_models.csv`,
materialised with `build_common_parameters.py --write --all-scenarios` into
`custom_potentials.csv` and the 17 scenario copies. The value is a total that
includes the existing fleet.

| year | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---:|---:|---:|---:|---:|---:|
| before | 8 000 | 8 000 | 8 000 | 8 000 | 8 000 | 8 000 |
| **now** | 8 000 | 8 000 | **4 362** | **5 800** | **6 000** | **6 267** |
| basis | envelope pin | envelope pin | + PEZ I+II (HVAC) | + PEZ III | + repowered Belwind, Nobelwind, C-Power, Norther (46 % of the zone, half the gain) | 3 500 + 2 767 (study maximum) |

* 2025 and 2030 stay at 8 000. The retimed envelopes pin them at 2 262 anyway.
  `scen_base`, `scen_corrige` and `scen_suff` still carry a 2030 min of 5 800
  (`agg_p_nom_minmax_{base,corrige}.csv`), which a 2 262 ceiling would make
  infeasible.
* The envelope floors stay compatible (2040 min 4 362, 2050 min 5 800).
* 8 000 can come back as a sensitivity: "capacity abroad counted as Belgian".
* Effect to expect (not yet run): the three-region `scen_central` built the full
  8.0 GW in 2040 and 2050. The new ceiling removes 2.2 GW (about 9 TWh/a) in
  2040 and 1.7 GW (about 7 TWh/a) in 2050, which other generation or imports
  must replace.
* The same write re-seeded the 15 Dec Brussels ground-PV cap
  (`BEBRU,solar,p_nom_max,0` from 2030, hand-added to the central file) into
  the scenario copies. It has no effect on three-region runs, which build no
  Brussels ground PV.

Sources:
[Esbjerg declaration, May 2022](https://news.belgium.be/sites/default/files/news-items/attachments/2022-05/Declaration%20of%20Energy%20Ministers_18%20May%202022%5B36%5D.pdf) ·
[Ostend declaration, Apr 2023](https://assets.publishing.service.gov.uk/media/65ae7a62fd784b0010e0c65d/ostend-energy-ministers-declaration-north-sea-as-green-power-plant.pdf) ·
[EnergyVille PATHS2050, wind delay (2025)](https://perspective2050.energyville.be/results/main-edition-2025/deepdive-2025-scenarios/wind-delay) ·
[MSP 2026–2034 approved (POM West-Vlaanderen)](https://www.pomwvl.be/nieuws/goedgekeur-marien-ruimtelijk-plan-2026-2034-biedt-ruimte-voor-innovatie-op-de-noordzee) ·
[MSP in force (FPS Health)](https://www.health.belgium.be/nl/nieuws/2026-3-nieuw-marien-ruimtelijk-plan-treedt-werking) ·
[reGlobal on Elia's offshore grid and adequacy figures, Nov 2026](https://reglobal.org/belgiums-elia-building-next-gen-offshore-grid-infrastructure/) ·
[Flows/SeaTalk, 20 Apr 2026](https://www.seatalk.be/techniek-innovatie/2026/04/20/belgie-zet-offshorewind-in-prinses-elisabeth-zone-opnieuw-in-beweging/) ·
[FPS Economy, additional studies (repowering)](https://economie.fgov.be/nl/themas/energie/bronnen-en-dragers-van-energie/offshore/tenders/bijkomende-studies) ·
[3E / DLA Piper for FPS Economy, Repowering the Eastern offshore wind zones (1 Mar 2024, PDF)](https://economie.fgov.be/sites/default/files/Files/Energy/North-Sea-Offshore-Wind-Repowering-Eastern-Wind-Zone.pdf) ·
[decommissioning stakeholder report 2022–23 (VLIZ)](https://www.vliz.be/imisdocs/publications/391745.pdf) ·
[FPS Economy, Belgian offshore wind (concession extensions)](https://economiepr.belgium.be/fr/themes/energie/sources-denergie/energies-renouvelables/exploitation-en-mer-du-nord/energie-eolienne-belge) ·
[Norton Rose Fulbright, Global offshore wind: Belgium](https://www.nortonrosefulbright.com/en/knowledge/publications/816b71d7/global-offshore-wind-belgium) ·
[Chamber, eastern zone 225 km²](https://www.lachambre.be/doc/CCRI/pdf/55/ic667.pdf) ·
[PEZ 285 km² (FPS Economy)](https://economie.fgov.be/en/themes/energy/belgian-offshore-wind-energy) ·
[Esbjerg cooperation, Danish–Belgian agreement (Amprion expert paper)](https://www.amprion.net/Dokumente/Presse/Fachpublikationen/Amprion_Publikation_OTC_TheEsbjergCooperation.pdf)

Onshore and solar potentials are **left as PyPSA-Eur calculates them**. They are
ordinary technical potentials — 3.0× Germany's 2045 ambition, 24× France's PPE3
target — which is what a technical potential should look like. The only local
overrides are Wallonia's, where PNEC-PACE / EDORA data is better than the raster:
`BEWAL onwind 6 500`, `BEWAL solar 13 000` (**6 500 since 2026-10-17**, ground PV capped at 6.5 GW for every scenario; sensitivity run: `docs/logs/2026-10-16_scen_central_pv65_2010_1h.md`), `BEWAL solar rooftop 46 000` MW.

> **The `BEWAL onwind 6 500` override has now been checked against a full
> land-and-siting calculation** (22 Sep 2026, revised 23 Sep 2026).
> [`workflow_onwind_wal/`](../workflow_onwind_wal/) recomputes the Walloon
> onshore-wind potential against the Region's own regulatory cartography — plan
> de secteur, *cadre de référence éolien* 2024, Natura 2000, reserves, landscape
> perimeters, natural hazards, the DGTA aeronautical obstacle map, the LiDAR
> slope grid and the classified-site registers — using the same atlite machinery
> PyPSA-Eur uses elsewhere, and then **places individual machines and parks** on
> the surviving land under the Cadre's park and open-horizon rules. Report:
> [`docs/onwind_potential_wallonia/`](onwind_potential_wallonia/). Five findings
> bear on this section directly:
>
> 1. For the **administrative Walloon Region** the credible gross technical
>    potential is **3.6–6.5 GW, central 5.0 GW** (NREL 4 MW, 5 D, parks of four,
>    130° of open horizon within 4 km of each village, the CoDT's agricultural
>    corridor). 6 500 MW is, to within a percent, the gross reference case
>    (6 480 MW): reachable only if none of the unmapped constraint families
>    (priority bird zones, partial constraints) binds.
> 2. The answer is decided by policy rules, each priced in §7 of the report:
>    the derogation route for agricultural land away from the main
>    infrastructure network is worth +40 %, dropping the minimum park size
>    +25 %; the 4–6 km inter-distance the 2024 Cadre *recommends* would cost
>    16–33 % if applied as a rule, the 2013 habitat setback 28 %.
> 3. 6 500 MW is a *deployment* expectation assembled from a project pipeline,
>    not a land potential. That the two land in the same place is a coincidence
>    of construction, not a confirmation.
> 4. The model's `BEWAL` region covers only **89.6 %** of Wallonia — 2 191 km²
>    of western Hainaut is inside `BEVLG` — so every land-based Walloon limit in
>    this document is stated on a region that is not the Walloon Region.
> 5. Earlier readings of the same study — 2–4.5 GW, then 3.2–5.7 GW (central
>    4.4 GW) — are superseded. The first rested on a patch-size screen with no
>    legal basis; the second on a farm-disc geometry that acted as a hidden 6 km
>    inter-distance, on an agricultural corridor drawn along every
>    plan-de-secteur road instead of the CoDT's PIC network, and on the claim
>    that the 2024 Cadre had dropped the inter-distance, which it has not.
>
> **No input has been changed.**

## 3. Growth rate: 2 × the IRENA annual record

`add_existing_baseyear.py` already reads `pm.data.IRENASTAT()` and computes
annual capacity additions per country and technology (`df.diff(axis=1)`), then
discards the annual resolution by binning into five-year vintages. The workflow
re-uses that same series to derive the build-rate limit — same source, no new
data, and it covers Belgium (which `powerplants.csv` does not: 0 % coverage for
Belgian wind and solar).

**Decision.** The limit is `2 × the single best annual addition observed
2000-2024`, applied as a ceiling on new build per horizon:

```
fleet(horizon) ≤ fleet(previous horizon) + 2 × record_annual × years_elapsed
```

Rationale for each choice:

- **Absolute MW/yr, not a growth fraction.** A relative rule cannot start a ramp
  from near-zero (French offshore at 1 486 MW would need ~25 %/yr for 25 years to
  reach 45 GW) and gives absurd allowances at the top (10 %/yr on 400 GW of German
  solar is 40 GW/yr). For mature onshore and solar markets the binding constraint
  is land, permitting and social acceptance, which does not scale with the fleet.
- **Single best year, not a multi-year average.** Five-year averages blend
  ramp-up with collapse years — Germany's 2019 crash sits inside its 2016-20
  window — and understate what the industry has demonstrated. Record year is the
  honest measure of demonstrated capability.
- **Multiplier 2 ×.** Chosen to keep this run comparable with the previous one
  rather than from first principles. It puts German 2050 onshore wind at 308 GW
  against the 365 GW the unconstrained run built — a real but modest tightening.
  It is a **configuration parameter**, and it is the one number in this document
  that is a judgement call rather than a measurement. Sensitivity-test it.

Observed records (MW/yr, IRENASTAT 2000-2024):

| | onwind | solar | offwind |
|---|---:|---:|---:|
| DE | 4 891 (2017) | 15 061 (2024) | 2 289 (2015) |
| FR | 1 933 (2017) | 4 129 (2024) | 986 (2023) |
| GB | 1 764 (2017) | 4 073 (2015) | 2 672 (2022) |
| NL | 998 (2021) | 3 918 (2023) | 1 502 (2020) |
| BE | 355 (2022) | 1 571 (2023) | 706 (2020) |
| LU | 56 (2016) | 129 (2024) | — |

IRENASTAT is country-level, so the Belgian rate is apportioned to BEWAL by its
share of existing capacity — the same apportionment `add_existing_baseyear`
already uses. Walloon onshore is 70.7 % of the Belgian fleet, giving 251 MW/yr.

## 4. The 2030 corridor

2030 is five years out. Most of what will stand then is already permitted,
tendered or under construction, so leaving it to the optimiser produces a
counterfactual rather than a forecast.

**Decision** (revised 30 Aug 2026 — see §4.1). For every node and technology:

```
min(2030) = min( land potential , national target )
max(2030) = min( land potential , growth cap )   … unless that would put the
                                                   ceiling at or below the floor,
                                                   in which case the growth cap
                                                   is dropped for that group
```

The floor is never clipped down to the growth cap. Where a national target is
reachable the target is the floor and the growth cap is a real ceiling above it;
where the target needs more than the industry has ever built, the target still
stands and the growth cap is discarded with a warning naming the group and both
numbers, leaving land use as the binding ceiling.

### 4.1 Why the floor is no longer clipped to the growth cap

The rule used to read `min(2030) = min(land, growth, target)`, so that the floor
could never exceed the ceiling. That is feasible by construction, but where the
target exceeds the growth cap it makes both bounds the *same number* and the
corridor collapses to a point. At 2030 that happened to two groups at once:

| group | stated floor | 2 × record × 5 yr | overshoot |
|---|---:|---:|---:|
| `GB offwind-all` | 34 008 MW | 26 720 MW | +27 % |
| `DE onwind` | 57 169 MW | 48 910 MW | +17 % |

The 2030 barrier then failed twice with `Numerical trouble encountered` and
*"Model may be infeasible or unbounded"*, dual infeasibility pinned at
`4.19e-04` for 200 iterations (269 iter / 3940 s, then 201 / 2424 s). With the
growth limit switched off entirely the same model solved in 169 iterations
(3.69148007e+11); with the precedence rule above it solved in 213 iterations at
**3.69265168e+11**, within +0.03 % — so the discarded ceilings were doing no
economic work, only creating a degenerate equality.

The warning is the point. "This 2030 target needs more than twice the best year
the industry has ever had" is a finding about the scenario; silently reconciling
the two numbers hid it.

### 4.2 The Belgian 2030 offshore floor is not deliverable

**Reviewed 2026-09-01** (FR / NL / EN press review, at the request of the 1 Sept
meeting). `BE offwind-all` carries **2030 min = 5 800 MW**, tagged
`NECP-BE-2030` — 2 262 MW standing plus the 3.5 GW Princess Elisabeth Zone
(PEZ I 700 + PEZ II 1 400 + PEZ III 1 400 MW). It is also the **only** offshore
floor in the caps file: 2035–2050 are blank. The model is therefore obliged to
commission the whole zone by 2030 and free to add nothing afterwards — the
inverse of the actual schedule.

What the sources say:

- **Feb 2025** — Elia postpones signing the island's **HVDC** contracts (island
  budget 3.6 → 7–8 bn EUR); reported as a ~3-year slip for that phase, which is
  the one carrying **PEZ III** and Nautilus ("from 2032"). The contracted HVAC
  phase serves PEZ I + II only.
- **Jul 2025** — the PEZ-1 tender is **withdrawn**: legal, calendar and financial
  framework judged unworkable.
- **Feb / May 2026** — relaunch misses the promised deadline; ~2 years lost;
  the delay is costed at ~400 MEUR by 2030 (EnergyVille, via Agoria).
- **18 Jul 2026** — new framework approved (two-sided CfD, no strike-price cap,
  construction window **48 → 60 months**, bid preparation ≥ 6 months plus a fixed
  5-month evaluation). Still awaiting Council of State review and EC state-aid
  clearance; relaunch planned late Sept / early Oct 2026.
- Island phase 1 (**MOG II**) must be operational by **1 Oct 2031** — no wind
  farm can export before its grid connection exists.
- The government now frames security of supply as "from 2035"; PATHS2050 asks for
  the zone operational by 2035; commentary states the park "will no longer
  contribute in time" to the 2030 EU 42.5 % target, with supply-security concerns
  in 2030–2032.

Arithmetic on the framework's own parameters — relaunch late 2026 → bids mid
2027 → award ~late 2027 → up to 60 months of construction, gated by the island in
Oct 2031 — puts **first PEZ-I power in 2031–2032 at the earliest**, the full
700 MW around 2032–33, PEZ II after that and PEZ III behind the postponed HVDC.
**No new Belgian offshore capacity can be online in 2030.**

Proposed retiming (not yet implemented; improvement-plan item 11):

| `BE offwind-all` | 2030 | 2040 | 2050 |
|---|---:|---:|---:|
| now | min **5 800** | — | — |
| proposed | min = max **2 262** (standing fleet) | min **4 362** (+ PEZ I + II, the contracted HVAC) | min **5 800** (full zone) |

Points of attention:

- 5 800 is a **min**, not a max — lowering a ceiling changes nothing. Pinning
  `min = max` at 2030 is what implements "no new installations before 2030", and
  the 0.5 % `tolerance` of §5.1 keeps that collapsed corridor solvable.
- Do **not** put the full 5 800 into 2040 as a floor: PEZ III depends on an HVDC
  decision that has slipped ~3 years and is not contracted. 4 362 MW is the
  committed-infrastructure reading.
- The §2 ceiling (BEVLG `p_nom_max` = 8 000 MW) is unaffected — it is a *sea
  potential*; this finding is about *timing*. And the same "policy target used as
  a floor" pattern is worth re-checking on the neighbours (NL 12 000, FR 3 600,
  GB 50 000 → clipped to 42 636 by growth).
- Removing ~3.5 GW of cheap offshore will make **2030 look worse**: higher
  Belgian prices, more imports, more gas, a higher 2030 CO₂ dual.

Sources:
[tender withdrawn (Jul 2025)](https://www.offshorewind.biz/2025/07/01/belgium-delays-tender-for-offshore-wind-farm-in-princess-elisabeth-zone-until-2026/) ·
[new framework and 1 Oct 2031 (Jul 2026)](https://www.offshorewind.biz/2026/07/24/belgium-approves-new-tender-framework-for-first-princess-elisabeth-zone-offshore-wind-site/) ·
[construction 48 → 60 months, bid and evaluation windows](https://www.loyensloeff.com/insights/news--events/news/belgium-offshore-wind-tender-amendment-and-ventilus-permit-push/) ·
[amended plan, PEZ 1 = 700 MW](https://www.rivieramm.com/news-content-hub/belgium-amends-plan-for-princess-elisabeth-zone-offshore-wind-tender-89460) ·
[Elia postpones the HVDC contracts](https://www.elia.be/nl/pers/2025/02/20250204_elia-temporarily-postpones-signing-hvdc-contracts-for-princess-elisabeth-island) ·
[RTBF: le retard, PEZ 1 / PEZ 2 capacities](https://www.rtbf.be/article/eolien-offshore-l-extension-de-la-capacite-belge-a-pris-du-retard-11727009) ·
[La Libre: ~400 MEUR pour les ménages](https://www.lalibre.be/dernieres-depeches/2026/05/12/le-retard-dans-leolien-offshore-coutera-des-centaines-de-millions-aux-menages-TAHEAHNJEJEB3LZPNF2CKPFQ5E/) ·
[La Libre: pas lancé ce trimestre (Feb 2026)](https://www.lalibre.be/belgique/politique-belge/2026/02/26/lappel-doffres-pour-la-zone-princesse-elisabeth-ne-sera-pas-lance-ce-trimestre-UGY7F3SOSZGF7DS2H66O2EDCKI/) ·
[Vandenbulcke: tender misses the deadline](https://www.flows.be/offshore/2026/02/vandenbulcke-tender-prinses-elisabeth-eiland-mist-beloofde-deadline/) ·
[island cost, missed 2030 EU target, 2030–32 supply concerns](https://gasoutlook.com/analysis/surging-costs-cloud-outlook-for-belgian-princess-elisabeth-wind-island/) ·
[relaunch late Sept / early Oct 2026](https://www.indegazette.be/nieuwe-regels-brengen-eerste-windpark-in-prinses-elisabethzone-dichterbij/) ·
[government: supply "from 2035"](https://www.seatalk.be/techniek-innovatie/2026/04/20/belgie-zet-offshorewind-in-prinses-elisabeth-zone-opnieuw-in-beweging/) ·
[industry doubts the realisation](https://www.lavenir.net/actu/2026/01/26/par-eolien-offshore-princesse-elisabeth-les-cooperatives-citoyennes-craignent-lexclusion-lindustrie-doute-de-sa-realisation-7FOLBRB5RBFSHJSZU6JU7PV3XA/)

## 5. 2040 and 2050

**Decision.** No policy limits at all. Both bounds are calculated:

```
max(horizon) = min( land potential , growth cap )
no minimum
```

Beyond 2030 stated policy is weak evidence anyway — PPE3 stops at 2035, the
Netherlands cut its 2040 offshore target from 50 to 30-40 GW in July 2025, and
Britain has nothing legislated past 2030. Using extrapolated policy as a hard
ceiling would assume the answer; a technical potential plus a demonstrated build
rate does not.

The base year is the one exception in the other direction: **2025 is pinned to
the historical fleet** (`min = max`), so it is a calibration, not an
optimisation. Without it the model built 4 796 MW of Walloon onshore wind in a
single year. That pin needs a width — see §5.1.

### 5.1 A pinned corridor needs a stated width

`min == max` on an aggregate is an equality on a *sum* of extendable capacities,
and with `include_existing` both constraints subtract the same standing fleet.
The residual right-hand side is then a difference of near-equal large numbers:
for `BE offwind-all` at 2025 the cap is 2 262 MW against 2 261.8 MW standing, so
the model is asked to drive a sum of variables whose own bounds add to 16 000 MW
onto **0.20 MW**, from both sides. On 29 Aug the 2025 barrier stopped 3.4 % above
its own dual bound and Gurobi reported `Sub-optimal termination`.

Eighteen of the twenty two-sided groups in the 2025 column are pinned this way,
so this is the normal case, not an edge case.

**Decision.** The caps files carry a `tolerance` column giving a *relative*
corridor width per (country, carrier) row; `solve_network.corridor_tolerance`
reads it and the ceiling of a collapsed corridor is lifted to
`min × (1 + tolerance)`. The width is data because it is a statement about how
precisely a given source pins that row's fleet — not a property of the code or
the solver. A blank cell, or a caps file without the column (upstream's
`data/agg_p_nom_minmax.csv`), keeps the exact equality.

Currently every collapsed row carries **0.005**, i.e. half a percent, which is
well inside the accuracy of the capacity statistics the caps come from. At the
stock solver settings this turned the 2025 solve from `Sub-optimal termination`
(212 iter / 1985 s, 3.4 % gap) into `Optimal objective 3.51964349e+11`
(235 iter / 1895 s) — no slower, and certified. `review_run.py` reads the same
column when it checks aggregate maxima, so a fleet sitting inside
`max × (1 + tolerance)` is a pass, not an overshoot.

The same width applies to corridors that collapse while the right-hand sides are
being built rather than in the file: at 2040 `BE nuclear-all` collapses on both
the generator and the link path and is widened by its own row's value.

## 6. What this produces

### 2030 — the corridor

| node | carrier | 2025 | rate MW/yr | growth cap | land | **max** | binds | target | **min** |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|
| BE | onwind | 3 337 | 355 | 6 887 | 10 976 | **6 887** | growth | 5 000 | **5 000** |
| BE | solar-all | 9 751 | 1 571 | 25 458 | 136 591 | **25 458** | growth | 16 500 | **16 500** |
| BE | offwind-all | 2 262 | 706 | 9 325 | 8 000 | **8 000** | land | 5 800 | **5 800** |
| BEWAL | onwind | 2 359 | 251 | 4 869 | 6 500 | **4 869** | growth | 3 000 | **3 000** |
| BEWAL | solar-all | 4 088 | 658 | 10 673 | 13 000 | **10 673** | growth | 6 500 | **6 500** |
| DE | onwind | 63 608 | 4 891 | 112 518 | 487 837 | **112 518** | growth | 115 000 | **112 518** ⚠ |
| DE | solar-all | 89 829 | 15 061 | 240 439 | 1 249 280 | **240 439** | growth | 215 000 | **215 000** |
| DE | offwind-all | 9 215 | 2 289 | 32 105 | 70 000 | **32 105** | growth | 30 000 | **30 000** |
| FR | onwind | 23 105 | 1 933 | 42 433 | 968 581 | **42 433** | growth | 31 000 | **31 000** |
| FR | solar-all | 21 521 | 4 129 | 62 811 | 1 811 328 | **62 811** | growth | 48 000 | **48 000** |
| FR | offwind-all | 1 486 | 986 | 11 343 | 45 000 | **11 343** | growth | 3 600 | **3 600** |
| GB | onwind | 16 230 | 1 764 | 33 870 | 438 656 | **33 870** | growth | 29 000 | **29 000** |
| GB | solar-all | 17 879 | 4 073 | 58 609 | 980 997 | **58 609** | growth | 47 000 | **47 000** |
| GB | offwind-all | 15 916 | 2 672 | 42 636 | 80 000 | **42 636** | growth | 50 000 | **42 636** ⚠ |
| NL | onwind | 6 987 | 998 | 16 963 | 46 852 | **16 963** | growth | 10 000 | **10 000** |
| NL | solar-all | 24 035 | 3 918 | 63 217 | 170 144 | **63 217** | growth | 30 000 | **30 000** |
| NL | offwind-all | 4 748 | 1 502 | 19 773 | 50 000 | **19 773** | growth | 12 000 | **12 000** |
| LU | onwind | 227 | 56 | 786 | 2 253 | **786** | growth | 453 | **453** |
| LU | solar-all | 524 | 129 | 1 814 | 7 017 | **1 814** | growth | 1 236 | **1 236** |

⚠ **Two corridors collapse to a point**, where the national target is *above*
what 2 × the record allows: German onshore wind (target 115 000, cap 112 518) and
British offshore wind (target 50 000, cap 42 636). Those two are pinned at
maximum growth with no optimiser freedom in 2030. See §7.

The growth cap binds nearly everywhere in 2030 — land binds only for Belgian
offshore. That is the expected shape five years out: the constraint is how fast
you can build, not whether there is room.

The `BE offwind-all` **min of 5 800** in that table is now known to be
undeliverable — nothing new can be commissioned in Belgian waters by 2030
(§4.2). The row is unchanged in the shipped caps file; the retiming is
improvement-plan item 11.

### 2050 — the envelope

| node | carrier | growth cap | land | **max** | binds |
|---|---|---:|---:|---:|---|
| BE | onwind | 21 087 | 10 976 | **10 976** | land |
| BE | solar-all | 88 286 | 136 591 | **88 286** | growth |
| BE | offwind-all | 37 577 | 8 000 | **8 000** | land |
| BEWAL | onwind | 14 907 | 6 500 | **6 500** | land |
| BEWAL | solar-all | 37 013 | 13 000 | **13 000** | land |
| DE | onwind | 308 158 | 487 837 | **308 158** | growth |
| DE | solar-all | 842 879 | 1 249 280 | **842 879** | growth |
| DE | offwind-all | 123 665 | 70 000 | **70 000** | land |
| FR | onwind | 119 744 | 968 581 | **119 744** | growth |
| FR | solar-all | 227 969 | 1 811 328 | **227 969** | growth |
| FR | offwind-all | 50 771 | 45 000 | **45 000** | land |
| GB | onwind | 104 430 | 438 656 | **104 430** | growth |
| GB | solar-all | 221 529 | 980 997 | **221 529** | growth |
| GB | offwind-all | 149 516 | 80 000 | **80 000** | land |
| NL | onwind | 56 869 | 46 852 | **46 852** | land |
| NL | solar-all | 219 944 | 170 144 | **170 144** | land |
| LU | onwind | 3 022 | 2 253 | **2 253** | land |
| LU | solar-all | 6 974 | 7 017 | **6 974** | growth |

The two limits divide the work cleanly:

- **Offshore is land-bound everywhere** — the §2 marine-spatial-plan ceilings are
  the operative limit, which is the intent.
- **Onshore and solar are growth-bound in the large countries** (DE, FR, GB) and
  land-bound in the small, dense ones (BE, BEWAL, NL, LU). Also the intent:
  France is not short of farmland, it is short of decades.
- **Wallonia reaches its PNEC/EDORA ceilings** — 6 500 MW onshore and 13 000 MW
  ground-mounted solar — but now on a trajectory (2 359 → 4 869 → … → 6 500)
  instead of jumping to the ceiling in 2025.

Relative to the 26 Aug run, the neighbours tighten substantially: German onshore
wind 365 018 → 308 158 MW, British 181 886 → 104 430, French 145 412 → 119 744,
Dutch 46 852 → 46 852 (unchanged, already at the land bound). The 2050 CO₂ dual,
import prices and congestion rent all move with that.

## 7. Open questions

3. ~~**`BEWAL low voltage` maps to country `BE`**~~ — settled. `add_CCL_constraints`
   now groups on `(bus location, carrier)` (§9.1), so the Walloon rooftop fleet is
   covered by whichever row names it. Rooftop is no longer 0 MW either: the
   base-year split of §9.3 plus the TIMES share pin give BEWAL 1.8 / 4.6 / 10.8 /
   12.1 GW of rooftop across the four horizons.
4. ~~**The Belgian 2030 offshore floor (5 800 MW) is not deliverable**~~ —
   implemented. `BE,offwind-all` is `min = max = 2 262` in 2025 **and** 2030;
   the Princess Elisabeth Zone becomes a 4 362 MW floor in 2040 and 5 800 MW in
   2050. Both floors are slack in practice — the model builds to the 8 000 MW
   land/sea ceiling in 2040.
5. **The envelope is duplicated across three `agg_p_nom_minmax_*` files** that now
   differ in only 2 of 54 rows (the nuclear caps). Nothing checks them against
   each other, and `build_common_parameters.py` manages only the demande-haute
   one. Proposed fix — scenario values as override files layered on the master
   table — in [`scenario-handling-proposal.md`](scenario-handling-proposal.md).
   **Not implemented.**
6. **DE 2030 onshore wind, 115 GW, is a collapsed corridor** — the national
   target sits above the growth cap, so §5.1's `tolerance` machinery lets the
   target win. It still sets the 2030 European price signal, and the run of
   2026-09-07 reproduces it exactly (115.00 GW). *Accept the target, or let the
   growth cap win?* Meeting decision, no code.
7. ~~**The Walloon biogas figure has no citation**~~ **Settled 2026-10-01.**
   4.0 TWh in 2040 and 6.9 in 2050 are a cap agreed between ICEDD and Valbiom
   and applied to **both** TIMES and PyPSA. It is a maximum on total Walloon
   biogas, sustainable and unsustainable. TIMES-consistent by construction: the
   30 Sep central export sits on it (4.000 / 6.93 TWh).
   2025/2030 stay at the Valbiom 8.3 TWh. Production in those years is roughly
   known and will not approach it, so the non-monotonic trajectory constrains
   nothing. See [`biogas.md`](biogas.md) §3.1.
8. **Two pellet-import channels describe the same physical flow** (§9.5) and
   only one may be active. `solid biomass import` (store + link, 4.0 / 4.0 /
   4.5 / 6.0 TWh, Bioenergy Europe) is **off**; `solid biomass transported`
   (`e_sum_max` 2.0 / 2.0 / 2.25 / 3.0 TWh, Valbiom) is the single channel,
   chosen because it is written as a Walloon potential rather than one plant's
   projection. Valbiom / ICEDD to confirm.
9. **European onshore wind halves after 2030, and fixed-tilt PV vanishes.**
   Measured on the 2026-09-07 run — DE onwind 63.9 → 115.0 → 92.0 → 63.2 GW,
   FR 23.2 → 31.0 → 21.4 → **8.4 GW** (36 % of today's fleet), NL 7.0 → 16.2 →
   24.2 → 19.8; and `solar` (fixed-tilt ground) is **exactly 0.00 GW in every
   country in 2050** while `solar-hsat` and `solar rooftop` grow. Both are
   consistent with the 25-year lifetimes that reached the model with `788cc75a`
   (`onwind` 30 → 25 y, PV 40 → 25 y): the standing fleet retires inside the
   horizon and myopic foresight re-picks the cheapest sub-carrier with no memory
   of what stood there. **This is the European price signal that drives every
   Walloon investment decision**, so it is not a neighbour-country footnote.
   Until it is settled: report *total* wind and *total* PV, never the
   sub-carriers, and do not publish a neighbour-country wind trajectory.
   *Decision needed: are the 25-year lifetimes intended here?*
10. **The BEWAL 2025 onshore-wind fleet has two sources** (§9.4). The Walloon
   Energy Balance pin (1 560 MW) currently wins over PyPSA-Eur's IRENASTAT
   land-potential split (1 694 MW). If ICEDD prefers the other reading, move the
   pin and switch `electricity.baseyear_reconcile_forced_build.scale_standing_fleet`
   back off.

## 8. Files

| File | Role |
|---|---|
| `config/input_parameters_for_models.csv` | the assumptions of record — 2025 base year and 2030 corridor floor, with `source` and `note` per row. 57 rows, down from 152 once the ceilings became calculated. |
| `data/walloon/agg_p_nom_minmax_<scenario>.csv` | generated from the above by `scripts/build_common_parameters.py --write`. Three values per row: 2025 min, 2025 max, 2030 min — plus a hand-maintained `tolerance` column, the per-row corridor width of §5.1. |
| `data/walloon/custom_potentials.csv` | offshore per-node ceilings (§2) and the Walloon PNEC/EDORA potentials |
| `data/walloon/res_build_rates.csv` | IRENA annual records, generated by `scripts/walloon_scripts/build_res_build_rates.py --network <2025 net>`. Committed rather than fetched at solve time: `add_CCL_constraints` runs on the cluster, where IRENASTAT has neither internet nor a cache. Refresh when IRENA publishes. |
| `config/config.walloon.yaml` | `solving.agg_p_nom_limits.growth_multiplier` (2.0) and `build_rates_file` |
| `scripts/solve_network.py` | `res_growth_allowance()` and its use in both branches of `add_CCL_constraints`; the floor-over-ceiling precedence of §4.1; `corridor_tolerance()` / `widen_collapsed_corridors()` / `_widen_against()` for §5.1 |
| `test/test_corridor_tolerance.py` | guards §4.1 and §5.1, including regressions pinned to the shipped caps file |
| `scripts/walloon_scripts/check_res_envelope.py` | validates the stored overrides against this design; `test/test_res_envelope.py` runs it over every scenario |

### Reproducing the inputs

```bash
python scripts/walloon_scripts/build_res_build_rates.py \
    --network resources/<prefix>/<run>/networks/base_s_adm___2025.nc
python scripts/build_common_parameters.py --check
python scripts/walloon_scripts/check_res_envelope.py \
    data/walloon/agg_p_nom_minmax_demande_haute.csv
```

---

## 9. Aggregate-cap machinery: five traps, and the base year

Retired here on 2026-09-08 from the 27 Aug / 1 Sept meeting worklist
(`docs/temporary_improvement_plans.md`, deleted; recoverable with
`git show 64d084c4:docs/temporary_improvement_plans.md`). The B- and item-
numbers cited in the code refer to that worklist and are kept as labels.

### 9.1 A region row used to detach that region from **every** parent row (B1)

`add_CCL_constraints` collected the level-0 index of the whole caps file and
rewrote `n.buses.country` for any bus whose *name* was in that set — carrier-
and horizon-blind. The first-ever `BEVLG` row (`BEVLG,nuclear-all`, `87552368`)
therefore removed Flanders from **every** `BE,*` row: 2025 built the full 8 GW
Belgian offshore potential against a 2 262 MW pin, and 2030 came back
`infeasible_or_unbounded` five times because Elia's whole 10 GW solar remainder
landed on Brussels.

**Fixed 2026-09-03.** The group key is `(bus location, carrier)` looked up
against the caps index, falling back to the bus's own country; the bus table is
never mutated, so solved networks keep real ISO codes. Guard:
`test/test_ccl_region_rows.py` (6 cases, 4 of which fail on the old code).

**How to apply.** Region rows are only needed where a region genuinely differs
from its parent — never hand-split a national target across regions, the
remainder arithmetic does it. After any caps edit, check realised `p_nom_opt`
*per node*, not just that the CSV parses. `check_res_envelope.py` polices
`BEVLG` and `BEBRU` rows on the same design as the modelled countries and
rejects a resurrected hand-split.

### 9.2 A generator `max` still caps only the extendable tranche

In `add_CCL_constraints`, the `include_existing` branch subtracts existing
capacity from the RHS for *minima* and for *link maxima*, but **not** for
generator maxima. Under myopic foresight the cap therefore resets at every
horizon. Diagnostic: the extendable tranche equals the cap **exactly** while the
total exceeds it. `review_run.py` level 4.1 compares against the total.

### 9.3 The base-year PV fleet had to be split before the TIMES share could bind (B5, item 8)

IRENASTAT delivers the historical fleet labelled entirely `solar` (utility),
while about two thirds of it is rooftop. Imposing a *share* on that fleet
demands gigawatts of new rooftop inside a corridor of megawatts.
`electricity.baseyear_pv_split` therefore relabels **1 770 MW** of the standing
BEWAL vintages (newest first) as non-extendable `solar rooftop` on
`BEWAL low voltage` (`data/walloon/baseyear_pv_split.csv`), alongside the
2 668 MW `solar-all` 2025 pin. 2025 is differentiated by *capacity*; the TIMES
share (`data/walloon/times_pv_rooftop_share.csv`) binds from 2030. Guards:
`test/test_baseyear_pv_split.py`, `test/test_rooftop_share.py`.

`rename_solar` maps `solar rooftop` **into** `solar-all`: the Elia numbers in
the caps file are *total* PV, and `res_build_rates.csv` derives the regional
split from that total. Taking rooftop out of the group unpins the base year.

> The share file is extracted from the `.vd` by hand and **is not a declared
> output of any rule**. When `sector.times_file` changes, re-extract it —
> the 2026-09-07 run shipped a file extracted from the previous export and
> over-allocated rooftop PV by up to 0.20 GW.

### 9.4 The base-year fleet is reconciled onto the measured pin (F7)

`add_existing_renewables` splits one IRENASTAT **country** total across a
country's nodes by `p_nom_max / p_nom_max.sum()` — remaining *land potential*,
not where the turbines stand — and Wallonia has the most free land in Belgium.
Every other country's 2025 onwind pin is the model's own fleet; BEWAL is the
only row sourced independently (the Walloon Energy Balance), which is why it was
the only one that broke.
`electricity.baseyear_reconcile_forced_build.scale_standing_fleet` (default
**false** — it rewrites historical capacity) scales the standing vintages pro
rata onto the pin: ×0.9207 on BEWAL's 2005–2020 bins. Both the flag and the caps
file are declared on `rule add_existing_baseyear`; reading them from
`snakemake.config` left the brownfield network stale and the change silently
inert.

### 9.5 Walloon biomass and biogas potentials

`data/walloon/custom_potentials.csv`, in GWh/an, stored as `e_sum_max` (MWh) on
annual-energy generators — **never read their `p_nom` as an annual potential**.

| BEWAL | 2025 | 2030 | 2040 | 2050 | source |
|---|---:|---:|---:|---:|---|
| `solid biomass` | 11 749 | 11 749 | 11 749 | 11 749 | Valbiom 9 222 (woody/agricultural) **+ 2 527 sludge** — see §9.7 |
| `solid biomass transported` | **0** | **0** | **0** | **0** | ICEDD `4a4116aa`: no solid-biomass imports in the central scenario |
| `solid biomass import` (off) | 4 000 | 4 000 | 4 500 | 6 000 | Bioenergy Europe — see §7.8 |
| `biogas` | 8 300 | 8 300 | 4 000 | 6 900 | Valbiom (2025–2030, loose ceiling); 2040–2050 an ICEDD–Valbiom cap on **total** biogas, applied in TIMES and PyPSA — see [`biogas.md`](biogas.md) §3.1 |

Two defects, both fixed 2026-09-05 (F8). `update_BEWAL_potentials` wrote the
remainder `potential − upstream` onto the unsustainable generator (correct) and
then overwrote the sustainable one with the **full** potential, so BEWAL entered
every solve with `2 × potential − upstream`; the same block also grew the
Europe-wide `unsustainable biomass limit` without removing BEWAL's previous
contribution. And `solid biomass import` and `solid biomass transported` are two
estimates of the same pellet flow — 2040 used both, 6.75 TWh against a
documented 2.25.

> **The EU-wide `biomass limit` binds in every horizon and is what actually
> rations biomass**, not these regional rows. In the 2026-09-07 run its shadow
> price runs −47 / −39 / −30 / **−1 087** EUR/MWh, and in 2050 the whole
> European potential is consumed by exogenous industrial demand, leaving 61.9
> TWh of regional `e_sum_max` unused (BEWAL 4.45 of 9.22). A slack Walloon row
> in 2050 is therefore *not* a Walloon statement. See
> [`ccs_alignment.md`](ccs_alignment.md) §13 for the mechanism.

### 9.6 The solid-biomass budget: why a horizon stalls, and how to check it before the barrier

The Walloon bus `BEWAL solid biomass` is shared by the biomass-boiler heat pin
(soft), rigid industry demand (hard) and optional consumers (CHP, liquids,
methanol — ~0 whenever biomass is scarce). Three failure modes, three
signatures:

1. **Hard infeasibility** — rigid industry fuel alone exceeds total supply.
   The LP is empty; `solve_network.py` answers with `compute_infeasibilities()`,
   a Gurobi IIS that ran 13 h without finishing on the 2040 network
   ([`heat-softlink.md`](heat-softlink.md) §8.7).
2. **Boundary stall** — the 2026-09-07 2030 case
   ([log](logs/2026-09-07_scen_demande_haute_2010_1h_stalled.md)): the budget
   lands within a fraction of a percent of the cap, the optimal face is
   near-degenerate, and the barrier crawls (402 iterations, sub-optimal
   termination). It prints `large rhs` / `large bounds` warnings and looks like
   numerics; it is not.
3. **Silent relaxation** — the boiler pin is soft (`profile.penalty`), so if
   supply covers industry but not the boiler, the solve "succeeds" with the pin
   partly undelivered and the heat electrified instead. TIMES-consistency is
   lost without an error; `RELAXATION_WARN_SHARE` (0.02) is the tripwire.

**Anatomy of the budget** (all BEWAL, TWh). Supply is the domestic
`solid biomass` potential plus the transported import cap. > **Both numbers
changed on 2026-09-12 and every figure in this subsection is the pre-change
one** — the potential is now **11 749** (sludge folded in) and the import cap is
**0** (ICEDD). The method below is unchanged and still the one to use; for the
current budget read [§9.7](#97-sludge-and-the-end-of-imports--the-2026-09-12-rebalance).
Historically the potential was 9 222 flat and the import cap ran
`e_sum_max` 2.000 / 2.000 / **2.125** / 2.250 / **2.625** / 3.000 —
the 2035/2045 steps being the `hold → interp` flip of `50f95de0`. Since F8 the
sustainable generator keeps its upstream value and the unsustainable one takes
the remainder, so the two sum to the potential; the pre-solve report
(`_biomass_report` in `scripts/walloon_scripts/times_heat_profiles.py`) sums
per-generator `e_sum_max` on the bus. Demand is the boiler fuel
(`energies["biomass boiler"] / 0.855`) plus industry fuel, which is the TIMES
industry figure divided by ~0.9 for the industry-CC capture penalty — not a
rule of thumb: on the solved 2030 network 4.522 / 0.9 = 5.024 TWh exactly.

The report prints one line per horizon in
`results/<run>/logs/*_python.log` **before the barrier starts**:

> `biomass boiler profile needs ~5.049 TWh of solid biomass at BEWAL solid
> biomass, whose own supply caps at 11.222 TWh (imports excepted) …`

and warns whenever the boiler alone claims more than 50 % of domestic supply.
That line is the instrument: read it for every new or tight horizon as soon as
its job starts, not after hours of queue.

**How to check without solving.** The line replicates exactly from prepared
artefacts, which is what caught the 6 222 episode below: boiler heat is
`share × E_PyPSA_heat` (TIMES share from the constrained decentral rows of
`heating_targets_{year}.csv` times the decentral heat load, including the
static agriculture `p_set` — use `decentral_heat_buses()` and
`decentral_heat_load()` from `scripts.walloon_scripts`, not the TIMES TWh
column); industry is the `solid biomass` category of
`wallon_demands_{year}.csv` divided by 0.9; supply is the two
`custom_potentials.csv` rows. Calibration against the code's own printout:
2030 predicted 4.810 vs printed 4.786 (<1 %), 2040 exact, and the live 2025
line of the 5-year run matched the prediction to three decimals
(2.284 / 11.222).

**Worked example — the 9 222 → 6 222 episode, 2026-09-09** (historical: both
the supply columns and the demand rows below predate the 2026-09-12 rebalance of
§9.7; kept because the *method* is what this example teaches).** `50f95de0` cut the
domestic potential to 6 222 on a double-counting rationale (Valbiom's 9 222
was read as including the separately-counted imports). The offline check,
before any solve was queued:

| horizon | demand (boiler + industry) | supply @9 222 | margin | supply @6 222 | margin |
|---|---:|---:|---:|---:|---:|
| 2025 | 2.28 + 5.50 = 7.79 | 11.222 | **+3.43** | 8.222 | +0.44, stall-risky |
| 2030 | 4.81 + 5.02 = 9.83 | 11.222 | **+1.39** | 8.222 | −1.61 |
| **2035** | 4.74 + 5.55 = 10.30 | 11.347 | **+1.05** | 8.347 | −1.95 |
| 2040 | 5.05 + 5.58 = 10.63 | 11.472 | **+0.84** | 8.472 | −2.16 |
| **2045** | 4.87 + 5.59 = 10.46 | 11.847 | **+1.39** | 8.847 | −1.61 |
| 2050 | 0.10 + 4.83 = 4.93 | 12.222 | +7.29 | 9.222 | +4.29 |

Under 6 222 every horizon 2030–2045 would have been 1.6–2.2 TWh short —
30–40 % forced relaxation of the boiler pin — and 2025 sat at +5 %, the exact
knife-edge that stalled 2030 a week earlier. Reverted to 9 222 the same
morning (`--write`, `--check` passed, 6 rows). Two independent strikes against
6 222 beyond the arithmetic: TIMES itself burns 8.0–8.7 TWh domestic in
2030/2040 with zero imports, so a 6.222 domestic cap contradicts the soft link;
and the 2026-09-07 production run (same demands, 9 222) served every pin with
1.3–1.7 TWh to spare. Note the restored margins are still tighter than that
precedent at 2035 (+1.05) and 2040 (+0.84) — both new-or-tight horizons keep
the read-the-budget-line instruction from §9.6's second paragraph.

### 9.7 Sludge and the end of imports — the 2026-09-12 rebalance

Two facts arrived from ICEDD on the same day and interact:

1. **The solid-biomass import potential is 0.** `4a4116aa` set
   `solid biomass transported` to zero in every horizon. This is TIMES-consistent
   — `IMPBIOPEL` never activates, and Wallonia *exports* 3.33 TWh of pellets in
   2025 — so the row had no TIMES counterpart to begin with.
2. **Sludge is outside the Valbiom solid-biomass total.** The 9 222 GWh is
   woody and agricultural biomass only.

Taken together they broke the balance, because **the PyPSA demand charged
against that pool does include sludge**:
`TIMES_PyPSA/data/extraction_rules.csv` lists commodity `BIOSLU` and the process
group `Fuel Tech - Waste Renewable (IND)` inside the industry `solid biomass`
category, and TIMES routes **1.568 TWh/a** of sludge to `INDSLU00`.

Supply fell from 11.222 to 9.222 TWh while demand kept counting sludge:

| horizon | boiler fuel | industry fuel | demand | supply 9 222 | supply 11 749 |
|---|---:|---:|---:|---:|---:|
| 2025 | 2.84 | 5.50 | 8.34 | +0.89 | **+3.41** |
| 2030 | 5.44 | 5.03 | 10.47 | **−1.25** | **+1.28** |
| 2040 | 5.53 | 5.58 | 11.11 | **−1.89** | **+0.64** |
| 2050 | 1.70 | 4.59 | 6.28 | +2.94 | **+5.47** |

(Boiler fuel = PyPSA decentral heat load × the TIMES share of
`heating_targets_{year}.csv` ÷ 0.855; industry = the `solid biomass` row of
`wallon_demands_{year}.csv` ÷ 0.9. Both recomputed on
`scen_central_v01_260911_1109.vd`; the boiler term is ~14 % above the 2026-09-07
export because the new `.vd` raises the decentral biomass share — 0.173 vs 0.153
in 2030, and 0.065 vs 0.004 in 2050.)

A 1.2–1.9 TWh shortfall in 2030 and 2040 would **not** have stopped the run. The
boiler pin is soft, so the solve "succeeds" with 20–35 % of it undelivered and
the heat silently electrified — failure mode 3 of §9.6, the one with no error
message. `RELAXATION_WARN_SHARE` (0.02) would have flagged it only after the
solve.

**Fix.** The pool now carries the whole Walloon sludge resource, so supply and
demand count the same fuels: 9 222 + **2 527** = **11 749 GWh/a**. The 2 527 is
`MINBIOSLU` `VAR_FOut`, flat in every period. Deliberately excluded: `BIOSLUH`
(0.704 TWh, methanation feedstock → biogas, not solid biomass) and `BIOBOU`
(0.024 Mt, unmapped).

**2040 is the tight horizon at +0.64 TWh (5 % headroom)** — read the pre-solve
budget line for it as §9.6 instructs, before trusting the result.

**Open with ICEDD.** PyPSA cannot keep sludge and wood apart on one bus, so
adding sludge to the pool also lets the optimiser burn it in boilers, whereas
TIMES puts 1.568 TWh in industry and 0.959 TWh in power. The alternative —
dropping `BIOSLU` from the industry extraction — would instead understate
industry fuel against TIMES. Confirm which they prefer.

## 10. Onshore wind full-load hours: TIMES 1 885 h vs PyPSA ~2 300–2 425 h (administration question, 2026-09-16)

**Question received from the administration.** TIMES-WAL uses 1 885 equivalent
full-load hours (FLH) for Walloon onshore wind; recomputing PyPSA-Wal's own
result as `production / installed capacity` gives ~2 307 h — a **+22 %** gap.
The Walloon energy-balance figure for 2024 is, if anything, *below* TIMES'
1 885 h. Two hypotheses were raised: (a) the weather year (2010) is
particularly favourable to wind; (b) PyPSA does not distinguish the ageing
existing fleet (older, shorter, lower-CF turbines) from new-build, whereas the
real fleet-average FLH is dragged down by the former.

**Verdict: (b) is confirmed as the dominant mechanism; (a) is ruled out — the
weather year moves the number by ~5 % and, if anything, in the wrong
direction.**

### 10.1 The weather year is not the explanation

`scripts/walloon_scripts/compare_weather_years.py` holds a fixed fleet and only
swaps the weather year, which isolates this effect cleanly. Its own output
([`docs/figures/weather_year_BEWAL_2050.md`](figures/weather_year_BEWAL_2050.md))
shows Wallonia's wind yield on the **same fleet** is *lower* in 2010 than in
2013 (14.97 vs 15.76 TWh, **−5.1 %**). Recomputing the BEWAL onwind resource
capacity factor directly from the on-disk atlite profiles confirms it at node
level:

| resource profile | mean p_max_pu | FLH |
|---|---:|---:|
| `resources/.../profile_adm_onwind.nc` (2010, shipped) | 0.2628 | 2 302 h |
| `resources/walloon_2013/.../profile_adm_onwind.nc` (2013) | 0.2769 | 2 425 h |

2013 is the *better* wind year at BEWAL, by ~5 %. The reported gap against
TIMES is +22 %, an order of magnitude larger and the opposite sign of what
"2010 is optimistic" would predict. Weather-year choice is real (§ the figure
above; see also [`docs/five_year_periods.md`](five_year_periods.md) and
[`instructions.md`](../instructions.md) "Selecting the weather year") but it
is not what is driving this discrepancy.

### 10.2 PyPSA applies one modern turbine curve to the whole fleet, existing and new alike

`config/config.default.yaml:227` sets
`renewable.onwind.resource.turbine: Vestas_V112_3MW` — hub height 80 m, a
turbine model commercialised around 2011 — and nothing in
`config/config.walloon.yaml` or `config/config.walloon_5y.yaml` overrides it
for BEWAL. `scripts/build_renewable_profiles.py` *can* take a
`{build_year: turbine_model}` mapping (a vintage-specific power curve), but
every config in this repo passes a plain string, so the rule produces exactly
**one** `p_max_pu` time series per node/carrier — no vintage axis at all.

More importantly, `scripts/add_existing_baseyear.py:376-390` gives the
**standing (brownfield) fleet the identical profile**, copied verbatim from
the base-year extendable generator:

```python
name_suffix_by = f" {resource_class} {generator}{suffix}-{baseyear}"
p_max_pu = n.generators_t.p_max_pu[capacity.index + name_suffix_by]
...
n.add("Generator", ..., p_max_pu=p_max_pu.rename(columns=n.generators.bus),
      build_year=grouping_year, ...)
```

So the 2005, 2010, 2015 and 2020 Walloon onshore-wind vintage bins — real
turbines that are on average shorter, smaller-rotor and lower-CF than a V112 —
are all credited with the same resource as a hypothetical brand-new one. No
`correction_factor` compensates: it is `1.0` for `onwind` in every config
checked (it is only ≠ 1 for the offshore carriers, `0.8855`, which is
unrelated).

This is directly observable on a solved network — the BEWAL onwind resource
FLH is flat regardless of how old the fleet behind it is:

| horizon | BEWAL onwind fleet | resource FLH (`mean(p_max_pu)×8760`) | actual FLH (`p/p_nom_opt`) |
|---|---:|---:|---:|
| 2025 | 1 568 MW, 84 % pre-2020 | 2 302 h | 2 299 h |
| 2030 | 3 977 MW | 2 302 h | 2 274 h |
| 2040 | 6 500 MW | 2 302 h | 2 258 h |
| 2050 | 6 500 MW | 2 302 h | 2 252 h |

(`results/walloon/scen_central`; the small and growing gap between the resource
and actual columns is curtailment, not a vintage effect — see § run-review
5.4.) The 2025 base-year fleet, 84 % of which predates 2020, gets exactly the
same 2 302 h as the fully-new 2050 fleet. The infrastructure to do otherwise
already exists — `existing_capacities.grouping_years_power` creates one
`Generator` per vintage bin precisely so lifetime/retirement can be tracked
per cohort — it is simply not used to vary the resource.

### 10.3 The 2 300–2 425 h figure is not a PyPSA artefact in isolation

Cross-checking against the Walloon planning bodies' own numbers
(`config/input_parameters_for_models.csv`, the `BEWAL onwind p_nom_max` row,
sourced to PNEC/EDORA): *"la Wallonie est sur la bonne trajectoire pour
atteindre son objectif de production de 6 200 GWh éoliens onshore annuels"*
against the same source's ~2 700 MW near-term capacity figure implies
**6 200 000 / 2 700 ≈ 2 296 h** — i.e. EDORA/PNEC's own planning assumption for
*future* Walloon onshore wind is essentially the same number PyPSA reports
(2 296 vs 2 302–2 425 h). PyPSA is not inventing an optimistic number; it is
correctly reproducing the FLH of a modern turbine fleet. The mismatch with
TIMES is not "PyPSA is wrong", it is **TIMES's 1 885 h being a
backward-looking, all-vintages-blended average and PyPSA's number being a
forward-looking, all-new-turbine average**, applied uniformly across the
entire fleet including the pre-2020 tranche that TIMES (correctly) still
prices at the lower, observed rate.

### 10.4 To do

- **This document previously carried no discussion of onshore wind FLH at
  all**; the `docs/run-review-checklist.md` §5.4 "22–27 %" expected range
  (≡ 1 927–2 366 h) is itself unsourced and simply brackets the same
  modern-turbine figure — it will not catch this issue because it is
  calibrated to the same assumption that causes it. Consider re-deriving that
  range from an explicit, cited fleet-average target instead of a plausibility
  band centred on the atlite output.
- **Not urgent to fix for new build** — PyPSA-Eur correctly wants a modern
  turbine's CF for capacity added from here on, which is the economically
  relevant question for investment decisions.
- **Worth fixing (or at least flagging clearly) for the existing/base-year
  fleet**, whose reported energy is what a reader will naturally compare
  against ICEDD's observed 2024 Walloon energy balance. Two options, neither
  implemented:
  1. Apply a lower `correction_factor` (or an explicit older-turbine curve, e.g.
     an 80 m/2 MW-class model) specifically to the pre-2020 `grouping_year`
     bins in `add_existing_baseyear.py`, calibrated to land on ~1 885 h.
  2. Leave the mechanics as-is but state explicitly, in every place this
     number is reported (run-review checklist, Explorer, cabinet slides),
     that **PyPSA's Walloon onshore-wind FLH is a new-turbine figure applied to
     the whole fleet**, not a TIMES-comparable blended-fleet average, so the
     two numbers answer different questions and should not be plotted as if
     they measure the same thing.
- No code change made yet — this section documents the finding for the
  administration's question and for whoever picks up the fix.

