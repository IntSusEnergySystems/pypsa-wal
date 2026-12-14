# Electrification of Walloon industry in TIMES

How far each industrial process electrifies between 2025 and 2050 in the
reference scenario, and which TIMES technology does it.

**Scenario.** `scen_central`, read from the 9 October 2026 3 GW export
`TIMES_PyPSA/data/scen_central_v1_3gw_261009_0910.vd`, region `RW`. The 2050
industry total matches the soft-linked demand file already used by the run
(`resources/walloon/scen_central/wallon_demands_2050.csv`: 24.4 TWh of grid and
on-site PV electricity). The 19 October file named in
`config/scenarios.walloon.yaml` is not in this checkout.

**What is measured.** For each energy service, the electricity share of its
energy input in 2050 minus the same share in 2025, in percentage points.
On-site combined heat and power is counted on the heat it delivers, with its
fuel split between heat and the electricity it co-produces. Demand nodes that
only buy these services (chemicals demand, food demand) are not listed again:
their energy is the steam, the motors and the process heat already in the
tables.

**What the electric technologies are.** Resistance boilers, resistance process
heaters, an electric arc furnace, motors, electrolytic cells and efficient
paper-machine drives. No industrial heat pump is used. Where electricity does
not take the whole service, the rest is a hydrogen furnace or a biomass or
waste kiln.

Electricity at the processes below sums to 10.1 TWh in 2025 and 23.9 TWh in
2050, against 10.4 and 24.5 TWh of `INDELC` consumed by industry. The gap is
processes too small to list.

---

## Full switch, +90 to +100 points

These services leave gas or biomass and arrive on an electric boiler.

| Process | Electricity share | 2025 → 2050 energy | Technology | What it replaces |
|---|---:|---|---|---|
| Chemicals, steam | 1% → 99% (**+98**) | 3.44 → 3.64 TWh | Electric boiler `ICHSTMELC01` (3.57 TWh) | Gas boiler `ICHSTMGMX01` and the chemicals gas CHP `CHPINDICH00` |
| Other industry, steam | 0% → 100% (**+100**) | 0.07 → 1.09 TWh | Electric boiler `IOISTMELC01` (1.07 TWh) | A small gas boiler. Most of this steam is new load, not a converted one |
| Other food, steam | 5% → 94% (**+89**) | 0.96 → 1.68 TWh | Electric boiler `IOFSTMELC01` (1.52 TWh) | Food gas CHP `CHPINDIOF00`. About 0.1 TWh stays on waste heat |
| Wood, process heat | 0% → 100% (**+100**) | 1.50 → 1.09 TWh | Electric boiler `IBOHTHSTMELC01` (1.09 TWh) | Wood-chip boilers and the wood CHP `CHPINDIBP00` |
| Potato processing, process heat | 3% → 100% (**+97**) | 1.21 → 0.42 TWh | Electric boiler `IPOHTHSTMELC01` (0.38 TWh) | Gas and biogas CHP |
| Sugar, process heat | 0% → 100% (**+100**) | 0.75 → 0.63 TWh | Electric boiler `ISGHTHSTMELC01` (0.63 TWh) | Gas CHP and a gas boiler |
| Other non-metallic minerals, steam | 0% → 100% (**+100**) | 0.37 → 0.35 TWh | Electric boiler `INMSTMELC01` | Two gas boilers |
| Dairy, process heat | 0% → 100% (**+100**) | 0.15 → 0.13 TWh | Electric boiler `IMLHTHSTMELC01` | Dairy gas CHP |
| Non-ferrous metals, steam | 19% → 100% (**+81**) | 0.09 → 0.05 TWh | Electric boiler `INFSTMELC01` | Gas boiler |
| Quarrying, mobile plant | oil → electric | 0.19 → 0.07 TWh | Electric motor `IQREXCELC01` | Light-fuel-oil motor `IQREXCLFO00` |

Chemicals steam is the one that matters in this band: it adds about 3.6 TWh of
electricity. The others are the same device, an electric boiler, on smaller or
shrinking loads. Several of them replace an on-site gas or biomass CHP rather
than a boiler alone, so the electricity is new grid load and the CHP
electricity disappears with it.

## Large but incomplete, +40 to +85 points

