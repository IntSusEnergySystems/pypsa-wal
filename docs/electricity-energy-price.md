# Energy component of Walloon electricity bills, from PyPSA

**Question (22 Oct 2026).** TIMES-WAL builds electricity bills as energy + network + taxes,
and reproduces today's bills. Its energy part is its commodity price over 120 timeslices,
which is too coarse to see integration costs. The plan is to take the energy part from
PyPSA's hourly prices instead, and keep TIMES's network and tax components. That means
taking the grid costs out of PyPSA's dual.

**Where this fits.** This note covers the energy component. How it combines with
ICEDD's decomposition of the TIMES delivery cost, and with a PyPSA distribution
component, into bills is in [`electricity-bills-plan.md`](electricity-bills-plan.md).

**Two groups are kept apart throughout** (revised 22 Oct after review):
* **standard bills** — what a household, a business or an industry is billed for;
* **heat pumps, resistive heating and EV charging** — end uses that are not part of the bill
  a user pays. They belong to heating and mobility costs, and enter a bill only for a user
  who owns one, as that end use's own volume times its own price.

No column mixes the two.

**Run.** The central of 19 Oct 2026:
* *Where:* S3 `test/pypsa_raw_results/20261019_walloon_scen_central/`; local copy
  `results/_aws_review/20261019_walloon_scen_central`.
* *Settings:* commit `940fd473`, NIC6, 1 h, weather 2010, all four horizons optimal.
* *TIMES export:* `scen_central_v1_3gw_261019_1910.vd`, the TIMES run of ICEDD's bill
  workbook, so prices and TIMES volumes share one vintage.
* *Model:* the batch-3 model ([log](logs/2026-10-18_cabinet_batch_20261017_2010_1h.md) on
  `origin`), with ICEDD's nuclear parameters of 19 Oct.
* *Earlier version:* until 22 Oct this note used the 17 Oct central (9 Oct export). Its energy
  prices are within 1 €/MWh of these; its 2050 import-cap dual was 12.7 €/MWh, not 5.4.

**Script.** [`scripts/walloon_scripts/export_energy_prices.py`](../scripts/walloon_scripts/export_energy_prices.py)
writes three files in the run's `csvs/`:

| file | content |
|---|---|
| `electricity_energy_prices_eur2025.csv` | **the handover table** (§0): recommended basis, `bill_*` columns then `enduse_*` columns, TIMES periods, €2025/MWh |
| `electricity_profile_factors.csv` | the alternative (option B, D10): each column's price divided by the baseload price |
| `electricity_energy_prices.csv` | every price basis, profile and diagnostic, EUR2025 and EUR2021, with TIMES's own prices |

---

## 0. Summary

**The numbers.** All prices are €2025/MWh, the unit of ICEDD's bill decomposition. TIMES
values are converted with TIMES's own currency factor (D8). The basis is the Belgian zonal
HV price with the BEWAL import-cap dual taken out, weighted by each profile's hourly
consumption. Periods marked * are interpolated.

| period | **bills:** households & services | **bills:** industry & agriculture (baseload) | **bills:** all users | **end use:** heat pumps | **end use:** resistive heating | **end use:** EV charging |
|---|---:|---:|---:|---:|---:|---:|
| 2025 | 105.6 | 105.1 | 105.4 | 109.5 | 108.8 | 104.9 |
| 2030 | 119.9 | 118.6 | 119.4 | 143.9 | 140.9 | 113.5 |
| 2035* | 108.9 | 107.9 | 108.5 | 126.4 | 123.9 | 102.7 |
| 2040 | 97.9 | 97.3 | 97.6 | 109.0 | 107.0 | 92.0 |
| 2045* | 108.6 | 106.4 | 107.4 | 141.4 | 136.9 | 101.5 |
| 2050 | 119.2 | 115.4 | 117.1 | 173.8 | 166.8 | 111.0 |

* *Households & services* is PyPSA's `electricity` load: TIMES's non-heating residential and
  services electricity (appliances, lighting, cooling, data centres, cooking) plus rail.
* *All users* is the volume-weighted total of the standard bills.

PyPSA volumes and their energy cost on this basis:

| 2025 / 2030 / 2040 / 2050 | TWh | bn €2025/a |
|---|---|---|
| standard bills | 17.8 / 21.0 / 34.1 / 43.7 | 1.87 / 2.51 / 3.32 / 5.12 |
| heat pumps + resistive heating | 2.4 / 2.8 / 5.6 / 6.5 | 0.26 / 0.40 / 0.61 / 1.12 |
| EV charging, all road electricity | 0.7 / 4.9 / 12.8 / 17.3 | 0.07 / 0.56 / 1.17 / 1.92 |

**Five findings.**

1. **What was taken out.**
   * *Distribution.* For the standard household and services profile, the LV-bus price is
     11–13 €2025/MWh above the HV price: 6–7 of distribution capacity rent and 5–6 of
     losses.
   * *Import cap.* The BEWAL import-cap dual adds 0 / 0 / 2.8 / 5.4 €2025/MWh to the
     Walloon nodal price.
   * *Congestion.* Congestion inside Belgium moves the Walloon price by at most 1.4 against
     the zonal one. (§1, D2–D4)
