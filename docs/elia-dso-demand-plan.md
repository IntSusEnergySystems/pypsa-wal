# Elia's distribution-grid offtake: what it says, and how to use it

24 Dec 2026. Status: **proposal**, nothing in the model uses this data yet. Decisions needed in §6.

## 1. In short

* Elia now publishes the measured power each of about 360 stations feeds into the distribution grids, every
  2 minutes, since February 2025. It is downloaded, cleaned and placed on our 26 zones.
* It is trustworthy: it closes against Elia's own national figures, and the solar hidden behind the stations can
  be recovered from the readings alone.
* It shows three things the model gets wrong today:
  1. **Where demand sits.** 14 % of Walloon and 13 % of Flemish demand is in the wrong zone.
  2. **How much there is.** We use the raw 2010 national load: 90.4 TWh for Belgium, against 80.4 in 2025.
  3. **What shape it has.** Every zone and region follows the same 2010 national profile, which includes heavy
     industry and is too flat for distribution-level demand (peak 1.38 times the mean, against about 1.57).
* Proposal: a new zone key first (small change, most of the gain), then regional profiles. The national level is a
  separate decision, because it changes every run and every country.

## 2. The data

| | |
|---|---|
| Source | Elia open data, ODS091 "Infeed to Distribution System Operators networks", monthly archives in the Export tab. ODS090, the regular archive, is still broken |
| Period | February 2025 – November 2026 (22 files, 288 MB zipped) |
| Resolution | one reading every 2 minutes per station, MW, Belgian local time |
| Stations | 360 (185 Flanders, 139 Wallonia, 36 Brussels), with town, operator and voltage |
| Raw files | `/sylvain/mount/pypsa-wal-data/grid_be/sources/elia_ods091/` (with checksums) |
| Derived files and scripts | `/sylvain/mount/pypsa-wal-data/grid_be/elia_dso/`: hourly and 15-minute series in UTC, station table with coordinates and zone, station health, zone series |
| Context series | ODS001 (total load), ODS003 (load on the Elia grid), ODS031 (wind), ODS032 (solar), same period, in `sources/elia_context/` |

**What it measures.** The *net* flow from Elia's grid into the distribution grid: demand minus the solar, wind and
cogeneration connected below. It does not see customers connected directly to Elia (large industry).

**Energy balance, Feb 2025 – Jan 2026 (TWh).**

| | |
|---|---:|
| Net offtake of the distribution grids (this dataset, dead station included) | 32.5 |
| Load on the Elia grid (ODS003) | 57.0 |
| → customers connected directly to Elia, and grid losses | about 25 |
| Total Belgian load (ODS001) | 80.3 |
| → generation embedded below: solar 10.3, distribution wind 4.6, other (mostly cogeneration) about 8 | 23.3 |

**Checks passed.**
* A regression of each station on Elia's provincial solar output recovers the solar connected below it. Summed per
  province this gives 0.7 to 1.25 times Elia's own figure. For distribution wind: 1.04 in Wallonia, 0.80 in Flanders.
* Direct customers come out almost flat (winter/summer 1.03, 2.5–3.4 GW), at about 25 TWh. The model puts 24.8 TWh
  of flat industrial demand at high voltage in 2025. That assumption is confirmed.

