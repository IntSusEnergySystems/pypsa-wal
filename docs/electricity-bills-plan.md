# Walloon electricity bills: TIMES delivery decomposition + PyPSA integration costs (plan)

**Status (22 Oct 2026).** A plan, refined after reading ICEDD's workbook
`Pour Sylvain Décomposition coût électricité livrée €2025-MWh_runs du 19-10,.xlsx` (repo root),
with first results.
* *The workbook* has not been changed.
* *The PyPSA run* is the central of 19 Oct (S3 `test/pypsa_raw_results/20261019_walloon_scen_central/`),
  coupled to the same TIMES run as the workbook (`scen_central_v1_3gw_261019`).
* *Scripts:*
  * [`export_energy_prices.py`](../scripts/walloon_scripts/export_energy_prices.py) — energy,
    documented in [`electricity-energy-price.md`](electricity-energy-price.md);
  * [`network_cost_report.py`](../scripts/walloon_scripts/network_cost_report.py) — network
    costs, see [`network-costs-review-20260928.md`](network-costs-review-20260928.md);
  * [`export_bill_inputs.py`](../scripts/walloon_scripts/export_bill_inputs.py) — the bills.

## 0. Summary

**What the workbook is.** A decomposition of TIMES's marginal cost of the electricity
delivered to its three demand sectors. It covers 7 scenarios, 8 periods (2021–2050) and the
120 timeslices, for RSD (residential), COM (tertiary) and IND (industry). Each price splits
into:
* energy at the connection point;
* the delivery cost, i.e. TIMES's mark-up, split with CWaPE 2024 tariffs into transport,
  distribution, green certificates, surcharges and taxes;
* VAT.

Colours mark the plan: **energy at the connection point and distribution are to come from
PyPSA**, and their VAT is to be recomputed. Transport, green certificates, surcharges and taxes
stay TIMES/CWaPE.

**The method, in five lines.**
1. **Energy.** PyPSA's Belgian zonal HV price (import-cap dual out, no losses), weighted
   hour by hour by each user type's own profile. Annual values, not per TIMES timeslice
   (§4).
2. **Distribution.** PyPSA's calibrated distribution revenue requirement, losses included,
   allocated by cost causation (§5):
   * capacity costs by each end use's share of the distribution peak;
   * customer costs per connection;
   * energy-related costs per MWh.
3. **Transport, green certificates, surcharges, taxes.** From the workbook, unchanged.
   Residential VAT recomputed on the new energy and distribution values (§6).
4. **Bills per user type, not per TIMES sector.** The standard client's bill covers its
   standard consumption. Heat pumps, EV charging and rooftop PV are separate add-ons (§3).
5. **Before use, fix the workbook's withdrawal test.** It reads the wrong column (§2).

**First results, 19 Oct central.** Residential standard client (3 500 kWh, no PV, heat pump or
EV), €2025/MWh incl. VAT:

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| TIMES workbook, residential sector average | 288 | 308 | 357 | 294 |
| TIMES, residential standard client | 286 | 305 | 349 | 284 |
| **PyPSA energy + distribution by cost causation (c)** | **323** | **332** | **290** | **309** |
| PyPSA energy + distribution indexed on the system €/MWh (a) | 323 | 327 | 280 | 297 |
| PyPSA energy + distribution at constant class revenue shares (b) | 323 | 380 | 353 | 375 |

Against TIMES's standard client, the 2050 change under (c) is +25 €/MWh. It splits into:
* energy: +50 (PyPSA 119 without losses, against TIMES 69 with losses);
* distribution: −26 (63 against the frozen 89.6);
* VAT: +1.

In 2040 the change is −59: energy −32, distribution −23, VAT −3.

* *How much the allocation moves the bill:* as much as the energy price does.
* *2025:* the gap is all energy. PyPSA's 2025 price is 27 % above the observed day-ahead
  average, so 2025 should keep TIMES's or the observed energy price.

---

