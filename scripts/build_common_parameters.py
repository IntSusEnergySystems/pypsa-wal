#!/usr/bin/env python3
"""Apply config/input_parameters_for_models.csv to the pypsa-wal input files.

The shared TIMES/PyPSA table is authoritative for the parameters it covers
(see common_parameters.md). This script mostly **patches values in place** in
the files the workflow already reads, so the hand-written structure, sources
and comments of those files survive and ``git diff`` shows exactly what the
shared table changed.

Exception: ``data/walloon/discount_rates.csv`` (and any
``discount_rates_<variant>.csv``) is **generated wholesale** from the
``hurdle:*`` rows plus ``config/hurdle_rate_mapping.csv`` — it is still
committed, but row count may change when the technology universe moves.

    config/input_parameters_for_models.csv        (authoritative values)
                │
                ├─► data/walloon/custom_costs.csv          cost:<tech>:<param>
                ├─► data/walloon/custom_potentials.csv     potential:<bus>:<tech>:<attr>
                ├─► data/walloon/ntc_<year>.csv            ntc:<A>-<B>
                ├─► data/walloon/agg_p_nom_minmax_demande_haute.csv
                │                                          agg:<country>:<carrier>:<min|max>
                ├─► data/walloon/discount_rates.csv        hurdle:<sector>  [generated]
                └─► config/config.walloon.yaml             config:budget_national
                                                           + costs.social_discountrate (from CSV)
                                                           + config:sector.<key> scalars
                                                           fill_values stay at PyPSA defaults

Failsafe (patched files only): a patch may only rewrite the ``value`` cell of
an existing row. If the row count or the row keys change, or a row would have
to be added or removed, the run aborts and reports what needs a manual edit
instead.

Modes:
    --check   validate the master CSV and verify the input files are in sync
    --report  summarise the master CSV
    --write   patch / generate the input files (use --dry-run to preview)
"""

from __future__ import annotations

import argparse
import functools
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
CSV_PATH = ROOT / "config" / "input_parameters_for_models.csv"
META_PATH = ROOT / "config" / "common_parameters_meta.yaml"
WALLOON_CONFIG = ROOT / "config" / "config.walloon.yaml"
DEFAULT_CONFIG = ROOT / "config" / "config.default.yaml"
COSTS_FILE = ROOT / "data" / "walloon" / "custom_costs.csv"
POTENTIALS_FILE = ROOT / "data" / "walloon" / "custom_potentials.csv"
# TIMES-aligned nuclear (and other) country/carrier caps for the central
# scenario. Sensitivity scenarios no longer keep hand-maintained copies of this
# file: `--scenario <name>` layers config/scenarios/<name>.csv over the master
# table and regenerates a per-scenario copy, so every scenario's inputs are
# managed and `--check` proves it. See docs/scenario-handling-proposal.md
# (implemented 2026-09-12) and the SCENARIO OVERRIDES section below.
AGG_FILE = ROOT / "data" / "walloon" / "agg_p_nom_minmax_demande_haute.csv"
# Per-scenario override tables, same schema as the master CSV. One flat level:
# a scenario layers over the master, never over another scenario.
SCENARIO_DIR = ROOT / "config" / "scenarios"
NTC_GLOB = "ntc_*.csv"
COST_ARCHIVE_GLOB = "costs_*.csv"
COST_TABLE_RENAMES = {"solar-utility single-axis tracking": "solar-hsat"}
COST_TABLE_CLONES = {"waste": "waste CHP"}
HURDLE_MAPPING_FILE = ROOT / "config" / "hurdle_rate_mapping.csv"
DISCOUNT_RATES_FILE = ROOT / "data" / "walloon" / "discount_rates.csv"
# TIMES-WAL ~TFM_INS NCAP_DRATE process groups, one hurdle:<sector> row each.
# Mapping to the Pset_Set names lives in config/hurdle_rate_mapping.csv
# (times_pset_set column) and in docs/discount-rates.md.
HURDLE_SECTORS = (
    "supply",  # SUP-processes
    "power",  # ELC-PUB
    "chp",  # ALL-CHP
    "pv",  # ALL-PV
    "transport",  # TRA-processes
    "industry",  # IND-process / IND-processNE
    "tertiary",  # COM-processes
    "agriculture",  # AGR-processes
    "residential",  # RSD-processes
    "residential_reno",  # RSD-RENO — config target, no cost-table technology
    "tertiary_reno",  # COM-RENO — config target, no cost-table technology
)
VARIANT_NAME_RE = re.compile(r"^[a-z0-9_]+$")
# Config files whose horizons and `budget_national:` block this run manages, in
# snakemake's `--configfile A B` order (later files override earlier ones). The
# default is the single Walloon config; `--config A B` selects an overlay such as
# config/config.walloon_5y.yaml, whose six-horizon grid then drives every patch.
# The *first* entry owns the horizon-independent `costs:`/`sector:` scalars, the
# *last* entry owns `budget_national:` — so an overlay never rewrites the base.
ACTIVE_CONFIGS: tuple[Path, ...] = (WALLOON_CONFIG,)

BUDGET_REGIONS = ("BEBRU", "BEVLG", "BEWAL", "DE", "FR", "GB", "NL", "LU")

ISO2_TO_ISO3 = {
    "BE": "BEL",
    "DE": "DEU",
    "FR": "FRA",
    "NL": "NLD",
    "LU": "LUX",
    "UK": "GBR",
    "GB": "GBR",
}

ALLOWED_STATUS = {"active", "pending", "none"}
ALLOWED_YEAR_RULE = {"all", "hold", "interp"}

# Unit tokens that change the numeric scale. process_cost_data.py multiplies by
# 1e3 for "/kW" and BEWAL_potentials.py by 1e3 for "GW"/"GWh", so a mismatch
# between the master CSV and the input file silently misscales a value.
SCALE_TOKENS = ("GWh", "MWh", "kWh", "GW", "MW", "kW")


# --------------------------------------------------------------------------- #
# master table
# --------------------------------------------------------------------------- #
def load_meta() -> dict:
    return yaml.safe_load(META_PATH.read_text())


def load_master() -> pd.DataFrame:
    return pd.read_csv(CSV_PATH)


# --------------------------------------------------------------------------- #
# SCENARIO OVERRIDES
#
# `config/scenarios/<name>.csv` carries only the rows a scenario *changes*,
# in the master CSV's own schema. Semantics (docs/scenario-handling-proposal.md
# §4, confirmed 2026-09-12):
#
#   key          composite (pypsa_wal_target, year)
#   granularity  the override replaces the WHOLE row, so `source` and the notes
#                travel with the deviation instead of being inherited silently
#   delete       an override row with status `none` drops the baseline row
#   add          a target the baseline lacks is allowed
#   chaining     NOT allowed — one flat level over the master
#
# Only the three files a scenario can select through config keys are written
# per scenario (`costs.custom_cost_fn`, `electricity.walloon_potentials`,
# `solving.agg_p_nom_limits.file`). NTC, discount rates and the config scalars
# stay global: the grid and the financial frame do not vary per scenario, and
# anything that must vary belongs in the scenario's YAML overlay.
# --------------------------------------------------------------------------- #
def scenario_override_path(scenario: str) -> Path:
    return SCENARIO_DIR / f"{scenario}.csv"


def known_scenarios() -> tuple[str, ...]:
    if not SCENARIO_DIR.is_dir():
        return ()
    return tuple(sorted(p.stem for p in SCENARIO_DIR.glob("*.csv")))


# Captured at import time. `scenario_outputs_bound` rebinds the three globals
# for the length of one scenario, so the central paths have to be read from a
# snapshot taken before any rebinding — reading the globals inside the bound
# context would return the scenario's own files and seed them from themselves.
CENTRAL_OUTPUTS = (COSTS_FILE, POTENTIALS_FILE, AGG_FILE)


def scenario_outputs(scenario: str | None) -> tuple[Path, Path, Path]:
    """(costs, potentials, agg) for `scenario`; the central files when None."""
    if scenario is None:
        return CENTRAL_OUTPUTS
    d = ROOT / "data" / "walloon"
    return (
        d / f"custom_costs_{scenario}.csv",
        d / f"custom_potentials_{scenario}.csv",
        d / f"agg_p_nom_minmax_{scenario}.csv",
    )


def _row_key(r: pd.Series) -> tuple[str, str]:
    """Composite override key. NaN year is its own ('yearless') slot."""
    year = r["year"]
    return (str(r["pypsa_wal_target"]), "" if pd.isna(year) else str(float(year)))