**Traps, all handled in the scripts.**
* Local time: one hour is repeated in October and one is missing in March.
* 15–30 April 2026 is absent; 21 hours are missing in December 2025.
* Dead sensors. One Brussels station (Chaussée d'Anvers) reads exactly 74 MW for the whole 22 months: 0.65 TWh a
  year, 16 % of the Brussels total. Thirteen stations are frozen for more than a month. Frozen periods are masked.
* Three entries are whole networks metered as one block (Limburg 104 MW, Liège 47 MW, West Flanders 53 MW).
* A station's customers are not always in its zone. Mouscron and Bas-Warneton (82 MW) stand in Wallonia but partly
  serve West Flanders, and Huy is mostly fed from stations in the Liège zone.
* 136 of the 360 stations are not on Elia's hosting-capacity map; they are placed by town name (OpenStreetMap).

## 3. What it says about the model

### 3.1 The zone key

The zonal model spreads each region's demand with a fixed share per zone, taken from a 2019 European raster
(`hub_key: load_oth`). Measured demand (solar and wind added back, Walloon customers only):

| Zone | In use | Measured | | Zone | In use | Measured |
|---|---:|---:|---|---|---:|---:|
| **Hainaut West** | 6.1 % | **12.5 %** | | Verviers | 8.1 % | 9.0 % |
| Liège + Huy | 22.6 % | 21.3 % | | Mons | 12.3 % | 11.5 % |
| Brabant wallon | 13.8 % | 10.6 % | | North Ardenne | 3.3 % | 4.5 % |
| Charleroi | 14.1 % | 11.7 % | | South Ardenne | 5.2 % | 5.2 % |
| Namur + Dinant | 14.5 % | 13.8 % | | | | |

In Flanders, Kortrijk–Roeselare–Westhoek is 20 % against 13 % in use. Halle-Vilvoorde (8 % against 12 %) and
Antwerp (13 % against 17 %) are lower.

Energy placed in the wrong zone, averaged over the hours of a year:

| | Key in use | Fixed measured key |
|---|---:|---:|
| Wallonia | 14.0 % | 3.7 % |
| Flanders | 13.1 % | 3.8 % |

**A fixed measured key removes about three quarters of the error.** Letting the shares vary by the hour would remove
the rest, at the price of a heavier model.

### 3.2 The level

`load.fixed_year` is off and the snapshots are 2010, so every country uses its raw 2010 metered load:

| TWh | BE | DE | FR | NL | LU |
|---|---:|---:|---:|---:|---:|
| Used in every run (2010) | 90.4 | 536.9 | 512.0 | 110.5 | 6.7 |
| Measured 2025 | 80.4 | 465.7 | 434.5 | 116.9 | 4.8 |

* Wallonia is protected: its demand is rescaled to TIMES.
* **Flanders and Brussels are not.** Industry and heating are treated separately, so the whole excess (about 7 TWh)
  stays in their residential and services demand, in every horizon.
* Part of the gap is weather: 2010 was cold. That part should stay, since the wind and solar are also those of 2010.
  Great Britain is not in this comparison: the European file has no recent British data.

### 3.3 The shape

| Relative to the mean | Model (2010, national) | Measured, Wallonia | Flanders | Brussels |
|---|---:|---:|---:|---:|
| Peak hour | 1.38 | 1.57 | 1.56 | 1.50 |
| Winter | 1.10 | 1.17 | 1.18 | 1.08 |
| Summer | 0.91 | 0.88 | 0.87 | 0.95 |

(Measured profiles carried to 2010 weather, see below.) For the same energy, the model understates the peak of
Walloon distribution-level demand by about 12 %.

**The profiles can be carried to the model's 2010 weather year.** A model with hour, day type, season and temperature,
fitted on February 2025 – January 2026 and tested on the nine unseen months after, explains 85–89 % of the hourly
variation per region, with a mean error of 5–8 %. It runs 5–7 % low in 2026 for Flanders and Wallonia, so demand is
probably growing. Small zones are noisier (40–60 % for Dinant, North Ardenne, Limburg North).

## 4. Proposed integration

| Step | What | Effect | Effort | Runs affected |
|---|---|---|---|---|
| **1** | **Data builder.** Move the scripts into `scripts/walloon_scripts/build_elia_demand.py`. It writes small CSVs in the repository: station table, zone key, regional profiles. Raw data stays outside, as for the other grid sources | reproducible base for the rest | 0.5 day | none |
| **2** | **Measured zone key.** New column `load_elia` in `zone_keys.csv`, selected with `hub_key: load_elia`. Liège/Huy and Limburg are balanced within the pair, and stations serving two regions are split by operator. No change to the optimisation | misplaced demand 14 → 4 % | 0.5 day + one zonal run | zonal only |
| **3** | **Regional profiles.** Replace the 2010 national shape by the measured regional shape at 2010 weather, for the residential, services and rail demand of the three regions. Annual energy stays as it is. Heating is removed from the shape where the model supplies it separately | right peak and season; no double heating season in Wallonia | 1–2 days + one run | all |
| **4** | **National level.** Rescale the 2010 load of each country to today's level at 2010 weather | about −7 TWh in Flanders and Brussels, −10 to −15 % in Germany and France | 1 day + one run | all, and all neighbours |
| **5** | **Validation report.** Compare the 2025 results with the measurements: regional peaks (2.4 GW net in Wallonia, 5.2 in Flanders), reverse flow at midday (−0.7 and −2.1 GW), solar and wind per zone | an independent check the project does not have today | 1 day | none |
| 6 | Hourly zone shares | misplaced demand 4 → 0 % | 1–2 days, slower solves | zonal only |

**Order.** 1 → 2 → 5, then 3 and 4 together with the next batch. Step 6 only if step 5 shows zone flows that a fixed
share cannot explain.

**Tests for each step.** Annual energy per region unchanged to 0.1 % (steps 2 and 3); shares sum to 1; no missing
hours; the Walloon total still equals TIMES. For step 2, solve 2025 alone first and compare flows, prices and
corridor builds with `scen_central_zbe_h35_v4`.

**Technical notes.**
* `load.fixed_year` cannot be used for step 4: `build_electricity_demand.py` reindexes to the 2010 snapshots before
  shifting the year, which returns no data. It would also misalign weekdays and weather.
* The zone share applies to the net flow of the regional hub (demand, industry, batteries, cogeneration), not to
  demand alone (`belgian_zones.add_zone_constraints`). Industry would deserve its own key; this dataset cannot give it.
* The future growth of demand (heat pumps, cars) follows the same key as today's demand. That is an assumption.

## 5. What this data cannot do

* Industry connected directly to Elia (about 25 TWh) stays invisible. A per-zone figure from Elia would complete the picture.
* Cogeneration below the stations is not separated, so "measured demand" here is about 8 TWh below real consumption nationally.
* Less than two years of data: no trend, and one full cycle to fit on.

## 6. Decisions needed

1. **Steps 1, 2 and 5: go?** They touch only the zonal model and the checks.
2. **Step 3: for the next batch?** It changes the Walloon hourly profile, so peaks and prices, at constant annual energy.
3. **Step 4: rescale the national loads?** It corrects a real bias but moves every result, neighbours included. If yes,
   it belongs in the same batch as step 3 and the offshore ceilings (R1), so that results change once.
4. **Ask Elia** for three things: the missing half of April 2026, the years before 2025, and the annual offtake of
   direct customers per area.