2. **For the bill a user pays, the profile effect is small.**
   * In PyPSA, households & services pay +0.5 / +1.3 / +0.6 / +3.8 €2025/MWh over
     baseload (factor 1.00–1.03). Industry is flat by construction.
   * TIMES gives the same consumption 0 to +0.6.
   * So on the standard bills, PyPSA's hourly resolution changes the energy price by
     3 % at most. What changes the bill is the price level (finding 4).
3. **The integration effects are in the end uses priced on their own.** Over baseload:
   * *Heat pumps:* +4 / +25 / +12 / +58 €2025/MWh in PyPSA, 0 to +3.7 in TIMES.
     Resistive heating is similar. Two-thirds of the 2050 premium is the level of the EU
     CO₂ dual (673 €/t). At TIMES's ETS value the premium would be +20 (§3.5).
   * *EV charging (all road):* a discount of 0.2–5.3 in PyPSA against 1.5–9.3 in TIMES.
   * *The grid:* heat pumps also see three times the distribution capacity rent per MWh
     of a standard household (18–19 against 6–7 €2025/MWh). That is a network cost,
     which a flat volumetric tariff does not see either. (§3.3, D5)
4. **The price level moves much more than the shape, and CO₂ drives most of it.**
   PyPSA's households & services price minus TIMES's is +40 / +37 / −23 / +55 €2025/MWh
   (baseload: +40 / +37 / −23 / +51). The two models price CO₂ differently (§3.5):
   * *CO₂ in the price.* It makes up 32 / 58 / 36 / 86 €2025/MWh of PyPSA's price, against
     0 / 23 / 53 / 26 in TIMES.
     * PyPSA's part includes the national caps (28 €/MWh in 2030) and the shadow price of
       the EU sequestration limit (22 in 2050).
     * TIMES's part is its ETS price (91 / 120 / 298 / 128 €2025/t), paid by the gas
       plants that set its price.
   * *At TIMES's ETS value*, PyPSA is +46 / +18 / +26 / +3 above TIMES. The CO₂ values
     account for −6 / +20 / −49 / +52 of the gap. The rest is the price-setting mix: gas
     sits behind PyPSA's price more often.
   * *Without emission pricing*, the two prices are within 8 €/MWh in 2025–2040. In 2050
     PyPSA is 17 above, all of it the sequestration shadow price.
   * *Hydrogen.* PyPSA's price also carries the European hydrogen economy (125 €/MWh H₂ in
     2050).

   Replacing the level brings all of this into TIMES's bills. (D7, D10)
5. **2025 is off in both models.** The observed Belgian day-ahead average for 2025 is about
   **82.6 €/MWh**. PyPSA gives 105.1 €2025/MWh (+27 %) and TIMES 65.3 (−21 %). Do not
   replace the 2021–22 base years, and do not use 2025 as a calibration point. (D9)

**Recommendation.**
* *Standard bills.* Option B (TIMES's own price × PyPSA's profile factor) leaves TIMES's
  energy price almost unchanged (factors 1.00–1.03). The full replacement (option A, the
  `bill_*` columns) changes it by the level gap of finding 4. That is a change of price
  scenario, not an integration-cost correction. Take it only if the team considers PyPSA's
  level the better estimate. In that case gas bills must follow PyPSA's CO₂ and fuel prices
  too.
* *Heat pumps and EV.* The `enduse_*` columns, or their factors on TIMES's level, carry the
  integration effect TIMES misses. Use them for heating and mobility costs. Add them to a
  bill only for a user type defined as owning the appliance. The 2050 heat-pump factor
  depends on the CO₂ value: 1.51 with PyPSA's, 1.31 with TIMES's ETS value (§3.5).
* *Checks needed at ICEDD:* the volume each bill uses (standard consumption, net of
  self-consumption or not), losses, the CRM levy, green certificates and the supplier
  margin (§5).

---

## 1. What PyPSA's price contains

Each Belgian region has two electricity buses: the HV bus (`BEWAL`) and the LV bus
(`BEWAL low voltage`). Between them is the `electricity distribution grid` link: two legs,
efficiency 0.95, one shared and extendable `p_nom`.

* **HV bus:** generators, interconnectors and 70 % of industry.
* **LV bus:** the household and services load, the rest of industry, agriculture,
  inflexible EV charging, heat pumps, resistive heaters, rooftop PV and home batteries.

The flexible EV share charges through `BEV charger` links from the LV bus.

The two duals relate as follows:

* **LV price** = HV price / 0.95 + distribution capacity rent. The rent is non-zero only in
  peak hours: 1 hour in 2025 and 2030, about 460–490 in 2040 and 2050. Over the year it
  recovers the distribution annuity (41.4 €/kW/a, [network costs](network-costs-review-20260928.md) E5).
* **BEWAL HV price** = Belgian zonal price + intra-Belgian congestion and losses
  (`transmission_losses: 2`) + **the import-cap dual**. The import cap
  (`import_limit_BEWAL`) bounds BEWAL's annual net imports, so its dual raises the BEWAL
  price by the same amount in every hour.
* **Inside every price:** fuel, VOM, the EU and national CO₂ duals of emitting plants,
  scarcity rents that pay for capacity, and the value of electricity in other sectors
  (H₂, heat).

**Decomposition for the standard household and services profile**, consumption-weighted,
€2025/MWh:

