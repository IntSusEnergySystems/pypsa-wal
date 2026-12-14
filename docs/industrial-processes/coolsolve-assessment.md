# CoolSolve assessment for industrial-process archetype models

Read-only review of `/home/sylvain/svn/CoolSolve` and `/home/sylvain/svn/CoolSolve_Library` (Dec 2025). CLI runs used `/home/sylvain/svn/CoolSolve/build-release/coolsolve` (v0.5.0 per `--help`); outputs went to `/tmp`.

---

## 1. Language and solver features

**Arrays and `DUPLICATE`** — Supported: array subscripts, ranges in routine headers (`X[1..n]`), and `DUPLICATE` loops with index variables usable elsewhere (`docs/language_reference.md` §6, §8). README lists control flow including `DUPLICATE`, `IF-THEN-ELSE`, `REPEAT-UNTIL`, `GOTO`.

**Routines** — `FUNCTION` and `PROCEDURE` with `CALL` are fully supported (explicit bodies, no recursion). **`MODULE` and `SUBPROGRAM` are not supported** (`language_reference.md`: parse error / “not yet handled”). The library workflow flattens native EES modules into the main program when importing (`model_library_support.md` `CS-GAP-MODULE`, decision D10 in `docs/model_workflow.md`).

**`$INCLUDE`** — Resolves **only** (1) `<name>.eescode` in the **model folder**, then (2) embedded library model by **name or `CSL-xxxx` ID**. **No arbitrary paths** (`model_library_support.md` §2.3, `language_reference.md` §7). Native EES `$INCLUDE file.lib` is not read.

**Lookup tables** — External **CSV** companions (`<model>-<table>.csv`), `LOOKUP$`, `LOOKUP$ROW`, `INTERPOLATE` / `INTERPOLATE2DM`, aggregate column functions; usable in equations, routines, and `INTEGRAL` models. String-array tables are replaced by `LOOKUP$` (README). `.lkt` is not supported (gap register: models rewritten with CSV).

**String variables** — Identifiers ending in `$`; string functions (`STRING$`, `UPPERCASE$`, …); **string arrays are not supported**. Strings from literals, aliases, lookup cells, or `CALL` outputs (`language_reference.md`).

**Unit checking** — **Fixed** SI basis: °C, Pa, J (`language_reference.md` warning block; `units.h`). Equations may carry `"[unit]"` comments; `$UnitSystem` is ignored with warnings. `CONVERT` / `UNITSYSTEM()` for EES compatibility; not a full dimensional checker.

**`INTEGRAL` (dynamic solver)** — Initial-value DAE in EES integral form; RK4, RK45, Euler, variable-order BDF; `$IntegralTable`, CSV trajectory (`docs/integral_table.md`, README). Documented limitations (stiff coupling, some EES gaps e.g. `CS-GAP-INTEGRAL-DUPLICATE` in gap register).

**Optimisation (EES Min/Max)** — **Not supported** (`ees_vs_coolsolve.csv`, `model_library_support.md` `CS-GAP-OPTIM`, P2). Library marks such models with kind `optimization` and status often `blocked`. Aggregator `min`/`max` of numbers **are** supported (not the EES optimise command).

**Parametric studies from CLI** — **Not available** on the command line. Parametric 1D/2D sweeps are **GUI/REST only** (`docs/gui.md` §4.8): `POST /api/v1/parametric` with `sweepVariables`, results via `GET /api/v1/parametric/result`, warm-started solves. CLI batching must loop externally (rewrite imposed constants, multiple solves, or drive the API).

**Size limits and solve times** — No hard equation-count cap documented. Verified library models: median **44** equations, **95th percentile 234**, max **4597**; largest SCC up to **3599** variables (`library.json` aggregates). Configurable `maxIterations`, `timeout` in `coolsolve.conf` (README). Regression suite uses **30 s** per-solve timeout (`docs/solver_roadmap.md` §3). Slowest cited library case **~61 s** (`thermosyphon_hx`); `tools/test_models.py` notes one variant **~3 min** (`CSL-0009:coolsolve`). Typical small models: **<1 s** (measured: `rankine1.eescode` 30 equations, 0.59 s wall; trivial property model 0.71 s).

**CLI JSON** — Default `-f json` writes **`generateAnalysisJSON`**: blocks, matching, stats — **not** solved variable values (`main.cpp`). Numeric solution is in **`.sol`** (and LaTeX report). REST `GET /api/v1/solve/result` returns full solve payload including variables.

---

## 2. Thermophysical coverage

**Steam/water, humid air** — CoolProp fluids; psychrometrics / `AirH2O` and chart support (README, HVAC library category).

