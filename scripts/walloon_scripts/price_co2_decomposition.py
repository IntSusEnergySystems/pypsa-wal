#!/usr/bin/env python3
# SPDX-FileCopyrightText: Contributors to PyPSA-Wal
#
# SPDX-License-Identifier: MIT
"""CO₂ component of PyPSA's prices, from the relations the solved network satisfies.

TIMES carries CO₂ in two ways, an exogenous ETS price and caps, and PyPSA in caps only
(the EU cap, national caps, the BEWAL capture cap, the sequestration limit). To compare
the two models' electricity prices like with like, each price has to be split into its
CO₂ part and the rest (docs/electricity-energy-price.md, D7).

**Method.** At the optimum, every dispatch variable strictly inside its bounds satisfies
its stationarity condition, which ties the prices of the buses it touches:

* a link j: ``Σ_{k≥1} η_k λ_{bus_k} − λ_{bus0} = c_j + (CO₂ duals × j's coefficients)
  + (other duals)``;
* a generator: ``λ_bus = c_g``;
* a store whose energy is between its bounds: ``λ_t = (1 − standing loss) λ_{t+1}``;
* a storage unit, through its water value ν: ``λ_t = c + ν_t / η_dispatch`` when
  dispatching, ``λ_t = η_store ν_t`` when storing, ``ν_t = ν_{t+1}`` when its state of
  charge is between its bounds;
* an AC line carrying less than its rating: the two prices differ only by marginal
  losses (and by the BEWAL import-cap dual where the line crosses BEWAL's border).

The relations kept are those the solved prices satisfy within a tolerance. Every other
dual acting on a variable (heat-profile pins, biomass limits, …) shows up as a residual
and drops it. Written with the CO₂ terms alone on the right-hand side, and the
``co2 atmosphere`` and ``co2 sequestered`` prices as the only fixed values, the same
relations give the CO₂ component of every price they reach. Written with the full
right-hand side, they must give back the solved prices: that is the validation, hour
by hour.

The system is solved by a weighted union-find over the two-unknown relations, which
collapses the long chains through stores and lines, then least squares on what
remains. The decomposition is the local, fixed-dispatch one: CO₂ component =
Σ duals × the marginal emissions behind each price, not the price a world without CO₂
constraints would have.

Usage::

    python scripts/walloon_scripts/price_co2_decomposition.py results/_aws_review/20261019_walloon_scen_central

``--from-hourly`` redoes the annual values from the saved hourly table without the
decomposition; ``--vd`` adds the TIMES side.
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import lsqr

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.walloon_scripts.export_energy_prices import (  # noqa: E402
    BE,
    HORIZONS,
    NODE,
    final_withdrawal,
    import_cap_duals,
    profiles,
    weighted,
)

VARIANTS = ("full", "eu_cap", "national_caps", "capture_cap", "sequestration")
V = {v: i for i, v in enumerate(VARIANTS)}
NV = len(VARIANTS)
# Booked to national caps as in scripts/solve_network.py (national_co2_country).
NATIONAL_CO2_EXCLUDE = ("EU oil refining", "EU methanol import", "EU oil import")
NATIONAL_CO2_SOURCE_PATTERNS = ("process emissions", "HVC to air", "electrobiofuels",
                                "unsustainable bioliquids", "biomass-to-methanol", "biomass to liquid")
AVIATION_CARRIER = "kerosene for aviation"
CO2_TRANSPORT_CARRIERS = ("CO2 pipeline", "CO2 pipeline new", "co2 disposal route")

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------- helpers
def _tv(n: pypsa.Network, comp: str, attr: str, idx: pd.Index) -> np.ndarray:
    """Time-varying attribute (snapshots × idx), static value where not time-varying."""
    static = getattr(n, comp)[attr].reindex(idx).astype(float).to_numpy()
    out = np.repeat(static[None, :], len(n.snapshots), axis=0)
    dyn = getattr(n, f"{comp}_t").get(attr)
    if dyn is not None and len(dyn.columns):
        cols = dyn.columns.intersection(idx)
        if len(cols):
            pos = idx.get_indexer(cols)
            out[:, pos] = dyn[cols].to_numpy()
    return out


def _co2_coefficients(n: pypsa.Network) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Per link: country of its national CO₂ booking, CO₂ to atmosphere, capture at BEWAL."""
    L = n.links
    country = L.bus1.map(n.buses.location)
    if "bus3" in L:
        dac = L.carrier == "DAC"
        country[dac] = L.loc[dac, "bus3"].map(n.buses.location)
    for pat in NATIONAL_CO2_SOURCE_PATTERNS:
        src = L.carrier.astype(str).str.contains(pat)
        country[src] = L.loc[src, "bus0"].map(n.buses.location)
    co2_bus = set(n.buses.index[n.buses.carrier == "co2"])
    ports = [c[3:] for c in L.columns if c.startswith("bus") and c[3:].isdigit()]
    eps = pd.Series(0.0, index=L.index)
    for k in ports:
        eff = pd.Series(1.0, index=L.index) if k == "0" else L["efficiency" if k == "1" else f"efficiency{k}"].astype(float)
        eps += np.where(L[f"bus{k}"].isin(co2_bus), eff, 0.0)
    excluded = L.index.isin(NATIONAL_CO2_EXCLUDE) | L.carrier.astype(str).str.contains(AVIATION_CARRIER)
    eps[excluded | (country == "EU")] = 0.0
    capture = pd.Series(0.0, index=L.index)
    stored = f"{NODE} co2 stored"
    for k in ports:
        if k == "0":
            continue
        eff = L["efficiency" if k == "1" else f"efficiency{k}"].astype(float)
        sel = (L[f"bus{k}"] == stored) & (eff > 0) & ~L.carrier.isin(CO2_TRANSPORT_CARRIERS)
        capture[sel] += eff[sel]
    return country, eps, capture


