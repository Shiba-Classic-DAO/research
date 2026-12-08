"""Closing the open conditions of theorem 4 (certify_local2.md) for the existing tile catalogue.

Catalogue: wire (4 directions), turn W->N, W->S, S->E, delay W->E +1 macro, fan-out W->E,N (tiles.py),
parity W->E, E->W, S->N, N->S (tiles_cross.py), NAND tile and constant-source tile (tiles_gate.py).
The inverter is the NAND tile with a constant column under its S port; it is not a tile type of its
own. Model as before: alpha 0.03, E 1, R 1.4, classes A/B/C at 0/60/120 degrees, six-step clock.

What the script does (see certify_local3.md):

  (1) collars       for every tile and edge, the islands within r = 3 of the edge, typed by a
                    signature (relative position, class, function, hop index along the port chain).
                    Port collars are compared across the catalogue; non-port collars and the 3 x 3
                    corner squares are listed (they give the adjacency rule A1-A3).
  (2) contexts      every tile is placed in its harness (both input spacers for one-input tiles) and
                    in one junction context per distinct facing port-collar type (both spacers);
                    the NAND tile at every arrival offset delta = P(S port) - P(W port) from -6 to 24.
                    The local certificate LC(k, 3) of certify_local2 (D = 3, exact integer bounds,
                    near part only) runs on every island of every non-spectator tile; each result
                    is filed under (tile type, local island name).
  (3) thresholds    one fixed hc per tile island: the midpoint of the intersection of all its
                    certified intervals. Phi_tol(k) = the largest uniform far budget that this
                    fixed hc tolerates in every context.
  (4) hold-out      the snapped full NAND of tiles_gate.py (279 islands) and the 3 x 3 composition of
                    tiles.py are certified with LC(k, 3) and checked against the FIXED thresholds,
                    with each island's own far sum and with the far bound of (5).
  (5) far field     a bound Phi_far(k) on sum_{j outside N(k,3)} |J_kj| valid in EVERY layout of
                    catalogue tiles on the 5L grid (per neighbour cell the worst catalogue tile,
                    Lemma 0 beyond 8 rings), compared with Phi_tol(k); and the wire-pitch lemma at
                    P = 5L for comparison.
  controls          must fail: reader moved by 0.2, fan-out branch island moved 0.62, NAND at offset
                    -9 (outside the contract), two parity W->E tiles stacked (collar rule A1).

Run from theory/:  python certify_local3.py          (writes certify-local3-2026-12-09.txt)
                   python certify_local3.py quick    (wire W->E and NAND harness only, no file)
"""
import copy
import itertools
import math
import sys
import time
from fractions import Fraction as Fr

import numpy as np

from certify_exact import ExactCert, SC
from certify_gates import ANG, NAND, NOT, ID, d
from certify_local2 import LocalCert2
from certify_local import INF
from compose_sched import phase_pos
import tiles as T
import tiles_gate as TG
import tiles_cross as TC
from tiles import S, L, PORT, NEIGH, OPP, t_wire, leg

OUT = "certify-local3-2026-12-09.txt"
R = 3.0
ALPHA = T.ALPHA
LINES = []


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- the port contract (importable)
#
# Every port island is class A. hops = longest hop path from the input port island to the output
# port island inside the tile; latency in cycles = hops / 3. parity: output = input XOR parity for
# one-input tiles. spacer: sigma_out = sigma_in XOR parity (one-input tiles, both sigma_in allowed).
# NAND: out N = NAND(W, S) XOR 1 (= AND(W, S)); the slot spacers are fixed (W slot 1, S slot 0), so
# sigma(W port) = 1, sigma(S port) = 0, sigma(N port) = 0; arrival offset delta = P(S port) - P(W
# port) must lie in [-6, inf) (certified -6 .. 24, configuration sets equal from +6 on, plateau
# argument beyond; section 4 of the md);
# P(N port) = P(S port) + 24 (when delta >= -6). const: frozen island at its own S port, P = 1,
# P(N port) = 16; the value is chosen so that the NAND slot sees 1 (const_column of tiles_gate).
# collar: 'std' = the standard track-macro collar at every port edge; 'nonstd' names the edge.
# keep_clear: edges whose facing neighbour must have an EMPTY collar (rule A1 of the md), and corner
# squares that must face an empty corner square (rule A2).
CONTRACT = {
    "wire W->E":           dict(ins=["W"], outs={"E": dict(hops=15, parity=0)}),
    "wire E->W":           dict(ins=["E"], outs={"W": dict(hops=15, parity=0)}),
    "wire S->N":           dict(ins=["S"], outs={"N": dict(hops=15, parity=1)}),
    "wire N->S":           dict(ins=["N"], outs={"S": dict(hops=15, parity=1)}),
    "turn W->N":           dict(ins=["W"], outs={"N": dict(hops=18, parity=0)}),
    "turn W->S":           dict(ins=["W"], outs={"S": dict(hops=12, parity=0)}),
    "turn S->E":           dict(ins=["S"], outs={"E": dict(hops=15, parity=0)}),
    "delay W->E +1 macro": dict(ins=["W"], outs={"E": dict(hops=18, parity=0)}),
    "fan-out W->E,N":      dict(ins=["W"], outs={"E": dict(hops=15, parity=0), "N": dict(hops=18, parity=0)}),
    "parity W->E":         dict(ins=["W"], outs={"E": dict(hops=42, parity=1)}),
    "parity E->W":         dict(ins=["E"], outs={"W": dict(hops=39, parity=1)}),
    "parity S->N":         dict(ins=["S"], outs={"N": dict(hops=18, parity=0)}),
    "parity N->S":         dict(ins=["N"], outs={"S": dict(hops=18, parity=0)}),
    "NAND":                dict(ins=["W", "S"], outs={"N": None}),
    "const one":           dict(ins=[], outs={"N": dict(hops=15, parity=1)}),
    "const zero":          dict(ins=[], outs={"N": dict(hops=15, parity=1)}),
}
CONTRACT["NAND"]["outs"]["N"] = dict(hops_from_S=24, hops_from_W=18, fn="NAND(W,S) XOR 1", sigma_W=1, sigma_S=0,
                                     sigma_N=0, delta_min=-6)