| Process | Electricity share | 2025 → 2050 energy | Electric technology | The rest of the service |
|---|---:|---|---|---|
| Steel finishing | 16% → 100% (**+84**) | 3.05 → 0.98 TWh | Electric finishing `IISFINELC01` (0.98 TWh) | Replaces the gas finishing lines `IISFINPRO00`. Energy falls because the gas furnaces leave |
| Other non-metallic minerals, process heat | 0% → 84% (**+84**) | 0.08 → 0.10 TWh | Electric heater `INMPRCELC01` | 16% hydrogen furnace `INMPRCHH202` |
| Chemicals, process heat | 0% → 74% (**+74**) | 0.64 → 0.72 TWh | Electric heater `ICHPRCELC01` (0.53 TWh) | 26% hydrogen furnace `ICHPRCHH202`, replacing the gas heater |
| Other industry, process heat | 0% → 48% (**+48**) | 0.25 → 0.28 TWh | Electric heater `IOIPRCELC01` (0.14 TWh) | 52% hydrogen furnace `IOIPRCHH202` |
| Paper machines | 20% → 60% (**+40**) | 1.99 → 2.41 TWh | Advanced electric drives `IPPHIGQUA55` (1.44 TWh of electricity) | 40% is still steam, bought from the pulp mill. The standard machine `IPPHIGQUA00` is retired |

## Already mostly electric, +22 points

Crude steel goes from 78% to 100% electricity (1.31 → 2.70 TWh). The old arc
furnace `IISELAFUR00` still burned some gas. The new one, `IISELAFUR01`, is
all-electric and takes over the route: crude steel output rises from 0.07 to
1.76 Mt, fed by scrap.

## A few points only — the electricity is not the heat

| Process | Electricity share | What actually changes |
|---|---:|---|
| Cement clinker | 5% → 11% (**+6**) | The wet and dry kilns are replaced by oxy-combustion on wood chips, `ICMPRC22` (3.5 TWh, of which 0.40 TWh is electricity for oxygen). This is a biomass switch. |
| Flat glass | 10% → 18% (**+7**) | Stays a gas furnace. |
| Hollow glass | 25% → 30% (**+6**) | Stays a gas furnace. |
| Glass fibre | 32% → 41% (**+9**) | Stays mostly gas. A small oxy-fuel line `IGHOTOCC01` adds 0.05 TWh of electricity. |
| Lime | 7% → 9% (**+2**) | Lignite, coal and oil kilns are replaced by a renewable-waste kiln `ILMQLMPRCC02` (1.04 TWh of waste, 0.10 TWh of electricity). |
| Cement grinding | already electric | `ICMFINPRO01`, 0.50 → 0.70 TWh. No change of share. `ICMPRDCC_02` (LEILAC) is a separate calciner; in this run it burns gas and renewable waste and uses only 0.11 TWh of electricity, so it does not electrify the kiln. |

## No further progress

### Already electric

The technology is a motor, a refrigeration compressor or an electrolytic cell,
and it was already the only technology in 2025. The share does not move.

| Process | Electricity, 2025 → 2050 | Technology |
|---|---:|---|
| Chemicals, machine drive | 2.47 → 2.84 TWh | Electric motor `ICHMCHELC01` |
| Other industry, machine drive | 0.77 → 0.89 TWh | Electric motor `IOIMCHELC01` |
| Other food, refrigeration | 0.26 → 0.82 TWh | Electric refrigeration `IOFFROELC01` |
| Chemicals, electrochemical | 0.28 → 0.32 TWh | Electrolytic cell `ICHELEELC01` |
| Other food, machine drive | 0.25 → 0.29 TWh | Electric motor `IOFMCHELC01` |
| Other food, electrochemical | 0.26 → 0.29 TWh | Electrolytic cell `IOFELEELC01` |
| Construction materials, machine drive | 0.23 → 0.26 TWh | Electric motor `ICOMCHELC01` |
| Non-metallic minerals, non-ferrous and other industry, drives and electrochemical | about 0.1 TWh each | Same motor or cell, unchanged |

### Not electrified

Pulp and paper steam stays on the black-liquor CHP `CHPINDBLQIPPN00_N`, about
2.5 TWh falling to 1.6 TWh, with no electric boiler. Paper process heat stays
on biomass (`IPPPRCBIO01`, about 0.2 TWh). Other food process heat stays off
electricity (about 0.2 TWh). Non-energy feedstock, the naphtha used by
chemicals, is unchanged and is not an energy use.

## Reading the percentages

A process that is already a motor shows zero points of progress and can still
be a large electricity load: chemicals machine drive is 2.8 TWh and does not
move. A process at +100 points can be small: dairy heat is 0.13 TWh. The
electricity added by the switches that matter is chemicals steam (+3.6 TWh),
the new arc furnace (+1.4 TWh) and the paper-machine drives (+1.0 TWh).

Industry as a whole, on the soft-linked fuel mix, goes from 16% electricity in
2025 (6.3 of 40.4 TWh) to 71% in 2050 (24.4 of 34.2 TWh). Gas falls from 23.6
to 2.8 TWh. That 71% is grid and on-site PV electricity. It does not include
the electricity industrial CHP used to generate itself, which is about 4 TWh
in 2025 and gone by 2050.