# --------------------------------------------------------------------------- union-find
class _Affine:
    """Weighted union-find: x_u = scale[u] · x_parent[u] + off[:, u], per variant."""

    def __init__(self, n_nodes: int):
        self.parent = list(range(n_nodes))
        self.size = [1] * n_nodes
        self.scale = [1.0] * n_nodes
        self.off = [[0.0] * n_nodes for _ in range(NV)]
        self.anchors: list[tuple[int, float, list[float]]] = []   # (node, coef, rhs): coef·x_node = rhs
        self.cycle_residual = 0.0

    def find(self, u: int):
        parent, scale, off = self.parent, self.scale, self.off
        path = []
        while parent[u] != u:
            path.append(u)
            u = parent[u]
        root = u
        a_acc, o_acc = 1.0, [0.0] * NV
        for node in reversed(path):
            a = scale[node] * a_acc
            o = [scale[node] * o_acc[v] + off[v][node] for v in range(NV)]
            parent[node], scale[node] = root, a
            for v in range(NV):
                off[v][node] = o[v]
            a_acc, o_acc = a, o
        return root

    def coef(self, u: int, root: int):
        if u == root:
            return 1.0, [0.0] * NV
        return self.scale[u], [self.off[v][u] for v in range(NV)]

    def relate(self, u: int, a1: float, w: int, a2: float, rhs: list[float]) -> None:
        """a1·x_u + a2·x_w = rhs."""
        ru, rw = self.find(u), self.find(w)
        Au, Ou = self.coef(u, ru)
        Aw, Ow = self.coef(w, rw)
        if ru == rw:
            c = a1 * Au + a2 * Aw
            r = [rhs[v] - a1 * Ou[v] - a2 * Ow[v] for v in range(NV)]
            if abs(c) > 1e-9 * (abs(a1 * Au) + abs(a2 * Aw)):
                self.anchors.append((ru, c, r))
            else:
                self.cycle_residual = max(self.cycle_residual, abs(r[0]))
            return
        if self.size[ru] > self.size[rw]:  # hang the smaller tree under the larger
            ru, rw, Au, Aw, Ou, Ow, a1, a2 = rw, ru, Aw, Au, Ow, Ou, a2, a1
        # a1 (Au x_ru + Ou) + a2 (Aw x_rw + Ow) = rhs  ->  x_ru = s x_rw + o
        d = a1 * Au
        self.parent[ru] = rw
        self.scale[ru] = -a2 * Aw / d
        for v in range(NV):
            self.off[v][ru] = (rhs[v] - a1 * Ou[v] - a2 * Ow[v]) / d
        self.size[rw] += self.size[ru]


