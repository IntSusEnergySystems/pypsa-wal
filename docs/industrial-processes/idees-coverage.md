# Industrial final energy in JRC-IDEES-2023

Source files: `data/jrc_idees/archive/2023-v1/EU27/JRC-IDEES-2023_Industry_EU27.xlsx` and
`data/jrc_idees/archive/2023-v1/BE/JRC-IDEES-2023_Industry_BE.xlsx` (local JRC-IDEES-2023 release;
copied to `/tmp/idees_extract` and read from there). Sheets used: `Ind_Summary` for the industry
energy total, the fuel split, non-energy use and the sector split; each sector sheet (`ISI`, `NFM`,
`CHI`, `NMM`, `PPA`, `FBT`, `TRE`, `MAE`, `TEL`, `WWP`, `OIS`) for physical output and the footnote
on other industries; each `*_fec` sheet for the process split. Final energy is the rows coded
`FEC.ktoe`. Rows coded `NONENERGY.ktoe` (chemical feedstock) are excluded and reported separately. A
leaf is the deepest end-use row that is not a fuel line. Fuel lines (solids, coke, oil, gas,
biomass, distributed steam, electricity, ambient heat and the like) stay inside the leaf. Where
IDEES splits a step into thermal, steam and electric rows, those rows are the leaves and the parent
total is not added. Both workbooks have 254 leaf rows. Conversion used throughout: 1 ktoe = 11.63
GWh. Leaf sums match the `Ind_Summary` sector totals to 0.01 ktoe in both countries and both years.

## 1. Sub-sectors

Final energy and the electricity inside it. Share is of that country's industry total.

**EU27.**

| Sub-sector | 2019 TWh | of which electricity | share | 2023 TWh | of which electricity | share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Iron and steel | 288.4 | 107.0 | 10.3% | 250.9 | 91.9 | 10.0% |
| Non-ferrous metals | 110.7 | 61.0 | 4.0% | 83.3 | 42.6 | 3.3% |
| Chemical industry | 595.3 | 165.5 | 21.3% | 513.1 | 149.0 | 20.5% |
| Non-metallic mineral products | 390.7 | 64.2 | 14.0% | 348.1 | 58.0 | 13.9% |
| Pulp, paper and printing | 378.1 | 103.6 | 13.5% | 340.8 | 85.3 | 13.6% |
| Food, beverages and tobacco | 321.1 | 111.0 | 11.5% | 309.8 | 107.7 | 12.4% |
| Transport equipment | 86.4 | 48.6 | 3.1% | 79.6 | 44.2 | 3.2% |
| Machinery equipment | 197.5 | 110.8 | 7.1% | 178.0 | 97.1 | 7.1% |
| Textiles and leather | 42.1 | 18.1 | 1.5% | 33.6 | 13.9 | 1.3% |
| Wood and wood products | 99.7 | 26.0 | 3.6% | 100.3 | 22.9 | 4.0% |
| Other industrial sectors | 285.6 | 116.9 | 10.2% | 259.8 | 102.4 | 10.4% |
| **Total** | **2795.4** | **932.7** | **100%** | **2497.3** | **815.1** | **100%** |

**Belgium.**

| Sub-sector | 2019 TWh | of which electricity | share | 2023 TWh | of which electricity | share |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Iron and steel | 12.1 | 3.9 | 9.7% | 9.6 | 3.5 | 8.9% |
| Non-ferrous metals | 3.5 | 2.1 | 2.8% | 3.2 | 2.0 | 3.0% |
| Chemical industry | 46.2 | 14.7 | 37.1% | 39.7 | 12.9 | 36.8% |
| Non-metallic mineral products | 15.8 | 2.0 | 12.7% | 13.6 | 2.0 | 12.6% |
| Pulp, paper and printing | 7.5 | 2.0 | 6.0% | 6.5 | 1.6 | 6.0% |
| Food, beverages and tobacco | 19.4 | 6.2 | 15.6% | 18.1 | 5.7 | 16.8% |
| Transport equipment | 1.4 | 0.8 | 1.1% | 1.0 | 0.6 | 1.0% |
| Machinery equipment | 3.3 | 1.6 | 2.6% | 2.9 | 1.5 | 2.7% |
| Textiles and leather | 2.0 | 1.0 | 1.6% | 1.4 | 0.6 | 1.3% |
| Wood and wood products | 3.0 | 0.6 | 2.4% | 3.4 | 0.7 | 3.1% |
| Other industrial sectors | 10.3 | 3.4 | 8.3% | 8.4 | 2.6 | 7.8% |
| **Total** | **124.3** | **38.3** | **100%** | **107.9** | **33.5** | **100%** |

Electricity is 33.4% of EU27 industry in 2019 and 32.6% in 2023. In Belgium it is 30.8% in 2019 and 31.1% in 2023.

## 2. Branches inside EU27 sub-sectors

Five sub-sectors are split into branches on the `*_fec` sheets. The other six are a single block; their totals are in section 1. Share is of the sub-sector. 2019 and 2023.

| Sub-sector | Branch | 2019 TWh | electricity | share | 2023 TWh | electricity | share |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Iron and steel | Integrated steelworks | 201.1 | 53.6 | 69.7% | 170.0 | 43.8 | 67.8% |
| Iron and steel | Electric arc | 87.4 | 53.4 | 30.3% | 80.9 | 48.1 | 32.2% |
| Non-ferrous metals | Alumina production | 22.4 | 5.3 | 20.2% | 14.9 | 3.5 | 17.9% |
| Non-ferrous metals | Aluminium - primary production | 31.8 | 28.6 | 28.7% | 14.7 | 12.3 | 17.6% |
| Non-ferrous metals | Aluminium - secondary production | 6.4 | 2.6 | 5.8% | 5.9 | 2.4 | 7.0% |
| Non-ferrous metals | Other non-ferrous metals | 50.2 | 24.5 | 45.3% | 47.8 | 24.3 | 57.4% |
| Chemical industry | Basic chemicals | 407.2 | 114.0 | 68.4% | 337.7 | 97.4 | 65.8% |
| Chemical industry | Other chemicals | 145.6 | 38.9 | 24.5% | 135.5 | 39.0 | 26.4% |
| Chemical industry | Pharmaceutical products etc. | 42.5 | 12.7 | 7.1% | 39.9 | 12.7 | 7.8% |
| Non-metallic mineral products | Cement | 159.1 | 15.5 | 40.7% | 144.3 | 14.1 | 41.5% |
| Non-metallic mineral products | Ceramics & other NMM | 160.2 | 27.5 | 41.0% | 139.4 | 24.3 | 40.0% |
| Non-metallic mineral products | Glass production | 71.4 | 21.2 | 18.3% | 64.3 | 19.6 | 18.5% |
| Pulp, paper and printing | Pulp production | 141.2 | 44.5 | 37.4% | 131.2 | 37.0 | 38.5% |
| Pulp, paper and printing | Paper production | 218.1 | 42.8 | 57.7% | 194.7 | 35.8 | 57.1% |
| Pulp, paper and printing | Printing and media reproduction | 18.8 | 16.3 | 5.0% | 14.9 | 12.5 | 4.4% |

## 3. Ranked process and end-use leaves

EU27, 2019. One row is one leaf. The name is the branch plus the IDEES row label when the sub-sector has several branches. Of 254 leaves, 3 are zero in both 2019 and 2023 (ceramics microwave drying, textiles electric drying, wood microwave drying). Positive leaves: 251. Reaching 80% of industry takes 61 leaves (the last one is 9.6 TWh). Reaching 90% takes 99 leaves (last 5.6 TWh). Reaching 95% takes 131 leaves (last 3.4 TWh). The table is the 80% set. Share of industry and the cumulative share use the unrounded total. Electricity share is electricity inside that leaf.