def apply_scenario_overrides(
    df: pd.DataFrame, scenario: str
) -> tuple[pd.DataFrame, list[str]]:
    """Layer `config/scenarios/<scenario>.csv` over the master table.

    Returns the merged frame and a human-readable list of every deviation, so
    `--report` can show what a scenario changes and against which baseline
    value. That listing is the mitigation for the failure mode this mechanism
    introduces: a baseline improvement silently masked by a stale override
    (proposal §5).
    """
    path = scenario_override_path(scenario)
    if not path.is_file():
        raise SystemExit(
            f"no override file for scenario '{scenario}': {path.relative_to(ROOT)}\n"
            f"  known scenarios: {', '.join(known_scenarios()) or '(none)'}\n"
            "  an empty scenario (identical to the central case) still needs a "
            "file with just the header row."
        )
    over = pd.read_csv(path)
    missing = [c for c in df.columns if c not in over.columns]
    extra = [c for c in over.columns if c not in df.columns]
    if missing or extra:
        raise SystemExit(
            f"{path.relative_to(ROOT)}: schema does not match the master CSV.\n"
            + (f"  missing column(s): {', '.join(missing)}\n" if missing else "")
            + (f"  unexpected column(s): {', '.join(extra)}\n" if extra else "")
        )
    over = over[df.columns.tolist()]

    # A scenario owns three FILES (costs / potentials / agg). `config:` targets
    # are patched into config/config.walloon.yaml, which is shared by every
    # scenario and cannot be swapped per run — so a `config:` row here would be
    # silently ignored. Refuse instead, and say where the value belongs.
    cfg_rows = over[over["pypsa_wal_target"].astype(str).str.startswith("config:")]
    if len(cfg_rows):
        targets = sorted(set(cfg_rows["pypsa_wal_target"].astype(str)))
        raise SystemExit(
            f"{path.relative_to(ROOT)}: {len(cfg_rows)} row(s) target the shared "
            f"config file and cannot be applied per scenario:\n"
            + "".join(f"    {t}\n" for t in targets)
            + "  config/config.walloon.yaml is global. Put these in the "
            "scenario's own overlay block in config/scenarios.walloon.yaml "
            "(e.g. `co2_budget:` / `budget_national:`), which IS per scenario, "
            "and drop the row from this file."
        )

    base_idx = {_row_key(r): i for i, r in df.iterrows()}
    merged = df.copy()
    deltas: list[str] = []
    added: list[pd.Series] = []
    dropped: list[int] = []
    # agg cells to blank in the generated file, see patch_agg_p_nom.
    cleared: set[tuple[str, str, str, int]] = set()

    for _, r in over.iterrows():
        if pd.isna(r["pypsa_wal_target"]):
            raise SystemExit(
                f"{path.relative_to(ROOT)}: every override row needs a "
                "pypsa_wal_target — that is the override key."
            )
        key = _row_key(r)
        tgt, year = key[0], key[1] or "all years"
        if key in base_idx:
            i = base_idx[key]
            old = merged.at[i, "value"]
            if str(r["status"]).strip().lower() == "none":
                dropped.append(i)
                deltas.append(f"{tgt} @ {year}: {old} -> DROPPED")
                parts = tgt.split(":")
                if parts[0] == "agg" and len(parts) == 4 and key[1]:
                    cleared.add((parts[1], parts[2], parts[3], int(float(key[1]))))
                elif parts[0] != "agg":
                    raise SystemExit(
                        f"{path.relative_to(ROOT)}: status=none is only supported "
                        f"for `agg:` targets, got {tgt!r}.\n"
                        "  A cost or potential file is a complete table: removing a "
                        "row there means 'fall back to the technology-data / PyPSA "
                        "default', which is a different change from 'this scenario "
                        "has no cap'. Set the value you want instead."
                    )
                continue
            merged.loc[i] = r
            if not (pd.isna(old) and pd.isna(r["value"])) and str(old) != str(
                r["value"]
            ):
                deltas.append(f"{tgt} @ {year}: {old} -> {r['value']}")
            else:
                deltas.append(f"{tgt} @ {year}: metadata only (value {old})")
        else:
            if str(r["status"]).strip().lower() == "none":
                deltas.append(f"{tgt} @ {year}: DROP requested but no baseline row")
                continue
            added.append(r)
            deltas.append(f"{tgt} @ {year}: ADDED {r['value']}")

    if dropped:
        merged = merged.drop(index=dropped)
    if added:
        merged = pd.concat([merged, pd.DataFrame(added)], ignore_index=True)
    return merged.reset_index(drop=True), deltas, cleared


def seed_scenario_outputs(scenario: str, write: bool) -> tuple[list[str], list[str]]:
    """Rebuild a scenario's three generated files from the central ones.

    The patch functions may only rewrite the `value` cell of an existing row —
    they never add or remove rows. A scenario therefore needs a structurally
    complete file to patch, and the central one is by definition that file;
    on a write it is copied afresh every time, then patched with the overrides.

    Returns (notes, missing). `missing` is non-empty only when seeding was not
    allowed to happen (``--check``, or ``--write --dry-run``): a preview must
    not create files, so the caller reports what is missing instead of
    patching a file that is not there.
    """
    notes: list[str] = []
    missing: list[str] = []
    for src, dst in zip(scenario_outputs(None), scenario_outputs(scenario)):
        if write:
            # Re-seed on EVERY write, not only when the copy is missing. The
            # patchers never add rows, so a copy seeded once kept the central's
            # structure of that day for good: on 2026-09-30 the 12 Sep copies
            # still lacked the 29 Sep network-cost calibration rows and carried
            # the pre-24 Sep electrolysis lifetime. A scenario owns nothing in
            # these files beyond its override values, so rebuilding them from
            # the central file loses nothing.
            if not dst.exists() or dst.read_bytes() != src.read_bytes():
                dst.write_bytes(src.read_bytes())
                notes.append(f"seeded {dst.relative_to(ROOT)} from {src.name}")
        elif not dst.exists():
            missing.append(str(dst.relative_to(ROOT)))
    return notes, missing


def _deep_update(base: dict, overlay: dict) -> dict:
    """Merge `overlay` into `base` the way snakemake merges several --configfile."""
    for key, value in overlay.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_update(base[key], value)
        else:
            base[key] = value
    return base


def active_config() -> dict:
    """The merged config of :data:`ACTIVE_CONFIGS`, later files winning."""
    merged: dict = {}
    for path in ACTIVE_CONFIGS:
        _deep_update(merged, yaml.safe_load(path.read_text()) or {})
    return merged


def budget_config() -> Path:
    """The config file that owns the `budget_national:` block for this horizon set."""
    return ACTIVE_CONFIGS[-1]


def cost_config_files() -> tuple[Path, ...]:
    """Config files carrying the horizon-independent `costs:` / `sector:` scalars."""
    return (ACTIVE_CONFIGS[0],)


def planning_horizons() -> tuple[int, ...]:
    """Planning horizons of the Walloon run — the horizons artefacts must cover."""
    cfg = active_config()
    return tuple(int(y) for y in cfg["scenario"]["planning_horizons"])


@functools.cache
def known_horizons() -> frozenset[int]:
    """Every horizon any `config/config.walloon*.yaml` solves.

    Input files are shared by both planning grids, so a row for a horizon *this*
    run does not solve is legitimate — but only if some config does solve it. A
    row for 2036 is a typo, and still fails the check.
    """
    years: set[int] = set()
    for path in sorted(ROOT.glob("config/config.walloon*.yaml")):
        cfg = yaml.safe_load(path.read_text()) or {}
        years.update(
            int(y) for y in cfg.get("scenario", {}).get("planning_horizons", []) or []
        )
    return frozenset(years)


def active_rows(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "active"]


def monetary_mask(df: pd.DataFrame) -> pd.Series:
    return df["units"].astype(str).str.contains("EUR", na=False) & df["value"].notna()


def expand_years(
    year_rule: str, anchors: dict[int, float], horizons: tuple[int, ...]
) -> dict[int, float]:
    """Expand sparse anchor years onto every planning horizon."""
    if not anchors:
        return {}
    rule = (year_rule or "hold").lower()
    xs = sorted(anchors)
    out: dict[int, float] = {}
    for h in horizons:
        if h in anchors:
            out[h] = float(anchors[h])
        elif rule == "all":
            out[h] = float(anchors[xs[0]])
        elif rule == "interp":
            if h <= xs[0]:
                out[h] = float(anchors[xs[0]])
            elif h >= xs[-1]:
                out[h] = float(anchors[xs[-1]])
            else:
                lo = max(y for y in xs if y <= h)
                hi = min(y for y in xs if y >= h)
                t = (h - lo) / (hi - lo)
                out[h] = float(anchors[lo]) * (1 - t) + float(anchors[hi]) * t
        else:  # hold: nearest earlier anchor, else the first one
            prev = [y for y in xs if y <= h]
            out[h] = float(anchors[prev[-1]] if prev else anchors[xs[0]])
    return out


@dataclass
class Target:
    """One `pypsa_wal_target` of the master CSV, expanded onto every horizon."""

    key: tuple[str, ...]
    values: dict[int, float]
    anchors: dict[int, float]
    unit: str
    origin: str
    year_rule: str

    @property
    def constant(self) -> bool:
        vals = list(self.values.values())
        return all(abs(v - vals[0]) < 1e-9 for v in vals)

    @property
    def label(self) -> str:
        return ":".join(self.key)


def collect_targets(
    df: pd.DataFrame, prefix: str, horizons: tuple[int, ...], nparts: int | None = None
) -> dict[tuple[str, ...], Target]:
    """Group active rows by `pypsa_wal_target` and expand their anchors."""
    act = active_rows(df)
    sel = act[act["pypsa_wal_target"].astype(str).str.startswith(f"{prefix}:")]
    out: dict[tuple[str, ...], Target] = {}
    for tgt, g in sel.groupby("pypsa_wal_target"):
        parts = str(tgt).split(":")[1:]
        if nparts is not None and len(parts) != nparts:
            continue
        anchors: dict[int, float] = {}
        unit = ""
        rule = "hold"
        for _, r in g.iterrows():
            if pd.isna(r["value"]):
                continue
            if pd.isna(r["year"]):
                # yearless row: the same value applies to every horizon
                anchors.update({h: float(r["value"]) for h in horizons})
            else:
                anchors[int(r["year"])] = float(r["value"])
            if pd.notna(r["units"]):
                unit = str(r["units"])
            if pd.notna(r.get("year_rule")):
                rule = str(r["year_rule"])
        if not anchors:
            continue
        key = tuple(parts)
        out[key] = Target(
            key=key,
            values=expand_years(rule, anchors, horizons),
            anchors=anchors,
            unit=unit,
            origin=str(g["data_origin_choice"].iloc[0]),
            year_rule=rule,
        )
    return out


# --------------------------------------------------------------------------- #
# value / unit helpers
# --------------------------------------------------------------------------- #
def scale_token(unit: str) -> str | None:
    """Return the energy/power token that fixes the numeric scale of a unit."""
    u = str(unit)
    for tok in SCALE_TOKENS:
        if tok in u:
            return tok
    return None


def units_compatible(csv_unit: str, file_unit: str) -> bool:
    a, b = scale_token(csv_unit), scale_token(file_unit)
    return a is None or b is None or a == b


def _absolute_fom(unit: str) -> bool:
    """An annual cost per unit of capacity (`EUR2025/kW_e/year`), not a %/year share."""
    u = str(unit).replace(" ", "")
    return "%" not in u and scale_token(u) is not None and u.endswith(("/year", "/a", "/yr"))


def _currency(unit: str) -> str | None:
    m = re.match(r"\s*(EUR\d{4}|USD\d{4}|EUR|USD)", str(unit))
    return m.group(1) if m else None