**Combustion and flue gas** — Ideal-gas species `OH`, `H`, `O`, `N`, `NO`, `NO2` plus standard species; `LowerHeatingValue` / `HigherHeatingValue`; **`CALL CHEM_EQUIL`** for 14-species equilibrium (NASA-Glenn); `CALL NASA` for 22 species (README, `language_reference.md` §5, §7). Fuels in heating-value and equilibrium workflows are the **C/H/O ideal-gas set** documented there (e.g. methane, fuel-oil style compositions in boiler models), not a full solid-fuel mineral matrix.

**Hydrogen / oxy-fuel** — No dedicated “oxy-combustion” model family; capability is via **user-defined composition** in `CHEM_EQUIL` and ideal gases (e.g. H2, O2 as fluids). No separate oxy-fuel property package beyond that.

**Chemical equilibrium** — `CHEM_EQUIL` implemented; additional equilibrium methods in EES inventory often blocked or pending import (`sources/ees_library`).

**Incompressible fluids** — CoolProp `INCOMP::` keys (thermal oils, glycols, brines, molten salts listed in CoolProp; EES brine names). LiBr–H2O (`X_LIBR`, …), `NH3H2O` mixture (README).

**Solids (lime, clinker, glass, steel)** — **No implemented solid-phase properties** in CoolSolve/CoolProp for process solids. `docs/solid_phase_properties.md` is a **design study only** (water ice, CO2 solid, PCM tables proposed; **not implemented**). Below melting line, CoolProp water returns NaN unless handled manually. **Enthalpies, cp, and reaction heats for solid process materials must be user correlations, constants, or CSV lookup tables** — matching how limestone/lime would be modelled today.

---

## 3. Headless operation and batching

**CLI** — Options in README § “Command Line Options” and measured `--help`: `-o`, `-f json|latex`, `-d`, `-g`, `--no-sol`, `--no-superancillary`, `--diagram`, `--gui`, `--host`, `--version`. No `--library` list/show yet (planned in `model_library_support.md`).

**Binary location** — `/home/sylvain/svn/CoolSolve/build-release/coolsolve` (also `build/coolsolve`). GUI build embeds library (`embedded_library.cpp`).

**Tested command** (output only under `/tmp`):

```bash
/home/sylvain/svn/CoolSolve/build-release/coolsolve \
  -o /tmp/coolsolve_rankine.json \
  /home/sylvain/svn/CoolSolve/examples/rankine1.eescode
```

**Result:** SUCCESS, 30 equations, wall time **0.59 s**. Wrote `rankine1.sol` and `rankine1_report.tex` beside the input unless `--no-sol` is used (noted for batch hygiene: copy model tree to `/tmp` or pass `--no-sol`).

**REST API** — Full surface in `docs/gui.md` §4: parse, solve (async + SSE), variables, parametric, lookup tables, library open, ZIP bundles. Localhost by default; `--host 0.0.0.0` for remote access (no auth).

**Python integration** — **No official Python package or pybind wrapper** found. Practical patterns: (1) `subprocess` to CLI + parse `.sol` / stdout; (2) HTTP client to REST API (parametric sweeps); (3) library maintenance already uses `tools/test_models.py` (subprocess + temp dir). Static library `libcoolsolve_lib.a` exists in build tree but is not exposed as a documented embedding API for Python.

**Batch regression** — `CoolSolve_Library/tools/test_models.py --coolsolve <path>` solves verified models against `.sol` baselines.

---

## 4. Library content (today)

**Counts from `library.json`** (336 models total): **verified 311**, **blocked 24**, **failing 1** (no `modified`/`stub` in index).

| Top category | Total | Verified | Blocked | Failing |
|---|---:|---:|---:|---:|
| fundamentals | 48 | 45 | 3 | 0 |
| heat_transfer | 37 | 30 | 7 | 0 |
| heat_exchangers | 28 | 28 | 0 | 0 |
| machines | 48 | 48 | 0 | 0 |
| components | 21 | 19 | 2 | 0 |
| power_cycles | 37 | 36 | 1 | 0 |
| engines | 26 | 25 | 1 | 0 |
| refrigeration_heat_pumps | 42 | 37 | 4 | 1 |
| hvac | 26 | 23 | 3 | 0 |
| buildings | 9 | 9 | 0 | 0 |
| renewables | 7 | 5 | 2 | 0 |
| energy_systems | 7 | 6 | 1 | 0 |

Taxonomy prose (305 models on 2026-11-03) in `docs/taxonomy.md` may lag the JSON snapshot embedded in the local CoolSolve build.

**Reusable unit-operation–like assets (verified, illustrative IDs):**