CONTRACT["const one"]["value_N"] = 0             # frozen 1, then an odd (NOT) path to the N port
CONTRACT["const zero"]["value_N"] = 1
for _n, _c in CONTRACT.items():
    _c["port_class"] = "A"
    _c["sigma_rule"] = ("sigma_out = sigma_in XOR parity, sigma_in in {0, 1}" if len(_c["ins"]) == 1 else
                        "fixed: W 1, S 0, N 0" if _n == "NAND" else "sigma_out in {0, 1}, set by the reader")
    _c["collar"] = {"in": {}, "out": {}}
# non-standard port collars (computed by collar_report and asserted at run time)
CONTRACT["NAND"]["collar"]["in"]["S"] = "nonstd"
CONTRACT["NAND"]["collar"]["out"]["N"] = "nonstd"
CONTRACT["parity S->N"]["collar"]["out"]["N"] = "nonstd"
CONTRACT["turn W->N"]["collar"]["out"]["N"] = "nonstd"
CONTRACT["fan-out W->E,N"]["collar"]["out"]["N"] = "nonstd"
CONTRACT["parity W->E"]["collar"]["out"]["E"] = "nonstd"
CONTRACT["parity E->W"]["collar"]["out"]["W"] = "nonstd"
CONTRACT["parity N->S"]["collar"]["out"]["S"] = "nonstd"
# rule A1: these non-port edges carry islands within r = 3 and must face an EMPTY collar
# (no tile with a port on the facing edge, and none of the tiles listed here on that edge);
# rule A2: these corner squares must face an empty corner square (diagonal neighbour)
KEEP_CLEAR = {"parity W->E": dict(edges=["N", "S"], corner=["SE"]),
              "parity E->W": dict(edges=["N", "S"], corner=["NW"]),
              "const one": dict(edges=["S"], corner=[]),
              "const zero": dict(edges=["S"], corner=[])}
# rule A3: the output port of these tiles is never left open (a circuit output is read through
# another tile); measured: an open end would cut their Phi_tol to 0.0088
CONTRACT["parity W->E"]["open_output"] = False
CONTRACT["parity E->W"]["open_output"] = False
# the inverter is not a tile type: NAND tile + n_k - 1 wire S->N + const tile under its S port,
# n_k = max(1, ceil((P(W port) - 7) / 15)) gives delta = 1 + 15 n_k - P(W port) >= -6
INVERTER = dict(n_k="max(1, ceil((P(W port) - 7) / 15))", const="value so that the late slot sees 1",
                latency_from_W_hops=18, latency_from_S_hops=24,
                value_N="W (gate g = NOT W; NOT W only after one further odd tile, e.g. a wire S->N)")
# rule A4: every circuit input is a frozen island at the far input port of a straight wire tile (the
# certified feeding configuration); a source directly at a NAND port is not a certified context
RULES = dict(A0="every port faces the matching port; a non-port edge faces a non-port edge or an empty cell",
             A1="a non-port edge with a nonempty collar (KEEP_CLEAR edges) faces an empty collar",
             A2="KEEP_CLEAR corner squares never face each other diagonally",
             A3="no open output on tiles with CONTRACT[t]['open_output'] == False",
             A4="every circuit input enters through a straight wire tile whose far input port holds the source")


# ---------------------------------------------------------------- catalogue

def build_catalogue():
    cat = dict(T.catalogue())
    TC.out = lambda s="": None
    for src, dst, want in (("W", "E", 1), ("E", "W", 1), ("S", "N", 0), ("N", "S", 0)):
        rs = TC.par_routes(src, dst, want)
        std = T.DIR_ANG[dst]
        rs.sort(key=lambda a: (len(a), a[-1] != std))
        cat[f"parity {src}->{dst}"] = T.t_route(src, dst, rs[0], f"parity {src}->{dst}")
    cat["NAND"] = TG.nand_tile()
    cat["const one"] = TG.t_const("one")
    cat["const zero"] = TG.t_const("zero")
    return cat


def fname(f):
    return {id(NAND): "NAND", id(NOT): "NOT", id(ID): "ID"}.get(id(f), str(f))


def tile_dist(t):
    """longest hop distance from each input port ('@e') to every island of the tile"""
    res = {}
    for e in t.ins:
        dist = {}
        for nm in t.order:                      # t.order is topological
            ins = t.isl[nm][3]
            best = None
            for x in ins:
                v = 1 if x == "@" + e else (dist[x] + 1 if x in dist else None)
                if v is not None:
                    best = v if best is None else max(best, v)
            if best is not None:
                dist[nm] = best
        res[e] = dist
    return res


def path_parity(t, src_ref, dst):
    """parity (number of NOT hops mod 2) along the unique single-input path from src_ref to dst"""
    par, cur = 0, dst
    while True:
        cls, pos, fn, ins = t.isl[cur]
        assert len(ins) == 1, (t.name, cur)
        par ^= 1 if fn is NOT else 0
        if ins[0] == src_ref:
            return par
        cur = ins[0]


def contract_of(name, t):
    """the port contract computed from the tile structure"""
    D = tile_dist(t)
    outs = {}
    for e, nm in t.outs.items():
        if name == "NAND":
            outs[e] = dict(hops_from_S=D["S"][nm], hops_from_W=D["W"][nm])
        elif not t.ins:
            # const: chain from the frozen island k
            outs[e] = dict(hops=len(t.order) - 1, parity=path_parity(t, "k", nm))
        else:
            src = t.ins[0]
            outs[e] = dict(hops=D[src][nm], parity=path_parity(t, "@" + src, nm))
    return outs


# ---------------------------------------------------------------- collars (P3)

def edge_dist(q, e):
    return {"W": q[0], "E": S - q[0], "S": q[1], "N": S - q[1]}[e]


def chain_rel(t, e):
    """hop index of the islands on the port chain of edge e: output edge -> -n (n hops before the
    port island, port 0); input edge -> +n (n hops after the port). Others are absent."""
    rel = {}
    if e in t.outs:
        cur, n = t.outs[e], 0
        while True:
            rel[cur] = -n
            ins = t.isl[cur][3]
            if len(ins) != 1 or ins[0].startswith("@") or ins[0] not in t.isl:
                break
            cur, n = ins[0], n + 1
    elif e in t.ins:
        readers = {}
        for nm in t.order:
            for x in t.isl[nm][3]:
                readers.setdefault(x, []).append(nm)
        cur, n = "@" + e, 0
        while len(readers.get(cur, [])) >= 1 and n < 60:
            nxt = readers[cur]
            if len(nxt) > 1:                     # a fork: every branch island gets its own index
                for b in nxt:
                    rel[b] = n + 1
                break
            cur, n = nxt[0], n + 1
            rel[cur] = n
            if len(t.isl[cur][3]) != 1:
                break
    return rel