## 1. The workbook

### 1.1 Sheets

| sheet | content |
|---|---|
| `param` | currency factors (TIMES's `G_CUREX`: 1 €2021 = 1.1743 €2025), the CWaPE 2024 delivery components per sector (table A in €2024/GJ, table B in €2025/MWh excl. VAT), voltage connection shares (table C), VAT rates, notes |
| `data` | TIMES shadow prices (`EQ_CombalM`, €2021/GJ) of RSDELC, COMELC, INDELC and of ELCHIG, ELCHIGG, ELCMED and ELCLOW: 120 timeslices × 7 scenarios × 8 periods (a VEDA pivot) |
| `data_volumes` | per timeslice: grid withdrawal (`VAR_FOut` of RSDELC00, COMELC00, INDELC00) and final consumption (`VAR_FIn` of RSDELC, COMELC, INDELC, with self-production and EV charging, without battery charging), GWh. ANNUAL flows are spread with `G_YRFR` |
| `ELC_TVA_isolee_EUR2025_MWh` | the decomposition: one row per scenario × period × timeslice × sector, 20 160 rows, €2025/MWh |
| `cles_data` | lookup keys |

* *Scenarios* (TIMES runs of 19 Oct): central v1 3 GW and v2 4 GW, each with biomethane and
  no-CCS-CCGT variants, and 3 GW réaliste.
* *Voltage shares* (`param` table C):
  * RSD 100 % LV;
  * COM 90 % LV, 10 % MV;
  * IND 70 % HV, 30 % MV.
* *Not covered:* transport electricity (TRAELC00: trucks, vans, rail; 10.9 TWh in 2050) and
  agriculture.

### 1.2 The decomposition (one row)

* **F**, TIMES's price of the sector's electricity, equals **K + delivery cost** when the
  sector withdraws from the grid.
  * K is the energy at the connection point: TIMES's HV/MV/LV prices mixed with the
    sector's voltage shares. TIMES's grid chain is lossy and costless (ELCHIG →0.984
    ELCHIGG →0.973 ELCMED →0.9683 ELCLOW), so K includes losses: ELCLOW = 1.0787 × ELCHIG.
  * The delivery cost is TIMES's mark-up on the sector's fuel tech (`VAROM`). The workbook
    splits it with CWaPE 2024 data, and the split adds up exactly to `VAROM`.
* **When the sector does not withdraw**, self-production sets F. The workbook keeps that
  price as "prix fixé hors réseau" and adds no delivery cost.
* **The corrected price** adds the 6 % VAT on residential energy, which the run does not
  carry.

The delivery cost, as split in the workbook (`param` table B), in €2025/MWh excl. VAT:

| | transport | distribution | green certificates | federal surcharges | regional | other taxes | VAT already inside | total = TIMES `VAROM` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| RSD (CWaPE 3 500 kWh client) | 28.6 | 89.6 | 29.6 | 53.3 | 0.8 | 0 | 8.9 | 210.8 |
| COM | 20.6 | 36.4 | 29.1 | 0 | 0 | 11.9 | 0 | 98.1 |
| IND | 7.3 | 6.6 | 22.6 | 0 | 0 | 3.4 | 0 | 40.0 |

### 1.3 What the colours ask for

| column | content | colour | meaning |
|---|---|---|---|
| M | energy at the connection point | orange | from PyPSA |
| O | distribution, excl. VAT | orange | from PyPSA |
| T | VAT on distribution | yellow | recompute: 6 % × PyPSA distribution |
| V | VAT on energy | yellow | recompute: 6 % × PyPSA energy |
| N, P, Q, R, S, U | transport, green certificates, surcharges, taxes, their VAT | — | kept |

### 1.4 Baseline: central v1 3 GW, withdrawal-weighted, €2025/MWh

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| RSD energy at connection (incl. losses) | 72.8 | 91.9 | 138.1 | 78.6 |
| RSD bill incl. VAT | 288.0 | 308.1 | 357.1 | 294.1 |
| COM bill | 168.5 | 189.7 | 236.0 | 177.3 |
| IND bill | 105.7 | 117.4 | 163.0 | 106.5 |
| RSD grid withdrawal / consumption, TWh | 5.3 / 6.5 | 4.2 / 7.0 | 4.9 / 10.8 | 5.8 / 11.7 |

* *What moves:* only energy (and its VAT). The delivery cost is the 2024 CWaPE value in
  every period and scenario.
* *Scenario spread:* small, except no-CCS-CCGT in 2050 (residential bill 348) and réaliste
  in 2025 (262).
* *Cross-check:* `export_energy_prices.py`, reading the TIMES export itself, reproduces the
  workbook's energy at connection exactly for all three sectors.

---

## 2. Issues to fix or settle first

1. **The withdrawal test reads the wrong column.**
   * *The bug:* column L is `IF(F >= K + VLOOKUP(sector, param!A20:O22, 10, …) − tol, 1, 0)`.
     Column 10 of table B is "dont TVA transport" (1.72 €/MWh for RSD), not the delivery
     cost total, which is column 12 (210.76). Two inserted VAT columns probably shifted it;
     `param!A32` still says "colonne J".
   * *The effect:* in the central scenario, 85 of 2 880 rows (RSD and COM, 2030–2050) are
     flagged as withdrawing although their withdrawal is 0. The hidden check column Z shows
     it, with up to 205 €/MWh.
   * *What it touches:* withdrawal-weighted bills are unaffected. Anything weighted by
     consumption overprices self-consumed MWh: 1.8 of the 10.8 TWh of residential
     consumption in 2040.
   * *Fix:* change the index to 12.
2. **Losses are counted twice** (noted by the author in `param!A34`).
   * CWaPE distribution tariffs include the DSOs' loss purchases (87 M€ in 2025), and K
     includes TIMES's physical losses.
   * *Combined model:* energy at the HV price **without** losses, losses **inside** the
     distribution component, as the tariff does.
3. **VAT base.**
   * Residential VAT is applied to energy, transport, distribution and green certificates,
     but not to the federal and regional surcharges (53.3 + 0.8 €/MWh).
   * The EU VAT directive (art. 78) includes duties and levies in the taxable amount.
     Unless the CWaPE surcharge figures already include VAT, the residential bill misses
     about 3.2 €/MWh.
   * To check against the CWaPE source sheet.
4. **Currency factor.**
   * The workbook converts TIMES with TIMES's own `G_CUREX` (×1.1743 from €2021 to €2025).
   * pypsa-wal's common parameters use the Eurostat HICP factor (×1.2219,
     `hicp_inflation.factor_2021_to_2025`), for instance for ICEDD's EUR2021 fuel prices.
   * The two differ by 4 %. The exports use `G_CUREX` for TIMES values. Which factor the
     shared parameters should use is for their owners to decide.