| # | TWh | % of industry | cumulative | % of sub-sector | elec. | Sub-sector | Process |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 191.6 | 6.9% | 6.9% | 32.2% | 0% | Chemical industry | Basic chemicals — Chemicals: Steam processing |
| 2 | 155.1 | 5.5% | 12.4% | 48.3% | 0% | Food, beverages and tobacco | Food: Steam processing |
| 3 | 151.3 | 5.4% | 17.8% | 40.0% | 0% | Pulp, paper and printing | Paper production — Paper: Paper machine - Steam use |
| 4 | 97.6 | 3.5% | 21.3% | 25.0% | 0% | Non-metallic mineral products | Ceramics & other NMM — Ceramics: Thermal kiln |
| 5 | 96.0 | 3.4% | 24.7% | 25.4% | 0% | Pulp, paper and printing | Pulp production — Pulp: Pulping thermal |
| 6 | 86.2 | 3.1% | 27.8% | 30.2% | 100% | Other industrial sectors | Other Industrial sectors: Electric machinery |
| 7 | 82.3 | 2.9% | 30.8% | 13.8% | 0% | Chemical industry | Basic chemicals — Chemicals: Furnaces - Thermal |
| 8 | 80.6 | 2.9% | 33.7% | 20.6% | 0% | Non-metallic mineral products | Cement — Cement: Clinker production (kilns) |
| 9 | 74.0 | 2.6% | 36.3% | 25.7% | 0% | Iron and steel | Integrated steelworks — Steel: Blast /Basic oxygen furnace |
| 10 | 73.5 | 2.6% | 38.9% | 25.8% | 0% | Other industrial sectors | Other Industrial sectors: Thermal processing |
| 11 | 68.6 | 2.5% | 41.4% | 11.5% | 0% | Chemical industry | Other chemicals — High-enthalpy heat processing - Steam |
| 12 | 64.0 | 2.3% | 43.7% | 64.2% | 0% | Wood and wood products | Wood: Specific processes with steam |
| 13 | 58.2 | 2.1% | 45.8% | 14.9% | 0% | Non-metallic mineral products | Cement — Cement: Pre-heating and pre-calcination |
| 14 | 52.3 | 1.9% | 47.6% | 18.3% | 0% | Other industrial sectors | Other Industrial sectors: Steam processing |
| 15 | 45.9 | 1.6% | 49.3% | 11.7% | 0% | Non-metallic mineral products | Glass production — Glass: Thermal melting tank |
| 16 | 40.0 | 1.4% | 50.7% | 13.9% | 29% | Iron and steel | Integrated steelworks — Steel: Sinter/Pellet-making |
| 17 | 33.1 | 1.2% | 51.9% | 5.6% | 100% | Chemical industry | Basic chemicals — Fans and pumps |
| 18 | 32.2 | 1.2% | 53.0% | 5.4% | 100% | Chemical industry | Basic chemicals — Chemicals: Generic electric process |
| 19 | 32.0 | 1.1% | 54.2% | 16.2% | 0% | Machinery equipment | Mach. Eq.: Steam processing |
| 20 | 31.7 | 1.1% | 55.3% | 11.0% | 100% | Iron and steel | Electric arc — Steel: Electric arc |
| 21 | 29.8 | 1.1% | 56.4% | 5.0% | 0% | Chemical industry | Other chemicals — Chemicals: Furnaces - Thermal |
| 22 | 29.1 | 1.0% | 57.4% | 9.1% | 100% | Food, beverages and tobacco | Food: Electric machinery |
| 23 | 27.6 | 1.0% | 58.4% | 9.7% | 0% | Other industrial sectors | Other Industrial sectors: Diesel motors (incl. biofuels) |
| 24 | 26.0 | 0.9% | 59.3% | 23.4% | 100% | Non-ferrous metals | Aluminium - primary production — Aluminium electrolysis (smelting) |
| 25 | 25.4 | 0.9% | 60.2% | 12.9% | 100% | Machinery equipment | Mach. Eq.: Heat treatment - Electric |
| 26 | 24.4 | 0.9% | 61.1% | 8.5% | 100% | Iron and steel | Integrated steelworks — Steel: Furnaces, refining and rolling - Electric |
| 27 | 24.3 | 0.9% | 62.0% | 8.4% | 0% | Iron and steel | Integrated steelworks — Steel: Furnaces, refining and rolling - Thermal |
| 28 | 24.2 | 0.9% | 62.9% | 6.4% | 100% | Pulp, paper and printing | Pulp production — Pulp: Pulping electric |
| 29 | 23.6 | 0.8% | 63.7% | 11.9% | 0% | Machinery equipment | Mach. Eq.: Heat treatment - Thermal |
| 30 | 22.0 | 0.8% | 64.5% | 11.1% | 100% | Machinery equipment | Mach. Eq.: General machinery |
| 31 | 21.3 | 0.8% | 65.2% | 6.6% | 100% | Food, beverages and tobacco | Food: Electric cooling |
| 32 | 20.4 | 0.7% | 66.0% | 3.4% | 100% | Chemical industry | Basic chemicals — Motor drives |
| 33 | 18.5 | 0.7% | 66.6% | 3.1% | 100% | Chemical industry | Basic chemicals — Air compressors |
| 34 | 18.4 | 0.7% | 67.3% | 4.7% | 0% | Non-metallic mineral products | Ceramics & other NMM — Ceramics: Thermal drying and sintering |
| 35 | 17.8 | 0.6% | 67.9% | 9.0% | 100% | Machinery equipment | Mach. Eq.: Electric Foundries |
| 36 | 17.7 | 0.6% | 68.6% | 4.7% | 0% | Pulp, paper and printing | Paper production — Paper: Product finishing - Steam use |
| 37 | 16.5 | 0.6% | 69.2% | 8.4% | 0% | Machinery equipment | Mach. Eq.: Thermal Foundries |
| 38 | 16.2 | 0.6% | 69.7% | 2.7% | 0% | Chemical industry | Pharmaceutical products etc. — High-enthalpy heat processing - Steam |
| 39 | 16.0 | 0.6% | 70.3% | 4.2% | 100% | Pulp, paper and printing | Paper production — Paper: Paper machine - Electricity |
| 40 | 15.5 | 0.6% | 70.9% | 17.9% | 0% | Transport equipment | Trans. Eq.: Steam processing |
| 41 | 14.9 | 0.5% | 71.4% | 7.5% | 100% | Machinery equipment | Mach. Eq.: Product finishing |
| 42 | 14.8 | 0.5% | 71.9% | 35.2% | 0% | Textiles and leather | Textiles: Wet processing with steam |
| 43 | 14.7 | 0.5% | 72.5% | 2.5% | 100% | Chemical industry | Other chemicals — Fans and pumps |
| 44 | 14.5 | 0.5% | 73.0% | 13.1% | 100% | Non-ferrous metals | Other non-ferrous metals — Metal production - Electric |
| 45 | 14.3 | 0.5% | 73.5% | 5.0% | 0% | Iron and steel | Electric arc — Steel: Furnaces, refining and rolling - Thermal |
| 46 | 13.7 | 0.5% | 74.0% | 4.3% | 100% | Food, beverages and tobacco | Motor drives |
| 47 | 13.5 | 0.5% | 74.5% | 4.7% | 100% | Iron and steel | Electric arc — Steel: Furnaces, refining and rolling - Electric |
| 48 | 13.3 | 0.5% | 74.9% | 12.0% | 0% | Non-ferrous metals | Other non-ferrous metals — Metal production - Thermal |
| 49 | 13.0 | 0.5% | 75.4% | 4.0% | 0% | Food, beverages and tobacco | Food: Thermal drying |
| 50 | 12.2 | 0.4% | 75.8% | 11.0% | 0% | Non-ferrous metals | Alumina production — Alumina production: High-enthalpy heat |
| 51 | 12.1 | 0.4% | 76.3% | 6.1% | 0% | Machinery equipment | Mach. Eq.: Thermal connection |
| 52 | 11.5 | 0.4% | 76.7% | 13.3% | 100% | Transport equipment | Trans. Eq.: Heat treatment - Electric |
| 53 | 11.2 | 0.4% | 77.1% | 3.5% | 0% | Food, beverages and tobacco | Food: Steam drying |
| 54 | 11.1 | 0.4% | 77.5% | 3.9% | 0% | Iron and steel | Electric arc — Steel: Smelters |
| 55 | 11.1 | 0.4% | 77.9% | 3.8% | 0% | Iron and steel | Integrated steelworks — Steel: Product finishing - Steam |
| 56 | 10.8 | 0.4% | 78.3% | 3.4% | 0% | Food, beverages and tobacco | Food: Direct Heat - Thermal |
| 57 | 10.3 | 0.4% | 78.6% | 3.2% | 100% | Food, beverages and tobacco | Fans and pumps |
| 58 | 10.2 | 0.4% | 79.0% | 2.7% | 100% | Pulp, paper and printing | Printing and media reproduction — Printing and publishing |
| 59 | 9.9 | 0.4% | 79.3% | 1.7% | 24% | Chemical industry | Basic chemicals — Low-enthalpy heat |
| 60 | 9.8 | 0.4% | 79.7% | 2.5% | 0% | Non-metallic mineral products | Ceramics & other NMM — Ceramics: Thermal furnace |
| 61 | 9.6 | 0.3% | 80.0% | 11.1% | 0% | Transport equipment | Trans. Eq.: Heat treatment - Thermal |

Energy still outside the 80% set, 2019: Iron and steel 44 TWh still outside (15% of the sub-sector, 15 leaves); Non-ferrous metals 45 TWh still outside (40% of the sub-sector, 38 leaves); Chemical industry 78 TWh still outside (13% of the sub-sector, 27 leaves); Non-metallic mineral products 80 TWh still outside (21% of the sub-sector, 28 leaves); Pulp, paper and printing 63 TWh still outside (17% of the sub-sector, 20 leaves); Food, beverages and tobacco 57 TWh still outside (18% of the sub-sector, 13 leaves); Transport equipment 50 TWh still outside (58% of the sub-sector, 11 leaves); Machinery equipment 33 TWh still outside (17% of the sub-sector, 6 leaves); Textiles and leather 27 TWh still outside (65% of the sub-sector, 12 leaves); Wood and wood products 36 TWh still outside (36% of the sub-sector, 11 leaves); Other industrial sectors 46 TWh still outside (16% of the sub-sector, 12 leaves).

Belgium, 2019. The workbook has the same 254 leaf rows. 33 of them are zero. Industry total 124.3 TWh.
Reaching 80% takes 45 leaves (last 0.58 TWh). 90% takes 79 (last 0.24 TWh). 95% takes 112 (last 0.14 TWh). Top 10:

| # | TWh | % of industry | cumulative | Process |
| ---: | ---: | ---: | ---: | --- |
| 1 | 14.97 | 12.0% | 12.0% | Chemical industry — Basic chemicals — Chemicals: Steam processing |
| 2 | 9.61 | 7.7% | 19.8% | Food, beverages and tobacco — Food: Steam processing |
| 3 | 6.81 | 5.5% | 25.2% | Chemical industry — Basic chemicals — Chemicals: Furnaces - Thermal |
| 4 | 4.57 | 3.7% | 28.9% | Non-metallic mineral products — Ceramics & other NMM — Ceramics: Thermal kiln |
| 5 | 4.36 | 3.5% | 32.4% | Chemical industry — Other chemicals — High-enthalpy heat processing - Steam |
| 6 | 3.35 | 2.7% | 35.1% | Chemical industry — Basic chemicals — Fans and pumps |
| 7 | 3.17 | 2.5% | 37.7% | Pulp, paper and printing — Paper production — Paper: Paper machine - Steam use |
| 8 | 3.04 | 2.4% | 40.1% | Other industrial sectors — Other Industrial sectors: Thermal processing |
| 9 | 3.03 | 2.4% | 42.6% | Iron and steel — Integrated steelworks — Steel: Blast /Basic oxygen furnace |
| 10 | 2.91 | 2.3% | 44.9% | Non-metallic mineral products — Cement — Cement: Clinker production (kilns) |

## 4. End-use kind, EU27 2019

Leaves are summed across sub-sectors. Each IDEES row label goes to one kind. A label that appears in several branches is listed once. Thermal, steam and electric parts of the same step stay with the kind of that part.