def fom_as_percent(
    targets: dict[tuple[str, ...], Target], patch: Patch
) -> dict[tuple[str, ...], Target]:
    """Express absolute FOM targets as %/year of the same technology's investment.

    process_cost_data reads FOM as a percentage of the investment. A master row in
    `EUR2025/kW_e/year` (the nuclear retrofit of the cabinet mail of 16/10/2026,
    183 EUR/kW_e/a) carries no MW/kW token clash with `%/year`, so
    `units_compatible` would let 183 through as 183 %/year. Convert it per horizon
    with the investment target of the same table, which must be per the same
    capacity unit and in the same currency.
    """
    out = dict(targets)
    for key, tgt in targets.items():
        if len(key) != 2 or key[1] != "FOM" or not _absolute_fom(tgt.unit):
            continue
        inv = targets.get((key[0], "investment"))
        if (
            inv is None
            or scale_token(inv.unit) != scale_token(tgt.unit)
            or _currency(inv.unit) != _currency(tgt.unit)
        ):
            patch.errors.append(
                f"cost:{tgt.label} is an absolute annual cost ({tgt.unit!r}); converting it "
                "to %/year needs an investment target of the same technology in the same "
                f"unit and currency (found: {inv.unit if inv else 'none'!r})"
            )
            del out[key]
            continue
        values = {h: 100.0 * v / inv.values[h] for h, v in tgt.values.items()}
        anchors = {h: 100.0 * v / inv.values[h] for h, v in tgt.anchors.items()}
        out[key] = Target(
            key=key,
            values=values,
            anchors=anchors,
            unit="%/year",
            origin=tgt.origin,
            year_rule=tgt.year_rule,
        )
        patch.notes.append(
            f"converted: cost:{tgt.label} {tgt.unit} -> %/year of the investment ("
            + ", ".join(
                f"{h}: {fmt_value(tgt.values[h])}/{fmt_value(inv.values[h])} = {values[h]:.4g} %"
                for h in sorted(tgt.anchors)
            )
            + ")"
        )
    return out


def fmt_value(v: float) -> str:
    if float(v).is_integer():
        return str(int(v))
    return f"{v:.10g}"


def same_value(cell: str, v: float) -> bool:
    try:
        c = float(cell)
    except (TypeError, ValueError):
        return False
    # `inf - inf` is nan, so an uncapped `inf` row would read as out of sync
    # forever and `--check` could never pass.
    if c == v:
        return True
    return abs(c - v) < 1e-9


# --------------------------------------------------------------------------- #
# patching
# --------------------------------------------------------------------------- #
@dataclass
class Patch:
    path: Path
    changes: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    soft_errors: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    managed: int = 0
    rows: int = 0

    @property
    def ok(self) -> bool:
        return not self.errors


def _read_str(path: Path) -> pd.DataFrame:
    """Read a CSV keeping every cell verbatim, so unpatched cells never change."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _newline(path: Path) -> str:
    """The file's own line ending, so a patch does not rewrite every line."""
    with path.open("rb") as f:
        return "\r\n" if b"\r\n" in f.read(4096) else "\n"


def _write(path: Path, frame: pd.DataFrame, before: pd.DataFrame, patch: Patch) -> None:
    """Write `frame` back, refusing anything but in-place value edits."""
    if len(frame) != len(before):
        patch.errors.append(
            f"{path.name}: row count changed {len(before)} -> {len(frame)} "
            "(patching may only rewrite existing rows)"
        )
        return
    if list(frame.columns) != list(before.columns):
        patch.errors.append(f"{path.name}: column layout changed")
        return
    frame.to_csv(path, index=False, lineterminator=_newline(path))


def patch_costs(df: pd.DataFrame, horizons: tuple[int, ...], dry_run: bool) -> Patch:
    """Patch data/walloon/custom_costs.csv from `cost:<tech>:<param>` targets."""
    patch = Patch(path=COSTS_FILE)
    # Expanded over every grid's horizons, as in `patch_potentials`. The file is
    # shared with config.walloon_5y.yaml, and process_cost_data.py only reads a
    # row whose planning_horizon equals the solved year (or `all`): before
    # 2026-10-17 the per-horizon rows stopped at 2025/2030/2040/2050, so a 5-year
    # run silently fell back to technology-data at 2035/2045.
    horizons = tuple(sorted(set(horizons) | known_horizons()))
    targets = collect_targets(df, "cost", horizons, nparts=2)
    # `cost:<tech>:discount rate` rows are per-technology overrides of the
    # sector hurdle rate: resolve_hurdle_rates writes them to the generated
    # discount_rates.csv, which process_cost_data applies last. They have no
    # business in custom_costs.csv, and requiring a row there would make every
    # override fail with "no row for active target".
    targets = {k: t for k, t in targets.items() if k[1] != "discount rate"}
    targets = fom_as_percent(targets, patch)
    frame = _read_str(COSTS_FILE)
    before = frame.copy()
    patch.rows = len(frame)

    seen: set[tuple[str, ...]] = set()
    per_horizon: dict[tuple[str, ...], set[int]] = {}
    for i, row in frame.iterrows():
        key = (row["technology"], row["parameter"])
        tgt = targets.get(key)
        if tgt is None:
            patch.notes.append(
                f"unmanaged row: {row['planning_horizon']}/{key[0]}/{key[1]} "
                "(no active target in the master CSV)"
            )
            continue
        seen.add(key)
        patch.managed += 1
        if row["planning_horizon"] != "all":
            per_horizon.setdefault(key, set()).add(int(row["planning_horizon"]))

        if not units_compatible(tgt.unit, row["unit"]):
            patch.errors.append(
                f"{COSTS_FILE.name}: unit mismatch for {tgt.label}: master CSV "
                f"{tgt.unit!r} vs file {row['unit']!r} — scales differ, refusing to patch"
            )
            continue

        ph = row["planning_horizon"]
        if ph == "all":
            if not tgt.constant:
                patch.errors.append(
                    f"{COSTS_FILE.name}: row 'all,{key[0]},{key[1]}' cannot hold "
                    f"{tgt.label}, whose master-CSV value varies by horizon "
                    f"({ {y: fmt_value(v) for y, v in tgt.values.items()} }). "
                    "Split it into one row per planning horizon."
                )
                continue
            new = next(iter(tgt.values.values()))
        else:
            try:
                new = tgt.values[int(ph)]
            except (KeyError, ValueError):
                patch.errors.append(
                    f"{COSTS_FILE.name}: row {ph}/{key[0]}/{key[1]} has a planning "
                    f"horizon outside {horizons}"
                )
                continue

        if same_value(row["value"], new):
            continue
        patch.changes.append(
            f"{ph:>4} {key[0]}/{key[1]}: {row['value']} -> {fmt_value(new)} {row['unit']}"
        )
        frame.at[i, "value"] = fmt_value(new)

    # A genuine Walloon override with no row here would be silently dropped.
    # PyPSA-origin targets need no row: their value *is* the technology-data value.
    for key, tgt in sorted(targets.items()):
        if key in seen or tgt.origin == "PyPSA":
            continue
        patch.errors.append(
            f"{COSTS_FILE.name}: no row for active target cost:{tgt.label} "
            f"(origin {tgt.origin}) — add it to the file or set status=none"
        )
    # A technology split into per-horizon rows must cover every horizon.
    for key, years in sorted(per_horizon.items()):
        missing = sorted(set(horizons) - years)
        if missing:
            patch.errors.append(
                f"{COSTS_FILE.name}: {'/'.join(key)} has no row for {missing}. "
                "process_cost_data.py matches the horizon exactly, so those "
                "horizons would silently keep the technology-data value."
            )

    if not dry_run and patch.ok and patch.changes:
        _write(COSTS_FILE, frame, before, patch)
    return patch


def patch_potentials(
    df: pd.DataFrame, horizons: tuple[int, ...], dry_run: bool
) -> Patch:
    """Patch data/walloon/custom_potentials.csv from `potential:...` targets."""
    patch = Patch(path=POTENTIALS_FILE)
    # Expanded over EVERY grid's horizons, not only this run's. The file is shared
    # by config.walloon.yaml [2025, 2030, 2040, 2050] and config.walloon_5y.yaml
    # (+2035/2045). Until 2026-10-06 a 10-year `--write` left the 2035/2045 rows
    # untouched, so a scenario copy re-seeded from the central kept the central's
    # values there: scen_noccsccgt had the CO2 route open and the power-CC caps
    # at inf in 2035/2045 while closed in the four solved years. `expand_years`
    # depends on the anchors only, so the 10-year values are unchanged.
    grid = tuple(sorted(set(horizons) | known_horizons()))
    targets = collect_targets(df, "potential", grid, nparts=3)
    # BEWAL_potentials.py matches `year` exactly; wildcard geographies are unresolved.
    targets = {k: v for k, v in targets.items() if "*" not in k[0]}
    frame = _read_str(POTENTIALS_FILE)
    before = frame.copy()
    patch.rows = len(frame)

    seen: set[tuple[str, ...]] = set()
    covered: dict[tuple[str, ...], set[int]] = {}
    for i, row in frame.iterrows():
        key = (row["bus"] or "BEWAL", row["technology"], row["parameter"])
        tgt = targets.get(key)
        if tgt is None:
            patch.notes.append(
                f"unmanaged row: {'/'.join(key)}@{row['year']} "
                "(no active target in the master CSV)"
            )
            continue
        seen.add(key)
        patch.managed += 1
        covered.setdefault(key, set()).add(int(row["year"]))

        if not units_compatible(tgt.unit, row["unit"]):
            patch.errors.append(
                f"{POTENTIALS_FILE.name}: unit mismatch for {tgt.label}: master CSV "
                f"{tgt.unit!r} vs file {row['unit']!r} — scales differ, refusing to patch"
            )
            continue

        year = int(row["year"])
        if year not in tgt.values:
            # A row for a horizon this run does not solve is inert in the solve
            # (BEWAL_potentials.py selects `year == planning_horizons`) but is
            # still patched above, from the same anchors. A year no config solves
            # at all is an error: that is a typo, not a grid.
            patch.errors.append(
                f"{POTENTIALS_FILE.name}: row {'/'.join(key)}@{year} is not a "
                "planning horizon of any config/config.walloon*.yaml"
            )
            continue
        new = tgt.values[year]
        if same_value(row["value"], new):
            continue
        patch.changes.append(
            f"{year} {'/'.join(key)}: {row['value']} -> {fmt_value(new)} {row['unit']}"
        )
        frame.at[i, "value"] = fmt_value(new)

    for key, tgt in sorted(targets.items()):
        if key not in seen:
            patch.errors.append(
                f"{POTENTIALS_FILE.name}: no row for active target potential:{tgt.label}"
                " — add it to the file or set status=none"
            )
            continue
        missing = sorted(set(horizons) - covered[key])
        if missing:
            patch.errors.append(
                f"{POTENTIALS_FILE.name}: {tgt.label} has no row for {missing}. "
                "BEWAL_potentials.py matches the year exactly, so those horizons "
                "would silently keep the PyPSA-Eur default."
            )

    if not dry_run and patch.ok and patch.changes:
        _write(POTENTIALS_FILE, frame, before, patch)
    return patch