# --------------------------------------------------------------------------- relations
def decompose(n: pypsa.Network, tol_abs: float = 0.5, tol_rel: float = 2e-3, margin: float = 1e-3,
              line_loss_band: float = 0.03, use_storage_units: bool = True,
              report_buses: list[str] | None = None) -> dict:
    """Bus-price components (snapshots × buses) for each variant, plus validation.

    The relations span the whole network; values are rebuilt only for
    ``report_buses`` (default: every bus), which is most of the run time saved.
    """
    T = n.snapshots
    nT = len(T)
    buses = n.buses.index
    nb = len(buses)
    bpos = pd.Series(np.arange(nb), index=buses)
    lam = n.buses_t.marginal_price.reindex(columns=buses).fillna(0.0).to_numpy()
    gc = n.global_constraints.mu if len(n.global_constraints) else pd.Series(dtype=float)

    known = np.zeros(nb, bool)
    known_val = {}
    for b in buses[n.buses.carrier == "co2"]:
        known[bpos[b]] = True
        val = np.zeros((nT, NV))
        val[:, V["full"]] = val[:, V["eu_cap"]] = lam[:, bpos[b]]
        known_val[bpos[b]] = val
    for b in buses[n.buses.carrier == "co2 sequestered"]:
        known[bpos[b]] = True
        val = np.zeros((nT, NV))
        val[:, V["full"]] = val[:, V["sequestration"]] = lam[:, bpos[b]]
        known_val[bpos[b]] = val

    su = n.storage_units.index
    n_nodes = nT * nb + len(su) * nT
    uf = _Affine(n_nodes)
    multi: list[tuple[list[tuple[int, float]], list[float]]] = []
    stats = {}

    def node(t: int, b: int) -> int:
        return t * nb + b

    def emit(t: int, terms: list[tuple[int, float]], rhs: list[float]) -> None:
        """Σ coef·x_bus = rhs at snapshot t; known buses move to the right-hand side."""
        acc: dict[int, float] = {}
        rhs = list(rhs)
        for b, c in terms:
            if known[b]:
                kv = known_val[b][t]
                for v in range(NV):
                    rhs[v] -= c * kv[v]
            else:
                acc[node(t, b)] = acc.get(node(t, b), 0.0) + c
        items = [(u, c) for u, c in acc.items() if abs(c) > 1e-12]
        if len(items) == 1:
            uf.anchors.append((items[0][0], items[0][1], rhs))
        elif len(items) == 2:
            (u, a1), (w, a2) = items
            uf.relate(u, a1, w, a2, rhs)
        elif items:
            multi.append((items, rhs))

    # ---- links
    L = n.links[n.links.p_nom_opt > 1e-3]
    country, eps, capture = _co2_coefficients(n)
    mu_nat = {ct: -float(gc.get(f"co2_limit_per_country{ct}", 0.0)) for ct in country.dropna().unique()}
    mu_cap = -float(gc.get(f"co2_capture_limit_{NODE}", 0.0))
    mu_imp = import_cap_duals(n).get(NODE, 0.0)
    ports = [c[3:] for c in L.columns if c.startswith("bus") and c[3:].isdigit()]
    idx = L.index
    p0 = n.links_t.p0[idx].to_numpy()
    pn = L.p_nom_opt.to_numpy()
    lo = _tv(n, "links", "p_min_pu", idx) * pn + margin * pn + 1e-6
    hi = _tv(n, "links", "p_max_pu", idx) * pn - margin * pn - 1e-6
    interior = (p0 > lo) & (p0 < hi)
    eff = {k: (np.ones((nT, len(idx))) if k == "0" else _tv(n, "links", "efficiency" if k == "1" else f"efficiency{k}", idx))
           for k in ports}
    busk = {k: L[f"bus{k}"].map(bpos).to_numpy() for k in ports}     # NaN where empty
    c = L.marginal_cost.to_numpy()
    nat = np.array([mu_nat.get(country.get(j), 0.0) * eps[j] for j in idx])
    cap = mu_cap * capture.reindex(idx).to_numpy()
    loc0, loc1 = L.bus0.map(n.buses.location), L.bus1.map(n.buses.location)
    cross = (L.carrier == "DC") & (loc0 != loc1)
    imp_in = (cross & (L.bus1 == NODE)).to_numpy()
    imp_out = (cross & (L.bus0 == NODE)).to_numpy()
    lhs = np.zeros((nT, len(idx)))
    scale = np.zeros((nT, len(idx)))
    for k in ports:
        bk = busk[k]
        ok = ~np.isnan(bk)
        lamk = np.zeros((nT, len(idx)))
        lamk[:, ok] = lam[:, bk[ok].astype(int)]
        term = (-1.0 if k == "0" else 1.0) * eff[k] * lamk
        lhs += term
        scale += np.abs(term)
    imp = mu_imp * (eff["1"] * imp_in[None, :] - imp_out[None, :])
    resid = lhs - c[None, :] - nat[None, :] - cap[None, :] - imp
    accept = interior & (np.abs(resid) < tol_abs + tol_rel * scale)
    stats["link relations"] = int(accept.sum())
    for jj in range(len(idx)):
        ts = np.nonzero(accept[:, jj])[0]
        if not len(ts):
            continue
        for t in ts:
            terms = []
            for k in ports:
                bk = busk[k][jj]
                if not np.isnan(bk):
                    terms.append((int(bk), (-1.0 if k == "0" else eff[k][t, jj])))
            rhs = [0.0] * NV
            rhs[V["full"]] = c[jj] + nat[jj] + cap[jj] + imp[t, jj]
            rhs[V["national_caps"]] = nat[jj]
            rhs[V["capture_cap"]] = cap[jj]
            emit(t, terms, rhs)

    # ---- generators: λ_bus = c_g when dispatched strictly inside its bounds
    G = n.generators[n.generators.p_nom_opt > 1e-3]
    gidx = G.index
    gp = n.generators_t.p[gidx].to_numpy()
    gpn = G.p_nom_opt.to_numpy()
    glo = _tv(n, "generators", "p_min_pu", gidx) * gpn + margin * gpn + 1e-6
    ghi = _tv(n, "generators", "p_max_pu", gidx) * gpn - margin * gpn - 1e-6
    gb = G.bus.map(bpos).to_numpy()
    gc_ = G.marginal_cost.to_numpy()
    gacc = (gp > glo) & (gp < ghi) & (np.abs(lam[:, gb] - gc_[None, :]) < tol_abs + tol_rel * np.abs(lam[:, gb]))
    stats["generator relations"] = int(gacc.sum())
    for jj in range(len(gidx)):
        for t in np.nonzero(gacc[:, jj])[0]:
            rhs = [0.0] * NV
            rhs[V["full"]] = gc_[jj]
            emit(t, [(int(gb[jj]), 1.0)], rhs)

    # ---- stores: λ_t = f λ_{t+1} while the energy is between its bounds
    S = n.stores[n.stores.e_nom_opt > 1e-3]
    sidx = S.index
    e = n.stores_t.e[sidx].to_numpy()
    en = S.e_nom_opt.to_numpy()
    elo = _tv(n, "stores", "e_min_pu", sidx) * en + margin * en + 1e-6
    ehi = _tv(n, "stores", "e_max_pu", sidx) * en - margin * en - 1e-6
    sb = S.bus.map(bpos).to_numpy()
    f = (1.0 - S.standing_loss.to_numpy())
    cyc = S.e_cyclic.to_numpy()
    nrel = 0
    for jj in range(len(sidx)):
        b = int(sb[jj])
        if known[b]:
            continue
        inside = (e[:, jj] > elo[:, jj]) & (e[:, jj] < ehi[:, jj])
        for t in np.nonzero(inside)[0]:
            t1 = t + 1
            if t1 == nT:
                if not cyc[jj]:
                    continue
                t1 = 0
            r = lam[t, b] - f[jj] * lam[t1, b]
            if abs(r) < tol_abs + tol_rel * abs(lam[t, b]):
                rhs = [0.0] * NV
                rhs[V["full"]] = r
                uf.relate(node(t, b), 1.0, node(t1, b), -f[jj], rhs)
                nrel += 1
    stats["store relations"] = nrel

    # ---- storage units, through their water value ν (extra unknowns)
    nrel = 0
    for s_i, s in enumerate(su if use_storage_units else []):
        r = n.storage_units.loc[s]
        b = int(bpos[r.bus])
        base = nT * nb + s_i * nT
        soc = n.storage_units_t.state_of_charge[s].to_numpy()
        pd_ = n.storage_units_t.p_dispatch[s].to_numpy()
        ps_ = n.storage_units_t.p_store[s].to_numpy()
        pnom = float(r.p_nom_opt)
        if pnom < 1e-3:
            continue
        socmax = pnom * float(r.max_hours)
        pmax = _tv(n, "storage_units", "p_max_pu", pd.Index([s]))[:, 0] * pnom
        pmin = -_tv(n, "storage_units", "p_min_pu", pd.Index([s]))[:, 0] * pnom
        ed, es, fl = float(r.efficiency_dispatch), float(r.efficiency_store), 1.0 - float(r.standing_loss)
        cd = float(r.marginal_cost)
        for t in range(nT):
            if margin * socmax < soc[t] < socmax * (1 - margin):
                t1 = t + 1 if t + 1 < nT else (0 if r.cyclic_state_of_charge else None)
                if t1 is not None:
                    uf.relate(base + t, 1.0, base + t1, -fl, [0.0] * NV)
                    nrel += 1
            if margin * pnom < pd_[t] < pmax[t] - margin * pnom and ed > 0:
                rhs = [0.0] * NV
                rhs[V["full"]] = cd
                uf.relate(node(t, b), 1.0, base + t, -1.0 / ed, rhs)  # λ = c + ν/η_d
                nrel += 1
            if margin * pnom < ps_[t] < pmin[t] - margin * pnom and es > 0:
                uf.relate(node(t, b), 1.0, base + t, -es, [0.0] * NV)  # λ = η_s ν
                nrel += 1
    stats["storage-unit relations"] = nrel

    # ---- AC lines below their rating: prices differ by marginal losses (and the import-cap dual)
    wedge = np.zeros(nb)
    wedge[bpos[NODE]] = mu_imp
    nrel = 0
    if len(n.lines):
        lp0 = n.lines_t.p0[n.lines.index].to_numpy()
        lim = (n.lines.s_nom_opt * n.lines.s_max_pu).to_numpy()
        for li, (b0n, b1n) in enumerate(zip(n.lines.bus0, n.lines.bus1)):
            b0, b1 = int(bpos[b0n]), int(bpos[b1n])
            for t in np.nonzero(np.abs(lp0[:, li]) < lim[li] * (1 - margin))[0]:
                l0, l1 = lam[t, b0] - wedge[b0], lam[t, b1] - wedge[b1]
                if abs(l0) > 1.0 and abs(l1) > 1.0:
                    ratio = l1 / l0
                    if abs(ratio - 1.0) > line_loss_band:
                        continue
                elif abs(l1 - l0) < tol_abs:
                    ratio = 1.0
                else:
                    continue
                rhs = [0.0] * NV
                rhs[V["full"]] = wedge[b1] - ratio * wedge[b0]
                uf.relate(node(t, b1), 1.0, node(t, b0), -ratio, rhs)
                nrel += 1
    stats["line relations"] = nrel
    stats["multi-unknown relations"] = len(multi)
    stats["max cycle inconsistency (full)"] = uf.cycle_residual

    # ---- reduce to the roots, solve what remains by least squares
    rows, cols, vals, rhs_rows = [], [], [], []
    root_id: dict[int, int] = {}

    def col(r: int) -> int:
        if r not in root_id:
            root_id[r] = len(root_id)
        return root_id[r]

    for u, cu, rhs in uf.anchors:
        r = uf.find(u)
        A, O = uf.coef(u, r)
        i = len(rhs_rows)
        rows.append(i)
        cols.append(col(r))
        vals.append(cu * A)
        rhs_rows.append([rhs[v] - cu * O[v] for v in range(NV)])
    for items, rhs in multi:
        i = len(rhs_rows)
        acc = list(rhs)
        for u, cu in items:
            r = uf.find(u)
            A, O = uf.coef(u, r)
            rows.append(i)
            cols.append(col(r))
            vals.append(cu * A)
            for v in range(NV):
                acc[v] -= cu * O[v]
        rhs_rows.append(acc)
    nr, ncol = len(rhs_rows), len(root_id)
    stats["reduced system"] = f"{nr} rows × {ncol} roots"
    root_val = np.full((ncol, NV), np.nan)
    if nr:
        M = coo_matrix((vals, (rows, cols)), shape=(nr, ncol)).tocsr()
        B = np.array(rhs_rows)
        for v in range(NV):
            root_val[:, v] = lsqr(M, B[:, v], atol=1e-12, btol=1e-12, iter_lim=50000)[0]
        # A root the equations do not pin down takes whatever value least squares
        # starts from: solve again from a random start, and drop the roots that move.
        rng = np.random.default_rng(0)
        x0 = rng.normal(scale=100.0, size=ncol)
        alt = lsqr(M, B[:, V["full"]], atol=1e-12, btol=1e-12, iter_lim=50000, x0=x0)[0]
        free = np.abs(alt - root_val[:, V["full"]]) > 1e-3
        root_val[free, :] = np.nan
        stats["roots left undetermined by the reduced system"] = int(free.sum())

    # ---- back to the reported bus-snapshots
    report = range(nb) if report_buses is None else [int(bpos[b]) for b in report_buses]
    out = np.full((NV, nT, nb), np.nan)
    for b in range(nb):
        if known[b]:
            out[:, :, b] = known_val[b].T
    for t in range(nT):
        for b in report:
            if known[b]:
                continue
            u = node(t, b)
            r = uf.find(u)
            j = root_id.get(r)
            if j is None:
                continue
            A, O = uf.coef(u, r)
            for v in range(NV):
                out[v, t, b] = A * root_val[j, v] + O[v]
    res = {v: pd.DataFrame(out[V[v]], index=T, columns=buses) for v in VARIANTS}
    res["price"] = pd.DataFrame(lam, index=T, columns=buses)
    res["stats"] = stats
    return res