| Kind | TWh | share | electricity TWh |
| --- | ---: | ---: | ---: |
| furnaces, kilns and process heat | 981.2 | 35.1% | 198.2 |
| steam | 915.6 | 32.8% | 0.0 |
| motors, pumps, fans, compressed air | 536.6 | 19.2% | 509.0 |
| drying | 86.5 | 3.1% | 13.5 |
| other | 72.5 | 2.6% | 72.5 |
| cooling and refrigeration | 59.9 | 2.1% | 29.3 |
| electrochemical or electric arc | 57.6 | 2.1% | 57.6 |
| low-enthalpy heat | 55.4 | 2.0% | 22.5 |
| lighting | 30.2 | 1.1% | 30.2 |
| **Total** | **2795.4** | **100%** | |

Labels in each kind:

**furnaces, kilns and process heat.** Alumina production: Refining; Aluminium finishing - Thermal; Aluminium processing - Electric; Aluminium processing - Thermal; Cement: Clinker production (kilns); Cement: Pre-heating and pre-calcination; Ceramics: Electric furnace; Ceramics: Electric kiln; Ceramics: Thermal furnace; Ceramics: Thermal kiln; Chemicals: Furnaces - Electric; Chemicals: Furnaces - Thermal; Food: Direct Heat - Electric; Food: Direct Heat - Microwave; Food: Direct Heat - Thermal; Food: Process Heat - Electric; Food: Process Heat - Microwave; Food: Process Heat - Thermal; Glass: Annealing - electric; Glass: Annealing - thermal; Glass: Electric melting tank; Glass: Thermal melting tank; High-enthalpy heat processing - Electric (microwave); Mach. Eq.: Electric Foundries; Mach. Eq.: Electric connection; Mach. Eq.: Heat treatment - Electric; Mach. Eq.: Heat treatment - Thermal; Mach. Eq.: Thermal Foundries; Mach. Eq.: Thermal connection; Metal finishing - Thermal; Metal processing - Electric; Metal processing - Thermal; Metal production - Electric; Metal production - Thermal; Other Industrial sectors: Electric processing; Other Industrial sectors: Thermal processing; Paper: Stock preparation - Thermal; Secondary aluminium - Electric; Secondary aluminium - Thermal; Steel: Blast /Basic oxygen furnace; Steel: Furnaces, refining and rolling - Electric; Steel: Furnaces, refining and rolling - Thermal; Steel: Product finishing - Thermal; Steel: Sinter/Pellet-making; Steel: Smelters; Trans. Eq.: Electric Foundries; Trans. Eq.: Electric connection; Trans. Eq.: Heat treatment - Electric; Trans. Eq.: Heat treatment - Thermal; Trans. Eq.: Thermal Foundries; Trans. Eq.: Thermal connection.

**steam.** Alumina production: High-enthalpy heat; Aluminium finishing - Steam; Cement: Precasting - Steam; Chemicals: Steam processing; Food: Steam processing; High-enthalpy heat processing - Steam; Mach. Eq.: Steam processing; Metal finishing - Steam; Other Industrial sectors: Steam processing; Paper: Paper machine - Steam use; Paper: Product finishing - Steam use; Pulp: Pulping thermal; Steel: Product finishing - Steam; Textiles: Pretreatment with steam; Textiles: Wet processing with steam; Trans. Eq.: Steam processing; Wood: Specific processes with steam.

**motors, pumps, fans, compressed air.** Air compressors; Cement: Grinding, milling of raw material; Cement: Grinding, packaging and precasting (electricity); Ceramics: Mixing of raw material; Chemicals: Generic electric process; Fans and pumps; Food: Electric machinery; Mach. Eq.: General machinery; Motor drives; Other Industrial sectors: Diesel motors (incl. biofuels); Other Industrial sectors: Electric machinery; Paper: Paper machine - Electricity; Paper: Stock preparation - Mechanical; Pulp: Pulping electric; Pulp: Wood preparation, grinding; Textiles: Electric general machinery; Trans. Eq.: General machinery; Wood: Electric mechanical processes.

**drying.** Ceramics: Microwave drying and sintering; Ceramics: Steam drying and sintering; Ceramics: Thermal drying and sintering; Food: Electric drying; Food: Freeze drying; Food: Microwave drying; Food: Steam drying; Food: Thermal drying; Other Industries: Electric drying; Other Industries: Steam drying; Other Industries: Thermal drying; Textiles: Electric drying; Textiles: Microwave drying; Textiles: Steam drying; Textiles: Thermal drying; Wood: Electric drying; Wood: Microwave drying; Wood: Steam drying; Wood: Thermal drying.

**other.** Aluminium finishing - Electric; Glass: Finishing processes; Glass: Forming; Mach. Eq.: Product finishing; Metal finishing - Electric; Paper: Product finishing - Electricity; Printing and publishing; Pulp: Cleaning; Steel: Product finishing - Electric; Textiles: Finishing Electric; Trans. Eq.: Product finishing; Wood: Finishing Electric.

**cooling and refrigeration.** Chemicals: Process cooling - Electric; Chemicals: Process cooling - Natural gas and biogas; Chemicals: Process cooling - Steam; Food: Electric cooling; Food: Steam cooling; Food: Thermal cooling; Other Industries: Electric cooling; Other Industries: Steam cooling; Other Industries: Thermal cooling.

**electrochemical or electric arc.** Aluminium electrolysis (smelting); Steel: Electric arc.

**low-enthalpy heat.** Low-enthalpy heat.

**lighting.** Lighting.

Notes on the assignment. Steam includes high-enthalpy steam rows (basic chemicals, other chemicals, alumina) and pulping, because those IDEES rows are steam. Drying includes the ceramics rows whose labels say drying and sintering. Motors, pumps, fans and compressed air include diesel motors in other industries, 27.6 TWh, which have no electricity; the rest of that kind is electric. Electrochemical or electric arc is only the rows 'Steel: Electric arc' and 'Aluminium electrolysis (smelting)'. Fuel-fired steel smelters stay under furnaces, kilns and process heat. Electric product finishing, glass forming, printing and pulp cleaning are 'other'. Ceramics electric kilns and electric furnaces stay under furnaces, kilns and process heat.

## 5. Physical output and specific energy, EU27

Specific energy is branch final energy divided by the physical output on the sector sheet: MWh/t = ktoe × 11.63 / kt. It matches the sheet row 'Energy intensity (toe/t of output)' times 11.63. It is the whole branch, not the kiln or the furnace alone. Food, transport equipment, machinery, textiles, wood and other industries have a physical-output index, not tonnes, so no MWh/t.

| Product | Output 2019 | Unit | Final energy TWh | Electricity TWh | MWh/t |
| --- | ---: | --- | ---: | ---: | ---: |
| Integrated steelworks | 86887 | kt steel | 201.1 | 53.6 | 2.31 |
| Electric arc steel | 63945 | kt steel | 87.4 | 53.4 | 1.37 |
| Alumina | 6223 | kt alumina | 22.4 | 5.3 | 3.59 |
| Primary aluminium | 2036 | kt aluminium | 31.8 | 28.6 | 15.59 |
| Secondary aluminium | 3413 | kt aluminium | 6.4 | 2.6 | 1.88 |
| Other non-ferrous metals | 13309 | kt lead-equivalent | 50.2 | 24.5 | 3.77 |
| Basic chemicals | 71218 | kt ethylene-equivalent | 407.2 | 114.0 | 5.72 |
| Other chemicals | 24010 | kt ethylene-equivalent | 145.6 | 38.9 | 6.06 |
| Pharmaceuticals | 9221 | kt ethylene-equivalent | 42.5 | 12.7 | 4.61 |
| Cement | 173894 | kt cement | 159.1 | 15.5 | 0.91 |
| Ceramics and other non-metallic minerals | 262074 | kt bricks-equivalent | 160.2 | 27.5 | 0.61 |
| Glass | 35495 | kt glass | 71.4 | 21.2 | 2.01 |
| Pulp | 38415 | kt pulp | 141.2 | 44.5 | 3.68 |
| Paper | 86151 | kt paper | 218.1 | 42.8 | 2.53 |
| Printing | 10322 | kt paper-equivalent | 18.8 | 16.3 | 1.82 |

Basic-chemicals feedstock is outside the table. It is 832.3 TWh in 2019, 11.69 MWh per tonne of ethylene-equivalent. The sheet's headline energy intensity for basic chemicals adds this feedstock to final energy. Cement output is tonnes of cement, not clinker. Aluminium production on the sheet is the sum of the primary and secondary rows.

## 6. Consistency with Eurostat final consumption in industry

IDEES industry final energy in 2019 is 2795.4 TWh for EU27 and 124.3 TWh for Belgium. The comparison figures given for Eurostat `nrg_bal_c` FC_IND_E are 2800 TWh (EU27) and 124.4 TWh (Belgium). EU27 is lower by 4.6 TWh (0.16%). Belgium is lower by 0.05 TWh.

What the sheets say about the boundary:

- `Ind_Summary` labels the total 'Energy consumption (ktoe)' and the fuel block 'by fuel (EUROSTAT DATA)'. That total equals the sum of the sector rows and the sum of the FEC leaves (240365.09 ktoe).
- Non-energy use is a separate block, 1028.2 TWh in EU27 2019 (basic chemicals 832.3 TWh, other industrial sectors 195.9 TWh). It is not in the 2795.4 TWh. Adding it would put IDEES well above the Eurostat industry figure, so the gap is not missing feedstock.
- Coke is inside iron and steel (16.0 TWh in 2019), on the blast-furnace rows. There is no separate coke-oven or blast-furnace transformation total outside industry.
- Ambient heat (3.68 TWh), solar (0.21 TWh) and geothermal (0.04 TWh) are inside the IDEES total, under low-enthalpy heat. They are too small, and already included, to explain a shortfall against 2800 TWh.
- The other-industries sheet footnote reads: 'Energy consumption includes consumption in Mining and Quarrying and Construction sectors'. There is no separate mining or construction sheet.
- The EU27 residual of 4.6 TWh is not identified by any further label. 2795 TWh rounded to the nearest 10 TWh is 2800, and the Belgian total matches 124.4 TWh to one decimal.

## 7. What IDEES does not resolve

These are the gaps a library of process archetypes would have to fill. They are read off the sheet structure, not inferred.