| step | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| BEWAL LV price | 117.0 | 133.0 | 111.3 | 138.2 |
| − distribution capacity rent | −6.8 | −6.8 | −6.1 | −5.9 |
| − distribution losses | −5.5 | −6.2 | −4.6 | −6.2 |
| = BEWAL HV price | 104.7 | 120.0 | 100.6 | 126.1 |
| − import-cap dual | 0 | 0 | −2.8 | −5.4 |
| = BEWAL HV, cap out | 104.7 | 120.0 | 97.8 | 120.7 |
| ± nodal → Belgian zonal | +0.9 | −0.1 | +0.1 | −1.5 |
| **= Belgian zonal HV, cap out (exported)** | **105.6** | **119.9** | **97.9** | **119.2** |

**The removed distribution component depends on the profile** (€2025/MWh, rent + losses):

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| households & services | 6.8 + 5.5 | 6.8 + 6.2 | 6.1 + 4.6 | 5.9 + 6.2 |
| heat pumps | 19.0 + 5.7 | 19.0 + 7.6 | 18.5 + 5.7 | 18.0 + 9.4 |
| resistive heating | 15.2 + 5.7 | 15.2 + 7.4 | 14.8 + 5.6 | 14.7 + 9.0 |
| EV charging | 5.9 + 5.5 | 5.2 + 5.8 | 4.3 + 4.2 | 4.7 + 5.7 |

Heat pumps run in the hours that size the distribution grid. If their electricity is billed
at a flat volumetric network tariff, that tariff undercharges them by about 12 €/MWh against
the standard profile.

For reference, `bill_harmonisation.py`'s zonal price keeps the import-cap dual in (D4).

---

## 2. Decisions

Each decision gives the options, the choice made and the size of the effect. Every
alternative is in `electricity_energy_prices.csv`, so a choice can be reversed without
re-running.

**D1. Which run.**
* *Choice:* the central of 19 Oct. It is coupled to the TIMES run ICEDD's bill workbook uses
  (`scen_central_v1_3gw_261019`).
* *Options not taken:* the 17 Oct central (9 Oct export) and the 18 Oct batch
  (`*_261016_1710` exports).
* *Other scenarios:* their 19 Oct runs are on S3 too (`20261019_walloon_scen_*`). The script
  works on any results tree.

**D2. Voltage level: HV, not LV.**
* *Why:* the LV price contains two grid items:
  * the distribution capacity rent, 6–7 €2025/MWh for the standard profile and 18–19
    for heat pumps (§1). It is the annuity of the distribution grid, recovered in peak
    hours, so it would be billed twice next to TIMES's network component;
  * the losses, 5–6 €2025/MWh.
* *Choice:* export the HV price per MWh consumed, **without losses**.
* *Basis for the losses choice:* in Wallonia the DSOs buy the losses and recover them in
  the distribution tariff (87 M€ of loss purchases, [network costs](network-costs-review-20260928.md) E7).
* *For ICEDD:* TIMES puts its losses in the commodity price instead. Its ELCLOW marginal is
  the ELCHIG one divided by 0.984 × 0.973 × 0.968 = 0.927.
  * If ICEDD's bill applies the energy price at the delivery commodity, and the kept
    network component does **not** contain losses, multiply the exported prices by
    TIMES's own factors: **1.016** (ELCHIGG), **1.045** (ELCMED), **1.079** (ELCLOW).
  * If the network component does contain them, use the exported prices as they are.
  * Either way, count losses once.

**D3. Transmission: Belgian zonal price, not the Walloon nodal price.**
* *Why:* Belgium is one bidding zone. Congestion inside it is relieved by redispatch,
  which Elia's tariff pays for, so it belongs to the network component.
* *Method:* each hour, the three Belgian HV prices are averaged, weighted by the final
  withdrawals of each node (HV loads plus what its LV grid buys).
* *Effect:* the Walloon nodal price, cap out, differs from the zonal price by −0.9 / +0.2 /
  −0.1 / +1.4 €2025/MWh for the standard bills. Weighting by the LV inflow only, as
  `bill_harmonisation.py` does, changes the result by less than 0.1.
* *What the zonal price still contains:* cross-border congestion, which is part of a real
  zonal price. Transmission investment is not in either price: existing lines are sunk,
  and new ones are paid by congestion rents. So no Elia cost is hidden in the export.

**D4. The import-cap dual: taken out.**
* *What it is:* the cap bounds BEWAL's annual net imports at TIMES's own net imports (6.47
  and 10.0 TWh in 2040 and 2050). It is a consistency device between the two models, and
  a self-sufficiency policy, not a market price. In a Belgian zone, such a policy would be
  paid through support to Walloon generation, not through the energy price.
* *Effect:* 2.8 and 5.4 €2025/MWh in 2040 and 2050. Billed through the energy price, it
  would cost 95 and 236 M€/a on the standard bills, or 146 and 364 M€/a with heat pumps
  and EV.
* *Choice:* report it as a candidate support levy (σ in the bill identity of
  [network costs §8.1](network-costs-review-20260928.md)), not as energy.
* *Inconsistency to note:* `bill_harmonisation.py` (group B1) keeps about a third of it,
  BEWAL's weight in the zonal average.

**D5. Standard bills and end uses priced on their own.**

*The rule.* A user's bill covers that user's standard consumption. Heat pumps, resistive
heating and EV charging are priced as separate end uses:
* they are heating and mobility costs (TIMES's indicators also count home charging as
  transport);
* only the users who own them pay for them;
* their hourly profiles differ from the standard consumption by more than anything else in
  the export (§3.3).