# --------------------------------------------------------------------------- report
CAPS = VARIANTS[1:]
EMISSION_CAPS = ("eu_cap", "national_caps")   # what TIMES's ETS price stands for
PROFILES = ("flat", "households_services", "bills", "heat_pumps", "resistive_heating", "ev", "final")


def zonal_hourly(n: pypsa.Network, dec: dict, tol: float = 1.0) -> pd.DataFrame:
    """Belgian zonal price and its CO₂ components per hour; ``validated`` where the three prices are rebuilt."""
    W = {b: final_withdrawal(n, b) for b in BE}
    tot = sum(W.values()).replace(0, np.nan)
    price, full = dec["price"], dec["full"]
    ok = pd.DataFrame({b: (full[b] - price[b]).abs() < tol for b in BE})
    hourly = pd.DataFrame(index=n.snapshots)
    wedge = import_cap_duals(n)
    hourly["zonal_price"] = sum((price[b] - wedge[b]) * W[b] for b in BE) / tot
    for v in CAPS:
        hourly[v] = sum(dec[v][b] * W[b] for b in BE) / tot
    hourly["co2_total"] = hourly[list(CAPS)].sum(axis=1, min_count=len(CAPS))
    hourly["validated"] = ok.all(axis=1) & hourly["co2_total"].notna()
    hourly["non_co2"] = hourly["zonal_price"] - hourly["co2_total"]
    return hourly