5. **Delivery costs are frozen at 2024.** Distribution is what PyPSA replaces (§5).
   Transport, green certificates and surcharges stay frozen unless decided otherwise (§6).
6. **A sector is not a user.**
   * RSDELC and COMELC include heat pumps and home/work EV charging, and are partly
     self-supplied (residential 2050: 11.7 TWh consumed, 5.8 TWh withdrawn).
   * A sector's average delivered cost is not the bill of the 3 500 kWh client whose
     tariffs it uses.

---

## 3. The combined bill

For a user type u and a period, per MWh withdrawn:

> bill<sub>u</sub> = M<sub>u</sub> + O<sub>u</sub> + N + P + Q + R + S + VAT<sub>u</sub>
>
> VAT<sub>u</sub> = 6 % × (M<sub>u</sub> + O<sub>u</sub>) + the workbook's VAT on transport and green certificates (column U) [+ on Q and R, item 3], residential users only

| component | in the combined model | source |
|---|---|---|
| M energy | PyPSA zonal HV price, import-cap dual out, no losses, weighted by u's hourly profile | `export_energy_prices.py` |
| O distribution | PyPSA distribution revenue requirement incl. losses, allocated to u | `network_cost_report.py` + allocation (§5) |
| N transport | CWaPE 2024, kept. Option: PyPSA's tariff view (Elia revenue × Walloon offtake share + Belgian increments) | workbook / `network_cost_report.py` |
| P, Q, R, S | green certificates, surcharges, other taxes: CWaPE 2024, kept | workbook |
| self-produced MWh | not billed | workbook (column X) |