def collar(t, e):
    """signature of the islands of t within R of edge e, positions relative to the edge's port
    point (or the edge midpoint of a non-port edge)"""
    rel = chain_rel(t, e)
    ref = PORT[e]
    sig = []
    for nm in t.order:
        cls, pos, fn, ins = t.isl[nm]
        if edge_dist(pos, e) <= R + 1e-9:
            sig.append((tuple(np.round(pos - ref, 6)), cls, fname(fn) if fn else "frozen", rel.get(nm, "other")))
    return tuple(sorted(sig, key=str))


def corner_square(t):
    """islands inside the R x R squares at the four cell corners"""
    out = {}
    for cx, cy, nmc in ((0, 0, "SW"), (S, 0, "SE"), (0, S, "NW"), (S, S, "NE")):
        hits = [nm for nm in t.order if abs(t.isl[nm][1][0] - cx) < R and abs(t.isl[nm][1][1] - cy) < R]
        if hits:
            out[nmc] = hits
    return out


def collar_report(cat):
    p("== (P3) collars: islands within r = 3 of each edge, typed by signature")
    std_in = {e: collar(t_wire(e, OPP[e]), e) for e in "WESN"}
    std_out = {e: collar(t_wire(OPP[e], e), e) for e in "WESN"}
    types_in = {e: {} for e in "WESN"}         # edge -> signature -> [tile names]
    types_out = {e: {} for e in "WESN"}
    nonport, corners = {}, {}
    for name, t in cat.items():
        for e in "WESN":
            sig = collar(t, e)
            if e in t.ins:
                types_in[e].setdefault(sig, []).append(name)
            elif e in t.outs:
                types_out[e].setdefault(sig, []).append(name)
            elif sig:
                nonport[(name, e)] = [s for s in sig]
        cs = corner_square(t)
        if cs:
            corners[name] = cs
    for kind, types, std in (("input", types_in, std_in), ("output", types_out, std_out)):
        for e in "WESN":
            for sig, names in types[e].items():
                tag = "standard" if sig == std[e] else "NON-STANDARD"
                p(f"   {kind} collar at {e}: {tag:12s} {len(sig):2d} islands: {names}")
    p("   non-port edges with islands within r (rule A1 applies):")
    for (name, e), sig in nonport.items():
        dmin = min(edge_dist(np.array(s[0]) + PORT[e], e) for s in sig)
        p(f"     {name:20s} edge {e}: {len(sig)} islands, closest {dmin:.3f} from the edge")
    p("   corner squares (3 x 3) with islands (rule A2 applies): " +
      "; ".join(f"{n} {cs}" for n, cs in corners.items()))
    p("")
    return types_in, types_out, std_in, std_out, nonport, corners


# ---------------------------------------------------------------- building a context

def ext_wire(e, m, label):
    """the straight feeding wire of edge e (from its far port towards the tile) with m extra macros
    in front: the frozen source sits m macros before the far port (outside the cell)"""
    ang = {"W": 0, "S": 90, "E": 180, "N": 270}[e]
    t = T.Tile(f"ext {e} +{m}")
    k = PORT[e] - m * L * d(ang)
    t.isl["k"] = ["A", k, None, []]
    t.order.append("k")
    last, pos, n, par = t.wire("k", k, "A", [ang] * m + leg(e, OPP[e]), "w")
    t.outs[OPP[e]] = last
    t.ins = []
    t.frozen = {"k": label}
    return t


def assign_spacers(c, seeds):
    """structural spacers: seeds (island -> sigma) walk back along single-input chains to the
    source; then forward in arrival order (a chain head next to a source defaults to 0)"""
    sp = {}
    for nm, v in seeds.items():
        cur = c.idx[nm]
        assert sp.get(nm, v) == v, ("seed conflict", nm)
        sp[nm] = v
        while len(c.ins[cur]) == 1:
            pred = c.idx[c.ins[cur][0]]
            if c.is_input(pred):
                break
            v = v ^ (1 if c.fn[cur] is NOT else 0)
            pn = c.nm[pred]
            if pn in sp:
                assert sp[pn] == v, ("spacer conflict", pn)
                break
            sp[pn] = v
            cur = pred
    P = phase_pos(c)
    for k in sorted((k for k in range(len(c.nm)) if not c.is_input(k)), key=lambda k: P[c.nm[k]]):
        nm = c.nm[k]
        ins = c.ins[k]
        if len(ins) == 2:
            v = int(NAND(sp[ins[0]], sp[ins[1]]))
        else:
            pred = c.idx[ins[0]]
            v = sp.get(nm, 0) if c.is_input(pred) else sp[ins[0]] ^ (1 if c.fn[k] is NOT else 0)
        assert sp.get(nm, v) == v, ("spacer forward conflict", nm)
        sp[nm] = v
    c.init_one = {nm for nm, v in sp.items() if v == 1 and c.lat[c.idx[nm]] == "C"}
    c.finish(cycles=max(math.ceil(v / 3) for v in P.values()) + 3)
    return sp, P