| Need | Library coverage |
|---|---|
| Boilers / burners | 5 models under `components/boilers_burners` (e.g. CSL-0263 fuel-oil boiler, CSL-0080 condensing boiler) |
| Steam turbines | 6 under `machines/steam_turbines` |
| Heat pumps (incl. high-T) | Cycles, systems, and `high_temperature` subcategory (e.g. CSL-0251, CSL-0313 NH3 two-stage) |
| Vapour recompression | **sCO2 recompression cycle** (CSL-0144), **not** classical MVR evaporator |
| Thermal storage | **Thin:** CSL-0009 DHW tank dynamic; CSL-0039 PCM in high-T HP context; ice tank CSL-0041 (dynamic, water/ice boundary issues per solid-phase doc) |
| Heat exchangers | Large set (`heat_exchangers/*`, function library CSL-0090 ε-NTU) |
| Cooling towers | 7 verified `hvac/cooling_towers` |
| Compressed air | Mostly **gas-turbine compressor maps** (CSL-0011, CSL-0293), not plant air-system models |
| Dryers / evaporators (process) | **`library.json` search: 0 dryer/MVR titles**; some **evaporator** refrigeration/HVAC coils, tank evaporation fundamentals |

**Missing for industry** — Kilns, cement/lime calcination, glass melt, steel reheating, spray dryers, MVR evaporators, granular solids handling, articulated **mass balances with solid streams**, and **equipment sizing at plant level**. No taxonomy branch for process industry.

**Roadmap / sources** — `roadmap.md` is overwhelmingly **thermo-energy/HVAC/teaching imports** (MSTh, TESPy, heat transfer textbooks). `sources/domain_expansion/README.md` discusses **chemical reactors / Cantera-style** translations and EES heat-transfer backlog; **does not plan cement/steel/lime routes**. `origin_type: industry` appears on a handful of existing models (vendor/refsim style), not new process sectors. pycse (ChE balances) noted as **GPL ideas only**.

---

## 5. Authoring workflow and AI agents

**Pipeline** — `docs/model_workflow.md`: triage → import/translate → SI conversion → verify vs EES stored solution → `model.json` + README → `build_index.py` → `test_models.py`. Gap registration in CoolSolve `docs/model_library_support.md`. Debugging: `docs/debugging_models.md` (debug folder, Try Harder / Deep Search).

**AI evidence** — `roadmap.md` progress log routinely names workers **`glm-5.3-flash`**, **`mimo`**, **`space-bunny-free`**, orchestrator on maintainer infra (`~/llm/scripts/csl/` — **outside these repos**). `model_workflow.md` explicitly addresses **“people and agents”** as workers. **No `AGENTS.md`, `CLAUDE.md`, or `.cursor/rules` in either repository** (searched). CoolSolve `docs/plans/dashboards.md` mentions a **`coolsolve-dashboard` skill** for plotting, not general `.eescode` authoring. Authoring templates: `CoolSolve_Library/templates/model/` (header, `model.json` template).

**Pitfalls** — Fixed SI units (manual conversion from EES); MODULE flattening; string-array / optimisation / native `$INCLUDE .lib` gaps; poor initials on large SCCs; CoolProp validity; procedure-as-function quirks (`CS-GAP-PROC-MULTIOUT`); **100+ rows** in gap register (`model_library_support.md` §4–5). Workers must not commit; maintainer reviews.

---

## 6. Adding an `industrial_processes` top category

Per `docs/taxonomy.md` §6:

1. Edit **`taxonomy.json`**: bump `version`, add top category and subcategories (3–7 models per leaf, ≤9 subcategories, two-level GUI rule).
2. Create folders under `models/industrial_processes/...`.
3. Or use **`tools/move_model.py --plan`** / `--declare-new` for undeclared categories.
4. Run **`tools/build_index.py`** (validates taxonomy vs folders).
5. Record change in **`roadmap.md`** log. IDs (`CSL-xxxx`) stable; `$INCLUDE` uses name/ID not path.

---

## Strengths for this use

- Equation-based steady-state + `INTEGRAL` dynamics aligned with unit-operation balances.
- Strong **working-fluid** and **energy-system** library plus **$INCLUDE** function libraries (HX, combustion).
- Open toolchain, CLI + REST, regression discipline, AI import pipeline already exercised at scale.
- CoolProp + `CHEM_EQUIL` cover **utility** side (steam, air, gas, many liquids).

## Weaknesses for this use

- **No solid-state or mineral-chemistry properties**; core of cement/lime/metals must be hand-built.
- **No Min/Max optimisation**, **no CLI parametrics**, **CLI JSON lacks solution values**.
- **MODULE/SUBPROGRAM** absent; large EES plant models need flattening.
- Library **does not yet contain** dryers, kilns, MVR, or industry archetypes.
- **No Python binding**; orchestration is subprocess/HTTP glue (fine but immature for hundreds of runs unless wrapped).

## Open points

- Whether archetypes should be **native CoolSolve `.eescode`**, **Python (CoolProp/Cantera)**, or **hybrid** with CoolSolve for utility blocks only.
- Effort to implement **solid properties** vs perpetual lookup tables for solids.
- Embedding policy: **`libcoolsolve_lib.a`** vs long-term **REST microservice**.
- Industrial taxonomy and **novelty rule** for AI-generated models (`model_workflow.md` §2).