**User types**, following the 22 Oct decision that heat pumps and EV are not part of the bill
a user pays:

| user type | M profile | O allocation | in `export_bill_inputs.py` |
|---|---|---|---|
| residential standard client (3 500 kWh) | households & services | capacity share of that profile + per connection + per MWh | yes |
| tertiary client | households & services | as residential, own class | yes |
| industry, 70 % HV, 30 % MV | flat | MV share only | yes |
| + heat pump, + resistive heating, + EV (residential add-ons) | the end use's own | its own peak share | yes |
| + rooftop PV (prosumer) | net of self-consumed PV (§4.3) | on net withdrawals | not yet |

* *Sector totals* (RSD, COM, IND, plus TRA and AGR) for the Walloon bill are the
  volume-weighted sums of these, using TIMES volumes by end use.
* *The heating and mobility cost:* the add-ons give each end use's price.

---

## 4. Energy (M)

### 4.1 Annual values from PyPSA's hours, not per TIMES timeslice

The workbook works per timeslice, but **PyPSA's prices should not be cut into TIMES
timeslices**:
* **The mapping is unknown.** The `.vd` and `.vdt` do not say which calendar hours belong to
  each timeslice. The 10 seasons last 19 to 51 days (recovered from AGRELC00), so they are
  clusters of days, not months. Only ICEDD's VEDA model holds the definition.
* **It would mix two dispatches.** TIMES's timeslice volumes (EV charging in the PV slices,
  heat pumps) are optimised against TIMES's prices. Pricing them at PyPSA's prices combines
  one model's dispatch with the other's prices.
* **It would lose the effect sought.** The integration cost lives in the hour-by-hour
  covariance of price and load, inside each timeslice too. PyPSA's prices and profiles are
  co-optimised, so their hourly product is consistent.

In the workbook, the annual M of a (scenario, period, sector or user) goes into every
withdrawal row, so the withdrawal-weighted bill returns exactly M.

*Later option, if ICEDD provides the timeslice definition:* a hybrid that keeps TIMES's
timeslice volumes and self-production timing and spreads each slice over its hours with
PyPSA's shapes. It is worth doing only if the self-production timing matters more than the
dispatch mismatch.

### 4.2 Values, 19 Oct central, €2025/MWh

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| households & services (standard clients) | 105.6 | 119.9 | 97.9 | 119.2 |
| flat (industry, agriculture) | 105.1 | 118.6 | 97.3 | 115.4 |
| heat pumps (add-on) | 109.5 | 143.9 | 109.0 | 173.8 |
| EV charging (add-on) | 104.9 | 113.5 | 92.0 | 111.0 |
| *TIMES workbook, RSD energy at connection (with losses)* | *72.8* | *91.9* | *138.1* | *78.6* |
| *TIMES, standard client (ELCLOW on the non-heating profile, with losses)* | *70.8* | *88.8* | *130.2* | *69.3* |

### 4.3 Self-consumption

A prosumer's, or a sector's, withdrawal profile is its consumption minus the PV it consumes
itself. Proposed method:
* hour by hour, with PyPSA's own rooftop-PV and load shapes;
* the PV share scaled so the annual self-consumption equals TIMES's for that sector and
  period (consumption − withdrawal, `data_volumes`).