def patch_ntc(df: pd.DataFrame, horizons: tuple[int, ...], dry_run: bool) -> list[Patch]:
    """Patch NTC_MW of every data/walloon/ntc_<year>.csv from `ntc:<A>-<B>` targets."""
    raw = collect_targets(df, "ntc", horizons, nparts=1)
    targets: dict[tuple[str, str], Target] = {}
    for (pair,), tgt in raw.items():
        m = re.fullmatch(r"([A-Za-z]{2,3})-([A-Za-z]{2,3})", pair)
        if not m:
            continue
        a, b = (ISO2_TO_ISO3.get(g.upper(), g.upper()) for g in m.groups())
        targets[(a, b)] = tgt

    patches: list[Patch] = []
    for path in sorted((ROOT / "data" / "walloon").glob(NTC_GLOB)):
        year_m = re.search(r"ntc_(\d{4})\.csv$", path.name)
        if not year_m:
            continue  # ntc_floors.csv and any other non-horizon table
        year = int(year_m.group(1))
        patch = Patch(path=path)
        frame = _read_str(path)
        before = frame.copy()
        patch.rows = len(frame)

        for (a, b), tgt in sorted(targets.items()):
            mask = (frame["source_country_code"] == a) & (
                frame["target_country_code"] == b
            )
            if not mask.any():
                patch.errors.append(
                    f"{path.name}: no {a}->{b} row for active target ntc:{tgt.label} "
                    "— add it to the file or set status=none"
                )
                continue
            patch.managed += int(mask.sum())
            # `ntc_2035.csv` etc. are not planning horizons of the Walloon run;
            # expand the anchors onto them with the row's own year_rule.
            values = (
                tgt.values
                if year in tgt.values
                else expand_years(tgt.year_rule, tgt.values, (year,))
            )
            new = values[year]
            for i in frame.index[mask]:
                if same_value(frame.at[i, "NTC_MW"], new):
                    continue
                patch.changes.append(
                    f"{a}->{b}: {frame.at[i, 'NTC_MW']} -> {fmt_value(new)} MW"
                )
                frame.at[i, "NTC_MW"] = fmt_value(new)

        if not dry_run and patch.ok and patch.changes:
            _write(path, frame, before, patch)
        patches.append(patch)
    return patches


def _parse_agg_header(lines: list[str]) -> list[tuple[str, str]]:
    """Year/bound pairs from the three-line header of an agg_p_nom_minmax CSV."""
    if len(lines) < 3:
        raise ValueError("agg file shorter than 3 header lines")
    years = lines[0].split(",")[2:]
    bounds = lines[1].split(",")[2:]
    if len(years) != len(bounds):
        raise ValueError(
            f"agg header year/bound length mismatch {len(years)} vs {len(bounds)}"
        )
    return list(zip(years, bounds))


def patch_agg_p_nom(
    df: pd.DataFrame,
    horizons: tuple[int, ...],
    dry_run: bool,
    path: Path | None = None,
    clear: set[tuple[str, str, str, int]] | None = None,
) -> Patch:
    """Patch BE/BEWAL nuclear (etc.) caps in the demande-haute agg file.

    Target shape: ``agg:<country>:<carrier>:<min|max>``. Only *explicit* CSV
    anchor years are written (``Target.anchors``), so 2025/2030 stay empty
    when the table has no row for them — ``expand_years`` would otherwise
    hold-forward the first cap onto the legacy-fleet horizons. Extra dest
    columns such as 2035/2045 are patched when the table anchors them.
    """
    path = path or AGG_FILE
    patch = Patch(path=path)
    targets = collect_targets(df, "agg", horizons, nparts=3)
    if not targets:
        return patch
    if not path.exists():
        patch.errors.append(f"{path.name}: missing, cannot apply agg: targets")
        return patch

    raw = path.read_text()
    newline = "\r\n" if "\r\n" in raw[:4096] else "\n"
    lines = raw.splitlines()
    try:
        columns = _parse_agg_header(lines)
    except ValueError as exc:
        patch.errors.append(f"{path.name}: {exc}")
        return patch
    patch.rows = max(len(lines) - 3, 0)

    col_index: dict[tuple[str, str], int] = {}
    for i, (year, bound) in enumerate(columns):
        col_index[(str(year), bound)] = i

    # country,carrier -> line index in `lines`
    row_at: dict[tuple[str, str], int] = {}
    for i, line in enumerate(lines[3:], start=3):
        parts = line.split(",")
        if len(parts) < 2:
            continue
        row_at[(parts[0], parts[1])] = i

    seen: set[tuple[str, ...]] = set()
    for key, tgt in sorted(targets.items()):
        country, carrier, bound = key
        if bound not in ("min", "max"):
            patch.errors.append(
                f"{path.name}: agg:{tgt.label} bound must be min or max, not {bound!r}"
            )
            continue
        if not units_compatible(tgt.unit, "MW"):
            patch.errors.append(
                f"{path.name}: unit mismatch for agg:{tgt.label}: master CSV "
                f"{tgt.unit!r} vs file MW_e — scales differ, refusing to patch"
            )
            continue
        loc = (country, carrier)
        if loc not in row_at:
            patch.errors.append(
                f"{path.name}: no {country},{carrier} row for active target "
                f"agg:{tgt.label} — add it to the file or set status=none"
            )
            continue
        seen.add(key)
        patch.managed += 1
        li = row_at[loc]
        cells = lines[li].split(",")
        # pad so index+value cells cover every header column
        need = 2 + len(columns)
        if len(cells) < need:
            cells.extend([""] * (need - len(cells)))
        for year, val in sorted(tgt.anchors.items()):
            idx = col_index.get((str(year), bound))
            if idx is None:
                patch.errors.append(
                    f"{path.name}: no {year}/{bound} column for agg:{tgt.label}"
                )
                continue
            new = fmt_value(val)
            old = cells[2 + idx]
            if old and same_value(old, val):
                continue
            patch.changes.append(
                f"{country} {carrier} {year} {bound}: "
                f"{old or '(empty)'} -> {new} MW"
            )
            cells[2 + idx] = new
        lines[li] = ",".join(cells)

    # Cells a scenario override DELETED (`status: none`). Dropping the row from
    # the layered table only stops it being *managed* — the value seeded from
    # the central file is still sitting in the cell, and `--check` cannot see it
    # because nothing claims it any more. That is how the realiste scenarios
    # first came out with a 2030 corridor of min 6500 / max 3474 MW: an empty
    # corridor, and an infeasible LP whose cause is three files away from the
    # error message. A deletion has to blank the cell.
    for country, carrier, bound, year in sorted(clear or ()):
        loc = (country, carrier)
        li = row_at.get(loc)
        idx = col_index.get((str(year), bound))
        if li is None or idx is None:
            continue
        cells = lines[li].split(",")
        need = 2 + len(columns)
        if len(cells) < need:
            cells.extend([""] * (need - len(cells)))
        old = cells[2 + idx]
        if not old:
            continue
        patch.changes.append(
            f"{country} {carrier} {year} {bound}: {old} -> (cleared by override)"
        )
        cells[2 + idx] = ""
        lines[li] = ",".join(cells)

    if not dry_run and patch.ok and patch.changes:
        path.write_text(newline.join(lines) + newline)
    return patch


# --------------------------------------------------------------------------- #
# config:budget_national
# --------------------------------------------------------------------------- #
def build_budget_national(
    df: pd.DataFrame, horizons: tuple[int, ...]
) -> dict[int, dict[str, float]]:
    """CO2 trajectory as `budget_national`. The CSV stores %, the config a fraction."""
    act = active_rows(df)
    rows = act[act["pypsa_wal_target"] == "config:budget_national"]
    anchors: dict[int, float] = {}
    # An active row with a year and an empty value is an explicit hole: that
    # horizon has no national cap. Do not back-fill it from the next anchor
    # (interp would otherwise pin 2025 to the 2030 fraction).
    holes: set[int] = set()
    rule = "interp"
    for _, r in rows.iterrows():
        if pd.isna(r["year"]):
            continue
        year = int(r["year"])
        if pd.notna(r.get("year_rule")):
            rule = str(r["year_rule"])
        if pd.isna(r["value"]):
            holes.add(year)
            continue
        anchors[year] = float(r["value"]) / 100.0
    expanded = expand_years(rule, anchors, horizons)
    for year in holes:
        expanded.pop(year, None)
    budget = {
        y: {reg: round(frac, 6) for reg in BUDGET_REGIONS}
        for y, frac in sorted(expanded.items())
    }
    # `config:budget_national:<REGION>` rows override one region at the years
    # they name and nowhere else: no interpolation, so a single 2040 anchor for
    # BEWAL cannot leak onto 2030 or 2050 (decided 2026-10-04: BEWAL 2040 on
    # TIMES-WAL's own 2040 tonnage, every other region on the shared series).
    for _, r in act[
        act["pypsa_wal_target"].astype(str).str.startswith("config:budget_national:")
    ].iterrows():
        reg = str(r["pypsa_wal_target"]).split(":", 2)[2]
        if reg not in BUDGET_REGIONS:
            raise SystemExit(
                f"config:budget_national:{reg}: unknown region; expected one of "
                f"{', '.join(BUDGET_REGIONS)}"
            )
        if pd.isna(r["year"]) or pd.isna(r["value"]):
            raise SystemExit(
                f"config:budget_national:{reg} needs an explicit year and value "
                "(region rows are not interpolated)"
            )
        year = int(r["year"])
        if year in budget:
            budget[year][reg] = round(float(r["value"]) / 100.0, 6)
    return budget


def render_budget_block(budget: dict[int, dict[str, float]]) -> str:
    lines = ["budget_national:"]
    for year, regions in budget.items():
        lines.append(f"  {year}:")
        lines.extend(f"    {reg}: {frac}" for reg, frac in regions.items())
    return "\n".join(lines) + "\n"