def impute(hourly: pd.DataFrame, bins: int = 10, min_valid: int = 20) -> pd.DataFrame:
    """CO₂ components of every hour: the decomposition's where validated, else the mean of
    the validated hours in the same price decile.

    The validated hours are no random sample (2040: mostly cheap hours, 2050: dear ones),
    so their mean misstates the year. A decile with fewer than ``min_valid`` validated
    hours takes the value interpolated, on the deciles' mean price, between those that
    have enough.
    """
    p, m = hourly["zonal_price"], hourly["validated"]
    q = pd.qcut(p.rank(method="first"), bins, labels=False)
    est = hourly[list(CAPS)].where(m)
    mean_p = p.groupby(q).mean()
    good = m.groupby(q).sum().reindex(mean_p.index, fill_value=0) >= min_valid
    if not good.any():
        return est
    vmean = hourly.loc[m, list(CAPS)].groupby(q[m]).mean().reindex(mean_p.index)
    for v in CAPS:
        fill = pd.Series(np.interp(mean_p, mean_p[good], vmean.loc[good, v]), index=mean_p.index)
        est[v] = est[v].fillna(q.map(fill))
    return est


def annual_rows(hourly: pd.DataFrame, est: pd.DataFrame, prof: dict, w: pd.Series, mu_eu: float,
                y: int) -> list[dict]:
    """Profile-weighted values: whole year (validated hours + decile estimates) and validated hours only."""
    m = hourly["validated"]
    rows = []
    for pk in PROFILES:
        pr = prof[pk]
        r = dict(year=y, profile=pk, validated_energy_share=float((pr * w)[m].sum() / (pr * w).sum()),
                 zonal_price=weighted(hourly["zonal_price"], pr, w),
                 zonal_price_validated=weighted(hourly["zonal_price"].where(m), pr.where(m, 0.0), w))
        for v in CAPS:
            r[v] = weighted(est[v], pr, w)
            # validated hours only (the weights of the other hours are set to 0)
            r[f"{v}_validated"] = weighted(hourly[v].where(m), pr.where(m, 0.0), w)
        r["co2_total"] = sum(r[v] for v in CAPS)
        r["co2_share"] = r["co2_total"] / r["zonal_price"]
        # the plain extrapolation, for comparison: the validated hours' share × the year's price
        r["co2_total_share_extrapolated"] = (sum(r[f"{v}_validated"] for v in CAPS)
                                             / r["zonal_price_validated"] * r["zonal_price"])
        r["price_ex_emission_caps"] = r["zonal_price"] - sum(r[v] for v in EMISSION_CAPS)
        r["eu_cap_value"] = mu_eu
        r["marginal_t_per_mwh"] = r["eu_cap"] / mu_eu          # emissions behind the price, t/MWh
        rows.append(r)
    return rows