TIMES shows the size of the effect: the residential grid purchases cost 2–9 €2025/MWh more
than a flat load in the four PyPSA years (18.5 in 2045), because the sunny slices are
self-supplied. The standard client has no PV
and needs no adjustment. Not implemented yet.

### 4.4 The level caveat

From the energy note, still open:
* *The gap is not time resolution.* PyPSA's baseload is +40 / +37 / −23 / +51 €2025/MWh
  above TIMES's (2025 / 2030 / 2040 / 2050). The CO₂ values differ:
  * TIMES's price carries its ETS price on its marginal gas plants;
  * PyPSA's carries its caps' duals (national caps in 2030, the EU's 673 €/t in 2050).

  The energy note §3.5 splits them out:
  * CO₂ is 32 / 58 / 36 / 86 €2025/MWh of PyPSA's households & services price, against
    0 / 23 / 53 / 26 of TIMES's.
  * At TIMES's ETS value, PyPSA's price would be 111 / 100 / 147 / 68, which is
    +46 / +18 / +26 / +3 above TIMES.

  So the CO₂ values account for −6 / +20 / −49 / +52 of the gap, and taking PyPSA's level
  means taking its CO₂ policy. The 2050 heat-pump add-on depends on it too: its factor is
  1.51 with PyPSA's CO₂ value and 1.31 with TIMES's.
* *2025.* PyPSA's 2025 price is 27 % above the observed day-ahead average.

The workbook's design takes PyPSA's level (option A). The alternative keeps TIMES's level and
applies PyPSA's profile factors (option B, `electricity_profile_factors.csv`). For the
standard client those factors are 1.00–1.03: option B would barely move its energy price.

---

## 5. Distribution (O)

### 5.1 Revenue requirement

From `network_cost_report.py` on the 19 Oct central (computed on NIC6 at landing),
calibrated on the 2025 CWaPE accounts, M€2025/a:

| | 2025 | 2030 | 2040 | 2050 |
|---|---:|---:|---:|---:|
| existing grid capital charges (L1) | 390.5 | 390.5 | 390.5 | 390.5 |
| OPEX (L3) | 287.4 | 295.0 | 311.4 | 329.6 |
| reinforcement, model (L2) | 0 | 47.2 | 129.4 | 189.4 |
| PSO, road-use fee, smart meters, other (L4) | 131.5 | 150.4 | 150.4 | 150.4 |
| losses at the HV price (L4) | 82.5 | 132.7 | 168.6 | 295.8 |
| **total** | **891.9** | **1 015.7** | **1 150.3** | **1 355.7** |
| *rooftop-PV hosting, inside the PV capex in the model* | *0* | *25.8* | *90.0* | *111.8* |
| LV/MV volume delivered, TWh | 14.8 | 19.0 | 30.0 | 39.1 |
| average, €/MWh | 60.4 | 53.5 | 38.3 | 34.7 |

The 2025 total matches CWaPE's authorised revenue (896 M€). Volumes grow ×2.6 by 2050, the
revenue requirement ×1.5.

### 5.2 Allocation: the main decision

Three ways to turn the total into €/MWh, implemented in `export_bill_inputs.py`. For the
standard residential client, which pays 89.6 €/MWh today:

| | 2030 | 2040 | 2050 | what it assumes |
|---|---:|---:|---:|---|
| (a) index on the system average €/MWh | 79.3 | 56.8 | 51.4 | every class gains from the volume growth, wherever it comes from |
| (b) constant class revenue shares | 129.5 | 125.7 | 125.4 | each class keeps its 2024 share of the revenue; residential withdrawals barely grow (5.3 → 5.8 TWh, self-consumption) |
| **(c) cost causation (recommended)** | **84.1** | **66.4** | **63.2** | see below |

How option (c) works:
* **Capacity costs** (L1 + L2 + the asset half of OPEX) are shared by each end use's share
  of the distribution capacity rent, i.e. PyPSA's hourly LV − HV price spread above losses.
* **Customer costs** (connection half of OPEX + smart meters) are paid per connection:
  1.95 M connections in 2024, +1 %/a. The tertiary class is assumed to hold 15 % of them,
  an assumption to replace with CWaPE's split.
* **Energy costs** (losses, PSO, road-use fee) are paid per MWh.
* **Calibration:** each class is scaled to its 2024 CWaPE tariff, with factors held in
  every period: RSD 1.39, COM 0.84, IND 0.69. The residential factor above 1 means today's
  residential tariff carries more than its cost-causation share.

Shares of the distribution peak (rent-weighted) against shares of the energy, 19 Oct central,
2025 / 2030 / 2040 / 2050:

| end use | energy share | peak share |
|---|---|---|
| households & services | 0.68 / 0.56 / 0.40 / 0.39 | 0.59 / 0.51 / 0.35 / 0.33 |
| heat pumps | 0.03 / 0.07 / 0.12 / 0.12 | 0.07 / 0.17 / 0.32 / 0.30 |
| resistive heating | 0.11 / 0.05 / 0.02 / 0.01 | 0.22 / 0.11 / 0.03 / 0.02 |
| EV charging | 0.04 / 0.21 / 0.32 / 0.34 | 0.03 / 0.14 / 0.20 / 0.23 |
| industry on LV/MV | 0.11 / 0.10 / 0.13 / 0.14 | 0.07 / 0.06 / 0.09 / 0.10 |

**Why (c).**
* It is where the distribution integration cost becomes visible: heat pumps carry 2.6× their
  energy share of the peak, EV 0.7×.
* It is also the logic of a capacity-based tariff.
* (a) and (b) stay as bounds. Today's volumetric tariff lies somewhere between them,
  depending on how CWaPE re-allocates revenue as volumes shift.

**Two sub-decisions:**
* *PV hosting.* Socialise the rooftop-PV hosting cost in O, as a DSO would recover it, or
  leave it with prosumers? It is 112 M€/a in 2050; not added yet.
* *Tariff design.* Should the bill model future tariff design, i.e. capacity tariffs? That
  is CWaPE's call. Option (c) is its natural proxy.

---

## 6. VAT and the components that stay

* **VAT:**
  * residential only: 6 % on the PyPSA energy and distribution, plus the workbook's VAT on
    transport and green certificates (column U, 3.5 €/MWh);
  * add VAT on the surcharges if item 3 confirms they are excluded;
  * tertiary and industry: 0, VAT is recoverable.
* **Transport (N).**
  * *Default:* kept at CWaPE 2024.
  * *Option:* PyPSA's tariff view gives 379 / 409 / 575 / 640 M€/a. That is Elia's revenue
    × Walloon offtake share + Belgian reinforcements, i.e. falling €/MWh as Walloon offtake
    grows.
  * It would carry transmission integration costs the same way O carries distribution ones.
* **Green certificates, surcharges, taxes:** kept at 2024 values. Their future path (e.g.
  green-certificate quotas, the excise reform) is a policy assumption, not a model output.
* **Not in any column:** the Belgian CRM, financed through Elia's tariffs since 2025. If it
  sits in N, PyPSA's energy price, which already pays for adequacy, counts it twice (energy
  note D6).