def patch_walloon_config(
    budget: dict[int, dict[str, float]], dry_run: bool, config: Path = WALLOON_CONFIG
) -> Patch:
    """Rewrite the `budget_national:` block of a config file in place."""
    patch = Patch(path=config)
    text = config.read_text()
    # The block runs from `budget_national:` to the next top-level key.
    m = re.search(r"^budget_national:\n(?:[ \t].*\n|\n)*", text, flags=re.MULTILINE)
    if not m:
        patch.errors.append(f"{config.name}: no `budget_national:` block found")
        return patch
    if not budget:
        patch.errors.append("master CSV has no active config:budget_national anchors")
        return patch

    old = m.group(0)
    new = render_budget_block(budget)
    trailing = "\n" if old.endswith("\n\n") else ""
    if old == new + trailing:
        patch.notes.append("budget_national already in sync")
        return patch

    def _year_label(regions: dict[str, float]) -> str:
        common = max(set(regions.values()), key=list(regions.values()).count)
        odd = [f"{reg} {v}" for reg, v in regions.items() if v != common]
        return f"{common}" + (f" ({', '.join(odd)})" if odd else "")

    patch.changes.append(
        "budget_national: "
        + ", ".join(f"{y}={_year_label(r)}" for y, r in budget.items())
    )
    if not dry_run:
        config.write_text(text[: m.start()] + new + trailing + text[m.end() :])
    return patch


# --------------------------------------------------------------------------- #
# discount / hurdle rates (generated file)
# --------------------------------------------------------------------------- #
def _default_max_hours() -> dict:
    """electricity.max_hours from config.default.yaml (walloon config omits it)."""
    cfg = yaml.safe_load(DEFAULT_CONFIG.read_text())
    return dict(cfg["electricity"]["max_hours"])


def pypsa_default_discount_rate() -> float:
    """Financial discount-rate fill from config.default.yaml (PyPSA default, 0.07)."""
    cfg = yaml.safe_load(DEFAULT_CONFIG.read_text())
    return float(cfg["costs"]["fill_values"]["discount rate"])


def pypsa_default_social_discountrate() -> float:
    """Social discount rate from config.default.yaml (PyPSA default, 0.02)."""
    cfg = yaml.safe_load(DEFAULT_CONFIG.read_text())
    return float(cfg["costs"]["social_discountrate"])


def _store_lookup_keys() -> set[str]:
    """Top-level keys of STORE_LOOKUP without importing add_electricity (heavy)."""
    text = (ROOT / "scripts" / "add_electricity.py").read_text()
    m = re.search(r"^STORE_LOOKUP\s*=\s*\{(.*?)^\}", text, flags=re.M | re.S)
    if not m:
        raise RuntimeError("STORE_LOOKUP not found in scripts/add_electricity.py")
    # Only top-level entries (value is a dict); skip nested "store"/"bicharger"/…
    return set(re.findall(r'^\s*"([^"]+)"\s*:\s*\{', m.group(1), flags=re.M))


def cost_table_technologies(meta: dict) -> set[str]:
    """Every technology key the processed cost table will contain.

    Mirrors the transformations in process_cost_data.py — keep in sync; test T1
    cross-checks against a real processed CSV when one exists.
    """
    archive = ROOT / meta["technology_data"]["archive_dir"]
    techs: set[str] = set()
    for path in sorted(archive.glob(COST_ARCHIVE_GLOB)):
        techs |= set(pd.read_csv(path)["technology"].dropna().unique())

    # custom_costs.csv may add technologies (process_cost_data.py:62-64)
    techs |= set(_read_str(COSTS_FILE)["technology"]) - {"all"}

    for old, new in COST_TABLE_RENAMES.items():
        techs.discard(old)
        techs.add(new)
    techs |= set(COST_TABLE_CLONES)

    cfg = yaml.safe_load(WALLOON_CONFIG.read_text())
    max_hours = cfg.get("electricity", {}).get("max_hours") or _default_max_hours()
    techs |= {k for k in max_hours if k in _store_lookup_keys()}
    return techs


@dataclass
class HurdleResolution:
    rates: dict[str, dict[int, float]]  # technology -> {horizon: rate}
    sectors: dict[str, str]  # technology -> sector (or "none" / "fallback")
    unmapped: list[str]  # in universe, absent from mapping
    unknown_sector: list[str]  # mapping names a sector with no rate
    stale: list[str]  # mapping row for tech not in universe
    fallback: dict[int, float]


def hurdle_variants(
    df: pd.DataFrame, horizons: tuple[int, ...]
) -> dict[str | None, dict[str, Target]]:
    """Sector rates per variant. Key None is the base; a variant inherits any
    sector it does not override."""
    base = collect_targets(df, "hurdle", horizons, nparts=1)  # hurdle:<sector>
    out: dict[str | None, dict[str, Target]] = {
        None: {k[0]: v for k, v in base.items()}
    }
    for (variant, sector), tgt in collect_targets(
        df, "hurdle", horizons, nparts=2  # hurdle:<var>:<sector>
    ).items():
        out.setdefault(variant, dict(out[None]))[sector] = tgt
    return out


def variant_path(variant: str | None) -> Path:
    return (
        DISCOUNT_RATES_FILE
        if variant is None
        else DISCOUNT_RATES_FILE.with_name(f"discount_rates_{variant}.csv")
    )


def resolve_hurdle_rates(
    df: pd.DataFrame,
    meta: dict,
    horizons: tuple[int, ...],
    sector_rates: dict[str, Target],
) -> HurdleResolution:
    """Resolve per-technology rates for one variant's sector_rates map."""
    per_tech = {
        k[0]: t
        for k, t in collect_targets(df, "cost", horizons, nparts=2).items()
        if k[1] == "discount rate"
    }
    # Unmapped techs fall back to the PyPSA default fill (config.default.yaml),
    # not a TIMES-negotiated rate — that lives only in hurdle:<sector> rows.
    fb = pypsa_default_discount_rate()
    fallback = {h: fb for h in horizons}

    mapping = pd.read_csv(HURDLE_MAPPING_FILE, dtype=str, keep_default_na=False)
    universe = cost_table_technologies(meta)
    mapped = set(mapping["technology"])

    unmapped = sorted(universe - mapped)
    stale = sorted(mapped - universe)

    rates: dict[str, dict[int, float]] = {}
    sectors: dict[str, str] = {}
    unknown_sector: list[str] = []

    for _, row in mapping.iterrows():
        tech = row["technology"]
        sector = row["hurdle_sector"]
        if tech not in universe:
            continue
        if sector == "none":
            sectors[tech] = "none"
            continue
        if tech in per_tech:
            rates[tech] = dict(per_tech[tech].values)
            sectors[tech] = f"override/{sector}"
            continue
        tgt = sector_rates.get(sector)
        if tgt is None:
            unknown_sector.append(tech)
            sectors[tech] = sector
            continue
        rates[tech] = dict(tgt.values)
        sectors[tech] = sector

    # Unmapped technologies get the PyPSA default (soft error); still emit a row.
    for tech in unmapped:
        rates[tech] = dict(fallback)
        sectors[tech] = "fallback"

    # Per-tech overrides for technologies not in the mapping still apply.
    for tech, tgt in per_tech.items():
        if tech in rates:
            continue
        if tech not in universe:
            continue
        rates[tech] = dict(tgt.values)
        sectors[tech] = "override"

    return HurdleResolution(
        rates=rates,
        sectors=sectors,
        unmapped=unmapped,
        unknown_sector=sorted(unknown_sector),
        stale=stale,
        fallback=fallback,
    )


def _rates_frame(resolution: HurdleResolution) -> pd.DataFrame:
    """Build the discount_rates.csv body from a resolution (sorted by tech)."""
    rows: list[dict[str, str]] = []
    for tech in sorted(resolution.rates):
        sector = resolution.sectors.get(tech, "")
        if sector == "none":
            continue
        values = resolution.rates[tech]
        if sector.startswith("override"):
            banner = "master CSV cost:<tech>:discount rate override"
        elif sector == "fallback":
            banner = "fallback (unmapped; PyPSA default fill_values discount rate)"
        else:
            banner = f"TIMES hurdle: {sector}"
        constant = all(abs(v - next(iter(values.values()))) < 1e-9 for v in values.values())
        if constant:
            horizons_iter: list[tuple[str, float]] = [
                ("all", next(iter(values.values())))
            ]
        else:
            horizons_iter = [(str(y), values[y]) for y in sorted(values)]
        for ph, val in horizons_iter:
            rows.append(
                {
                    "planning_horizon": ph,
                    "technology": tech,
                    "parameter": "discount rate",
                    "value": fmt_value(val),
                    "unit": "per unit",
                    "source": "input_parameters_for_models.csv",
                    "further_description": banner,
                }
            )
    return pd.DataFrame(
        rows,
        columns=[
            "planning_horizon",
            "technology",
            "parameter",
            "value",
            "unit",
            "source",
            "further_description",
        ],
    )


def _write_generated(path: Path, frame: pd.DataFrame) -> None:
    """Wholesale write of a generated CSV (row count may change)."""
    nl = _newline(path) if path.exists() else "\n"
    frame.to_csv(path, index=False, lineterminator=nl)


def _frame_csv_text(frame: pd.DataFrame, newline: str = "\n") -> str:
    return frame.to_csv(index=False, lineterminator=newline)