def build(cat, tname, sig_in=0, up=None, down=None, ext=None, grid_extra=None, nand_slots=(1, 0), stack=None):
    """the tile tname at cell (1,1); input sides fed by straight wires (or the given upstream tile),
    output sides read by straight wires (or the given downstream tile), spectators elsewhere.
    sig_in: spacer at the input port of a one-input tile. Returns (c, cellmap name prefix -> type)."""
    up, down, ext = up or {}, down or {}, ext or {}
    t = cat[tname]
    grid = {(1, 1): (tname, t)}
    lab = {}
    for e in t.ins:
        di, dj = NEIGH[e]
        cell = (1 + di, 1 + dj)
        if e in up:
            grid[cell] = (up[e], cat[up[e]])
        elif ext.get(e, 0):
            grid[cell] = ("ext", ext_wire(e, ext[e], f"in{e}"))
        else:
            grid[cell] = (f"wire {e}->{OPP[e]}", t_wire(e, OPP[e]))
            lab[(cell[0], cell[1], e)] = f"in{e}"
    for e in t.outs:
        di, dj = NEIGH[e]
        cell = (1 + di, 1 + dj)
        if e in down and down[e] is None:
            grid[cell] = ("empty", None)
        else:
            grid[cell] = (down[e], cat[down[e]]) if e in down else (f"wire {OPP[e]}->{e}", t_wire(OPP[e], e))
    if stack:
        for cell, nm in stack.items():
            grid[cell] = (nm, cat[nm])
    for e in "WESN":
        di, dj = NEIGH[e]
        cell = (1 + di, 1 + dj)
        if cell in grid:
            continue
        grid[cell] = ("spectator", t_wire("W", "E") if e in "SN" else t_wire("S", "N"))
        lab[(cell[0], cell[1], "W" if e in "SN" else "S")] = "spec"
    if grid_extra:
        grid.update(grid_extra)
    grid = {ij: v for ij, v in grid.items() if v[0] != "empty"}
    c = TG.snap({ij: tt for ij, (nm, tt) in grid.items()}, label_of=lab)
    seeds = {}
    for (i, j), (nm, tt) in grid.items():
        if nm == "NAND":
            seeds[f"t{i}{j}_" + tt.slots["early"]] = nand_slots[0]
            seeds[f"t{i}{j}_" + tt.slots["late"]] = nand_slots[1]
    if len(t.ins) == 1 and (t.ins[0] not in up or up[t.ins[0]] != "NAND"):
        e = t.ins[0]
        di, dj = NEIGH[e]
        cell = (1 + di, 1 + dj)
        port = f"t{cell[0]}{cell[1]}_" + grid[cell][1].outs[OPP[e]]
        seeds[port] = sig_in
    if not t.ins:                                     # const: the spacer at its own output port
        seeds["t11_" + t.outs["N"]] = sig_in
    sp, P = assign_spacers(c, seeds)
    cellmap = {f"t{i}{j}": (nm, (i, j)) for (i, j), (nm, tt) in grid.items()}
    return c, cellmap, sp, P


# ---------------------------------------------------------------- certify one context and file it

FILE = {}            # (type, local) -> list of dicts
CTX_LOG = []


def certify_ctx(ctx, c, cellmap, only=None, keep_configs=False, file=True):
    t0 = time.time()
    X = ExactCert(c, ANG, "dyadic")
    L0 = LocalCert2(c, X, 0)
    L3 = LocalCert2(c, X, 3, base=L0)
    res = {}
    bad_l1 = 0
    for k, nm in enumerate(c.nm):
        if c.is_input(k):
            continue
        pre, loc = nm.split("_", 1)
        typ, cell = cellmap.get(pre, (None, None))
        if typ in (None, "ext"):
            continue
        if only is not None and typ not in only and cell != (1, 1):
            continue
        v = L3.certify_island(k, R)
        if not keep_configs:
            v.pop("configs", None)
        bad_l1 += v["l1_bad"]
        v.update(ctx=ctx, typ=typ, loc=loc, nm=nm, cell=cell, sig=sig3(L3, k, R))
        res[nm] = v
        if file and typ != "spectator" and not L0.incons:
            FILE.setdefault((typ, loc), []).append(v)
    wins = [(v["on"] - v["off"], nm) for nm, v in res.items() if v["on"] is not None and v["off"] is not None]
    w = min(wins) if wins else (None, None)
    line = (f"   {ctx}: {len(c.nm)} islands, certified {len(res)}, (S) inconsistent {L0.incons or 'none'}, "
            f"sigma disagreements {len(L0.sig_disagree)}, local L1 fails {bad_l1}, "
            f"absolute patches {sum(v['absolute'] for v in res.values())}, smallest near window "
            f"{float(Fr(w[0], SC)) if w[0] is not None else float('nan'):+.6f} ({w[1]})  [{time.time() - t0:.0f} s]")
    if file and L0.incons:
        line += "  NOT FILED: (S) fails, the context breaks the contract"
    p(line)
    CTX_LOG.append(dict(ctx=ctx, incons=L0.incons, l1=bad_l1, n=len(c.nm)))
    return res, L0, X


def sig3(L, k, r):
    """patch signature as certify_local2.signature, but with the gate functions named (the module
    lambdas of certify_gates all carry the name '<lambda>', so signature() cannot tell NOT from ID)"""
    c = L.c
    N = L.patch(k, r)
    Nset = set(N)
    pk = np.array(c.pos[k])
    Pk = L.P[c.nm[k]]
    sig = []

    def rel(q):          # rounded relative position; + 0.0 turns -0.0 into 0.0 (else the str sort differs)
        return tuple(float(x) + 0.0 for x in np.round(np.array(q) - pk, 6))
    for j in N:
        nm = c.nm[j]
        ins = []
        if not c.is_input(j):
            for x in c.ins[j]:
                i = c.idx[x]
                if i in Nset:
                    ins.append(("in", rel(c.pos[i])))
                else:
                    ins.append(("bnd", L.sigma.get(x), L.P[x] - Pk, c.lat[i], fname(c.fn[i]) if c.fn[i] else "src"))
        sig.append((rel(c.pos[j]), c.lat[j], fname(c.fn[j]) if c.fn[j] else
                    ("const" if c.copy.get(nm) in getattr(c, "CONST", {}) else "src"), tuple(ins),
                    None if c.is_input(j) else (L.sigma.get(nm), L.P[nm] - Pk, L.start.get(j))))
    return tuple(sorted(sig, key=str))


# ---------------------------------------------------------------- fixed thresholds

def fixed_thresholds():
    """hc per (type, local) = midpoint of the intersection; Phi_tol = what it tolerates everywhere"""
    HC = {}
    for key, lst in FILE.items():
        if any(v["frozen_k"] for v in lst):
            continue
        lo = max(v["lower"] for v in lst)
        up = min(v["upper"] for v in lst)
        a = max(lo, 0)
        hc = (a + up) // 2 if up != INF else None
        tol = min(hc - lo, up - hc) if hc is not None else None
        tol = min(tol, hc) if tol is not None else None
        HC[key] = dict(hc=hc, lo=lo, up=up, tol=tol, n=len(lst), ctxs=sorted({v["ctx"] for v in lst}),
                       absolute=sum(v["absolute"] for v in lst), l1=sum(v["l1_bad"] for v in lst))
    return HC