- Food, textiles, wood, machinery and transport equipment have generic end uses only (steam, ovens or furnaces, drying, cooling, foundries, heat treatment, motors). They are not split by product.
- Basic chemicals are not split by chemical. Output is kilotonnes of ethylene-equivalent. The energy rows are steam, furnaces, process cooling, a generic electric process, and the cross-cutting uses. Feedstock is one non-energy block.
- Other chemicals and pharmaceuticals use the same generic end uses, also on an ethylene-equivalent output.
- Cement is one block. There is no separate clinker output and no dry-kiln or wet-kiln split. The kiln row is 'Cement: Clinker production (kilns)'.
- Ceramics and other non-metallic minerals are one block, in kilotonnes of bricks-equivalent. No lime, plaster or brick split. Glass is one block, with melting, forming, annealing and finishing, and no flat-glass or container-glass split.
- Other non-ferrous metals are one block, in kilotonnes of lead-equivalent. Primary and secondary aluminium are separate; alumina is separate.
- Printing is one electric row, 'Printing and publishing', plus the cross-cutting uses.
- Mining, quarrying and construction are inside 'Other industrial sectors', which otherwise has generic steam, process heat, drying, cooling, diesel motors and electric machinery.
- Lighting, motor drives, fans and pumps, air compressors and low-enthalpy heat are repeated in every branch. They are not tied to a production step.
- The deepest technical split is thermal / steam / electric. There is no temperature level, equipment size or site.
- Six sub-sectors have physical output only as an index, so specific energy in MWh per tonne is not available there.
- Non-energy use in other industrial sectors (see section 6) has no process split.

## Caveats