def _validate_hurdle_prerequisites(
    df: pd.DataFrame, horizons: tuple[int, ...]
) -> list[str]:
    """Hard-error checks that block any discount_rates write."""
    hard: list[str] = []

    try:
        fb = pypsa_default_discount_rate()
    except (KeyError, TypeError, ValueError) as exc:
        hard.append(
            f"{DEFAULT_CONFIG.relative_to(ROOT)}: cannot read "
            f"costs.fill_values.'discount rate' (PyPSA fallback): {exc}"
        )
        fb = None
    else:
        if not (0.0 <= fb < 0.30):
            hard.append(
                f"{DEFAULT_CONFIG.relative_to(ROOT)}: costs.fill_values."
                f"'discount rate'={fb} outside 0 ≤ r < 0.30"
            )

    if COSTS_FILE.exists():
        costs = _read_str(COSTS_FILE)
        if (costs["parameter"] == "discount rate").any():
            hard.append(
                f"{COSTS_FILE.relative_to(ROOT)}: contains a 'discount rate' row — "
                "per-technology rates must live only in discount_rates.csv "
                "(remove the custom_costs row)"
            )

    if not HURDLE_MAPPING_FILE.exists():
        hard.append(f"missing mapping file: {HURDLE_MAPPING_FILE.relative_to(ROOT)}")
        return hard

    mapping = pd.read_csv(HURDLE_MAPPING_FILE, dtype=str, keep_default_na=False)
    if mapping["technology"].duplicated().any():
        dups = sorted(mapping.loc[mapping["technology"].duplicated(), "technology"].unique())
        hard.append(
            f"{HURDLE_MAPPING_FILE.relative_to(ROOT)}: duplicate technology row(s): "
            + ", ".join(dups)
        )

    allowed = set(HURDLE_SECTORS) | {"none"}
    bad_sector = sorted(
        {s for s in mapping["hurdle_sector"] if s not in allowed}
    )
    if bad_sector:
        hard.append(
            f"{HURDLE_MAPPING_FILE.relative_to(ROOT)}: invalid hurdle_sector "
            f"(not in {'|'.join(sorted(allowed))}): {', '.join(bad_sector)}"
        )

    variants = hurdle_variants(df, horizons)
    base_sectors = variants[None]
    for sector, tgt in base_sectors.items():
        if sector not in HURDLE_SECTORS:
            hard.append(f"hurdle:{sector}: sector not in {HURDLE_SECTORS}")
            continue
        for y, r in tgt.values.items():
            if not (0.0 <= r < 0.30):
                hard.append(
                    f"hurdle:{sector} @ {y}: rate {r} outside 0 ≤ r < 0.30 "
                    "(did you mean a fraction, e.g. 0.075 not 7.5?)"
                )

    for variant, sectors in variants.items():
        if variant is None:
            continue
        if not VARIANT_NAME_RE.fullmatch(variant):
            hard.append(
                f"hurdle variant {variant!r}: name must match [a-z0-9_]+ "
                "(it becomes part of the filename)"
            )
        for sector, tgt in sectors.items():
            if sector not in HURDLE_SECTORS:
                hard.append(
                    f"hurdle:{variant}:{sector}: sector not in {HURDLE_SECTORS}"
                )
            for y, r in tgt.values.items():
                if not (0.0 <= r < 0.30):
                    hard.append(
                        f"hurdle:{variant}:{sector} @ {y}: rate {r} outside "
                        "0 ≤ r < 0.30"
                    )

    # Mapping names a sector that has no active hurdle rate in the base.
    used = set(mapping["hurdle_sector"]) - {"none"}
    missing_rates = sorted(used - set(base_sectors))
    if missing_rates:
        hard.append(
            "mapping names hurdle_sector(s) with no active hurdle:<sector> row: "
            + ", ".join(missing_rates)
        )

    return hard


def patch_discount_rates(
    df: pd.DataFrame, meta: dict, horizons: tuple[int, ...], dry_run: bool
) -> list[Patch]:
    """Validate, generate, and optionally write discount_rates.csv (+ variants)."""
    hard = _validate_hurdle_prerequisites(df, horizons)
    variants = hurdle_variants(df, horizons)
    patches: list[Patch] = []

    # One Patch per variant file; hard prerequisites attach to the base path.
    if hard:
        patch = Patch(path=DISCOUNT_RATES_FILE)
        patch.errors.extend(hard)
        patches.append(patch)
        return patches

    soft_shared: list[str] = []
    for variant, sector_rates in variants.items():
        path = variant_path(variant)
        patch = Patch(path=path)
        resolution = resolve_hurdle_rates(df, meta, horizons, sector_rates)

        if resolution.unknown_sector:
            patch.errors.append(
                f"{path.relative_to(ROOT)}: mapping names sector(s) with no "
                f"active rate for: {', '.join(resolution.unknown_sector)}"
            )

        # Soft: unmapped → still write fallback rows, but fail the run.
        if resolution.unmapped:
            fb = next(iter(resolution.fallback.values())) if resolution.fallback else float("nan")
            msg = (
                f"{path.relative_to(ROOT)}: {len(resolution.unmapped)} technology(ies) "
                f"have no row in {HURDLE_MAPPING_FILE.relative_to(ROOT)} — the fallback "
                f"rate {fmt_value(fb)} was written for them:\n"
                + "\n".join(f"  - {t}" for t in resolution.unmapped)
                + "\nAdd each to config/hurdle_rate_mapping.csv with one of "
                f"{'|'.join(HURDLE_SECTORS)}, or hurdle_sector=none "
                "if a rate is inert."
            )
            soft_shared.append(msg)
            patch.notes.append(msg)

        if resolution.stale:
            msg = (
                f"{path.relative_to(ROOT)}: {len(resolution.stale)} mapping row(s) "
                f"for technolog(ies) not in the cost-table universe:\n"
                + "\n".join(f"  - {t}" for t in resolution.stale)
                + "\nRemove them from config/hurdle_rate_mapping.csv or fix the name."
            )
            soft_shared.append(msg)
            patch.notes.append(msg)

        if patch.errors:
            patches.append(patch)
            continue

        frame = _rates_frame(resolution)
        patch.rows = len(frame)
        patch.managed = len(frame)

        # Sector counts for the report.
        counts: dict[str, int] = {}
        for tech, sector in resolution.sectors.items():
            if sector == "none" or tech not in resolution.rates:
                if sector == "none":
                    counts["none"] = counts.get("none", 0) + 1
                continue
            key = sector.split("/")[-1] if sector.startswith("override/") else sector
            counts[key] = counts.get(key, 0) + 1
        patch.notes.append(
            "sector counts: "
            + ", ".join(f"{k}={counts[k]}" for k in sorted(counts))
        )

        expected = _frame_csv_text(frame)
        if path.exists():
            current = path.read_text()
            # Normalise line endings for comparison.
            cur_norm = current.replace("\r\n", "\n")
            exp_norm = expected.replace("\r\n", "\n")
            if cur_norm != exp_norm:
                patch.changes.append(
                    f"regenerated content differs from committed file "
                    f"({len(frame)} row(s))"
                )
        else:
            patch.changes.append(f"file missing — would write {len(frame)} row(s)")

        if not dry_run and patch.ok:
            _write_generated(path, frame)
            # After a successful write, clear "out of sync" changes for write mode
            # reporting: still record that we wrote.
            if patch.changes:
                patch.changes = [f"wrote {len(frame)} row(s)"]

        patches.append(patch)

    # Soft errors are attached once (same list for every variant); surface on
    # the base patch so --check / --write exit 1 without blocking the write.
    if soft_shared and patches:
        seen: set[str] = set()
        for msg in soft_shared:
            key = msg.split(": ", 1)[-1]
            if key in seen:
                continue
            seen.add(key)
            patches[0].soft_errors.append(msg)

    return patches


def _costs_block_span(text: str) -> tuple[int, int] | None:
    """Return [start, end) of the top-level `costs:` block in a YAML file."""
    return _block_span(text, "costs")


def _block_span(text: str, key: str) -> tuple[int, int] | None:
    """Return [start, end) of a top-level `<key>:` block in a YAML file."""
    m = re.search(rf"^{re.escape(key)}:\n(?:[ \t].*\n|\n)*", text, flags=re.MULTILINE)
    if not m:
        return None
    return m.start(), m.end()


def _patch_yaml_scalar(
    text: str, block: tuple[int, int], pattern: str, new_value: str, key_hint: str
) -> tuple[str, str | None, str | None]:
    """Rewrite one scalar inside a YAML block. Returns (text, change, error).

    ``pattern`` must have group 1 = line prefix through the colon/space and
    group 2 = the value token to replace.
    """
    start, end = block
    body = text[start:end]
    m = re.search(pattern, body, flags=re.MULTILINE)
    if not m:
        return text, None, f"missing key {key_hint}"
    old = m.group(0)
    rebuilt = old[: m.start(2) - m.start()] + new_value + old[m.end(2) - m.start() :]
    if rebuilt == old:
        return text, None, None
    new_body = body[: m.start()] + rebuilt + body[m.end() :]
    return (
        text[:start] + new_body + text[end:],
        f"{key_hint}: {m.group(2)} -> {new_value}",
        None,
    )


def _insert_social_discountrate(text: str, span: tuple[int, int], sdr: str) -> str:
    """Insert ``social_discountrate:`` into the costs block (after hurdle_rate_fn)."""
    start, end = span
    body = text[start:end]
    line = f"  social_discountrate: {sdr}\n"
    m = re.search(r"^[ \t]*hurdle_rate_fn:[^\n]*\n", body, flags=re.MULTILINE)
    if m:
        body = body[: m.end()] + line + body[m.end() :]
    else:
        # After the `costs:` line.
        nl = body.find("\n")
        body = body[: nl + 1] + line + body[nl + 1 :]
    return text[:start] + body + text[end:]


def patch_costs_scalars(
    df: pd.DataFrame, horizons: tuple[int, ...], dry_run: bool
) -> list[Patch]:
    """Sync ``costs.social_discountrate`` from the master CSV into the walloon config.

    ``fill_values`` (including the financial discount-rate fallback) stay at the
    PyPSA defaults in ``config.default.yaml`` — the walloon overlay must not override
    them. TIMES-negotiated financial rates live only in ``discount_rates.csv``.
    """
    sdr_tgt = collect_targets(df, "config", horizons, nparts=1).get(
        ("costs.social_discountrate",)
    )
    pypsa_fb = pypsa_default_discount_rate()

    patches: list[Patch] = []
    for path in cost_config_files():
        patch = Patch(path=path)
        text = path.read_text()
        span = _costs_block_span(text)
        if span is None:
            patch.errors.append(f"{path.name}: no top-level `costs:` block found")
            patches.append(patch)
            continue

        block = text[span[0] : span[1]]
        if "hurdle_rate_fn:" not in block:
            patch.errors.append(
                f"{path.name}: costs block is missing hurdle_rate_fn — add:\n"
                "  hurdle_rate_fn: data/walloon/discount_rates.csv"
            )

        # Walloon overlays must not override the PyPSA fill_values discount rate.
        cfg = yaml.safe_load(text)
        ov = (cfg.get("costs") or {}).get("fill_values") or {}
        if "discount rate" in ov and float(ov["discount rate"]) != pypsa_fb:
            patch.errors.append(
                f"{path.name}: costs.fill_values.'discount rate'="
                f"{ov['discount rate']} overrides the PyPSA default {pypsa_fb}. "
                "Remove the override — unmapped technologies use the PyPSA fill, "
                "and TIMES hurdles live in data/walloon/discount_rates.csv."
            )

        if sdr_tgt is None:
            patch.errors.append(
                "master CSV has no active config:costs.social_discountrate row"
            )
        elif not sdr_tgt.constant:
            patch.errors.append(
                "config:costs.social_discountrate varies by horizon; "
                "the YAML scalar can only hold a single value"
            )
        else:
            sdr = fmt_value(next(iter(sdr_tgt.values.values())))
            text2, change, err = _patch_yaml_scalar(
                text,
                span,
                r"^([ \t]*social_discountrate:\s*)([^\s#]+)",
                sdr,
                "costs.social_discountrate",
            )
            if err:
                text = _insert_social_discountrate(text, span, sdr)
                span = _costs_block_span(text) or span
                patch.changes.append(f"costs.social_discountrate: (inserted) {sdr}")
            else:
                text = text2
                span = _costs_block_span(text) or span
                if change:
                    patch.changes.append(change)
                else:
                    patch.notes.append("social_discountrate already in sync")

        if not dry_run and patch.ok and patch.changes:
            path.write_text(text)
        patches.append(patch)
    return patches