def _mu_eu(n: pypsa.Network) -> float:
    return -float(n.global_constraints.mu.get("CO2Limit", np.nan))


def horizon_summary(n: pypsa.Network, y: int, dec: dict, tol: float = 1.0) -> tuple[list[dict], pd.DataFrame]:
    """Profile-weighted annual values and the hourly zonal table."""
    hourly = zonal_hourly(n, dec, tol)
    rows = annual_rows(hourly, impute(hourly), profiles(n), n.snapshot_weightings.generators, _mu_eu(n), y)
    hourly.insert(0, "year", y)
    return rows, hourly


def summary_from_hourly(run: Path, horizons) -> list[dict]:
    """Annual values from a saved hourly table; the networks are read for the profiles only."""
    saved = pd.read_csv(run / "csvs" / "price_co2_components_hourly.csv", index_col=0, parse_dates=True)
    rows = []
    for y in horizons:
        n = pypsa.Network(run / "networks" / f"base_s_adm___{y}.nc")
        hourly = saved[saved.year == y].drop(columns="year")
        if not hourly.index.equals(pd.DatetimeIndex(n.snapshots)):
            raise ValueError(f"{y}: the saved hourly table does not match the network's snapshots")
        hourly.index = n.snapshots
        rows += annual_rows(hourly, impute(hourly), profiles(n), n.snapshot_weightings.generators, _mu_eu(n), y)
    return rows


FUEL_TECHS = ("RSDELC00", "COMELC00", "INDELC00", "AGRELC00", "TRAELC00")
VD_MARGINALS = ("ELCHIG", "ELCHIGG", "ELCMED", "ELCLOW", "ELCGAS", "ETSCO2N", "ELCCO2c", "CO2STOCK")