---

## 7. Results, 19 Oct central

From `export_bill_inputs.py`; €2025/MWh, residential incl. VAT; 2035 and 2045 are in the CSVs,
interpolated.

| user type | method | 2025 | 2030 | 2040 | 2050 |
|---|---|---:|---:|---:|---:|
| residential standard client | (c) | 322.7 | 332.0 | 289.9 | 309.2 |
| | (a) | 322.7 | 326.9 | 279.8 | 296.7 |
| | (b) | 322.7 | 380.1 | 352.7 | 375.1 |
| tertiary client | (c) | 203.7 | 212.1 | 179.6 | 200.0 |
| industry (70 % HV) | (c) | 145.1 | 157.4 | 134.5 | 152.5 |
| add-on: heat pump | (c) | 363.4 | 374.7 | 305.9 | 367.7 |
| add-on: EV charging | (c) | 279.5 | 275.7 | 238.2 | 259.6 |
| *TIMES workbook: RSD / COM / IND sector average* | | *288.0 / 168.5 / 105.7* | *308.1 / 189.7 / 117.4* | *357.1 / 236.0 / 163.0* | *294.1 / 177.3 / 106.5* |

What drives the differences with TIMES:
* **Energy** dominates the tertiary and industrial bills, where distribution is small:
  * industry +39 / +40 / −29 / +46;
  * tertiary +35 / +22 / −56 / +23.