# --------------------------------------------------------------------------- #
# config:sector.<key>
# --------------------------------------------------------------------------- #
#: `config:sector.<key>` targets that may be synced into the overlay configs.
#: A key must already exist in the `sector:` block — this patcher rewrites a
#: value, it does not invent policy switches.
SECTOR_SCALARS = ("power_plant_cc_from_year",)


def _set_sector_scalar(
    text: str, block: tuple[int, int], key: str, value: str
) -> tuple[str, str | None, str | None]:
    """Set `key: value` inside a YAML block. Returns (text, change, error).

    Unlike `_patch_yaml_scalar` this also fills a key whose value is **empty**
    (`key:`, i.e. YAML null) — which is how an off-by-default option ships, so
    it is the case the enable path actually has to handle. Any trailing comment
    is preserved, and the rewritten line always keeps the space after the colon
    (`key:2040` would be a plain scalar, not a mapping).
    """
    start, end = block
    body = text[start:end]
    pattern = rf"^(?P<indent>[ \t]*){re.escape(key)}:[ \t]*(?P<val>[^\s#]*)(?P<tail>[ \t]*(?:#.*)?)$"
    m = re.search(pattern, body, flags=re.MULTILINE)
    if not m:
        return text, None, f"missing key {key}"
    if m.group("val") == value:
        return text, None, None
    line = f"{m.group('indent')}{key}: {value}{m.group('tail')}"
    new_body = body[: m.start()] + line + body[m.end() :]
    old_val = m.group("val") or "(null)"
    return (
        text[:start] + new_body + text[end:],
        f"sector.{key}: {old_val} -> {value}",
        None,
    )


def patch_sector_scalars(
    df: pd.DataFrame, horizons: tuple[int, ...], dry_run: bool
) -> list[Patch]:
    """Write `config:sector.<key>` rows into the `sector:` block of each config."""
    targets = collect_targets(df, "config", horizons, nparts=1)
    patches = []
    for path in cost_config_files():
        patch = Patch(path=path)
        text = path.read_text()
        span = _block_span(text, "sector")
        for key in SECTOR_SCALARS:
            tgt = targets.get((f"sector.{key}",))
            if tgt is None:
                continue
            if span is None:
                patch.errors.append(f"{path.name}: no top-level `sector:` block")
                break
            if not tgt.constant:
                patch.errors.append(
                    f"config:sector.{key} varies by horizon; the YAML scalar "
                    "can only hold a single value"
                )
                continue
            value = fmt_value(next(iter(tgt.values.values())))
            text2, change, err = _set_sector_scalar(text, span, key, value)
            if err:
                patch.errors.append(f"{path.name}: {err} — add it to `sector:`")
                continue
            text = text2
            span = _block_span(text, "sector") or span
            if change:
                patch.changes.append(change)
            else:
                patch.notes.append(f"sector.{key} already in sync")
        if not dry_run and patch.ok and patch.changes:
            path.write_text(text)
        patches.append(patch)
    return patches