def check_fixed(res, HC, phi_of):
    """slack of the fixed thresholds on a certified design: min over islands of
    min(hc - lower - phi, upper - phi - hc); phi_of(v) gives the far budget of island v"""
    worst, missing, n, fails = None, [], 0, []
    for nm, v in res.items():
        key = (v["typ"], v["loc"])
        if v["frozen_k"] or v["typ"] == "spectator":
            continue
        if key not in HC or HC[key]["hc"] is None:
            missing.append(nm)
            continue
        h = HC[key]["hc"]
        f = phi_of(v)
        s = min(h - v["lower"] - f, v["upper"] - f - h, h)
        n += 1
        if s <= 0 or v["l1_bad"]:
            fails.append((nm, float(Fr(int(s), SC)) if s not in (INF, -INF) else s))
        if worst is None or s < worst[0]:
            worst = (s, nm)
    return dict(n=n, worst=worst, missing=missing, fails=fails)


# ---------------------------------------------------------------- far field on the 5L grid

AXV = {k: d(a) for k, a in ANG.items()}


@np.errstate(divide="ignore", invalid="ignore")
def J_abs_vec(pk, ck, Q, C):
    """|J| between island (pk, class ck) and the islands at positions Q (..., 2) with axis rows C"""
    rv = pk - Q
    r = np.linalg.norm(rv, axis=-1)
    uk = AXV[ck]
    a = rv @ uk
    b = np.sum(rv * C, axis=-1)
    uu = C @ uk
    return np.abs(ALPHA * (3 * a * b / r ** 5 - uu / r ** 3)), r


def allowed_nbrs(cat, name, e):
    """tiles that may sit across edge e of tile name in a legal layout: (P2) port faces matching
    port; a non-port edge faces a non-port edge; (A1) a nonempty non-port collar faces an empty one"""
    t = cat[name]
    o = OPP[e]
    res = []
    for n2, t2 in cat.items():
        if e in t.outs:
            ok = o in t2.ins
        elif e in t.ins:
            ok = o in t2.outs
        else:
            ok = o not in t2.ins and o not in t2.outs and not (collar(t, e) and collar(t2, o))
        if ok:
            res.append(n2)
    return res


def far_bound(cat, M=8):
    """Phi_far(k) >= sum over j outside N(k, 3) of |J_kj| in ANY layout of catalogue tiles (plus
    frozen sources at port positions): own tile exactly; every other cell within M rings contributes
    the maximum over the catalogue (and the empty cell) of its islands' |J| (float, x (1 + 1e-6)),
    plus frozen sources at that cell's W and S port (Lemma 0, any class); beyond M rings Lemma 0
    (|J| <= 2 alpha / r^3) with N_max islands per cell at distance >= (m - 1) S."""
    offs = np.array([(a * S, b * S) for a in range(-M, M + 1) for b in range(-M, M + 1)])
    own = np.all(offs == 0, axis=1)
    tiles = {n: (np.array([v[1] for v in t.isl.values()]), np.array([AXV[v[0]] for v in t.isl.values()]))
             for n, t in cat.items()}
    edge_off = {NEIGH[e]: e for e in "WESN"}
    offl = [(a, b) for a in range(-M, M + 1) for b in range(-M, M + 1)]
    nmax = max(len(t.isl) for t in cat.values()) + 2
    tail = 16 * ALPHA * nmax / S ** 3 * (sum(m / (m - 1) ** 3 for m in range(M + 1, 200000)) + 1 / (2 * 199999 ** 2))
    srcp = np.concatenate([offs + PORT["W"], offs + PORT["S"]])
    out = {}
    for name, t in cat.items():
        for nm in t.order:
            ck, pk = t.isl[nm][0], t.isl[nm][1]
            Po = np.array([t.isl[q][1] for q in t.order if q != nm])
            Co = np.array([AXV[t.isl[q][0]] for q in t.order if q != nm])
            j, r = J_abs_vec(pk, ck, Po, Co)
            tot = float(np.sum(j[r > R]))
            best = np.zeros(len(offs))
            per = {}
            for n2, (P2, C2) in tiles.items():
                Q = P2[None, :, :] + offs[:, None, :]
                jj, rr = J_abs_vec(pk, ck, Q, np.broadcast_to(C2, Q.shape))
                per[n2] = np.where(rr > R, jj, 0).sum(axis=1)
            for i_, ab in enumerate(offl):
                if ab == (0, 0):
                    continue
                cand = allowed_nbrs(cat, name, edge_off[ab]) if ab in edge_off else list(cat)
                best[i_] = max([per[n2][i_] for n2 in cand] + [0.0])
            tot += float(best.sum())
            rs = np.linalg.norm(srcp - pk, axis=1)
            tot += float(np.sum(np.where(rs > R, 2 * ALPHA / np.maximum(rs, R) ** 3, 0)))
            out[(name, nm)] = tot * (1 + 1e-6) + tail
    return out, tail, nmax


def lemma_value(b, P=S, kappa=math.sqrt(3) / 2):
    return 32 * ALPHA * b * math.ceil(P / kappa) / P ** 3


# ---------------------------------------------------------------- main