A composite "households incl. heat pumps and EV" price would describe no actual user. A
bill for a user type that owns one is built by addition:

> energy cost = V<sub>standard</sub> × p<sub>bill</sub> + V<sub>heat pump</sub> × p<sub>heat pump</sub> + V<sub>EV</sub> × p<sub>EV</sub>

using that user type's own volumes.

*The PyPSA profiles* (BEWAL):

| column | profile |
|---|---|
| `bill_households_services` | the `electricity` load on the LV bus. It is scaled to TIMES's `total electricity residential` + `total electricity services` + cooking + rail, which excludes electric heating and EV charging. One shape for residential and services |
| `bill_industry_agriculture` | flat: PyPSA's industry (HV and LV) and agriculture loads are constant, so this is the baseload price |
| `bill_all_users` | the volume-weighted total of the two |
| `enduse_heat_pumps` | electricity drawn by rural and urban decentral heat pumps (option B′ pinned heat × COP, weather 2010) |
| `enduse_resistive_heating` | decentral resistive heaters |
| `enduse_ev_charging` | all road electricity: inflexible EV load (Elia curves) + `BEV charger` flow (smart share), cars and trucks alike |

*Excluded from every column:* district heating, which the heat network buys (0.4 TWh), and
home batteries, which sit behind the meter.