# --------------------------------------------------------------------------- #
# validation
# --------------------------------------------------------------------------- #
def untargeted_monetary_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Monetary rows that cannot reach a PyPSA input file.

    `pypsa_wal_target` is what makes a row an input to this tool; rows without
    one are reference documentation (TIMES-side sources, literature). They keep
    the currency year of their own source, so the EUR_REF tag is not required
    of them — see `check_currency`.
    """
    return df.loc[monetary_mask(df) & df["pypsa_wal_target"].isna()]


def check_currency(df: pd.DataFrame, meta: dict) -> list[str]:
    """Every monetary value this tool *writes* must be tagged EUR_REF.

    Scoped to rows carrying a `pypsa_wal_target`. The 20 untargeted rows added
    with the JRC/ETRI reference costs (central gas CHP, central solid biomass
    CHP, SMR, H2 (l) storage tank, `4459a96c`) record their source currency
    (EUR2010/2012/2013) and no PyPSA file reads them; failing on those blocked
    `--write` entirely, which is why the PV/onwind lifetime change of `788cc75a`
    never reached `data/walloon/custom_costs.csv`. `--check` still lists them,
    as a note rather than an error. See common_parameters.md S8 "Still open"
    (worklist B7).
    """
    eur_ref = int(meta["EUR_REF"])
    prefix = f"EUR{eur_ref}"
    fails: list[str] = []
    # `none:` targets are documentation (pending placeholders). They are not
    # written into any PyPSA file, so a source-currency unit must not block
    # `--write` of the rows that do flow.
    targeted = df.loc[
        monetary_mask(df)
        & df["pypsa_wal_target"].notna()
        & ~df["pypsa_wal_target"].astype(str).str.startswith("none:")
    ]
    for r in targeted.itertuples():
        if not str(r.units).startswith(prefix):
            fails.append(
                f"units: {r.technology_name_pypsa}/{r.parameter}/{r.year} -> {r.units}"
            )
        if pd.isna(r.year_currency) or int(r.year_currency) != eur_ref:
            fails.append(
                f"year_currency: {r.technology_name_pypsa}/{r.parameter}/{r.year}"
                f" -> {r.year_currency}"
            )
    archive = ROOT / meta["technology_data"]["archive_dir"]
    tag = meta["technology_data"]["tag"]
    if not archive.is_dir():
        fails.append(f"technology-data archive missing: {archive}")
    elif archive.name != tag:
        fails.append(f"archive folder {archive.name} != meta tag {tag}")
    return fails


def check_schema(df: pd.DataFrame) -> list[str]:
    fails = [
        f"missing column {col}"
        for col in ("pypsa_wal_target", "year_rule", "status")
        if col not in df.columns
    ]
    if fails:
        return fails
    for r in df[df["status"].notna() & ~df["status"].isin(ALLOWED_STATUS)].itertuples():
        fails.append(f"bad status {r.status!r} at row {r.Index}")
    for r in df[
        df["year_rule"].notna() & ~df["year_rule"].isin(ALLOWED_YEAR_RULE)
    ].itertuples():
        fails.append(f"bad year_rule {r.year_rule!r} at row {r.Index}")

    act = active_rows(df).dropna(subset=["pypsa_wal_target"])
    dup = act.groupby(["pypsa_wal_target", "year"], dropna=False).size()
    for (tgt, year), n in dup.items():
        if n > 1 and not str(tgt).startswith("none:"):
            fails.append(f"duplicate active target {tgt} @ {year} (n={n})")
    return fails


def check_smr(df: pd.DataFrame) -> list[str]:
    """§3.3: cost-file key `SMR` is steam methane reforming, not a nuclear SMR."""
    fails = []
    if COSTS_FILE.exists() and (_read_str(COSTS_FILE)["technology"] == "SMR").any():
        fails.append(f"{COSTS_FILE.name} contains technology=SMR (see §3.3)")
    bad = active_rows(df)["pypsa_wal_target"].astype(str) == "cost:SMR:investment"
    if bad.any():
        fails.append("master CSV has an active cost:SMR:* target (see §3.3)")
    return fails


def check_archive_drift(df: pd.DataFrame, meta: dict) -> list[str]:
    """PyPSA-origin targets with no override row must still match technology-data.

    Such a row is not written anywhere: pypsa-wal gets the value straight from
    the pinned technology-data archive. If the archive moves away from the
    negotiated figure, TIMES and PyPSA silently disagree.
    """
    horizons = planning_horizons()
    targets = collect_targets(df, "cost", horizons, nparts=2)
    overrides = _read_str(COSTS_FILE)
    have = set(zip(overrides["technology"], overrides["parameter"]))
    archive = ROOT / meta["technology_data"]["archive_dir"]
    warnings: list[str] = []
    for year in horizons:
        path = archive / f"costs_{year}.csv"
        if not path.exists():
            continue
        base = pd.read_csv(path).set_index(["technology", "parameter"])["value"]
        base = base[~base.index.duplicated()]
        for key, tgt in sorted(targets.items()):
            # Only compare years the table actually anchors: a held-forward value
            # is not a claim about that horizon.
            if key in have or tgt.origin != "PyPSA" or key not in base.index:
                continue
            if year not in tgt.anchors:
                continue
            want, got = tgt.values[year], float(base.loc[key])
            if abs(want - got) > max(1e-6, 1e-4 * abs(want)):
                warnings.append(
                    f"{tgt.label} @ {year}: master CSV {want:g} vs "
                    f"technology-data {meta['technology_data']['tag']} {got:g}"
                )
    return warnings


# --------------------------------------------------------------------------- #
# modes
# --------------------------------------------------------------------------- #
def report_patch(patch: Patch, verbose: bool) -> None:
    rel = patch.path.relative_to(ROOT)
    if patch.errors:
        state = "FAIL"
    elif patch.soft_errors:
        state = "WARN"
    elif patch.changes:
        state = "update"
    else:
        state = "in sync"
    print(f"  {rel}  [{state}]  rows={patch.rows} managed={patch.managed}")
    for c in patch.changes:
        print(f"      ~ {c}")
    for e in patch.errors:
        print(f"      ✗ {e}")
    for e in patch.soft_errors:
        print(f"      ! {e}")
    if verbose:
        for n in patch.notes:
            print(f"      · {n}")
    else:
        for n in patch.notes:
            if n.startswith(("sector counts:", "converted:")):
                print(f"      · {n}")


def cmd_check(df: pd.DataFrame, meta: dict, verbose: bool = False) -> int:
    fails = check_currency(df, meta) + check_schema(df) + check_smr(df)
    if fails:
        print("master CSV:")
        for f in fails:
            print(f"  ✗ {f}")

    untargeted = untargeted_monetary_rows(df)
    off_tag = untargeted.loc[
        ~untargeted["units"].astype(str).str.startswith(f"EUR{int(meta['EUR_REF'])}")
    ]
    if len(off_tag):
        print(
            f"note: {len(off_tag)} monetary row(s) keep a non-EUR{meta['EUR_REF']} "
            "source currency and have no pypsa_wal_target (reference only, "
            "nothing reads them):"
        )
        for tech, grp in off_tag.groupby("technology_name_pypsa"):
            years = sorted({str(y) for y in grp["year_currency"].dropna()})
            print(f"  · {tech} ({len(grp)} rows, EUR{'/'.join(years)})")

    horizons = planning_horizons()
    patches = [
        patch_costs(df, horizons, dry_run=True),
        patch_potentials(df, horizons, dry_run=True),
        *patch_ntc(df, horizons, dry_run=True),
        patch_agg_p_nom(df, horizons, dry_run=True),
        patch_walloon_config(
            build_budget_national(df, horizons), True, budget_config()
        ),
        *patch_costs_scalars(df, horizons, dry_run=True),
        *patch_sector_scalars(df, horizons, dry_run=True),
        *patch_discount_rates(df, meta, horizons, dry_run=True),
    ]
    print(f"input files (planning horizons {list(horizons)}):")
    for p in patches:
        report_patch(p, verbose)
        fails.extend(p.errors)
        fails.extend(p.soft_errors)
        fails.extend(f"{p.path.name} out of sync: {c}" for c in p.changes)

    drift = check_archive_drift(df, meta)
    if drift:
        print("technology-data drift (PyPSA-origin rows with no override):")
        for d in drift:
            print(f"      ! {d}")

    if fails:
        print(f"\nCHECK FAILED ({len(fails)} problem(s)) — run --write to re-sync")
        return 1
    print("\nCHECK PASSED")
    return 0


def cmd_write(df: pd.DataFrame, meta: dict, dry_run: bool, verbose: bool) -> int:
    fails = check_currency(df, meta) + check_schema(df)
    if fails:
        print("Refusing to write, master CSV is invalid:")
        for f in fails:
            print(f"  ✗ {f}")
        return 1

    horizons = planning_horizons()
    print(f"{'DRY RUN — ' if dry_run else ''}patching for horizons {list(horizons)}:")
    patches = [
        patch_costs(df, horizons, dry_run),
        patch_potentials(df, horizons, dry_run),
        *patch_ntc(df, horizons, dry_run),
        patch_agg_p_nom(df, horizons, dry_run),
        patch_walloon_config(
            build_budget_national(df, horizons), dry_run, budget_config()
        ),
        *patch_costs_scalars(df, horizons, dry_run),
        *patch_sector_scalars(df, horizons, dry_run),
        *patch_discount_rates(df, meta, horizons, dry_run),
    ]
    for p in patches:
        report_patch(p, verbose)

    broken = [p for p in patches if not p.ok]
    soft = [p for p in patches if p.soft_errors]
    if broken:
        print(
            f"\nFAILED: {sum(len(p.errors) for p in broken)} problem(s) in "
            f"{len(broken)} file(s). Nothing was written for those files."
        )
        return 1

    n = sum(len(p.changes) for p in patches)
    print(f"\n{'Would patch' if dry_run else 'Patched'} {n} value(s).")
    if soft:
        n_soft = sum(len(p.soft_errors) for p in soft)
        print(
            f"WARNING: {n_soft} soft error(s) — discount_rates written with "
            "fallback where needed; fix mapping and re-run."
        )
        return 1
    if not dry_run:
        print(f"Review with: git diff data/walloon {budget_config().relative_to(ROOT)}")
    return 0


def cmd_report(df: pd.DataFrame, meta: dict, verbose: bool) -> int:
    horizons = planning_horizons()
    print(
        f"EUR_REF={meta['EUR_REF']}  "
        f"technology-data={meta['technology_data']['tag']}  "
        f"horizons={list(horizons)}  rows={len(df)}"
    )
    print("\nstatus:")
    print(df["status"].value_counts(dropna=False).to_string())
    print("\ndata_origin_choice:")
    print(df["data_origin_choice"].value_counts(dropna=False).to_string())
    mon = df.loc[monetary_mask(df)]
    print(f"\nmonetary rows: {len(mon)} (all EUR{meta['EUR_REF']})")
    print("\nactive target families:")
    act = active_rows(df)
    print(
        act["pypsa_wal_target"].astype(str).str.split(":").str[0]
        .value_counts()
        .to_string()
    )
    for prefix, nparts in (
        ("cost", 2),
        ("potential", 3),
        ("ntc", 1),
        ("agg", 3),
        ("hurdle", 1),
    ):
        targets = collect_targets(df, prefix, horizons, nparts=nparts)
        by_origin: dict[str, int] = {}
        for t in targets.values():
            by_origin[t.origin] = by_origin.get(t.origin, 0) + 1
        print(f"\n{prefix}: {len(targets)} distinct targets  {by_origin}")

    # Hurdle mapping sector counts (technology universe).
    if HURDLE_MAPPING_FILE.exists():
        mapping = pd.read_csv(HURDLE_MAPPING_FILE, dtype=str, keep_default_na=False)
        print("\nhurdle mapping sector counts:")
        print(mapping["hurdle_sector"].value_counts().to_string())
        universe = cost_table_technologies(meta)
        print(
            f"\ncost-table universe: {len(universe)} technologies  "
            f"mapping: {len(mapping)} row(s)"
        )

    return cmd_check(df, meta, verbose)


@contextmanager
def scenario_outputs_bound(scenario: str | None):
    """Point the three per-scenario output paths at `scenario`'s copies.

    The patch functions read module-level paths. Rebinding them for the length
    of one scenario keeps the patching logic untouched and makes it impossible
    for a scenario pass to write to the central files by accident.
    """
    global COSTS_FILE, POTENTIALS_FILE, AGG_FILE
    saved = (COSTS_FILE, POTENTIALS_FILE, AGG_FILE)
    COSTS_FILE, POTENTIALS_FILE, AGG_FILE = scenario_outputs(scenario)
    try:
        yield
    finally:
        COSTS_FILE, POTENTIALS_FILE, AGG_FILE = saved


def scenario_patches(
    df: pd.DataFrame, horizons, dry_run: bool, clear=None
) -> list[Patch]:
    """The three files a scenario owns. NTC / discount rates / config stay global."""
    return [
        patch_costs(df, horizons, dry_run),
        patch_potentials(df, horizons, dry_run),
        patch_agg_p_nom(df, horizons, dry_run, clear=clear),
    ]


def run_scenario(
    scenario: str,
    df: pd.DataFrame,
    meta: dict,
    *,
    write: bool,
    dry_run: bool,
    verbose: bool,
) -> int:
    """`--check` or `--write` for one scenario overlay."""
    merged, deltas, cleared = apply_scenario_overrides(df, scenario)
    horizons = planning_horizons()
    print(f"\n=== scenario {scenario} "
          f"({scenario_override_path(scenario).relative_to(ROOT)}) ===")
    if deltas:
        print(f"  overrides vs the central table ({len(deltas)}):")
        for d in deltas:
            print(f"      Δ {d}")
    else:
        print("  overrides vs the central table: none (identical to central)")

    fails = check_currency(merged, meta) + check_schema(merged)
    if fails:
        print("  master CSV + overrides invalid:")
        for f in fails:
            print(f"      ✗ {f}")
        return 1

    # A preview must not create files, so seeding is confined to a real write.
    seeding = write and not dry_run
    notes, missing = seed_scenario_outputs(scenario, write=seeding)
    for n in notes:
        print(f"      · {n}")
    if missing:
        print("  not generated yet:")
        for m in missing:
            print(f"      ✗ {m}")
        print(f"      → run: build_common_parameters.py --write --scenario {scenario}")
        return 1

    with scenario_outputs_bound(scenario):
        patches = scenario_patches(merged, horizons, dry_run=not seeding, clear=cleared)
        for p in patches:
            report_patch(p, verbose)

    for p in patches:
        fails.extend(p.errors)
        fails.extend(p.soft_errors)
        if not write:
            fails.extend(f"{p.path.name} out of sync: {c}" for c in p.changes)
    return 1 if fails else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="validate CSV + file sync")
    mode.add_argument("--report", action="store_true", help="summarise the master CSV")
    mode.add_argument("--write", action="store_true", help="patch the input files")
    parser.add_argument(
        "--dry-run", action="store_true", help="with --write: preview, change nothing"
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="also list unmanaged rows"
    )
    parser.add_argument(
        "--scenario",
        action="append",
        default=[],
        metavar="NAME",
        help=(
            "also process the scenario overlay config/scenarios/NAME.csv, "
            "writing data/walloon/{custom_costs,custom_potentials,"
            "agg_p_nom_minmax}_NAME.csv. Repeatable."
        ),
    )
    parser.add_argument(
        "--all-scenarios",
        action="store_true",
        help="process every overlay in config/scenarios/ (implies --scenario for each)",
    )
    parser.add_argument(
        "--config",
        type=Path,
        nargs="+",
        default=[WALLOON_CONFIG],
        metavar="FILE",
        help=(
            "config file(s) whose scenario.planning_horizons the artefacts must "
            "cover, merged in snakemake's --configfile order (later wins). "
            "Default: config/config.walloon.yaml. Use "
            "`--config config/config.walloon.yaml config/config.walloon_5y.yaml` "
            "for the 5-year grid; budget_national is then written to the overlay "
            "and the base config is left untouched."
        ),
    )
    args = parser.parse_args()

    global ACTIVE_CONFIGS
    missing = [p for p in args.config if not p.is_file()]
    if missing:
        parser.error("no such config file: " + ", ".join(str(p) for p in missing))
    # report_patch() prints paths relative to ROOT, so keep them absolute.
    ACTIVE_CONFIGS = tuple(p.resolve() for p in args.config)

    meta, df = load_meta(), load_master()

    scenarios = list(known_scenarios()) if args.all_scenarios else list(args.scenario)
    if scenarios and args.report:
        parser.error("--report summarises the master table; drop --scenario")

    # The central table first: a scenario is a delta on it, so a broken
    # baseline has to surface before any overlay is reported.
    if args.check:
        rc = cmd_check(df, meta, args.verbose)
    elif args.report:
        return cmd_report(df, meta, args.verbose)
    else:
        rc = cmd_write(df, meta, args.dry_run, args.verbose)

    for scenario in scenarios:
        rc |= run_scenario(
            scenario, df, meta,
            write=args.write, dry_run=args.dry_run, verbose=args.verbose,
        )
    if scenarios:
        print(
            f"\n{len(scenarios)} scenario overlay(s) processed: "
            + ", ".join(scenarios)
        )
    return rc


if __name__ == "__main__":
    sys.exit(main())