* **Distribution** is where heat pumps and EV differ from the standard client. Under (c) a
  heat pump pays 124 / 100 / 70 / 64 €/MWh and EV charging 50 / 37 / 24 / 25, against
  90 / 84 / 66 / 63 for the standard client. By 2050 the heat-pump add-on carries no
  per-connection cost, but its capacity cost per MWh is 3× the household's.
* **2025** is all energy (D-E).

**Outputs** (`csvs/` of the run):
* `bill_inputs.csv` holds M and O under (a), (b) and (c) for every TIMES period. It is keyed
  `période|scénario|secteur`, ready for the workbook's orange columns. Sector rows carry the
  standard consumption of each sector: households & services for RSD and COM, flat for IND.
* `bill_components.csv` holds every bill, component by component, with TIMES's figures.

---

## 8. Data still needed

**ICEDD**
* **Volumes:** TIMES volumes by end use within each sector, per period:
  * standard consumption, heat pumps, heaters, home and work charging;
  * self-consumption by end use.

  They hold them; the `.vd` has the flows.
* **User types:** the reference clients for bills (the CWaPE 3 500 kWh client, a tertiary
  client, an MV industry) and their volumes.
* **Workbook checks:** the VAT status of the federal and regional surcharges (item 3), and
  the withdrawal-test fix (item 1).
* **Timeslice definition** (day → season, hour → slice), only if the per-timeslice hybrid
  (§4.1) is wanted.
* **Bills not in the workbook:** whether TRAELC00 and agriculture bills are needed. TRAELC00
  has no mark-up in TIMES.

**CWaPE / DSOs**
* The 2024 split of authorised revenue and connections by customer class. It replaces the
  15 % tertiary-connection assumption and the single calibration factor per class.

**PyPSA:** nothing to re-run. The 19 Oct runs of every scenario are on S3
(`test/pypsa_raw_results/20261019_walloon_scen_*`); only the central is used here.

---

## 9. Steps

1. **Fix and agree.** Workbook items 1 and 3. Decisions D-A to D-F below.
2. **Done (first version).** `export_bill_inputs.py`:
   * M and O per user type and sector, methods (a), (b) and (c), keyed like the workbook;
   * the rebuilt bills (§7).
3. **A copy of the workbook with a `pypsa` sheet.**
   * The orange columns look PyPSA values up with `INDEX`/`MATCH` on `bill_inputs.csv`.
   * T and V are recomputed.
   * The TIMES-only columns stay alongside for comparison.
   * ICEDD's file is not overwritten.
4. **Prosumer user type and sector totals.**
   * Self-consumption netting (§4.3) for the prosumer.
   * End-use volumes from TIMES for the Walloon total.
5. **Validation.**
   * 2025 against CWaPE's published residential bill and its components.
   * Closure checks: the components add up to the bill in every row.
   * Decomposition of the change against TIMES into energy level, energy shape and
     distribution.
6. **Other scenarios** if needed: same commands on their 19 Oct trees.

### Decisions for the team