def main():
    quick = "quick" in sys.argv
    T0 = time.time()
    p("certify_local3.py -- fixed thresholds, collars, arrival offsets, port contracts and the far field")
    p(f"alpha {ALPHA}, E 1, R 1.4; cell S = 5L = {S:.4f}; LC(k, r = {R}) of certify_local2 at D = 3, exact integer bounds")
    p("(units 1e-30, shown as floats), near part only; far part as a budget Phi.")
    p("")
    cat = build_catalogue()
    if quick:
        cat = {k: cat[k] for k in ("wire W->E", "NAND")}
    # ---- contract
    p("== port contracts (computed from the tile structure)")
    for name, t in cat.items():
        cmp_ = contract_of(name, t)
        want = CONTRACT[name]["outs"]
        for e, v in cmp_.items():
            if name == "NAND":
                assert v["hops_from_S"] == want[e]["hops_from_S"] and v["hops_from_W"] == want[e]["hops_from_W"], (name, v)
            else:
                assert v == want[e], (name, e, v, want[e])
        assert sorted(t.ins) == sorted(CONTRACT[name]["ins"]), name
        p(f"   {name:20s} ins {t.ins} outs {cmp_}")
    p("")
    types_in, types_out, std_in, std_out, nonport, corners = collar_report(cat)
    for e in "WESN":
        for sig, names in types_in[e].items():
            for nm in names:
                assert (sig != std_in[e]) == (CONTRACT[nm]["collar"]["in"].get(e) == "nonstd"), (nm, e)
        for sig, names in types_out[e].items():
            for nm in names:
                assert (sig != std_out[e]) == (CONTRACT[nm]["collar"]["out"].get(e) == "nonstd"), (nm, e)
    assert {(n, e) for (n, e) in nonport} == {(n, e) for n, v in KEEP_CLEAR.items() if n in cat for e in v["edges"]}
    assert {n: sorted(v) for n, v in corners.items()} == {n: v["corner"] for n, v in KEEP_CLEAR.items()
                                                         if n in cat and v["corner"]}
    p("   collar facts equal CONTRACT / KEEP_CLEAR (asserted)")
    p("")
    if "contract" in sys.argv:
        return

    # ---- contexts
    p("== contexts (LC r 3, D 3); one line per context")
    one_input = [n for n, t in cat.items() if len(t.ins) == 1]
    for name in one_input:
        for s in (0, 1):
            c, cm, sp, P = build(cat, name, sig_in=s)
            certify_ctx(f"{name} | harness | sigma_in {s}", c, cm)
    if "NAND" in cat:
        # arrival offsets delta = P(S port) - P(W port), harness neighbours standard
        for delta in range(-9, 25, 3):
            ext = {"S": delta // 3} if delta > 0 else ({"W": -delta // 3} if delta < 0 else {})
            c, cm, sp, P = build(cat, "NAND", ext=ext)
            tl = cat["NAND"]
            ga, gb = "t11_" + tl.slots["early"], "t11_" + tl.slots["late"]
            ctx = f"NAND | offset {delta:+d} | slots P {P[ga]}/{P[gb]}"
            if delta < -6:
                res, L0, X = certify_ctx(ctx + " | CONTROL (outside the contract)", c, cm, file=False)
                CTRL.append(("NAND at offset -9 (S port 9 hops early)", res, L0))
            else:
                res, L0, X = certify_ctx(ctx, c, cm, keep_configs=True)
                if delta == 0:
                    RESULT["nand0"] = (c, L0)
                OFFS[delta] = {nm: v.get("configs") for nm, v in res.items() if nm.startswith("t11_")}
                for v in res.values():
                    v.pop("configs", None)
    if not quick:
        # junction contexts: every facing port-collar type that differs from the harness neighbour
        for name, t in cat.items():
            for e in t.ins:
                for sig, names in types_out[OPP[e]].items():
                    if sig == std_out[OPP[e]]:
                        continue
                    rep = names[0]
                    for s in ((0, 1) if len(t.ins) <= 1 and rep != "NAND" else (None,)):
                        junction(cat, name, s, f"{name} | upstream {rep} at {e} (collar of {names}) | sigma_in {s}",
                                 up={e: rep})
            for e in t.outs:
                for sig, names in types_in[OPP[e]].items():
                    if sig == std_in[OPP[e]]:
                        continue
                    rep = names[0]
                    for s in ((0, 1) if len(t.ins) <= 1 else (None,)):
                        junction(cat, name, s, f"{name} | downstream {rep} at {e} (collar of {names}) | sigma_in {s}",
                                 down={e: rep})
        # const tiles: harness (wire S->N above), both spacers at the N port
        for cn in ("const one", "const zero"):
            for s in (0, 1):
                junction(cat, cn, s, f"{cn} | harness | sigma_out {s}")
        # open ends: an output port with nothing behind it (the read-out end of a circuit)
        for name, t in cat.items():
            for e in t.outs:
                for s in ((0, 1) if len(t.ins) <= 1 else (None,)):
                    ok = CONTRACT[name].get("open_output", True)
                    junction(cat, name, s, f"{name} | open output {e} | sigma {s}" +
                             ("" if ok else " | NOT FILED: rule A3 forbids an open output on this tile"),
                             file=ok, down={e: None})
    p("")

    # ---- offsets: stabilisation of the configuration sets
    if OFFS:
        ds = sorted(OFFS)
        p("== (P2) arrival offsets of the NAND tile: configuration sets per offset (r 3, D 3)")
        for a, b in zip(ds, ds[1:]):
            diff = [nm for nm in OFFS[a] if OFFS[a][nm] != OFFS[b].get(nm)]
            sub = all(OFFS[a][nm] <= OFFS[b][nm] for nm in OFFS[a] if OFFS[a][nm] is not None)
            p(f"   offset {a:+d} -> {b:+d}: islands with a different set {len(diff)} {diff[:6]}; "
              f"subset {sub}")
        stab = None
        for i in range(len(ds) - 2):
            if all(OFFS[ds[i]] == OFFS[ds[j]] for j in range(i, len(ds))):
                stab = ds[i]
                break
        p(f"   configuration sets equal for every offset >= {stab} (checked up to {ds[-1]})")
        p("")
        RESULT["offset_stable"] = stab
        c0, L0n = RESULT["nand0"]
        cone = {}

        def cn(k):
            if k not in cone:
                cone[k] = ({c0.copy.get(c0.nm[k], c0.nm[k])} if c0.is_input(k) else
                           set().union(*[cn(c0.idx[x]) for x in c0.ins[k]]))
            return cone[k]
        P0 = phase_pos(c0)
        dstar, both = {}, 0
        for k, nm in enumerate(c0.nm):
            if not nm.startswith("t11_"):
                continue
            N = L0n.patch(k, R)
            S_ = set(N) | {c0.idx[x] for j in N if not c0.is_input(j) for x in c0.ins[j]}
            S_ = [j for j in S_ if not c0.is_input(j)]
            early = [P0[c0.nm[j]] for j in S_ if cn(j) == {"inW"}]
            late = [P0[c0.nm[j]] for j in S_ if "inS" in cn(j)]
            if early and late:
                both += 1
                dstar[nm] = max(early) - min(late) + 3
        mx = max(dstar.items(), key=lambda x: x[1]) if dstar else (None, None)
        p(f"   plateau argument: {both} NAND patches see both input cones; a cycle with every early-cone island")
        p(f"   final and every late-cone island at its spacer exists in all of them for delta >= delta* = {mx[1]} ({mx[0]})")
        RESULT["dstar"] = mx[1]

    # ---- fixed thresholds
    HC = fixed_thresholds()
    RESULT["HC"] = HC
    p("== (P5) one fixed threshold per tile island (midpoint of the intersection over all contexts)")
    p("   per tile: islands, contexts per island (min..max), smallest Phi_tol (island), islands with an")
    p("   empty intersection, local L1 failures")
    by_t = {}
    for (typ, loc), h in HC.items():
        by_t.setdefault(typ, []).append((loc, h))
    for typ in sorted(by_t):
        lst = by_t[typ]
        tols = [(h["tol"], loc) for loc, h in lst if h["tol"] is not None]
        empty = [loc for loc, h in lst if h["tol"] is None or h["tol"] <= 0]
        mt = min(tols) if tols else (None, None)
        p(f"   {typ:20s} {len(lst):3d} islands, contexts {min(h['n'] for _, h in lst)}..{max(h['n'] for _, h in lst)}, "
          f"min Phi_tol {float(Fr(mt[0], SC)) if mt[0] is not None else float('nan'):.6f} ({mt[1]}), "
          f"empty {empty or 'none'}, L1 {sum(h['l1'] for _, h in lst)}")
    p("")

    # ---- far field
    p("== (5) far field on the 5L grid")
    FB, tail, nmax = far_bound(cat)
    p(f"   Phi_far(k): own tile exact, worst catalogue tile per cell within 8 rings, sources at every W and S port,")
    p(f"   Lemma 0 beyond (N_max = {nmax} islands per cell; tail {tail:.6f})")
    worst = {}
    for (typ, loc), h in HC.items():
        if h["tol"] is None:
            continue
        fb = FB.get((typ, loc))
        if fb is None:
            continue
        tol = float(Fr(h["tol"], SC))
        r_ = (tol - fb, loc, fb, tol)
        if typ not in worst or r_ < worst[typ]:
            worst[typ] = r_
    allok = True
    for typ in sorted(worst):
        sl, loc, fb, tol = worst[typ]
        allok &= sl > 0
        p(f"   {typ:20s} tightest {loc:6s}: Phi_far {fb:.6f} vs Phi_tol {tol:.6f} -> slack {sl:+.6f} "
          f"{'holds' if sl > 0 else 'FAILS'}")
    p(f"   (H_far) with the fixed thresholds holds for every catalogue island: {allok}")
    RESULT["hfar"] = allok
    p(f"   largest Phi_far over all islands {max(FB.values()):.6f}; smallest {min(FB.values()):.6f}")
    p("   wire-pitch lemma of farfield_wires.md at P = 5L, kappa = sqrt3/2 (unrelated term only): " +
      ", ".join(f"b {b}: {lemma_value(b):.5f}" for b in (1, 2, 3, 4, 6)))
    heads = {}
    for name, t in cat.items():
        rd = {}
        for nm in t.order:
            for x in t.isl[nm][3]:
                rd.setdefault(x, []).append(nm)
        h = 0
        for nm in t.order:
            ins = t.isl[nm][3]
            if not ins or len(ins) == 2 or ins[0].startswith("@") or ins[0] not in t.isl or \
                    len(t.isl[ins[0]][3]) == 2 or len(rd.get(ins[0], [])) > 1:
                h += 1
        heads[name] = h
    bmax = 4 * max(heads.values())
    p(f"   chains per tile (b per cell): {heads}; a disk of diameter 5L meets at most 4 cells, so b <= {bmax}:")
    p(f"   lemma at b = {bmax}: {lemma_value(bmax):.5f}. Its pitch hypothesis (A3)/(A4) does not hold on this grid")
    p(f"   (islands of different tiles come within 1.73 at junctions), so the lemma is a comparison only; the")
    p(f"   verdict above uses Phi_far, which needs none of its hypotheses (n0, kappa, kappa_0, b).")
    p("")
    if quick:
        p(f"[total {time.time() - T0:.0f} s]")
        return

    # ---- hold-out: snapped full NAND and the 3 x 3 composition of tiles.py
    p("== hold-out designs (NOT used to fit the thresholds): LC r 3, D 3, checked with the FIXED hc")
    c, sp, P, info = TG.composition()
    nk = info["n_k"]
    gridn = {(1, 1): "NAND", (1, 2): "wire S->N", (1, 3): "turn S->E", (2, 3): "wire W->E", (3, 3): "NAND",
             (2, 0): "NAND", (2, 1): "wire S->N", (2, 2): "turn S->E", (3, 2): "NAND", (3, 4): "wire S->N"}
    par = (nk + cat["NAND"].cand["piL"]) % 2
    lab = "one" if (1 ^ par) == 1 else "zero"
    for m in range(nk):
        gridn[(3, 1 - m)] = "wire S->N" if m < nk - 1 else f"const {lab}"
    cm = {f"t{i}{j}": (nm, (i, j)) for (i, j), nm in gridn.items()}
    res, L0, X = certify_ctx(f"snapped full NAND x = NAND(NAND(a,b), NAND(c,d)), n_k {nk}", c, cm, file=False)
    holdout("snapped full NAND", res, HC, FB)
    import tiles as tl
    catd = dict(tl.catalogue())
    gn = {(0, 1): "wire W->E", (1, 1): "fan-out W->E,N", (2, 1): "delay W->E +1 macro", (1, 2): "turn S->E",
          (2, 2): "wire W->E", (0, 0): "wire W->E", (1, 0): "wire W->E", (2, 0): "wire W->E", (0, 2): "wire W->E"}
    c2 = TG.snap({ij: catd[nm] for ij, nm in gn.items()}, label_of={(0, 1, "W"): "a", (0, 0, "W"): "b", (0, 2, "W"): "c"})
    assign_spacers(c2, {})
    res2, _, _ = certify_ctx("3 x 3 tile composition of tiles.py (spacer heads 0)", c2,
                             {f"t{i}{j}": (nm, (i, j)) for (i, j), nm in gn.items()}, file=False)
    holdout("3 x 3 composition", res2, HC, FB)
    p("")

    # ---- controls
    p("== controls (must fail)")
    t = cat["NAND"]
    cat2 = dict(cat)
    cat2["NAND"] = TG.moved(t, "r", t.isl["r"][1] + np.array([0.2, 0.0]), "NAND, reader moved")
    cat2["NAND"].slots, cat2["NAND"].cand = t.slots, t.cand
    c, cm, sp, P = build(cat2, "NAND")
    res, L0, X = certify_ctx("CONTROL NAND tile, reader moved by (0.2, 0)", c, cm, file=False)
    CTRL.append(("NAND reader moved by 0.2", res, L0))
    fo = cat["fan-out W->E,N"]
    cat3 = dict(cat)
    a_, b_ = fo.isl["f0"][1], fo.isl["w8"][1]
    cat3["fan-out W->E,N"] = TG.moved(fo, "f0", a_ + 0.62 * (b_ - a_) / np.linalg.norm(b_ - a_), "fan-out moved")
    c, cm, sp, P = build(cat3, "fan-out W->E,N")
    res, L0, X = certify_ctx("CONTROL fan-out, branch island f0 moved 0.62 towards w8", c, cm, file=False)
    CTRL.append(("fan-out f0 moved 0.62", res, L0))
    c, cm, sp, P = build(cat, "parity W->E", stack={(1, 2): "parity W->E"})
    dmin = min(np.linalg.norm(np.array(c.pos[a]) - np.array(c.pos[b])) for a in range(len(c.nm)) for b in range(a)
               if {c.nm[a][:4], c.nm[b][:4]} == {"t11_", "t12_"})
    res, L0, X = certify_ctx(f"CONTROL parity W->E with a second parity W->E stacked on top (rule A1 broken; "
                             f"closest pair {dmin:.3f})", c, cm, file=False)
    CTRL.append(("two parity W->E stacked (A1 broken)", res, L0))
    p("")
    allfail = True
    for nm, res, L0 in CTRL:
        chk = check_fixed(res, HC, lambda v: v["far_abs"])
        own = own_lc(res)
        failed = bool(chk["fails"]) or bool(L0.incons) or not own[0]
        allfail &= failed
        why = []
        if L0.incons:
            why.append(f"(S) fails at {L0.incons[:3]} (label / contract rejection)")
        if not own[0]:
            why.append(f"LC with its own thresholds fails (window {own[1]:+.6f} at {own[2]}, margin {own[3]:+.6f} at {own[4]})")
        else:
            why.append(f"LC with its own thresholds passes (window {own[1]:+.6f})")
        if chk["fails"]:
            why.append(f"fixed hc fails at {len(chk['fails'])} islands {[f[0] for f in chk['fails'][:3]]}")
        p(f"   {nm}: " + "; ".join(why) + f" -> {'FAILS (as required)' if failed else 'PASSES (control broken)'}")
    RESULT["controls_fail"] = allfail
    p("")
    p(f"[total {time.time() - T0:.0f} s]")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")
        fh.write("\n== fixed thresholds hc (field units) and Phi_tol, per tile island\n")
        for (typ, loc), h in sorted(HC.items()):
            fb = FB.get((typ, loc))
            fh.write(f"{typ} | {loc} | hc {float(Fr(h['hc'], SC)) if h['hc'] is not None else None!r} | interval "
                     f"[{float(Fr(h['lo'], SC)):.6f}, {float(Fr(h['up'], SC)) if h['up'] != INF else 'inf'}] | "
                     f"Phi_tol {float(Fr(h['tol'], SC)) if h['tol'] is not None else None} | Phi_far "
                     f"{fb if fb is None else round(fb, 6)} | contexts {h['n']} (absolute {h['absolute']})\n")


def nand_delta(cat, P, cell="t11"):
    tl = cat["NAND"]
    return P[f"{cell}_" + tl.slots["late"]] - P[f"{cell}_" + tl.slots["early"]] - 6


def junction(cat, name, s, ctx, file=True, **kw):
    try:
        c, cm, sp, P = build(cat, name, sig_in=s or 0, **kw)
        if name == "NAND":
            dl = nand_delta(cat, P)
            if dl < 0 and "S" not in kw.get("up", {}):
                kw["ext"] = {"S": -(dl // 3)}
                c, cm, sp, P = build(cat, name, sig_in=s or 0, **kw)
                ctx += f" | S fed {-(dl // 3)} macros later"
            ctx += f" | offset {nand_delta(cat, P):+d}"
    except AssertionError as ex:
        p(f"   {ctx}: not a legal context (the port spacers contradict the contract: {ex.args[0]})")
        return
    certify_ctx(ctx, c, cm, file=file)


def own_lc(res):
    """LC with the island's own threshold interval and own far sum (certify_local2.summarize)"""
    wmin, mmin, l1 = None, None, 0
    for nm, v in res.items():
        f = v["far_abs"]
        l1 += v["l1_bad"]
        if v["on"] is not None and v["off"] is not None:
            w = v["on"] - v["off"] - 2 * f
            wmin = (w, nm) if wmin is None or w < wmin[0] else wmin
        if not v["frozen_k"] and v["upper"] != INF:
            m = (v["upper"] - f) - max(v["lower"] + f, 0)
            mmin = (m, nm) if mmin is None or m < mmin[0] else mmin
    ok = wmin[0] > 0 and mmin[0] > 0 and l1 == 0
    return ok, float(Fr(wmin[0], SC)), wmin[1], float(Fr(mmin[0], SC)), mmin[1]


def holdout(name, res, HC, FB):
    own = check_fixed(res, HC, lambda v: v["far_abs"])
    bnd = check_fixed(res, HC, lambda v: int(FB.get((v["typ"], v["loc"]), 1.0) * SC) + 1)
    for tag, chk in (("own far sum", own), ("far bound Phi_far", bnd)):
        w = chk["worst"]
        p(f"   {name}, fixed hc, {tag}: {chk['n']} islands checked, failing {len(chk['fails'])} "
          f"{chk['fails'][:4]}, without threshold {len(chk['missing'])} {chk['missing'][:4]}, smallest slack "
          f"{float(Fr(int(w[0]), SC)) if w else float('nan'):+.6f} ({w[1] if w else '-'})")
    RESULT.setdefault("holdout", {})[name] = (own, bnd)
    um, ua, n_, na = [], [], 0, 0
    for nm, v in res.items():
        if v["frozen_k"]:
            continue
        known = {u["sig"] for u in FILE.get((v["typ"], v["loc"]), [])}
        if v["absolute"]:
            na += 1
            if v["sig"] not in known:
                ua.append(nm)
        else:
            n_ += 1
            if v["sig"] not in known:
                um.append(nm)
    p(f"   {name}, patch congruence: source-free patches congruent to a certified context {n_ - len(um)}/{n_} "
      f"(unmatched {um[:8]}); absolute patches matched {na - len(ua)}/{na} (unmatched {ua[:8]})")
    RESULT.setdefault("congr", {})[name] = (n_, um, na, ua)


CTRL = []
OFFS = {}
RESULT = {}

if __name__ == "__main__":
    main()