*How the TIMES side is classified the same way* (`times_end_use`, by `Aggregation Level 2`
of TIMES_PyPSA's `mapping_processes.csv`). The consumers of RSDELC and COMELC fall into:
* households & services: `residential other`, `residential cooking`, `commercial other`
  and `Commercial data centres` (19.1 TWh in 2050, which with 0.6 TWh of rail matches
  PyPSA's 19.6);
* heat pumps (4.7 TWh);
* electric heaters (0.5 TWh);
* home and work EV charging (6.95 TWh).

All road electricity adds TRAELC00 (trucks, LCVs, rail; 10.9 TWh) to home and work charging.

*Mapping to the TIMES fuel techs:* RSDELC00 and COMELC00 feed all four groups, so their
volumes cannot be billed at one price. In 2050:
* the end uses behind them total 31.2 TWh: standard consumption 19.1, heat pumps 4.7,
  heaters 0.5, charging 6.95. Another 0.2 TWh goes into home batteries;
* the fuel techs buy only 19.4 TWh from the grid. Rooftop self-consumption supplies the
  rest.

The standard bill must use the standard-consumption volume. INDELC00 and AGRELC00 map to
the baseload column. TRAELC00 maps to EV charging.

**D6. Scarcity hours: kept.**
* *Why:* PyPSA has no capacity market or reserve constraint. Peak capacity is paid by the
  few hours priced above its running cost. Taking them out would drop adequacy from the
  energy cost.
* *Size:* the part of the price above 500 €/MWh adds 1.4 (2030) and 2.6 (2040)
  €2025/MWh to the standard bills, and 2.5 and 4.8 to heat pumps.
* *Robustness:* the 2040 maximum (12 987 €/MWh zonal) is one hour whose height differs
  between near-identical runs (8.6–13.9 k€/MWh at BEWAL, review R6). That is worth about
  ±1 €/MWh.
* *Double-counting risk:* Belgium's CRM is financed through Elia's tariffs since 2025
  ([Lexgo](https://www.lexgo.be/nl/nieuws-en-publicaties/7616-the-crm-takes-shape)). If
  TIMES's kept network or levy component contains it, adequacy is paid twice.

**D7. CO₂ shadow prices: kept, measured in §3.5.**
* *The duals in each price* (€2025/t):

  | | 2025 | 2030 | 2040 | 2050 |
  |---|---:|---:|---:|---:|
  | EU cap | 77 | 93 | 117 | 673 |
  | national cap, BEWAL | – | 85 | 27 | 0 |
  | national cap, BEVLG | – | 142 | 28 | 0 |
  | national cap, BEBRU | – | 130 | 20 | 0 |

  The national caps cover all sectors, power included, so their duals reach the
  electricity price.
* *Size in 2030*, for a new CCGT at BEWAL (€2025/MWh):

  | cost of a new BEWAL CCGT | €2025/MWh |
  |---|---:|
  | fuel + VOM | 70.4 |
  | + EU CO₂ dual | 102.2 |
  | + national CO₂ dual | 131.3 |
  | same plant in Flanders, all duals | 149.9 |

  In 2030 the Flemish price sits at 150–160 €/MWh, the cost of a Flemish CCGT with both
  duals, in 2 040 hours. The Walloon price sits at 125–140 €/MWh in 1 476 hours.
* *What a real market would do:* the power sector is in the ETS, so national targets would
  not be priced into the wholesale market. TIMES works that way: its ETS price is 91 /
  120 / 298 / 128 €2025/t, and its non-ETS dual (205 in 2030, 3 940 in 2050) does
  not reach electricity.
* *Choice:* kept in the handover. Taking the national component out for good needs a
  re-solve with ETS-only pricing.
* *Order of magnitude*, measured at the solved dispatch for households & services (§3.5):
  * EU and national caps: 32 / 58 / 36 / 64 €2025/MWh in 2025 / 2030 / 2040 / 2050, of
    which the national caps are 0 / 28 / 3 / 0;
  * the sequestration limit: another 22 in 2050.

  A **decision for the team** (D10).

**D8. Currency.** Everything is €2025, PyPSA's unit and the unit of ICEDD's bill
decomposition.
* *TIMES values* (M€2021/PJ) are converted with TIMES's own `G_CUREX` (M€2025 → M€2021 =
  0.8516, i.e. 1 €2021 = 1.174 €2025), as the workbook does.
* *Not used:* the HICP factor of `config/common_parameters_meta.yaml` (1.222). The two
  differ by 4 % ([plan](electricity-bills-plan.md) §2).
* *First version:* until 22 Oct the handover table was in EUR2021 with the HICP factor.

**D9. Periods.**
* *Solved:* 2025, 2030, 2040 and 2050.
* *Interpolated:* 2035 and 2045, linearly. A 5-year chain has never been solved, and the
  2040 dip (biogas block, 2040 knife-edge) makes linear interpolation crude.
* *Not covered:* 2021 and 2022. Keep TIMES's calibrated values there.
* *2025 is not a calibration point.* PyPSA's 2025 price stays between 1.6 and 148 €/MWh,
  with gas setting most hours. The observed 2025 had 519 negative-price hours and averaged
  82.6 €/MWh ([Electricity Maps](https://www.electricitymaps.com/grid-in-review-2025/belgium)).
  PyPSA's 2025 should not replace an observed 2025 bill.

**D10. Level or shape.** The handover table (option A) replaces TIMES's level and shape at
once. Two of the drivers of the level gap have nothing to do with time resolution:
* the CO₂ values, TIMES's ETS price against PyPSA's cap duals (§3.5);
* European sector coupling.

Option B transfers the shape only:

> p = p<sub>TIMES, time average</sub> × k, with k = p<sub>PyPSA, column</sub> / p<sub>PyPSA, baseload</sub>

* *Factors* (`electricity_profile_factors.csv`):

  | | 2025 | 2030 | 2040 | 2050 |
  |---|---:|---:|---:|---:|
  | households & services | 1.00 | 1.01 | 1.01 | 1.03 |
  | standard bills, all users | 1.00 | 1.01 | 1.00 | 1.01 |
  | heat pumps | 1.04 | 1.21 | 1.12 | 1.51 |
  | resistive heating | 1.04 | 1.19 | 1.10 | 1.45 |
  | EV charging | 1.00 | 0.96 | 0.95 | 0.96 |
* *What option B leaves out:* the part of integration costs that raises the whole level
  (adequacy and storage paid by every MWh). TIMES's 120 timeslices see little of it.
* *Additive or multiplicative:* the file also gives the additive version. Prefer the factor:
  the profile premium scales with the price level.

A third option, from §3.5, is PyPSA's price restated at TIMES's ETS value. It keeps
PyPSA's hours and price-setting mix under TIMES's CO₂ policy: 111 / 100 / 147 / 68 €2025/MWh
for households & services. It is a first-order estimate and is not in the handover table.

---

## 3. Results

### 3.1 Handover table

See §0. The file also flags the interpolated rows.

### 3.2 Price basis, standard bills of all users, €2025/MWh

| basis | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| **Belgian zonal HV, cap out (exported)** | **105.4** | **119.4** | **97.6** | **117.1** |
| Belgian zonal HV, cap in | 105.4 | 119.4 | 98.4 | 118.8 |
| BEWAL HV, cap out | 104.5 | 119.5 | 97.5 | 118.6 |
| BEWAL HV, cap in (raw dual) | 104.5 | 119.5 | 100.3 | 124.0 |
| BEWAL LV (raw dual) | 116.2 | 131.8 | 110.4 | 135.5 |

### 3.3 Premium over a flat load: TIMES against PyPSA, €2025/MWh

* PyPSA: zonal HV price.
* TIMES: ELCLOW marginal weighted by the group's timeslice flows, minus the same for
  AGRELC00, which is flat. Groups as in D5.

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| **standard bill: households & services**, PyPSA | +0.5 | +1.3 | +0.6 | +3.8 |
| standard bill: households & services, TIMES | +0.4 | +0.4 | +0.6 | 0.0 |
| **end use: heat pumps**, PyPSA | +4.4 | +25.3 | +11.7 | +58.4 |
| end use: heat pumps, TIMES | +3.7 | +0.2 | 0.0 | +0.6 |
| **end use: resistive heating**, PyPSA | +3.7 | +22.3 | +9.7 | +51.4 |
| end use: resistive heating, TIMES | +2.2 | −0.1 | −0.3 | +1.1 |
| **end use: EV charging, all road**, PyPSA | −0.2 | −5.1 | −5.3 | −4.4 |
| end use: EV charging, all road, TIMES | −1.5 | −2.9 | −9.3 | −8.0 |
| end use: EV home and work charging only, TIMES | −3.4 | −5.7 | −18.1 | −20.6 |
| *self-consumption effect: residential grid purchases (RSDELC00), TIMES* | *+2.4* | *+3.4* | *+8.5* | *+9.3* |

**Why TIMES gives heat pumps no premium.** Its winter price is flat: the same gas plant
sets it in most winter timeslices (86.1 €2025/MWh in 72 of the 120 in 2050). It is lower only in summer
middays, and can fall to 0 there.

**Why TIMES's EV discount is larger.** TIMES charges cars in those zero-price slices; its
trucks (TRAELC00) are flat. In PyPSA, only the smart share of the fleet shifts
(`bev_dsm_availability` 0.07 in 2030, 0.18 from 2040). The rest follows Elia's charging
curves.

**The last row is not an end-use effect.** RSDELC00 buys from the grid in 84 of 120
timeslices in 2050. In the sunny slices, rooftop PV covers residential demand, so the grid
purchases that remain fall in dearer hours. The same holds for any bill whose volume is net
of self-consumption. PyPSA's columns are per MWh consumed (gross), and PyPSA has no
prosumer split to measure it (§4).

### 3.4 Levels: PyPSA against TIMES (19 Oct export), €2025/MWh

| | 2025 | 2030 | 2035 | 2040 | 2045 | 2050 |
|---|---:|---:|---:|---:|---:|---:|
| PyPSA baseload (zonal HV, cap out) | 105.1 | 118.6 | 107.9* | 97.3 | 106.4* | 115.4 |
| TIMES ELCHIG, time average | 65.3 | 82.0 | 97.9 | 120.1 | 132.7 | 64.2 |
| TIMES ELCHIG, consumption-weighted | 65.3 | 79.8 | 95.0 | 121.6 | 136.9 | 66.6 |
| TIMES households & services (ELCLOW, incl. losses) | 70.8 | 88.8 | 106.2 | 130.2 | 143.3 | 69.3 |
| TIMES INDELC00 (ELCHIGG + ELCMED), = workbook IND | 65.7 | 77.4 | 94.4 | 123.0 | 135.9 | 66.5 |
| TIMES TRAELC00 / AGRELC00 (ELCLOW, flat) | 70.4 | 88.4 | 105.7 | 129.6 | 143.1 | 69.3 |

The TIMES rows reproduce ICEDD's workbook exactly: RSDELC00 72.8 / 91.9 / 108.3 / 138.1 /
161.6 / 78.6, the workbook's residential energy at the connection point.

TIMES's own trajectory peaks in 2045 and falls back in 2050, and ICEDD should document
why. PyPSA's dips in 2040, for the reasons recorded in the run log.

### 3.5 CO₂ in the price: PyPSA against TIMES, €2025/MWh

The two models put CO₂ into the price differently:
* *TIMES* has an exogenous ETS price, paid by the gas plant that sets the electricity
  price. Its non-ETS cap does not reach electricity.
* *PyPSA* has caps only: the EU cap, the national caps (which cover power, D7), the BEWAL
  capture cap and the EU sequestration limit.

Set side by side as they are, the two price levels mix CO₂ policy with everything else.
`price_co2_decomposition.py` splits both.

**How PyPSA's price is split.**
* *Relations.* Every dispatch variable strictly inside its bounds ties together the prices
  of the buses it touches. This holds for links, generators, stores, pumped hydro and AC
  lines.
  * With the CO₂ duals alone as inputs, these relations give the CO₂ part of every price
    they reach.
  * With the full costs as inputs, they must give back the solved prices. That is the
    hour-by-hour check.
* *What it measures.* The duals times the emissions behind the price, at the solved
  dispatch. A gas plant at the margin passes on η⁻¹ × its CO₂ intensity × the dual, and
  storage carries that into the hours it discharges. It is not the price that a world
  without CO₂ caps would have.
* *Coverage.* The three Belgian prices are rebuilt within 1 €/MWh in 85 / 43 / 28 / 36 % of
  the households & services energy (2025 / 2030 / 2040 / 2050). The other hours carry
  duals that the relations cannot follow: heat pins, biomass limits, storage chains left
  undetermined.
* *The other hours* get the mean of the rebuilt hours in the same price decile. The rebuilt
  hours are not a random sample: in 2040 they are the cheaper hours (80 against
  98 €/MWh), in 2050 the dearer ones (157 against 119). The simpler method, scaling the
  rebuilt hours' CO₂ share to the year, gives totals within 5 €/MWh (31.6 / 60.4 / 38.8 /
  90.5).
* *Like for like.* The EU and national caps are the counterpart of TIMES's ETS price. The
  capture and sequestration caps stay with the rest of the price, as the value of captured
  CO₂ stays in TIMES's.

**How TIMES's price is split.** In each timeslice the HV price is compared with the unit
cost of every gas-fired producer. That cost counts:
* gas at its marginal;
* VAROM;
* ETS emissions at the ETS marginal;
* captured CO₂ at its marginal.

Where a plant matches within 2 %, the slice's CO₂ part is that plant's ETS cost. Elsewhere
it is 0.

**The split, households & services, HV prices.**

| €2025/MWh | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| **PyPSA price** | 105.6 | 119.9 | 97.9 | 119.2 |
| EU cap (dual €/t: 77 / 93 / 117 / 673) | 31.7 | 30.3 | 33.4 | 63.7 |
| national caps | 0 | 28.1 | 2.8 | 0 |
| sequestration limit | 0 | 0 | 0.3 | 22.1 |
| price without the EU and national caps | 73.9 | 61.5 | 61.7 | 55.5 |
| emissions behind the price, t/MWh | 0.41 | 0.32 | 0.29 | 0.09 |
| **TIMES price** (ELCHIG) | 65.6 | 82.4 | 120.7 | 64.2 |
| ETS cost of the gas plant setting it (ETS €2025/t: 91 / 120 / 298 / 128) | (0) | 23.4 | 53.4 | 25.7 |
| price without ETS | 65.6 | 59.0 | 67.3 | 38.5 |
| consumption in gas-set timeslices | 0 % | 61 % | 56 % | 66 % |
| **PyPSA at TIMES's ETS value** | 111.2 | 100.3 | 147.0 | 67.7 |

The capture cap contributes 0. The flat profile is within 4 €/MWh of these values. The end
uses are in `price_co2_components.csv`.

PyPSA minus TIMES:

| €2025/MWh | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| as solved | +40 | +37 | −23 | +55 |
| PyPSA at TIMES's ETS value | +46 | +18 | +26 | +3 |
| explained by the CO₂ values (first row − second) | −6 | +20 | −49 | +52 |
| both without emission pricing | +8 | +2 | −6 | +17 |

**Reading.**
1. **CO₂ is a third to two-thirds of PyPSA's price:** 32 / 58 / 36 / 86 €/MWh. TIMES has
   0 / 23 / 53 / 26.
   * *2030.* Half of PyPSA's CO₂ part is the national caps (28 €/MWh). A market with power
     in the ETS would not price them (D7).
   * *2050.* The EU dual is all in the dearer half of the hours. The cheapest five price
     deciles carry no CO₂ at all; the dearest four carry 44–234 €/MWh. Another 22 €/MWh is
     the shadow price of the EU sequestration limit, passed on by plants with capture at
     the margin.
2. **The CO₂ values explain most of the level gap in 2030–2050.** At TIMES's ETS value:
   * the 2030 gap halves (+37 to +18);
   * the 2040 gap changes sign (−23 to +26), because TIMES's 298 €/t is far above PyPSA's
     117 €/t;
   * the 2050 gap almost closes (+55 to +3), because PyPSA's 673 €/t is far above TIMES's
     128 €/t.

   The remainder is the price-setting mix. At equal CO₂ value, gas sits behind PyPSA's
   price more often, and TIMES's 2025 price is not set by gas at all.
3. **Without emission pricing, the two models are close in 2025–2040** (+8 / +2 / −6). In
   2050 PyPSA is 17 above, all of it the sequestration shadow price. Without that shadow
   price, PyPSA is 5 below TIMES.
4. **One end-use premium depends on it: the 2050 heat-pump premium.** At TIMES's ETS
   value, the factor over baseload drops from 1.51 to 1.31, and the premium from +58 to
   +20 €/MWh. Two-thirds of the premium is the EU dual's level in the winter hours heat
   pumps buy in. The other factors move by 0.02 at most (EV charging 0.95–0.97).

**Limits.**
* *First order.* "PyPSA at TIMES's ETS value" keeps PyPSA's dispatch and investment. With
  298 €/t in 2040, PyPSA would burn less gas, and its price would rise less than shown.
* *Coverage.* 2030–2050 rest on 28–43 % of the hours plus the decile fill. In 2050 the
  two middle deciles (49–80 €/MWh) have almost no rebuilt hours. Depending on what they
  carry, the flat profile's sequestration part is 15–28 €/MWh and its CO₂ total 75–89.
* *TIMES's CO₂ part is a lower bound.* A slice not matched to a gas plant gets 0, even
  where storage or trade carries a gas-set price into it. PyPSA's split follows those
  chains.
* *TIMES 2025.* No slice matches a gas plant, so TIMES's 2025 CO₂ part is not identified.
* *TIMES's captured CO₂* stays in its price without ETS. It is 0 unless a plant with
  capture sets the price.

---

## 4. Limitations

**What the price is.**
* It is the shadow price of a linear programme: perfect competition, perfect foresight
  within the year, no market power, no load shedding.
* The duals come from the barrier method without crossover (`BarConvTol` 1e-5). That is
  fine for annual averages. A single hour can sit anywhere on a degenerate optimal face.
* It is a long-run price in each horizon: extendable capacity recovers its cost. Floors
  lower the price, and their missing money is a support need:
  * the TIMES rooftop floor: 74 and 110 M€/a in 2030 and 2040 (17 Oct review, R2);
  * the nuclear minimums (`bill_harmonisation.py` group S).

  Caps raise the price above cost: onshore wind is at its potential in 2040 and 2050.
* Its CO₂ part is measured at the solved dispatch, directly in 28–85 % of the hours and by
  price decile in the rest (§3.5).

**What the price is not.** The following are not in the price and must stay in, or be
added to, the TIMES components:
* ancillary services, balancing, imbalance;
* the supplier margin and fee;
* green-certificate quota costs, which on Walloon bills sit inside the supplier's energy
  block.

**Profiles.**
* **One weather year (2010, cold).** The heat-pump premium depends on cold spells. A
  milder year gives a smaller premium. No multi-year runs exist.
* **Residential and services share one shape**, and that shape is PyPSA-Eur's standard
  load curve. Data centres are 6.9 of the 19.6 TWh in 2050 and run flat in reality. So the
  true household & services profile is flatter, and its small premium is, if anything,
  overstated.
* **EV charging uses car charging curves for trucks too.** Trucks and vans are 10.4 of
  the 17.3 TWh in 2050.
* **Heat-pump hours are pinned** to TIMES shares × PyPSA's heat-load shape (option B′).
* **No split between prosumers and non-prosumers.** LV is one regional bus, with no local
  congestion. The self-consumption effect on billed volumes (§3.3) cannot be measured in
  PyPSA.

**Coupling.**
* The replacement is ex post. TIMES chose its technologies with its own price, and at
  174 instead of 70 €2025/MWh in 2050 its heat pumps would look less attractive.
  Consistency needs the price fed back into TIMES, then one more PyPSA run.
* The export is per scenario. The numbers hold for the 19 Oct central. A scenario with a
  different import cap, CO₂ path or nuclear fleet has its own.

**Robustness of this run.** The 17 Oct review's caveats apply to the same model. The
19 Oct run has no critical review of its own yet (batch-3 log §6):
* 2040 ground PV is interior (R4b);
* 2050 rooftop and BEWAL batteries move with the cost path (R2);
* the 2040 scarcity hour is not stable (R6).

---

## 5. To settle with ICEDD

1. **The bill volume.** Which volume does each bill use?
   * RSDELC00 and COMELC00 mix standard consumption with heat pumps and EV charging, and
     are net of self-consumption.
   * The standard bill needs the standard-consumption volume (19.1 TWh in 2050, D5).
   * Heat pumps and EV need their own volumes.
2. **The quantity being replaced.** Which TIMES quantity is the energy part of the bill?
   EQ_CombalM at ELCHIG, or at the delivery commodity? This decides the losses factor
   (D2).
3. **The content of the kept mark-ups.** Do they contain:
   * losses;
   * the CRM levy;
   * green certificates;
   * the supplier margin?

   This decides the double counting (D2, D6, §4).
4. **Option A or B.** If A, the gas bills should be repriced with PyPSA's CO₂ and gas
   prices (D7, D10).
5. **The `G_YRFR` timeslice durations.** They are needed to confirm the time averages
   derived from AGRELC00 (§6).
6. **The self-sufficiency cost** (import-cap dual, D4): does it belong in a bill?
7. **Transport electricity.** TRAELC00 has no `Cost_Act` mark-up. Do trucks and rail pay
   no network or tax component in the TIMES bills?
8. **The TIMES price path.** Is the fall from 2045 to 2050 meant?
   * The ETS value TIMES applies drops from 368 to 109 €2021/t, because the 2050 bound on
     net ETS emissions binds (dual 314 €2021/t).
   * A plant at the margin pays the second value.

---

## 6. Side findings

* **TIMES's HV and import prices are equal, but imports do not set them** (corrected
  23 Oct; the first version said the HV price *was* the import price).
  * `EQ_CombalM(ELCHIG)` equals `EQ_CombalM(ELCIMP)` in every timeslice, because the
    import/export transfer is free both ways.
  * Imports run in few slices: `IMPELCHIG` in 24 of 120 in 2050, plus offshore wind
    (`IMPELCOFFWINBE`).
  * In most winter slices a gas plant sets the price, ETS cost included (§3.5).
* **TIMES timeslice durations can be recovered.** AGRELC00 and TRAELC00 have the same
  shape, constant within each season, so their shares stand in for `G_YRFR` (to be
  confirmed with ICEDD, item 5).
* **`bill_harmonisation.py` compares across currencies and weightings:**
  * it sets PyPSA EUR2025 against TIMES EUR2021 without conversion. Its +17–21 % gas-price
    gap is the currency factor (17 % with TIMES's `G_CUREX`, 22 % with HICP): in €2025 the two
    gas prices are within 5 %;
  * it averages TIMES prices over timeslices without weights;
  * it ignores TRAELC00;
  * its zonal price keeps a third of the import-cap dual.

---

## 7. Reproduction

```bash
aws s3 sync s3://intervectoriel/test/pypsa_raw_results/20261019_walloon_scen_central/ results/_aws_review/20261019_walloon_scen_central --exclude "html/*" --exclude "explorer/pypsa/*" --exclude "explorer/strategy/*" --exclude "graphs/*" --exclude "benchmarks/*"
```

```bash
python scripts/walloon_scripts/export_energy_prices.py results/_aws_review/20261019_walloon_scen_central --vd results/_aws_review/20261019_walloon_scen_central/explorer/times/scen_central_v1_3gw_261019_1910.vd
```

* *Runtime:* about 4 minutes. It reads the four networks and the `.vd`.
* *Finding the `.vd`:* the script takes `sector.times_file` from the run's config, falls
  back to `../TIMES_PyPSA/data/`, or uses `--vd`.
* *Classifying TIMES end uses:* the script reads `mapping_processes.csv` from the `.vd`'s
  folder or `../TIMES_PyPSA/data/`, and falls back to process names.
* *Guard:* the script warns if a load or link on the BEWAL HV or LV bus is not attributed
  to a profile, so a new consumer cannot drop out silently.

The CO₂ split (§3.5):

```bash
python scripts/walloon_scripts/price_co2_decomposition.py results/_aws_review/20261019_walloon_scen_central --vd results/_aws_review/20261019_walloon_scen_central/explorer/times/scen_central_v1_3gw_261019_1910.vd
```

* *Runtime:* about 17 minutes and 2.6 GB of memory for the four horizons.
* *Outputs:* `price_co2_components.csv` (per profile), `price_co2_components_hourly.csv`
  (zonal, per hour, with the `validated` flag) and `price_co2_comparison.csv` (with TIMES).
* *Re-running the summary:* `--from-hourly` redoes the annual values from the saved hourly
  table without the decomposition, in about 2 minutes.
* *Tests:* `test/test_price_co2_decomposition.py` (toy networks: a marginal gas plant and a
  battery, scaling with the dual, an unreachable price; the decile fill).