TWh figures in the tables are rounded to one decimal (two decimals for Belgium's top 10 and for the small fuel rows in section 6). Shares use the unrounded totals. The 2023 columns are the 2023 values stored on the same sheets; this note does not describe how they were constructed. Low-enthalpy heat includes ambient heat used by heat pumps as well as fuels and electricity.

## Appendix: extraction script

The first script reads the two workbooks, checks leaf sums against `Ind_Summary`, and writes `/tmp/idees_extract/extract.json`. The second script builds this note from that file.

```python
#!/usr/bin/env python3
"""Extract JRC-IDEES-2023 industry final energy by sub-sector and process.

Reads the Industry workbooks only. Final energy is the FEC-coded rows.
NONENERGY-coded feedstock is excluded from final energy and reported aside.
1 ktoe = 11.63 GWh.
"""

from __future__ import annotations

import json
from collections import defaultdict
from openpyxl import load_workbook

KTOE_TO_TWH = 11.63 / 1000.0  # 1 ktoe = 11.63 GWh
KTOE_TO_MWH = 11.63 * 1000.0  # 1 ktoe = 11 630 MWh

SECTORS = [
    "ISI", "NFM", "CHI", "NMM", "PPA", "FBT", "TRE", "MAE", "TEL", "WWP", "OIS",
]
SECTOR_NAME = {
    "ISI": "Iron and steel",
    "NFM": "Non-ferrous metals",
    "CHI": "Chemical industry",
    "NMM": "Non-metallic mineral products",
    "PPA": "Pulp, paper and printing",
    "FBT": "Food, beverages and tobacco",
    "TRE": "Transport equipment",
    "MAE": "Machinery equipment",
    "TEL": "Textiles and leather",
    "WWP": "Wood and wood products",
    "OIS": "Other industrial sectors",
}

# Fuel carriers sitting under a process total. An ELEC/MECH/GENERIC/MICROW
# row is an end use, not a fuel line.
FUEL_CARRIERS = {"THERM", "STEAM", "HP"}

# Kind of end use. Every process token that occurs as a leaf must be listed.
# Ambiguous tokens are resolved in kind_of().
KIND_BY_PROCESS = {
    "LIGHT": "lighting",
    "AIRCOMP": "motors, pumps, fans, compressed air",
    "MOTOR": "motors, pumps, fans, compressed air",
    "FANS": "motors, pumps, fans, compressed air",
    "GENERIC": "motors, pumps, fans, compressed air",
    "GRINDING_RAW": "motors, pumps, fans, compressed air",
    "MIXING": "motors, pumps, fans, compressed air",
    "PREPARATION_ELEC": "motors, pumps, fans, compressed air",
    "PULPING_MECH": "motors, pumps, fans, compressed air",
    "PRECAST": "motors, pumps, fans, compressed air",
    "PAPER_MACHINE_ELEC": "motors, pumps, fans, compressed air",
    "LOW_ENTH": "low-enthalpy heat",
    "DRYING": "drying",
    "DRYING_STEAM": "drying",
    "DRYING_ELEC": "drying",
    "DRYING_FREEZE": "drying",
    "DRYING_MICROW": "drying",
    "PROC_COOL": "cooling and refrigeration",
    "PROC_COOL_STEAM": "cooling and refrigeration",
    "PROC_COOL_ELEC": "cooling and refrigeration",
    "PROC_COOL_THERM": "cooling and refrigeration",
    "ARC_FURNACE": "electrochemical or electric arc",
    "FINISHING_STEAM": "steam",
    "SEC_FINISHING_STEAM": "steam",
    "OTH_FINISHING_STEAM": "steam",
    "PRECAST_STEAM": "steam",
    "PROCESSING_STEAM": "steam",
    "PULPING": "steam",
    "PAPER_MACHINE": "steam",
    "PRETREAT": "steam",
    "A_PRODUCTION": "steam",
    "SINTERING": "furnaces, kilns and process heat",
    "BLAST_FURNACE": "furnaces, kilns and process heat",
    "REFINING": "furnaces, kilns and process heat",
    "A_REFINING": "furnaces, kilns and process heat",
    "PROC_HEAT": "furnaces, kilns and process heat",
    "PROC_HEAT_ELEC": "furnaces, kilns and process heat",
    "PROC_HEAT_MICROW": "furnaces, kilns and process heat",
    "OVEN": "furnaces, kilns and process heat",
    "OVEN_MICROW": "furnaces, kilns and process heat",
    "KILN": "furnaces, kilns and process heat",
    "KILN_THERM": "furnaces, kilns and process heat",
    "KILN_ELEC": "furnaces, kilns and process heat",
    "PREHEAT": "furnaces, kilns and process heat",
    "FOUNDRY": "furnaces, kilns and process heat",
    "HEAT_TREAT": "furnaces, kilns and process heat",
    "MELTING": "furnaces, kilns and process heat",
    "MELTING_ELEC": "furnaces, kilns and process heat",
    "ANNEALING": "furnaces, kilns and process heat",
    "ANNEALING_ELEC": "furnaces, kilns and process heat",
    "SEC_REMELTING": "furnaces, kilns and process heat",
    "OTH_PRODUCTION": "furnaces, kilns and process heat",
    "SEC_PROCESSING": "furnaces, kilns and process heat",
    "OTH_PROCESSING": "furnaces, kilns and process heat",
    "CONNECTION_THERM": "furnaces, kilns and process heat",
    "CONNECTION_ELEC": "furnaces, kilns and process heat",
    "PREPARATION": "furnaces, kilns and process heat",
    "FINISHING_ELEC": "furnaces, kilns and process heat",  # overridden below when it is not a furnace
    "FORMING": "other",
    "BLEACHING": "other",
    "PRINTING": "other",
}


def kind_of(process, carrier, fuel, label):
    lab = label.lower()
    if process == "SMELTING" and carrier == "ELEC":
        return "electrochemical or electric arc"
    if process == "SMELTING":
        return "furnaces, kilns and process heat"
    if process == "PROCESSING":
        if "steam" in lab:
            return "steam"
        return "furnaces, kilns and process heat"
    if process == "PREPARATION" and carrier == "MECH":
        return "motors, pumps, fans, compressed air"
    if process == "FINISHING":
        if "steam" in lab:
            return "steam"
        if "furnace" in lab:
            return "furnaces, kilns and process heat"
        if fuel == "ELEC" or "electric" in lab:
            return "other"
        return "furnaces, kilns and process heat"
    if process in ("SEC_FINISHING", "OTH_FINISHING"):
        if fuel == "ELEC" or "electric" in lab:
            return "other"
        return "furnaces, kilns and process heat"
    if process == "FINISHING_ELEC" and "furnace" not in lab and "kiln" not in lab:
        return "other"
    if process not in KIND_BY_PROCESS:
        raise SystemExit(f"unmapped process token {process!r} label {label!r}")
    return KIND_BY_PROCESS[process]


def year_columns(ws):
    header = next(ws.iter_rows(min_row=1, max_row=1, values_only=True))
    cols = {}
    for i, cell in enumerate(header):
        if isinstance(cell, (int, float)) and 1990 <= int(cell) <= 2100:
            cols[int(cell)] = i
    return cols


def num(value):
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    raise SystemExit(f"non-numeric value {value!r}")


def parse_fec(path, cc):
    wb = load_workbook(path, read_only=True, data_only=True)
    ws0 = wb[f"{SECTORS[0]}_fec"]
    cols = year_columns(ws0)
    for year in (2019, 2023):
        if year not in cols:
            raise SystemExit(f"{cc}: year {year} missing, have {sorted(cols)}")
    leaves = []
    nonenergy = []
    checks = []
    for sec in SECTORS:
        ws = wb[f"{sec}_fec"]
        # read the detail block
        rows = []
        pending_header = None
        branch_label = {}
        for i, row in enumerate(ws.iter_rows(min_row=5, max_col=105, values_only=True), 5):
            label = row[0]
            text = "" if label is None else str(label).replace("\n", " ").strip()
            if "Market shares" in text:
                break
            code = row[104]
            values = {y: num(row[cols[y]]) for y in (2019, 2023)}
            if code is None:
                if text:
                    pending_header = text
                    rows.append({"header": text, "values": values, "row": i})
                continue
            parts = str(code).split(".")
            if len(parts) != 8 or parts[0] not in ("FEC", "NONENERGY"):
                raise SystemExit(f"unexpected code {code}")
            rec = {
                "row": i,
                "label": text,
                "family": parts[0],
                "sec": parts[3],
                "branch": parts[4],
                "process": parts[5],
                "carrier": parts[6],
                "fuel": parts[7],
                "code": str(code),
                "values": values,
            }
            if parts[3] != sec:
                raise SystemExit(f"sector mismatch {code}")
            rows.append(rec)
            if parts[0] == "FEC" and parts[4] == "TOTAL" or (
                parts[0] == "FEC" and parts[5] == "TOTAL" and parts[6] == "TOTAL" and parts[7] == "TOTAL"
            ):
                branch_label[parts[4]] = text
            if parts[0] == "FEC" and parts[5] == "TOTAL" and pending_header and parts[4] not in branch_label:
                branch_label[parts[4]] = pending_header
        # headers before the first coded row of a branch
        seen_branch = set()
        last_header = None
        for rec in rows:
            if "code" not in rec:
                last_header = rec["header"]
                continue
            b = rec["branch"]
            if b not in seen_branch:
                seen_branch.add(b)
                if b not in branch_label and last_header:
                    branch_label[b] = last_header
        # group FEC rows
        groups = defaultdict(list)
        for rec in rows:
            if "code" not in rec or rec["family"] != "FEC":
                if "code" in rec and rec["family"] == "NONENERGY" and rec["fuel"] == "TOTAL" and rec["process"] == "TOTAL" and rec["carrier"] == "TOTAL":
                    nonenergy.append({
                        "cc": cc, "sec": sec, "label": rec["label"],
                        "ktoe": rec["values"],
                    })
                continue
            if rec["process"] == "TOTAL":
                # branch total
                continue
            groups[(rec["branch"], rec["process"])].append(rec)
        branch_totals = {}
        for rec in rows:
            if "code" not in rec or rec["family"] != "FEC":
                continue
            if rec["process"] == "TOTAL" and rec["carrier"] == "TOTAL" and rec["fuel"] == "TOTAL":
                branch_totals[rec["branch"]] = rec["values"]
        for (branch, process), grows in groups.items():
            carriers_with_total = {r["carrier"] for r in grows if r["fuel"] == "TOTAL"}
            end_uses = []
            for r in grows:
                if r["fuel"] == "TOTAL":
                    if r["carrier"] != "TOTAL":
                        end_uses.append(r)
                    continue
                if r["carrier"] in carriers_with_total and r["carrier"] != "TOTAL":
                    continue  # fuel under a carrier aggregate
                if "TOTAL" in carriers_with_total and r["carrier"] in FUEL_CARRIERS:
                    continue  # fuel under the process total
                end_uses.append(r)
            if not end_uses:
                totals = [r for r in grows if r["carrier"] == "TOTAL" and r["fuel"] == "TOTAL"]
                if len(totals) != 1:
                    raise SystemExit(f"no leaf for {sec} {branch} {process}: {grows}")
                end_uses = totals
            for leaf in end_uses:
                if leaf["fuel"] == "TOTAL":
                    elec = {y: 0.0 for y in (2019, 2023)}
                    for r in grows:
                        if r["fuel"] != "ELEC":
                            continue
                        if leaf["carrier"] == "TOTAL" or r["carrier"] == leaf["carrier"]:
                            for y in elec:
                                elec[y] += r["values"][y]
                else:
                    elec = {y: (leaf["values"][y] if leaf["fuel"] == "ELEC" else 0.0) for y in (2019, 2023)}
                kind = kind_of(leaf["process"], leaf["carrier"], leaf["fuel"], leaf["label"])
                leaves.append({
                    "cc": cc,
                    "sec": sec,
                    "sector": SECTOR_NAME[sec],
                    "branch": branch,
                    "branch_label": branch_label.get(branch, branch),
                    "process": process,
                    "carrier": leaf["carrier"],
                    "fuel": leaf["fuel"],
                    "label": leaf["label"],
                    "kind": kind,
                    "ktoe": leaf["values"],
                    "elec_ktoe": elec,
                    "row": leaf["row"],
                })
        # check branch totals
        leaf_sum = defaultdict(lambda: {2019: 0.0, 2023: 0.0})
        for lf in leaves:
            if lf["sec"] != sec:
                continue
            for y in (2019, 2023):
                leaf_sum[lf["branch"]][y] += lf["ktoe"][y]
        for branch, total in branch_totals.items():
            for y in (2019, 2023):
                got = leaf_sum[branch][y]
                if abs(got - total[y]) > 0.05:
                    checks.append(f"FAIL {cc} {sec} {branch} {y}: leaves {got:.2f} vs branch {total[y]:.2f}")
        # branches with no total row
        for branch, got in leaf_sum.items():
            if branch not in branch_totals:
                checks.append(f"NO_BRANCH_TOTAL {cc} {sec} {branch} {got[2019]:.2f} {got[2023]:.2f} label={branch_label.get(branch)}")
    wb.close()
    return leaves, nonenergy, checks


def summary_block(path):
    """Energy consumption and non-energy use from Ind_Summary, plus physical output."""
    wb = load_workbook(path, read_only=True, data_only=True)
    ws = wb["Ind_Summary"]
    cols = year_columns(ws)
    energy = {}
    nonenergy = {}
    mode = None
    depth = None
    for row in ws.iter_rows(min_row=1, max_col=25, values_only=True):
        label = row[0]
        if label is None:
            continue
        text = str(label).replace("\n", " ").strip()
        if text.startswith("Energy consumption"):
            mode, depth = "energy", None
            continue
        if text.startswith("Non-energy use"):
            mode, depth = "nonenergy", None
            continue
        if text.startswith("CO2 emissions") or text.startswith("Value added intensity"):
            mode = None
            continue
        if mode is None:
            continue
        if text.startswith("by fuel"):
            depth = "fuel"
            bucket = energy if mode == "energy" else nonenergy
            bucket["__total__"] = {y: num(row[cols[y]]) for y in (2019, 2023)}
            continue
        if text.startswith("by sector"):
            depth = "sector"
            bucket = energy if mode == "energy" else nonenergy
            bucket["__by_sector__"] = {y: num(row[cols[y]]) for y in (2019, 2023)}
            continue
        if depth == "sector":
            bucket = energy if mode == "energy" else nonenergy
            bucket.setdefault("sectors", {})[text] = {y: num(row[cols[y]]) for y in (2019, 2023)}
        elif depth == "fuel" and text == "Electricity":
            energy["electricity"] = {y: num(row[cols[y]]) for y in (2019, 2023)}
        elif depth == "fuel" and text in ("Solar", "Geothermal", "Ambient heat", "Coke"):
            energy.setdefault("fuels", {})[text] = {y: num(row[cols[y]]) for y in (2019, 2023)}
    # physical output and the OIS footnote
    physical = {}
    footnotes = {}
    for sec in SECTORS:
        ws = wb[sec]
        cols = year_columns(ws)
        capture = False
        items = []
        for row in ws.iter_rows(min_row=1, max_col=25, values_only=True):
            label = row[0]
            if label is None:
                if capture and items:
                    break
                continue
            text = str(label).replace("\n", " ").strip()
            if text.startswith("Physical output"):
                capture = True
                items.append((text, {y: num(row[cols[y]]) for y in (2019, 2023)}))
                continue
            if capture:
                if text.startswith("Installed") or text.startswith("Capacity") or text.startswith("Energy"):
                    break
                items.append((text, {y: num(row[cols[y]]) for y in (2019, 2023)}))
            if text.startswith("*"):
                footnotes[sec] = text
        physical[sec] = items
        # also grab a footnote that sits on the energy header, stored in a later row
        for row in ws.iter_rows(min_row=1, max_col=1, values_only=True):
            if row[0] and str(row[0]).startswith("*"):
                footnotes[sec] = str(row[0]).replace("\n", " ").strip()
    wb.close()
    return {"energy": energy, "nonenergy": nonenergy, "physical": physical, "footnotes": footnotes, "cols_ok": True}


def twh(ktoe):
    return ktoe * KTOE_TO_TWH


def coverage(sorted_pairs, total):
    out = []
    cum = 0.0
    for p in sorted_pairs:
        cum += p["twh"]
        out.append({**p, "share": p["twh"] / total if total else 0.0, "cum": cum / total if total else 0.0})
    def n_to(frac):
        for i, p in enumerate(out, 1):
            if p["cum"] >= frac - 1e-12:
                return i
        return len(out)
    return out, {80: n_to(0.80), 90: n_to(0.90), 95: n_to(0.95)}


def pair_name(lf, multi_branch):
    if multi_branch:
        return f"{lf['branch_label']} | {lf['label']}"
    return lf["label"]


def main():
    sources = {
        "EU27": "/tmp/idees_extract/JRC-IDEES-2023_Industry_EU27.xlsx",
        "BE": "/tmp/idees_extract/JRC-IDEES-2023_Industry_BE.xlsx",
    }
    all_leaves = {}
    all_ne = {}
    all_checks = {}
    summaries = {}
    for cc, path in sources.items():
        leaves, ne, checks = parse_fec(path, cc)
        all_leaves[cc] = leaves
        all_ne[cc] = ne
        all_checks[cc] = checks
        summaries[cc] = summary_block(path)
        print(f"\n==== {cc} checks ({len(checks)}) ====")
        for c in checks:
            print(" ", c)
        # compare to Ind_Summary
        sec_ktoe = defaultdict(lambda: {2019: 0.0, 2023: 0.0})
        sec_elec = defaultdict(lambda: {2019: 0.0, 2023: 0.0})
        for lf in leaves:
            for y in (2019, 2023):
                sec_ktoe[lf["sector"]][y] += lf["ktoe"][y]
                sec_elec[lf["sector"]][y] += lf["elec_ktoe"][y]
        print(f"---- {cc} sector vs Ind_Summary ----")
        summary_sectors = summaries[cc]["energy"]["sectors"]
        for label, vals in summary_sectors.items():
            # skip sub-branch rows; match top sectors by exact stripped name
            key = label.strip()
            if key not in SECTOR_NAME.values() and key not in (
                "Iron and steel", "Non-ferrous metals", "Chemical industry",
                "Non-metallic mineral products", "Pulp, paper and printing",
            ):
                continue
            got = sec_ktoe.get(key, {2019: None, 2023: None})
            if got[2019] is None:
                continue
            for y in (2019, 2023):
                diff = got[y] - vals[y]
                flag = "OK" if abs(diff) < 0.1 else "DIFF"
                print(f"  {flag} {y} {key}: leaves {got[y]:.2f} summary {vals[y]:.2f} diff {diff:.2f}")
        total_leaves = {y: sum(lf["ktoe"][y] for lf in leaves) for y in (2019, 2023)}
        total_elec = {y: sum(lf["elec_ktoe"][y] for lf in leaves) for y in (2019, 2023)}
        et = summaries[cc]["energy"]["__total__"]
        ee = summaries[cc]["energy"].get("electricity", {})
        for y in (2019, 2023):
            print(f"  TOTAL {y}: leaves {total_leaves[y]:.2f} ktoe = {twh(total_leaves[y]):.3f} TWh; summary {et[y]:.2f}")
            print(f"  ELEC  {y}: leaves {total_elec[y]:.2f} summary {ee.get(y)}")
        print("  NONENERGY fec", [(n["label"], {y: round(n["ktoe"][y], 1) for y in (2019, 2023)}) for n in ne])
        print("  footnotes", summaries[cc]["footnotes"])
        print("  physical", {s: [it[0] for it in items] for s, items in summaries[cc]["physical"].items()})

    # multi-branch flags
    result = {"leaves": all_leaves, "summaries_energy_total": {}, "pair_counts": {}}
    for cc in sources:
        leaves = all_leaves[cc]
        branches_in = defaultdict(set)
        for lf in leaves:
            branches_in[lf["sec"]].add(lf["branch"])
        total = sum(lf["ktoe"][2019] for lf in leaves)
        pairs = []
        for lf in leaves:
            pairs.append({
                "sector": lf["sector"],
                "sec": lf["sec"],
                "process": pair_name(lf, len(branches_in[lf["sec"]]) > 1),
                "label": lf["label"],
                "branch_label": lf["branch_label"],
                "kind": lf["kind"],
                "twh": twh(lf["ktoe"][2019]),
                "elec_twh": twh(lf["elec_ktoe"][2019]),
                "twh_2023": twh(lf["ktoe"][2023]),
                "elec_twh_2023": twh(lf["elec_ktoe"][2023]),
            })
        pairs.sort(key=lambda p: (-p["twh"], p["sector"], p["process"]))
        ranked, nreach = coverage(pairs, twh(total))
        result["pair_counts"][cc] = {"n": len(ranked), "reach": nreach, "total_twh": twh(total)}
        # write compact ranked json later
        all_leaves[cc + "_ranked"] = ranked
        print(f"\n{cc} 2019 pairs {len(ranked)} reach {nreach} total {twh(total):.2f} TWh")
        print("TOP 15")
        for i, p in enumerate(ranked[:15], 1):
            print(f"  {i:2d} {p['share']*100:5.2f}% cum {p['cum']*100:5.2f}% {p['twh']:7.2f}  {p['sector']} | {p['process']}")

    # kinds EU27 2019
    print("\n==== KINDS EU27 2019 ====")
    kind_sum = defaultdict(lambda: {"twh": 0.0, "elec": 0.0, "labels": set()})
    for lf in all_leaves["EU27"]:
        k = kind_sum[lf["kind"]]
        k["twh"] += twh(lf["ktoe"][2019])
        k["elec"] += twh(lf["elec_ktoe"][2019])
        k["labels"].add(lf["label"])
    total = sum(v["twh"] for v in kind_sum.values())
    for k, v in sorted(kind_sum.items(), key=lambda kv: -kv[1]["twh"]):
        print(f"  {v['twh']:8.2f} ({100*v['twh']/total:5.1f}%) elec {v['elec']:.2f}  {k}")
        print("     ", "; ".join(sorted(v["labels"])))

    # save machine-readable extract
    def conv_leaf(lf):
        return {
            "cc": lf["cc"], "sec": lf["sec"], "sector": lf["sector"],
            "branch": lf["branch"], "branch_label": lf["branch_label"],
            "process": lf["process"], "label": lf["label"], "kind": lf["kind"],
            "ktoe_2019": lf["ktoe"][2019], "ktoe_2023": lf["ktoe"][2023],
            "elec_ktoe_2019": lf["elec_ktoe"][2019], "elec_ktoe_2023": lf["elec_ktoe"][2023],
        }
    payload = {
        "leaves": {cc: [conv_leaf(lf) for lf in all_leaves[cc]] for cc in sources},
        "ranked": {cc: all_leaves[cc + "_ranked"] for cc in sources},
        "nonenergy": all_ne,
        "summaries": {
            cc: {
                "energy_total": summaries[cc]["energy"]["__total__"],
                "electricity": summaries[cc]["energy"].get("electricity"),
                "fuels": summaries[cc]["energy"].get("fuels"),
                "sectors": summaries[cc]["energy"]["sectors"],
                "nonenergy_total": summaries[cc]["nonenergy"].get("__total__"),
                "nonenergy_sectors": summaries[cc]["nonenergy"].get("sectors"),
                "physical": {s: [(n, v) for n, v in items] for s, items in summaries[cc]["physical"].items()},
                "footnotes": summaries[cc]["footnotes"],
            }
            for cc in sources
        },
    }
    with open("/tmp/idees_extract/extract.json", "w") as f:
        json.dump(payload, f)
    print("\nwrote /tmp/idees_extract/extract.json")


if __name__ == "__main__":
    main()
```

```python
#!/usr/bin/env python3
"""Build idees-coverage.md from extract.json. Numbers come only from that file."""

import json
import textwrap
from collections import defaultdict
from pathlib import Path

K = 11.63 / 1000.0
NOTE = Path("/home/sylvain/svn/pypsa-wal/docs/industrial-processes/idees-coverage.md")
SCRIPT = Path("/tmp/idees_extract/extract_idees.py")
DATA = json.loads(Path("/tmp/idees_extract/extract.json").read_text())

ORDER = [
    "Iron and steel",
    "Non-ferrous metals",
    "Chemical industry",
    "Non-metallic mineral products",
    "Pulp, paper and printing",
    "Food, beverages and tobacco",
    "Transport equipment",
    "Machinery equipment",
    "Textiles and leather",
    "Wood and wood products",
    "Other industrial sectors",
]

# Physical-output row -> (sector code, branch label, unit phrase)
PRODUCTS = [
    ("Integrated steelworks", "ISI", "Integrated steelworks", "kt steel"),
    ("Electric arc steel", "ISI", "Electric arc", "kt steel"),
    ("Alumina", "NFM", "Alumina production", "kt alumina"),
    ("Primary aluminium", "NFM", "Aluminium - primary production", "kt aluminium"),
    ("Secondary aluminium", "NFM", "Aluminium - secondary production", "kt aluminium"),
    ("Other non-ferrous metals", "NFM", "Other non-ferrous metals", "kt lead-equivalent"),
    ("Basic chemicals", "CHI", "Basic chemicals", "kt ethylene-equivalent"),
    ("Other chemicals", "CHI", "Other chemicals", "kt ethylene-equivalent"),
    ("Pharmaceuticals", "CHI", "Pharmaceutical products etc.", "kt ethylene-equivalent"),
    ("Cement", "NMM", "Cement", "kt cement"),
    ("Ceramics and other non-metallic minerals", "NMM", "Ceramics & other NMM", "kt bricks-equivalent"),
    ("Glass", "NMM", "Glass production", "kt glass"),
    ("Pulp", "PPA", "Pulp production", "kt pulp"),
    ("Paper", "PPA", "Paper production", "kt paper"),
    ("Printing", "PPA", "Printing and media reproduction", "kt paper-equivalent"),
]


def twh_of(ktoe):
    return ktoe * K


def phys_lookup():
    out = {}
    for sec, items in DATA["summaries"]["EU27"]["physical"].items():
        for name, vals in items:
            out[(sec, name.strip())] = vals
    return out


def branch_energy(cc):
    acc = defaultdict(lambda: {2019: [0.0, 0.0], 2023: [0.0, 0.0]})
    for lf in DATA["leaves"][cc]:
        for year, key in ((2019, "ktoe_2019"), (2023, "ktoe_2023")):
            acc[(lf["sector"], lf["branch_label"])][year][0] += lf[key]
            elec_key = "elec_ktoe_2019" if year == 2019 else "elec_ktoe_2023"
            acc[(lf["sector"], lf["branch_label"])][year][1] += lf[elec_key]
    return acc


def sector_energy(cc):
    acc = defaultdict(lambda: {2019: [0.0, 0.0], 2023: [0.0, 0.0]})
    for lf in DATA["leaves"][cc]:
        acc[lf["sector"]][2019][0] += lf["ktoe_2019"]
        acc[lf["sector"]][2019][1] += lf["elec_ktoe_2019"]
        acc[lf["sector"]][2023][0] += lf["ktoe_2023"]
        acc[lf["sector"]][2023][1] += lf["elec_ktoe_2023"]
    return acc


def wrap(text, width=100, indent=""):
    return textwrap.wrap(text, width=width, subsequent_indent=indent) or [""]


def kind_block():
    acc = defaultdict(lambda: {"twh": 0.0, "elec": 0.0, "labels": set()})
    for lf in DATA["leaves"]["EU27"]:
        acc[lf["kind"]]["labels"].add(lf["label"])
        if lf["ktoe_2019"] <= 0:
            continue
        acc[lf["kind"]]["twh"] += twh_of(lf["ktoe_2019"])
        acc[lf["kind"]]["elec"] += twh_of(lf["elec_ktoe_2019"])
    total = sum(v["twh"] for v in acc.values())
    rows = sorted(acc.items(), key=lambda kv: -kv[1]["twh"])
    return rows, total


def main():
    lines = []
    A = lines.append
    sec = {cc: sector_energy(cc) for cc in ("EU27", "BE")}
    br = branch_energy("EU27")
    phys = phys_lookup()
    eu_tot = {y: sum(sec["EU27"][s][y][0] for s in ORDER) for y in (2019, 2023)}
    be_tot = {y: sum(sec["BE"][s][y][0] for s in ORDER) for y in (2019, 2023)}
    eu_el = {y: sum(sec["EU27"][s][y][1] for s in ORDER) for y in (2019, 2023)}
    be_el = {y: sum(sec["BE"][s][y][1] for s in ORDER) for y in (2019, 2023)}

    A("# Industrial final energy in JRC-IDEES-2023")
    A("")
    intro = (
        "Source files: `data/jrc_idees/archive/2023-v1/EU27/JRC-IDEES-2023_Industry_EU27.xlsx` and "
        "`data/jrc_idees/archive/2023-v1/BE/JRC-IDEES-2023_Industry_BE.xlsx` (local JRC-IDEES-2023 release; "
        "copied to `/tmp/idees_extract` and read from there). "
        "Sheets used: `Ind_Summary` for the industry energy total, the fuel split, non-energy use and the sector split; "
        "each sector sheet (`ISI`, `NFM`, `CHI`, `NMM`, `PPA`, `FBT`, `TRE`, `MAE`, `TEL`, `WWP`, `OIS`) for physical output "
        "and the footnote on other industries; each `*_fec` sheet for the process split. "
        "Final energy is the rows coded `FEC.ktoe`. Rows coded `NONENERGY.ktoe` (chemical feedstock) are excluded and reported separately. "
        "A leaf is the deepest end-use row that is not a fuel line. Fuel lines (solids, coke, oil, gas, biomass, distributed steam, electricity, ambient heat and the like) stay inside the leaf. "
        "Where IDEES splits a step into thermal, steam and electric rows, those rows are the leaves and the parent total is not added. "
        "Both workbooks have 254 leaf rows. "
        "Conversion used throughout: 1 ktoe = 11.63 GWh. "
        "Leaf sums match the `Ind_Summary` sector totals to 0.01 ktoe in both countries and both years."
    )
    lines.extend(wrap(intro))
    A("")
    A("## 1. Sub-sectors")
    A("")
    A("Final energy and the electricity inside it. Share is of that country's industry total.")
    A("")
    for cc, tot, el, title in (
        ("EU27", eu_tot, eu_el, "EU27"),
        ("BE", be_tot, be_el, "Belgium"),
    ):
        A(f"**{title}.**")
        A("")
        A("| Sub-sector | 2019 TWh | of which electricity | share | 2023 TWh | of which electricity | share |")
        A("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for s in ORDER:
            a, ae = sec[cc][s][2019]
            b, be_ = sec[cc][s][2023]
            A(f"| {s} | {twh_of(a):.1f} | {twh_of(ae):.1f} | {100*twh_of(a)/twh_of(tot[2019]):.1f}% | {twh_of(b):.1f} | {twh_of(be_):.1f} | {100*twh_of(b)/twh_of(tot[2023]):.1f}% |")
        A(f"| **Total** | **{twh_of(tot[2019]):.1f}** | **{twh_of(el[2019]):.1f}** | **100%** | **{twh_of(tot[2023]):.1f}** | **{twh_of(el[2023]):.1f}** | **100%** |")
        A("")
    A(f"Electricity is {100*twh_of(eu_el[2019])/twh_of(eu_tot[2019]):.1f}% of EU27 industry in 2019 and {100*twh_of(eu_el[2023])/twh_of(eu_tot[2023]):.1f}% in 2023. "
      f"In Belgium it is {100*twh_of(be_el[2019])/twh_of(be_tot[2019]):.1f}% in 2019 and {100*twh_of(be_el[2023])/twh_of(be_tot[2023]):.1f}% in 2023.")
    A("")

    A("## 2. Branches inside EU27 sub-sectors")
    A("")
    A("Five sub-sectors are split into branches on the `*_fec` sheets. The other six are a single block; their totals are in section 1. Share is of the sub-sector. 2019 and 2023.")
    A("")
    A("| Sub-sector | Branch | 2019 TWh | electricity | share | 2023 TWh | electricity | share |")
    A("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    # stable order
    branch_order = []
    seen = set()
    for lf in DATA["leaves"]["EU27"]:
        key = (lf["sector"], lf["branch_label"])
        if key in seen:
            continue
        seen.add(key)
        # only multi-branch
        n = len({x["branch"] for x in DATA["leaves"]["EU27"] if x["sector"] == lf["sector"]})
        if n > 1:
            branch_order.append(key)
    for sector, label in branch_order:
        k19, e19 = br[(sector, label)][2019]
        k23, e23 = br[(sector, label)][2023]
        sector_k19 = sec["EU27"][sector][2019][0]
        sector_k23 = sec["EU27"][sector][2023][0]
        A(f"| {sector} | {label} | {twh_of(k19):.1f} | {twh_of(e19):.1f} | {100*k19/sector_k19:.1f}% | {twh_of(k23):.1f} | {twh_of(e23):.1f} | {100*k23/sector_k23:.1f}% |")
    A("")

    A("## 3. Ranked process and end-use leaves")
    A("")
    ranked = DATA["ranked"]["EU27"]
    total = twh_of(eu_tot[2019])
    # sector totals in TWh for share-of-sector
    sec_twh = {s: twh_of(sec["EU27"][s][2019][0]) for s in ORDER}
    n_pos = sum(1 for p in ranked if p["twh"] > 1e-6)
    n_zero = len(ranked) - n_pos
    cuts = {}
    for frac, name in ((0.80, 80), (0.90, 90), (0.95, 95)):
        for i, p in enumerate(ranked, 1):
            if p["cum"] >= frac - 1e-12:
                cuts[name] = (i, p)
                break
    A("EU27, 2019. One row is one leaf. The name is the branch plus the IDEES row label when the sub-sector has several branches. "
      f"Of 254 leaves, {n_zero} are zero in both 2019 and 2023 (ceramics microwave drying, textiles electric drying, wood microwave drying). "
      f"Positive leaves: {n_pos}. "
      f"Reaching 80% of industry takes {cuts[80][0]} leaves (the last one is {cuts[80][1]['twh']:.1f} TWh). "
      f"Reaching 90% takes {cuts[90][0]} leaves (last {cuts[90][1]['twh']:.1f} TWh). "
      f"Reaching 95% takes {cuts[95][0]} leaves (last {cuts[95][1]['twh']:.1f} TWh). "
      "The table is the 80% set. Share of industry and the cumulative share use the unrounded total. "
      "Electricity share is electricity inside that leaf.")
    A("")
    A("| # | TWh | % of industry | cumulative | % of sub-sector | elec. | Sub-sector | Process |")
    A("| ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    for i, p in enumerate(ranked[:cuts[80][0]], 1):
        name = p["process"].replace(" | ", " — ")
        elec_pct = 100 * p["elec_twh"] / p["twh"] if p["twh"] else 0
        A(f"| {i} | {p['twh']:.1f} | {100*p['share']:.1f}% | {100*p['cum']:.1f}% | {100*p['twh']/sec_twh[p['sector']]:.1f}% | {elec_pct:.0f}% | {p['sector']} | {name} |")
    A("")
    top_n = cuts[80][0]
    in_top = defaultdict(float)
    n_out = defaultdict(int)
    for i, p in enumerate(ranked):
        if i < top_n:
            in_top[p["sector"]] += p["twh"]
        else:
            n_out[p["sector"]] += 1
    weak = []
    for s in ORDER:
        rest = sec_twh[s] - in_top[s]
        weak.append(f"{s} {rest:.0f} TWh still outside ({100*rest/sec_twh[s]:.0f}% of the sub-sector, {n_out[s]} leaves)")
    A("Energy still outside the 80% set, 2019: " + "; ".join(weak) + ".")
    A("")
    A("Belgium, 2019. The workbook has the same 254 leaf rows. "
      f"{sum(1 for p in DATA['ranked']['BE'] if p['twh']<=1e-6)} of them are zero. "
      "Industry total "
      f"{twh_of(be_tot[2019]):.1f} TWh.")
    be_ranked = DATA["ranked"]["BE"]
    be_total = twh_of(be_tot[2019])
    be_cuts = {}
    for frac, name in ((0.80, 80), (0.90, 90), (0.95, 95)):
        for i, p in enumerate(be_ranked, 1):
            if p["cum"] >= frac - 1e-12:
                be_cuts[name] = (i, p)
                break
    A(f"Reaching 80% takes {be_cuts[80][0]} leaves (last {be_cuts[80][1]['twh']:.2f} TWh). "
      f"90% takes {be_cuts[90][0]} (last {be_cuts[90][1]['twh']:.2f} TWh). "
      f"95% takes {be_cuts[95][0]} (last {be_cuts[95][1]['twh']:.2f} TWh). "
      "Top 10:")
    A("")
    A("| # | TWh | % of industry | cumulative | Process |")
    A("| ---: | ---: | ---: | ---: | --- |")
    for i, p in enumerate(be_ranked[:10], 1):
        name = p["process"].replace(" | ", " — ")
        A(f"| {i} | {p['twh']:.2f} | {100*p['share']:.1f}% | {100*p['cum']:.1f}% | {p['sector']} — {name} |")
    A("")

    A("## 4. End-use kind, EU27 2019")
    A("")
    A("Leaves are summed across sub-sectors. Each IDEES row label goes to one kind. "
      "A label that appears in several branches is listed once. "
      "Thermal, steam and electric parts of the same step stay with the kind of that part.")
    A("")
    rows, kind_total = kind_block()
    A("| Kind | TWh | share | electricity TWh |")
    A("| --- | ---: | ---: | ---: |")
    for kind, v in rows:
        A(f"| {kind} | {v['twh']:.1f} | {100*v['twh']/kind_total:.1f}% | {v['elec']:.1f} |")
    A(f"| **Total** | **{kind_total:.1f}** | **100%** | |")
    A("")
    A("Labels in each kind:")
    A("")
    for kind, v in rows:
        A(f"**{kind}.** " + "; ".join(sorted(v["labels"])) + ".")
        A("")
    diesel = twh_of(sum(lf["ktoe_2019"] for lf in DATA["leaves"]["EU27"] if "Diesel motors" in lf["label"]))
    A(f"Notes on the assignment. Steam includes high-enthalpy steam rows (basic chemicals, other chemicals, alumina) and pulping, because those IDEES rows are steam. "
      f"Drying includes the ceramics rows whose labels say drying and sintering. "
      f"Motors, pumps, fans and compressed air include diesel motors in other industries, {diesel:.1f} TWh, which have no electricity; the rest of that kind is electric. "
      "Electrochemical or electric arc is only the rows 'Steel: Electric arc' and 'Aluminium electrolysis (smelting)'. "
      "Fuel-fired steel smelters stay under furnaces, kilns and process heat. "
      "Electric product finishing, glass forming, printing and pulp cleaning are 'other'. "
      "Ceramics electric kilns and electric furnaces stay under furnaces, kilns and process heat.")
    A("")

    A("## 5. Physical output and specific energy, EU27")
    A("")
    A("Specific energy is branch final energy divided by the physical output on the sector sheet: MWh/t = ktoe × 11.63 / kt. "
      "It matches the sheet row 'Energy intensity (toe/t of output)' times 11.63. "
      "It is the whole branch, not the kiln or the furnace alone. "
      "Food, transport equipment, machinery, textiles, wood and other industries have a physical-output index, not tonnes, so no MWh/t.")
    A("")
    A("| Product | Output 2019 | Unit | Final energy TWh | Electricity TWh | MWh/t |")
    A("| --- | ---: | --- | ---: | ---: | ---: |")
    # map product branch label to phys row name
    phys_name = {
        ("ISI", "Integrated steelworks"): "Integrated steelworks",
        ("ISI", "Electric arc"): "Electric arc",
        ("NFM", "Alumina production"): "Alumina production (kt)",
        ("NFM", "Aluminium - primary production"): "Aluminium - primary production",
        ("NFM", "Aluminium - secondary production"): "Aluminium - secondary production",
        ("NFM", "Other non-ferrous metals"): "Other non-ferrous metals (kt lead eq.)",
        ("CHI", "Basic chemicals"): "Basic chemicals (kt ethylene eq.)",
        ("CHI", "Other chemicals"): "Other chemicals (kt ethylene eq.)",
        ("CHI", "Pharmaceutical products etc."): "Pharmaceutical products etc. (kt ethylene eq.)",
        ("NMM", "Cement"): "Cement (kt)",
        ("NMM", "Ceramics & other NMM"): "Ceramics & other NMM (kt bricks eq.)",
        ("NMM", "Glass production"): "Glass production  (kt)",
        ("PPA", "Pulp production"): "Pulp production (kt)",
        ("PPA", "Paper production"): "Paper production  (kt)",
        ("PPA", "Printing and media reproduction"): "Printing and media reproduction (kt paper eq.)",
    }
    for title, scode, blabel, unit in PRODUCTS:
        kt = phys[(scode, phys_name[(scode, blabel)].strip())]["2019"]
        # glass key has double space; strip on lookup key only if stored stripped
        ktoe, elec = br[(ORDER[{"ISI": 0, "NFM": 1, "CHI": 2, "NMM": 3, "PPA": 4}[scode]], blabel)][2019]
        # branch_energy keyed by full sector name
        sector_name = {
            "ISI": "Iron and steel", "NFM": "Non-ferrous metals", "CHI": "Chemical industry",
            "NMM": "Non-metallic mineral products", "PPA": "Pulp, paper and printing",
        }[scode]
        ktoe, elec = br[(sector_name, blabel)][2019]
        sec_mwh = ktoe * 11.63 / kt
        A(f"| {title} | {kt:.0f} | {unit} | {twh_of(ktoe):.1f} | {twh_of(elec):.1f} | {sec_mwh:.2f} |")
    ne_bc = DATA["summaries"]["EU27"]["nonenergy_sectors"]["Basic chemicals"]["2019"]
    kt_bc = phys[("CHI", "Basic chemicals (kt ethylene eq.)")]["2019"]
    A("")
    A(f"Basic-chemicals feedstock is outside the table. It is {twh_of(ne_bc):.1f} TWh in 2019, "
      f"{ne_bc * 11.63 / kt_bc:.2f} MWh per tonne of ethylene-equivalent. "
      "The sheet's headline energy intensity for basic chemicals adds this feedstock to final energy. "
      "Cement output is tonnes of cement, not clinker. "
      "Aluminium production on the sheet is the sum of the primary and secondary rows.")
    A("")

    A("## 6. Consistency with Eurostat final consumption in industry")
    A("")
    idees_eu = twh_of(eu_tot[2019])
    idees_be = twh_of(be_tot[2019])
    gap_eu = 2800 - idees_eu
    gap_be = 124.4 - idees_be
    ne = DATA["summaries"]["EU27"]["nonenergy_total"]["2019"]
    ne_ois = DATA["summaries"]["EU27"]["nonenergy_sectors"]["Other industrial sectors"]["2019"]
    fuels = DATA["summaries"]["EU27"]["fuels"]
    A(f"IDEES industry final energy in 2019 is {idees_eu:.1f} TWh for EU27 and {idees_be:.1f} TWh for Belgium. "
      f"The comparison figures given for Eurostat `nrg_bal_c` FC_IND_E are 2800 TWh (EU27) and 124.4 TWh (Belgium). "
      f"EU27 is lower by {gap_eu:.1f} TWh ({100*gap_eu/2800:.2f}%). Belgium is lower by {gap_be:.2f} TWh.")
    A("")
    A("What the sheets say about the boundary:")
    A("")
    A(f"- `Ind_Summary` labels the total 'Energy consumption (ktoe)' and the fuel block 'by fuel (EUROSTAT DATA)'. That total equals the sum of the sector rows and the sum of the FEC leaves ({DATA['summaries']['EU27']['energy_total']['2019']:.2f} ktoe).")
    A(f"- Non-energy use is a separate block, {twh_of(ne):.1f} TWh in EU27 2019 (basic chemicals {twh_of(ne_bc):.1f} TWh, other industrial sectors {twh_of(ne_ois):.1f} TWh). It is not in the {idees_eu:.1f} TWh. Adding it would put IDEES well above the Eurostat industry figure, so the gap is not missing feedstock.")
    A(f"- Coke is inside iron and steel ({twh_of(fuels['Coke']['2019']):.1f} TWh in 2019), on the blast-furnace rows. There is no separate coke-oven or blast-furnace transformation total outside industry.")
    A(f"- Ambient heat ({twh_of(fuels['Ambient heat']['2019']):.2f} TWh), solar ({twh_of(fuels['Solar']['2019']):.2f} TWh) and geothermal ({twh_of(fuels['Geothermal']['2019']):.2f} TWh) are inside the IDEES total, under low-enthalpy heat. They are too small, and already included, to explain a shortfall against 2800 TWh.")
    A("- The other-industries sheet footnote reads: 'Energy consumption includes consumption in Mining and Quarrying and Construction sectors'. There is no separate mining or construction sheet.")
    A(f"- The EU27 residual of {gap_eu:.1f} TWh is not identified by any further label. {idees_eu:.0f} TWh rounded to the nearest 10 TWh is 2800, and the Belgian total matches 124.4 TWh to one decimal.")
    A("")

    A("## 7. What IDEES does not resolve")
    A("")
    A("These are the gaps a library of process archetypes would have to fill. They are read off the sheet structure, not inferred.")
    A("")
    A("- Food, textiles, wood, machinery and transport equipment have generic end uses only (steam, ovens or furnaces, drying, cooling, foundries, heat treatment, motors). They are not split by product.")
    A("- Basic chemicals are not split by chemical. Output is kilotonnes of ethylene-equivalent. The energy rows are steam, furnaces, process cooling, a generic electric process, and the cross-cutting uses. Feedstock is one non-energy block.")
    A("- Other chemicals and pharmaceuticals use the same generic end uses, also on an ethylene-equivalent output.")
    A("- Cement is one block. There is no separate clinker output and no dry-kiln or wet-kiln split. The kiln row is 'Cement: Clinker production (kilns)'.")
    A("- Ceramics and other non-metallic minerals are one block, in kilotonnes of bricks-equivalent. No lime, plaster or brick split. Glass is one block, with melting, forming, annealing and finishing, and no flat-glass or container-glass split.")
    A("- Other non-ferrous metals are one block, in kilotonnes of lead-equivalent. Primary and secondary aluminium are separate; alumina is separate.")
    A("- Printing is one electric row, 'Printing and publishing', plus the cross-cutting uses.")
    A("- Mining, quarrying and construction are inside 'Other industrial sectors', which otherwise has generic steam, process heat, drying, cooling, diesel motors and electric machinery.")
    A("- Lighting, motor drives, fans and pumps, air compressors and low-enthalpy heat are repeated in every branch. They are not tied to a production step.")
    A("- The deepest technical split is thermal / steam / electric. There is no temperature level, equipment size or site.")
    A("- Six sub-sectors have physical output only as an index, so specific energy in MWh per tonne is not available there.")
    A("- Non-energy use in other industrial sectors (see section 6) has no process split.")
    A("")
    A("## Caveats")
    A("")
    A("TWh figures in the tables are rounded to one decimal (two decimals for Belgium's top 10 and for the small fuel rows in section 6). Shares use the unrounded totals. "
      "The 2023 columns are the 2023 values stored on the same sheets; this note does not describe how they were constructed. "
      "Low-enthalpy heat includes ambient heat used by heat pumps as well as fuels and electricity.")
    A("")
    A("## Appendix: extraction script")
    A("")
    A("The first script reads the two workbooks, checks leaf sums against `Ind_Summary`, and writes `/tmp/idees_extract/extract.json`. The second script builds this note from that file.")
    A("")
    A("```python")
    lines.append(SCRIPT.read_text().rstrip())
    lines.append("```")
    A("")
    A("```python")
    lines.append(Path("/tmp/idees_extract/write_note.py").read_text().rstrip())
    lines.append("```")
    lines.append("")
    text = "\n".join(lines)
    NOTE.write_text(text)
    # body line count excludes the appendix fence and script. The '## Appendix' heading and the intro line of the appendix count.
    # User asked: at most 260 lines before the appendix. Count lines before '## Appendix'.
    before = text.split("## Appendix")[0].count("\n")
    print(f"lines before appendix: {before}")
    print(f"total lines: {text.count(chr(10))+1}")
    print(f"wrote {NOTE}")


if __name__ == "__main__":
    main()
```