def read_vd(vd: Path, periods, weight_key) -> dict:
    """One pass over a TIMES ``.vd`` for the electricity prices and what sets them.

    Keeps the marginals of the electricity and CO₂ commodities, the gas plants' flows and
    costs, the fuel techs' inflows per timeslice, and per timeslice the ``VAR_FIn`` of every
    row that ``weight_key(commodity, process)`` names (under that key; None skips the row).
    PJ and M€2021/PJ.
    """
    per = {str(p) for p in periods}
    d = dict(marg={}, gas=defaultdict(float), fout=defaultdict(float), act=defaultdict(float),
             cost=defaultdict(float), ft=defaultdict(float), w=defaultdict(float))
    with open(vd, encoding="latin-1") as f:
        for line in f:
            if not line.startswith('"'):
                continue
            a = line[1:line.index('"', 1)]
            if a not in ("EQ_CombalM", "VAR_FIn", "VAR_FOut", "VAR_Act", "Cost_Act"):
                continue
            r = next(csv.reader([line]))
            c, pr, pe, ts, v = r[1], r[2], r[3], r[6], float(r[8])
            if pe not in per:
                continue
            if a == "EQ_CombalM":
                if c in VD_MARGINALS:
                    d["marg"][(c, pe, ts)] = v
            elif a == "VAR_FIn":
                if c == "ELCGAS":
                    d["gas"][(pr, pe)] += v
                if pr in FUEL_TECHS:
                    d["ft"][(pr, c, pe, ts)] += v
                k = weight_key(c, pr)
                if k is not None:
                    d["w"][(k, pe, ts)] += v
            elif a == "VAR_FOut":
                if c in ("ELCHIG", "ETSCO2N", "ELCCO2c"):
                    d["fout"][(pr, c, pe)] += v
            elif a == "VAR_Act":
                d["act"][(pr, pe)] += v
            else:
                d["cost"][(pr, pe)] += v
    return d


def timeslice_co2(d: dict, pe: str, tol: float = 0.02) -> dict:
    """Per timeslice of period ``pe``: (ELCHIG price, ETS cost of the gas plant setting it, set by gas,
    storage cost of the CO₂ that plant captures).

    The gas-fired ELCHIG producers' unit cost (gas at the ELCGAS marginal, VAROM, ETS emissions
    at the ETSCO2N marginal, captured CO₂ at the ELCCO2c marginal, else CO2STOCK's) is matched
    with the ELCHIG price of each timeslice. Where one matches within ``tol``, the timeslice's
    CO₂ part is that plant's ETS cost, and its captured-CO₂ part what storing its captured CO₂
    costs (a CCS plant); elsewhere both are 0 (imports, nuclear, renewables, storage at the
    margin). M€2021/PJ.
    """
    marg = d["marg"]

    def m(c, ts="ANNUAL"):
        return marg.get((c, pe, ts), marg.get((c, pe, "ANNUAL"), 0.0))

    plants = {}
    for (pr, p_), gas in d["gas"].items():
        el = d["fout"].get((pr, "ELCHIG", pe), 0.0)
        if p_ != pe or el <= 0:
            continue
        act = d["act"].get((pr, pe))
        plants[pr] = dict(gas=gas / el, co2=d["fout"].get((pr, "ETSCO2N", pe), 0.0) / el,
                          capt=d["fout"].get((pr, "ELCCO2c", pe), 0.0) / el,
                          varom=d["cost"].get((pr, pe), 0.0) / act if act else 0.0)
    out = {}
    for (c, p_, ts), P in marg.items():
        if c != "ELCHIG" or p_ != pe:
            continue
        best, gap = None, np.inf
        capt_value = m("ELCCO2c", ts) or m("CO2STOCK")
        for x in plants.values():
            unit = x["gas"] * m("ELCGAS", ts) + x["varom"] - x["co2"] * m("ETSCO2N", ts) - x["capt"] * capt_value
            if abs(unit - P) <= tol * max(abs(P), 1.0) and abs(unit - P) < gap:
                best, gap = (-x["co2"] * m("ETSCO2N", ts), -x["capt"] * capt_value), abs(unit - P)
        out[ts] = (P, best[0] if best else 0.0, best is not None, best[1] if best else 0.0)
    return out


def times_ets_value(d: dict, pe: str) -> float:
    """TIMES's ETS price in period ``pe`` (the ETSCO2N marginal), M€2021/kt."""
    return -d["marg"].get(("ETSCO2N", pe, "ANNUAL"), 0.0)


