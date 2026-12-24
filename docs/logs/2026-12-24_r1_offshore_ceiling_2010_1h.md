# Solve log — R1, one offshore ceiling per country (`scen_central_corr_r1`, `scen_central_zbe_h35_v4`)

Status (24 Dec 2026, 14:30): **queued** on NIC6 (2040 solves 219367 and 219368, `ulg`).

## 0. Decisions (Claude, autonomous)

| # | Decision | Reason |
|---|---|---|
| A | The ceiling binds the **whole fleet of a location**: AC, DC and floating together, standing vintages included, every bus of the location | The rows are national totals from the marine spatial plans (`docs/renewable-potentials.md` §2), and §5 of that note already lists 70 / 45 / 80 GW as the 2050 maxima of DE / FR / GB |
| B | The total travels as a bus column (`offwind_fleet_max`) written by `update_BEWAL_potentials`; `solve_network.add_offshore_fleet_ceiling` enforces it. The per-technology `p_nom_max` stays | One source of truth, the potentials file. No new input file for the solve |
| C | A fleet already above its ceiling blocks new build but stays standing | A hard limit would be infeasible in a myopic chain |
| D | A capacity floor (`offwind-all` minimum) is clipped to what the ceiling leaves | Otherwise the two contradict each other |
| E | Two validation runs, **re-solving 2040 and 2050 only**: the 10-year central and the zonal reference candidate. Earlier horizons are taken from `scen_central_corr` and `scen_central_zbe_h35_v3_hv2` | No ceiling binds before 2040 (DE 32 GW in 2030; the 2035 review of v3_hv2 has no FAIL), so those horizons keep their optimum. Four solves instead of nine |
| F | `SKIP_REMOTE_CHECKS=1` in `cluster/nic5.sh` (opt-in) | Zenodo answered 403 to NIC6 on 24 Dec, and Snakemake checks cached downloads on every call. The files are in the cache |
| G | The published 19 Oct batch is not re-run now | As D-I of the previous log; its offshore figures for DE, FR and GB are too high |

## 1. Checks

* Full test suite: 862 passed. New: `test/test_offshore_fleet_ceiling.py` (8 tests), one of which reproduces the bug
  (210 GW against a 70 GW ceiling).
* Seeding (`p2h-zones/r1_seed.sh`): dry run = 2 `add_brownfield` + 2 solves for each run.

## 2. What to check in the results

* `review_run.py`: no offshore FAIL left in 2040 and 2050.
* DE at 70 GW in 2050 (was 115.9), FR 45 (50.8), GB 80 (82.7).
* What replaces about 50 GW of offshore wind next door: prices, Belgian imports, gas, and Wallonia's mix.

## 3. Results

Pending.