| id | decision | recommendation |
|---|---|---|
| D-A | energy level: PyPSA's (as the workbook plans) or TIMES's × PyPSA profile factors | PyPSA's, with the caveats of §4.4 shown next to the bill |
| D-B | distribution allocation | (c) cost causation, with (a) and (b) as bounds |
| D-C | rooftop-PV hosting cost | in O, allocated to prosumers when they are a user type |
| D-D | transport tariff | keep CWaPE 2024 for now; PyPSA tariff view as a sensitivity |
| D-E | 2021–2025 | keep TIMES's (calibrated) energy; PyPSA from 2030 |
| D-F | self-sufficiency cost (import-cap dual, 2.8 / 5.4 €/MWh in 2040 / 2050) | outside the energy price; a levy line if the policy is to be billed |

## 10. Reproduction

```bash
aws s3 sync s3://intervectoriel/test/pypsa_raw_results/20261019_walloon_scen_central/ results/_aws_review/20261019_walloon_scen_central --exclude "html/*" --exclude "explorer/pypsa/*" --exclude "explorer/strategy/*" --exclude "graphs/*" --exclude "benchmarks/*"
```

```bash
python scripts/walloon_scripts/export_energy_prices.py results/_aws_review/20261019_walloon_scen_central --vd results/_aws_review/20261019_walloon_scen_central/explorer/times/scen_central_v1_3gw_261019_1910.vd
```

```bash
python scripts/walloon_scripts/export_bill_inputs.py results/_aws_review/20261019_walloon_scen_central --workbook "Pour Sylvain Décomposition coût électricité livrée €2025-MWh_runs du 19-10,.xlsx" --times-scenario scen_central_v1_3gw_261019
```

The run's `csvs/network_costs_calibrated.csv` comes with the S3 tree. On a local run, produce
it first with `network_cost_report.py`.

The dashboard shows each model's price component by component for two average users, all uses
and without EV and heating, and the proposed combination. It is published with the central's other
reports at <https://pypsa.squoilin.eu/scen_central_20261019/bills/bill_dashboard.html> (linked from the
run's hub page). The figures are confidential: publish them nowhere else.

The proposal takes CO₂ from TIMES (decision of 23 Oct 2026):
* *Energy:* PyPSA's hourly price minus all of its CO₂ parts (EU cap, national caps, CO₂ storage
  limit).
* *CO₂:* TIMES's own CO₂ cost for the same user, that is the ETS cost of the gas plant setting the
  price plus the storage of the CO₂ a CCS plant captures.
* *2035 and 2045:* interpolated, because PyPSA has no run for those years.

The earlier version priced PyPSA's emissions at TIMES's ETS price. In 2040 that gave 85 €/MWh of
CO₂, above both models, so it was dropped.

To publish an update, copy `html/bills/` on its own to the run's folder on the server. Never re-run
`publish_html`: its `--delete` removes remote folders absent locally, and `bills/` is one of them.
The hub rule lists the dashboard whenever `html/bills/bill_dashboard.html` exists.

Its data come from:

```bash
python scripts/walloon_scripts/bill_dashboard_data.py results/_aws_review/20261019_walloon_scen_central --workbook "Pour Sylvain Décomposition coût électricité livrée €2025-MWh_runs du 19-10,.xlsx" --times-scenario scen_central_v1_3gw_261019 --vd results/_aws_review/20261019_walloon_scen_central/explorer/times/scen_central_v1_3gw_261019_1910.vd
```

* *Order:* run it after the three scripts above and `price_co2_decomposition.py`. It takes about
  10 seconds.
* *Outputs:*
  * `csvs/bill_dashboard_{stack,mix,checks}.csv`, the tables the dashboard embeds;
  * `html/bills/bill_dashboard.html`, the same dashboard as one file with the tables embedded.
    Any browser opens it. It loads d3 from a CDN, so it needs a connection. It sits with the
    run's other HTML reports, so `publish_html` uploads it with them. `--no-html` skips it.
* *The page* is `scripts/walloon_scripts/bill_dashboard_page.html`; both versions are rendered
  from it.
* *Basis:* the dashboard prices consumption. It charges tariffs and taxes on every MWh, rooftop
  self-consumption included, unlike the workbook, which prices grid withdrawals.