def times_co2_component(vd: Path, fx: float, periods=HORIZONS, tol=0.02) -> pd.DataFrame:
    """CO₂ part of TIMES's HV electricity price, where a gas plant sets it (``timeslice_co2``).

    Weighted by the flat load (AGRELC00) and by the non-heating residential and services
    consumption, as the energy export does. €2025/MWh (``fx`` = €2021 per €2025).
    """
    from scripts.walloon_scripts.export_energy_prices import _process_agg, times_end_use

    agg = _process_agg(vd)

    def key(c, pr):
        if c == "ELCLOW" and pr == "AGRELC00":
            return "flat"
        if c in ("RSDELC", "COMELC") and times_end_use(pr, agg.get(pr, "")) == "households_services":
            return "households_services"
        return None

    d = read_vd(vd, periods, key)
    rows = []
    for pe in sorted({str(p) for p in periods}):
        comp = timeslice_co2(d, pe, tol)
        for prof in ("flat", "households_services"):
            wts = {ts: d["w"].get((prof, pe, ts), 0.0) for ts in comp}
            W = sum(wts.values())
            if not W:
                continue
            price = sum(comp[ts][0] * w for ts, w in wts.items()) / W * 3.6 / fx
            co2 = sum(comp[ts][1] * w for ts, w in wts.items()) / W * 3.6 / fx
            gas_set = sum(w for ts, w in wts.items() if comp[ts][2]) / W
            rows.append(dict(year=int(pe), profile=prof, times_price=price, times_co2=co2, times_price_ex_ets=price - co2,
                             times_gas_set_share=gas_set, times_ets_value=times_ets_value(d, pe) * 1000 / fx))
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run", type=Path)
    ap.add_argument("--horizons", type=int, nargs="*", default=list(HORIZONS))
    ap.add_argument("--no-storage-units", action="store_true", help="drop the pumped-hydro relations")
    ap.add_argument("--vd", type=Path, default=None, help="TIMES .vd for the side-by-side comparison")
    ap.add_argument("--compare-only", action="store_true", help="reuse csvs/price_co2_components.csv, only add TIMES")
    ap.add_argument("--from-hourly", action="store_true",
                    help="reuse csvs/price_co2_components_hourly.csv: redo the annual values, not the decomposition")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for name in ("pypsa", "linopy", "xarray"):
        logging.getLogger(name).setLevel(logging.ERROR)
    out = args.run / "csvs"
    if args.compare_only:
        compare(args, out)
        return
    if args.from_hourly:
        summary = summary_from_hourly(args.run, args.horizons)
    else:
        summary, hourly_all = [], []
        for y in args.horizons:
            n = pypsa.Network(args.run / "networks" / f"base_s_adm___{y}.nc")
            dec = decompose(n, use_storage_units=not args.no_storage_units,
                            report_buses=list(BE) + [f"{b} low voltage" for b in BE])
            log.info("%s: %s", y, dec["stats"])
            rows, hourly = horizon_summary(n, y, dec)
            log.info("%s: hours whose three Belgian prices are rebuilt within 1 €/MWh: %.1f %%",
                     y, 100 * hourly["validated"].mean())
            summary += rows
            hourly_all.append(hourly)
        pd.concat(hourly_all).to_csv(out / "price_co2_components_hourly.csv")
    pd.DataFrame(summary).to_csv(out / "price_co2_components.csv", index=False)
    pd.set_option("display.width", 220)
    print(pd.DataFrame(summary).round(2).to_string(index=False))
    print(f"\nwrote {out / 'price_co2_components.csv'}")
    if args.vd:
        compare(args, out)


def compare(args, out: Path) -> None:
    """PyPSA and TIMES side by side, and PyPSA restated at TIMES's ETS value."""
    from scripts.walloon_scripts.export_energy_prices import G_CUREX_2025_TO_2021

    py = pd.read_csv(out / "price_co2_components.csv")
    t = times_co2_component(args.vd, G_CUREX_2025_TO_2021)
    df = py.merge(t, on=["year", "profile"], how="left")
    # PyPSA's price with its emission caps (EU, national) replaced by TIMES's ETS value on
    # the same marginal emissions (first order: same dispatch). The capture and
    # sequestration caps stay, as the value of captured CO₂ stays in TIMES's price.
    df["pypsa_at_times_ets"] = df["price_ex_emission_caps"] + df["marginal_t_per_mwh"] * df["times_ets_value"]
    df.to_csv(out / "price_co2_comparison.csv", index=False)
    cols = ["year", "profile", "validated_energy_share", "zonal_price", "co2_total", "eu_cap", "national_caps",
            "sequestration", "co2_total_share_extrapolated", "price_ex_emission_caps", "marginal_t_per_mwh",
            "times_price", "times_co2", "times_price_ex_ets", "times_gas_set_share", "times_ets_value",
            "pypsa_at_times_ets"]
    print(df[cols].round(2).to_string(index=False))
    print(f"\nwrote {out / 'price_co2_comparison.csv'}")


if __name__ == "__main__":
    main()
