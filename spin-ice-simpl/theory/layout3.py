"""Layout procedure 3: layout2 on the REAL crossing block of tiles_cross2 (2 x 2 cells, both paths NOT).

See layout3.md for the scheme, the formulas and the logspace argument. Short form:

* The abstract layout of layout2 (gate j owns the abstract columns c_j - 2 .. c_j, rows R_j - 2 ..
  R_j + 2, bus row B(j) = R_j + 2) is kept cell for cell. Only the physical grid changes:
    every abstract column becomes wc physical columns   (wc = 3 with the ring switch on, 2 off),
    every abstract BUS row becomes wb = 2 physical rows (all other rows stay 1 row high).
  X(i) = wc * i,  Y(r) = r + (wb - 1) * nb(r),  nb(r) = #bus rows below r (closed form).
* Macro of an abstract cell: its tile in the lower-left physical cell; W->E padding wires along the
  bottom row if the tile has an E output; S->N padding in the upper row of a bus macro if the tile
  has an N output. A CROSS becomes the real block (W, S ports in block cell (0,0), E in (1,0), N in
  (0,1)): horizontal stays in the bus row, vertical stays in the column.
* Parity. The block is NOT on both paths. Vertical: a block spans the whole bus macro, so a crossing
  stays odd as in layout2; a plain vertical pass in a bus row is WIRE_SN + COPY_SN (odd, as layout2's
  one WIRE_SN). Horizontal: every crossing flips the bus. A tap at column x sees the bus parity
  p(s, x) = #crossings of bus s in [start(s), x) mod 2 (a counting loop); its upper padding cell is
  COPY_SN if p = 0 and WIRE_SN if p = 1, which restores layout2's branch parity. Read-out polarity
  = 1 XOR p(s, Wlast + 1).
* Timing: layout2's closed-form potential on the abstract grid with the macro latencies
  (H >= block W->E + padding, V >= block S->N, ...); the constant column's arrival is exact:
  P_k = 1 + 15 (N - j) + (15 + cp)(j - X_j) + x_s X_j.
* W input operands enter through ONE straight wire next to the NAND (the other cells of that
  macro stay empty), so two-source NANDs keep P(S) >= P(W) - e.

Run from theory/:  python layout3.py [tests] [inst] [lc]
  tests  abstract layout + checker: hand circuits, random circuits, mutations, ring switch, growth
  inst   real tiles: block from tiles_cross2 (search ~1 min, cached in the temp dir), interface by hop
         tracing, XOR at island level, abstract (P, spacer, value) against the island network
  lc     local certificate LC(k, 3) of certify_local3 on every island of the XOR layout, fixed hc
"""
import copy
import itertools
import math
import json
import os
import random
import sys
import tempfile
import time
from fractions import Fraction as Fr

sys.setrecursionlimit(200000)

import layout2 as L2
from layout2 import NEIGH, OPP, R0, C0, CNAME, cvp_eval, random_circuit, hand_circuits
from certify_local3 import CONTRACT, KEEP_CLEAR

OUT_LINES = []
OUTFILE = ["layout3-2026-12-09.txt"]


def out(s=""):
    print(s, flush=True)
    OUT_LINES.append(s)


def save():
    with open(OUTFILE[0], "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT_LINES) + "\n")


# ---------------------------------------------------------------- the crossing block (tiles_cross2)

import tiles_cross2 as TC2
BLOCK_CELLS = TC2.BLOCKS["2x2"]["cells"]          # (2, 2)
BLOCK_PC = TC2.BLOCKS["2x2"]["pc"]                # W (0,0), S (0,0), E (1,0), N (0,1)
assert BLOCK_CELLS == (2, 2) and BLOCK_PC == {"W": (0, 0), "E": (1, 0), "S": (0, 0), "N": (0, 1)}
# block #1 of tiles_cross2.md; asserted against the island tile by hop tracing in inst()
BLOCK_WE = (54, 1)
BLOCK_SN = (51, 1)
# spacer front measured in tiles_cross2 (E 0, N 1 in its harness) = sigma_in XOR parity; asserted in inst()


def phys_cat(aW=7, aS=13, gO=10, cp=18, xw=BLOCK_WE[0], xs=BLOCK_SN[0], pw=BLOCK_WE[1], ps=BLOCK_SN[1]):
    """physical one-cell catalogue (REAL of layout2) plus the block CROSS2"""
    cat = {k: dict(v) for k, v in L2.REAL.items()}
    cat["COPY_SN"] = {("S", "N"): (cp, 0)}
    cat["NAND"] = dict(aW=aW, aS=aS, gO=gO, piW=0, piS=0, piO=1)
    cat["CROSS2"] = {("W", "E"): (xw, pw), ("S", "N"): (xs, ps)}
    return cat


def eff_cat(pc, wc, wb=2):
    """abstract (macro) latencies for layout2.potential: every abstract column is wc physical columns,
    every bus row wb physical rows. Parities are handled physically; the entries below only satisfy
    layout2.check_interface."""
    assert wb == 2
    we = pc["WIRE_WE"][("W", "E")][0]
    sn = pc["WIRE_SN"][("S", "N")][0]
    cp = pc["COPY_SN"][("S", "N")][0]
    pad_v = max(cp, sn)                                       # upper padding of a bus macro
    cat = L2.catalogue(xh=pc["CROSS2"][("W", "E")][0] + we * (wc - 2), xv=pc["CROSS2"][("S", "N")][0],
                       aW=pc["NAND"]["aW"], aS=pc["NAND"]["aS"], gO=pc["NAND"]["gO"], cp=cp)
    cat["WIRE_WE"] = {("W", "E"): (we * wc, 0)}
    cat["WIRE_SN"] = {("S", "N"): (sn + pad_v, 1)}            # a plain pass through a bus row
    cat["TURN_SE"] = {("S", "E"): (pc["TURN_SE"][("S", "E")][0] + we * (wc - 1), 0)}
    cat["TURN_WN"] = {("W", "N"): (pc["TURN_WN"][("W", "N")][0] + pad_v, 0)}
    cat["FANOUT"] = {("W", "E"): (pc["FANOUT"][("W", "E")][0] + we * (wc - 1), 0),
                     ("W", "N"): (pc["FANOUT"][("W", "N")][0] + pad_v, 0)}
    return cat


# ---------------------------------------------------------------- the layout

class Layout3(L2.Layout):
    """the abstract cells of layout2 (inherited: ops, c, R, B, start, end, active, taps, X, vertical,
    _cell, Phi_W) on the physical grid with the real block. Every method is a closed form or a counting
    loop over O(log m)-bit counters; _memo is a cache only."""

    def __init__(self, n, gates, outs, xs, pcat, ring=True, const_override=None, copy_drop=None,
                 src_flip=None, pad_flip=None, polarity_naive=False):
        self.ring = ring
        self.wc = 3 if ring else 2
        self.wb = 2
        self.pcat = pcat
        ecat = eff_cat(pcat, self.wc, self.wb)
        super().__init__(n, gates, outs, xs, ecat, const_override=const_override, copy_drop=copy_drop,
                         src_flip=src_flip)
        self.cp = pcat["COPY_SN"][("S", "N")][0]
        self.xs_ = pcat["CROSS2"][("S", "N")][0]
        self.pw = pcat["CROSS2"][("W", "E")][1]
        self.sn = pcat["WIRE_SN"][("S", "N")][0]
        self.pad_flip = pad_flip                      # mutation: (s, column) of one tap whose padding is swapped
        self.polarity_naive = polarity_naive          # mutation: read-out polarity ignores crossings

    # --- timing (overrides of layout2: the W input wire is one cell, the column cells have macro latencies)
    def target(self, j):
        a, _ = self.ops(j)
        e, delta = self.k["e"], self.k["delta"]
        PWbound = (self.Phi_W(self.c(j), self.R(j)) + 1 if self.is_gate(a)
                   else 1 + self.pcat["WIRE_WE"][("W", "E")][0])     # source -> ONE input wire
        return max(self.Phi_W(self.c(j), self.R(j) - 2) + 1 - e, PWbound - e - delta)

    def fixed_lat(self, j):
        """latency of the column part above row R0 (rows R0+1 .. R_j - 3) minus its normal cells"""
        X = self.X(j)
        return (self.sn + self.cp) * (j - X) + self.xs_ * X

    def N(self, j):
        if j in self.const_override:
            return self.const_override[j]
        nmin = self.R(j) - R0 - 3                      # reach row R0 + 1, below every bus row
        need = max(0, -(-(self.target(j) - 1 - self.fixed_lat(j)) // self.sn))
        return max(nmin, j + need)

    def Pk(self, j):
        if j in self.const_override:
            return None
        return 1 + self.sn * (self.N(j) - j) + self.fixed_lat(j)

    # --- physical coordinates (closed forms)
    def is_bus(self, r):
        return self.bus_row_signal(r) is not None

    def nb(self, r):
        """number of bus rows strictly below abstract row r"""
        return min(self.m, max(0, (r - R0 - 3) // 6 + 1))

    def Xp(self, i):
        return self.wc * i

    def Yp(self, r):
        return r + (self.wb - 1) * self.nb(r)

    def inv(self, X, Y):
        """(i, sx, r, sy): abstract cell and position inside its macro (closed form)"""
        i, sx = divmod(X, self.wc)
        per = 6 + self.wb - 1
        Yq = Y - (R0 + 2)
        if Yq < 0:
            return i, sx, Y, 0
        q, rem = divmod(Yq, per)
        if q >= self.m:
            return i, sx, Y - (self.wb - 1) * self.m, 0
        if rem < self.wb:
            return i, sx, R0 + 2 + 6 * q, rem
        return i, sx, R0 + 2 + 6 * q + rem - self.wb + 1, 0

    # --- bus parity (a counting loop)
    def cross_par(self, s, x):
        """parity of bus s on arrival at abstract column x: crossings in [start(s), x)"""
        cnt = 0
        for i in range(self.start(s), min(x, self.end(s) + 1)):
            if self.vertical(i, self.B(s)) is not None and self.taps(s, i) is None:
                cnt += 1
        return (cnt * self.pw) % 2

    def macro(self, i, r):
        """physical content of abstract cell (i, r): {(sx, sy): (typ, role)}; a block is ('CROSS2', role)
        at (0, 0) and ('PART', (0, 0)) elsewhere"""
        x = self.cell(i, r)
        if x is None:
            return {}
        typ, role = x
        wc, h = self.wc, (self.wb if self.is_bus(r) else 1)
        res = {}
        if typ == "CROSS":
            res[(0, 0)] = ("CROSS2", role)
            for d in ((1, 0), (0, 1), (1, 1)):
                res[d] = ("PART", (0, 0))
            for k in range(2, wc):
                res[(k, 0)] = ("WIRE_WE", ("pad", (i, r), k))
            assert h == 2
            return res
        if role[0] == "inW":                          # the W input enters through ONE wire next to the NAND
            res[(wc - 1, 0)] = (typ, role)
            return res
        res[(0, 0)] = (typ, role)
        outs = {b for (_, b) in self.pcat[typ]} if typ != "NAND" else {"N"}
        if "E" in outs:
            for k in range(1, wc):
                res[(k, 0)] = ("WIRE_WE", ("pad", (i, r), k))
        if "N" in outs:
            for k in range(1, h):
                if typ in ("FANOUT", "TURN_WN"):
                    s = role[1]
                    p = self.cross_par(s, i)
                    if self.pad_flip == (s, i):
                        p ^= 1
                    res[(0, k)] = ("WIRE_SN" if p else "COPY_SN", ("tpad", (i, r), p))
                else:
                    assert typ == "WIRE_SN", (typ, role)
                    res[(0, k)] = ("COPY_SN", ("vpad", (i, r)))
        return res

    def pcell(self, X, Y):
        """content of physical cell (X, Y), computed from the counters alone"""
        i, sx, r, sy = self.inv(X, Y)
        if self.Yp(r) != Y - sy:
            return None
        return self.macro(i, r).get((sx, sy))

    # --- physical grid, sources, sinks
    def pgrid(self):
        g = {}
        for i in range(self.Wlast + 1):
            for r in range(self.bottom(), self.top()):
                for (sx, sy), v in self.macro(i, r).items():
                    if v[0] == "PART":
                        v = ("PART", (self.Xp(i), self.Yp(r)))
                    g[(self.Xp(i) + sx, self.Yp(r) + sy)] = v
        return g

    def main_of(self):
        """physical anchor -> abstract cell, for the potential check at macro inputs"""
        m = {}
        for i in range(self.Wlast + 1):
            for r in range(self.bottom(), self.top()):
                for (sx, sy), v in self.macro(i, r).items():
                    if v[0] != "PART" and v[1][0] not in ("pad", "tpad", "vpad"):
                        m[(self.Xp(i) + sx, self.Yp(r) + sy)] = (i, r)
        return m

    def psources(self):
        src = {}
        for (i, r, e), v in self.sources().items():
            if e == "W":                                 # W input wire: the one cell next to the NAND
                src[(self.Xp(i) + self.wc - 1, self.Yp(r), e)] = v
            else:
                src[(self.Xp(i), self.Yp(r), e)] = v
        return src

    def psinks(self):
        sk = {}
        for (i, r, e), (kind, s, pol) in self.sinks().items():
            p = 0 if self.polarity_naive else self.cross_par(s, self.Wlast + 1)
            sk[(self.Xp(i) + self.wc - 1, self.Yp(r), e)] = (kind, s, pol ^ p)
        return sk

    def Phi_port(self, i, r, e):
        return self.H * (i - C0 + 1) + self.V * (r - R0 + 1) + (self.D if e == "S" else 0)


# ---------------------------------------------------------------- checker (physical grid)

def tile_ports(pcat, typ):
    """[(dx, dy, edge)] inputs and outputs of a placed item"""
    if typ == "NAND":
        return [(0, 0, "W"), (0, 0, "S")], [(0, 0, "N")]
    if typ == "CROSS2":
        return [(0, 0, "W"), (0, 0, "S")], [(1, 0, "E"), (0, 1, "N")]
    p = pcat[typ]
    return [(0, 0, a) for a in sorted({a for a, _ in p})], [(0, 0, b) for b in sorted({b for _, b in p})]


def items_of(grid):
    """anchor -> (typ, role, cells)"""
    it = {}
    for c, (typ, role) in grid.items():
        if typ == "PART":
            continue
        cells = [c] if typ != "CROSS2" else [(c[0] + dx, c[1] + dy) for dx in (0, 1) for dy in (0, 1)]
        it[c] = (typ, role, cells)
    for c, (typ, role) in grid.items():
        if typ == "PART":
            assert role in it and it[role][0] == "CROSS2" and c in it[role][2], ("orphan block part", c)
    return it


def check3(grid, sources, sinks, pcat, n, gates, outs, xs, lay=None, ring=True):
    """propagate (value, spacer, P) through the physical items using only tile semantics and adjacency"""
    it = items_of(grid)
    owner = {}
    for a, (typ, role, cells) in it.items():
        for c in cells:
            assert c not in owner, ("overlap", c)
            owner[c] = a
    pin, pout = {}, {}                            # (X, Y, e) -> anchor
    for a, (typ, role, cells) in it.items():
        ins, os_ = tile_ports(pcat, typ)
        for dx, dy, e in ins:
            pin[(a[0] + dx, a[1] + dy, e)] = a
        for dx, dy, e in os_:
            pout[(a[0] + dx, a[1] + dy, e)] = a
    # structure: every input has exactly one driver, every output one consumer
    for (x, y, e), a in pin.items():
        di, dr = NEIGH[e]
        fn = (x + di, y + dr, OPP[e]) in pout
        fs = (x, y, e) in sources
        assert fn + fs == 1, f"input {(x, y, e)} of {it[a][:2]}: neighbour {fn}, source {fs}"
    for (x, y, e), a in pout.items():
        di, dr = NEIGH[e]
        tn = (x + di, y + dr, OPP[e]) in pin
        ts = (x, y, e) in sinks
        assert tn + ts == 1, f"output {(x, y, e)} of {it[a][:2]}: neighbour {tn}, sink {ts}"
    for k in sources:
        assert k in pin, ("source not at an input port", k)
    nd = pcat["NAND"]
    val = cvp_eval(n, gates, xs)
    sig = {k: (v, sp, 1) for k, (lab, v, sp) in sources.items()}
    need = {a: [(a[0] + dx, a[1] + dy, e) for dx, dy, e in tile_ports(pcat, it[a][0])[0]] for a in it}
    ready = [a for a in it if all(p in sig for p in need[a])]
    done = set()
    res = dict(R_viol=[], tile_cond=[], spacer_viol=[], slot_mismatch=[], P_mod=[], sink={}, nand=0, ret=0,
               maxP=0, bound_viol=[], exact_viol=[], slack_nand=[], slack_ret=[], port_sig={}, cross=0)
    while ready:
        a = ready.pop()
        if a in done:
            continue
        done.add(a)
        typ, role, cells = it[a]
        for p in need[a]:
            res["port_sig"][p] = sig[p]
        outv = {}
        if typ == "NAND":
            PW, PS = sig[(a[0], a[1], "W")][2], sig[(a[0], a[1], "S")][2]
            sl = {}
            for e in ("W", "S"):
                v, sp, P = sig[(a[0], a[1], e)]
                p = nd["pi" + e]
                sl[e] = (v ^ p, sp ^ p, P + nd["a" + e])
            (vw, sw, pw), (vs, ss, ps) = sl["W"], sl["S"]
            if pw > ps and sw != 0 or ps > pw and ss != 0 or pw == ps and sw == 1 and ss == 1:
                res["R_viol"].append((a, role, sl))
            if ss != 0 or ps < pw:
                res["tile_cond"].append((a, role, PS - PW))
            g, gs = 1 - (vw & vs), 1 - (sw & ss)
            if gs != 1:
                res["spacer_viol"].append((a, role))
            Pg = max(pw, ps) + 1
            outv[(a[0], a[1], "N")] = (g ^ nd["piO"], gs ^ nd["piO"], Pg + nd["gO"])
            kind, j = role
            ga, gb = min(gates[j]), max(gates[j])
            if kind == "gate":
                res["nand"] += 1
                res["slack_nand"].append(ps - pw)
                if (vw, sw, vs, ss) != (val[ga], 1, val[gb], 0):
                    res["slot_mismatch"].append((a, role, sl))
            else:
                res["ret"] += 1
                res["slack_ret"].append(ps - pw)
                if (vw, sw, vs, ss) != (val[gb], 1, 1, 0):
                    res["slot_mismatch"].append((a, role, sl))
                if lay is not None and lay.Pk(j) is not None:
                    if PS != lay.Pk(j) or not lay.target(j) <= PS <= lay.target(j) + 14:
                        res["exact_viol"].append((a, j, "Pk"))
        else:
            if typ == "CROSS2":
                res["cross"] += 1
            ins, os_ = tile_ports(pcat, typ)
            pos_of = {e: (a[0] + dx, a[1] + dy) for dx, dy, e in ins + os_}
            for (a_, b_), (lat, par) in pcat[typ].items():
                v, sp, P = sig[(pos_of[a_][0], pos_of[a_][1], a_)]
                outv[(pos_of[b_][0], pos_of[b_][1], b_)] = (v ^ par, sp ^ par, P + lat)
        for (x, y, e), s_ in outv.items():
            if s_[2] % 3 != 1:
                res["P_mod"].append((a, e))
            res["maxP"] = max(res["maxP"], s_[2])
            if (x, y, e) in sinks:
                res["sink"][sinks[(x, y, e)]] = s_
                continue
            di, dr = NEIGH[e]
            key = (x + di, y + dr, OPP[e])
            sig[key] = s_
            b = pin[key]
            if all(p in sig for p in need[b]):
                ready.append(b)
    assert len(done) == len(it), f"not every item evaluated ({len(done)} of {len(it)}): a cycle or a gap"
    if lay is not None:
        mo = lay.main_of()
        for (x, y, e), (v, sp, P) in res["port_sig"].items():
            a = pin[(x, y, e)]
            if a not in mo or (x, y) != a:
                continue
            typ, role, _ = it[a]
            if role[0] in ("const", "rcopy", "ocopy"):
                continue
            if role[0] == "ret" and e == "S" or role[0] == "gate" and e == "S" and lay.has_ret(role[1]):
                continue
            if role[0] == "cross" and e == "S" and role[2][0] == "k":
                continue
            if role[0] == "inW":
                continue
            i, r = mo[a]
            phi = lay.Phi_port(i, r, e)
            if P > phi + 1:
                res["bound_viol"].append(((x, y, e), P, phi))
        for j in range(lay.m):
            if lay.has_ret(j) and lay.Pk(j) is not None:
                PS = res["port_sig"][(lay.Xp(lay.c(j)), lay.Yp(lay.R(j)), "S")][2]
                if PS != lay.Pk(j) + lay.k["delta"]:
                    res["exact_viol"].append(((lay.c(j), lay.R(j)), j, "NAND S"))
    res["adj"] = adjacency3(grid, sources, sinks, pcat, ring=ring)
    res["out_val"] = {}
    for key, s_ in res["sink"].items():
        if key[0] == "out":
            res["out_val"][key[1]] = s_[0] ^ key[2]
    res["outputs_ok"] = sorted(res["out_val"]) == sorted(outs) and all(res["out_val"][o] == val[o] for o in outs)
    res["val"] = val
    return res


def straight(typ, d):
    """a straight wire tile along direction d ('WE' or 'SN'); a const tile is the straight S->N wire of
    the block harness with its frozen source"""
    return typ == "WIRE_WE" if d == "WE" else typ in ("WIRE_SN", "CONST")


def adjacency3(grid, sources, sinks, pcat, ring=True):
    """A0-A4 of certify_local3 on the physical grid; P (the certified placement of the block,
    tiles_cross2.md) and A5 (the empty ring, if ring)"""
    v = {k: [] for k in ("A0", "A1", "A2", "A3", "A4", "P", "A5")}
    it = items_of(grid)
    owner = {}
    for a, (typ, role, cells) in it.items():
        for c in cells:
            owner[c] = a
    port = {}
    for a, (typ, role, cells) in it.items():
        ins, os_ = tile_ports(pcat, typ)
        for dx, dy, e in ins:
            port[(a[0] + dx, a[1] + dy, e)] = "in"
        for dx, dy, e in os_:
            port[(a[0] + dx, a[1] + dy, e)] = "out"
    for c, a in owner.items():
        typ = it[a][0]
        name = CNAME.get(typ)
        kc = KEEP_CLEAR.get(name, {"edges": [], "corner": []})
        for e in "WESN":
            di, dr = NEIGH[e]
            nb = (c[0] + di, c[1] + dr)
            mine = port.get((c[0], c[1], e))
            if nb in owner:
                if owner[nb] == a:
                    continue                                   # inside a block
                th = port.get((nb[0], nb[1], OPP[e]))
                if not (mine is None and th is None or {mine, th} == {"in", "out"}):
                    v["A0"].append((c, e, typ, it[owner[nb]][0]))
                if e in kc["edges"]:
                    v["A1"].append((c, e, typ, it[owner[nb]][0]))
            else:
                if mine == "in" and (c[0], c[1], e) not in sources:
                    v["A0"].append((c, e, typ, "open input"))
                if mine == "out" and (c[0], c[1], e) not in sinks:
                    v["A0"].append((c, e, typ, "open output"))
                if mine == "out" and name in CONTRACT and CONTRACT[name].get("open_output") is False:
                    v["A3"].append((c, e, typ))
        for cn in kc["corner"]:
            dx = 1 if "E" in cn else -1
            dy = 1 if "N" in cn else -1
            nb = (c[0] + dx, c[1] + dy)
            if nb in owner:
                kc2 = KEEP_CLEAR.get(CNAME.get(it[owner[nb]][0]), {"corner": []})
                opp = ("N" if dy < 0 else "S") + ("W" if dx > 0 else "E")
                if opp in kc2["corner"]:
                    v["A2"].append((c, nb))
    for (x, y, e), (lab, _, _) in sources.items():
        typ = it[owner[(x, y)]][0]
        if lab in ("one", "zero"):
            if not (typ == "CONST" and e == "S"):
                v["A4"].append(((x, y, e), lab, typ, "constant not in a CONST tile"))
        elif not (typ == "WIRE_WE" and e == "W" or typ == "WIRE_SN" and e == "S"):
            v["A4"].append(((x, y, e), lab, typ))
    # the block: port neighbours are straight wires in the port direction (its certified harness);
    # non-port edge cells face an empty cell or a straight wire parallel to that edge (tiles_cross2.md);
    # with the ring switch, every other cell of the one-cell ring is empty
    for a, (typ, role, cells) in it.items():
        if typ != "CROSS2":
            continue
        x0, y0 = a
        tp = lambda c: it[owner[c]][0] if c in owner else None
        for c, d in (((x0 - 1, y0), "WE"), ((x0 + 2, y0), "WE"), ((x0, y0 - 1), "SN"), ((x0, y0 + 2), "SN")):
            if not straight(tp(c), d):
                v["P"].append((a, "port neighbour", c, tp(c)))
        for c, d in (((x0 - 1, y0 + 1), "SN"), ((x0 + 2, y0 + 1), "SN"), ((x0 + 1, y0 - 1), "WE"), ((x0 + 1, y0 + 2), "WE")):
            t_ = tp(c)
            if t_ is not None and not straight(t_, d):
                v["P"].append((a, "non-port edge", c, t_))
        if ring:
            ports_nb = {(x0 - 1, y0), (x0 + 2, y0), (x0, y0 - 1), (x0, y0 + 2)}
            for dx in range(-1, 3):
                for dy in range(-1, 3):
                    c = (x0 + dx, y0 + dy)
                    if 0 <= dx <= 1 and 0 <= dy <= 1 or c in ports_nb:
                        continue
                    if c in owner:
                        v["A5"].append((a, c, tp(c)))
    return v


def verdict3(res, m, nret, ring=True):
    adj = res.get("adj", {})
    keys = ("A0", "A1", "A2", "A3", "A4", "P") + (("A5",) if ring else ())
    return (not any(adj.get(k) for k in keys) and not res["R_viol"] and not res["tile_cond"]
            and not res["spacer_viol"] and not res["slot_mismatch"] and not res["P_mod"] and not res["bound_viol"]
            and not res["exact_viol"] and res["outputs_ok"] and res["nand"] == m and res["ret"] == nret)


def run3(n, gates, outs, xs, pcat, check_pcat=None, ring=True, **kw):
    lay = Layout3(n, gates, outs, xs, pcat, ring=ring, **kw)
    g = lay.pgrid()
    res = check3(g, lay.psources(), lay.psinks(), check_pcat or pcat, n, gates, outs, xs, lay=lay, ring=ring)
    return lay, g, res


def nret_of(lay):
    return sum(lay.has_ret(j) for j in range(lay.m))


def pstats(lay, g):
    types = {}
    for typ, _ in g.values():
        types[typ] = types.get(typ, 0) + 1
    xs_ = [c[0] for c in g]
    ys_ = [c[1] for c in g]
    return dict(width=max(xs_) - min(xs_) + 1, height=max(ys_) - min(ys_) + 1, cells=len(g), types=types,
                blocks=types.get("CROSS2", 0))


def random_pcat(rng):
    r3 = lambda lo, hi, off: rng.choice([x for x in range(lo, hi + 1) if x % 3 == off])
    aW, aS = sorted((r3(4, 40, 1), r3(4, 40, 1)))
    return phys_cat(aW=aW, aS=aS, gO=r3(4, 40, 1), cp=r3(12, 36, 0), xw=r3(30, 90, 0), xs=r3(30, 90, 0))


# ---------------------------------------------------------------- tests

def tests(n_seeds=2000):
    pc0 = phys_cat()
    for ring in (True, False):
        lay = Layout3(2, [(0, 1)], [2], [0, 0], pc0, ring=ring)
        out(f"== potential, real catalogue + real block (W->E {BLOCK_WE[0]} NOT, S->N {BLOCK_SN[0]} NOT), ring "
            f"{'on (wc 3)' if ring else 'off (wc 2)'}, wb 2 ==")
        out(f"  e {lay.k['e']}, delta {lay.k['delta']}, K {lay.k['K']}; H {lay.H}, V {lay.V}, D {lay.D} "
            f"(growth per gate 3H + 6V = {3 * lay.H + 6 * lay.V} hops)")
    out("")
    out("== hand-written circuits, every input assignment, ring on and off ==")
    for ring in (True, False):
        for name, (n, gates, outs, f) in hand_circuits().items():
            oks, slk, slr = [], [], []
            for xs in itertools.product((0, 1), repeat=n):
                lay, g, res = run3(n, gates, outs, list(xs), pc0, ring=ring)
                okf = [res["out_val"][o] for o in outs] == f(list(xs))
                oks.append(verdict3(res, len(gates), nret_of(lay), ring) and okf)
                slk += res["slack_nand"]
                slr += res["slack_ret"]
            st = pstats(lay, g)
            pv = {k: len(v) for k, v in res["adj"].items() if v}
            out(f"  ring {'on ' if ring else 'off'} {name:11s}: n {n}, m {len(gates)}, ok {sum(oks)}/{len(oks)}; physical "
                f"{st['width']} x {st['height']}, {st['cells']} cells, {st['blocks']} blocks, {st['types'].get('COPY_SN', 0)} "
                f"COPY_SN, {nret_of(lay)} retimers; min lateness S - W: NAND {min(slk)}, retimer "
                f"{min(slr) if slr else '-'}; max P {res['maxP']}; rule hits {pv or 'none'}")
            if ring:
                assert all(oks), name
            save()
    # logspace cell function = the expansion
    out("")
    out("== pcell(X, Y) from counters equals the expanded grid (every cell of the bounding box) ==")
    for name, (n, gates, outs, f) in hand_circuits().items():
        for ring in (True, False):
            lay = Layout3(n, gates, outs, [0] * n, pc0, ring=ring)
            g = lay.pgrid()
            xs_ = [c[0] for c in g]
            ys_ = [c[1] for c in g]
            bad = 0
            tot = 0
            for X in range(min(xs_) - 2, max(xs_) + 3):
                for Y in range(min(ys_) - 2, max(ys_) + 3):
                    tot += 1
                    pc_ = lay.pcell(X, Y)
                    gv = g.get((X, Y))
                    if pc_ is not None and pc_[0] == "PART":
                        i, sx, r, sy = lay.inv(X, Y)
                        pc_ = ("PART", (lay.Xp(i), lay.Yp(r)))
                    bad += pc_ != gv
            out(f"  {name:11s} ring {'on ' if ring else 'off'}: {tot} cells compared, {bad} differ")
            assert bad == 0
    save()
    out("")
    out(f"== {n_seeds} random circuits (n 2..6, m 5..30, random catalogue and block latencies per seed, random "
        f"inputs, ring on) ==")
    t0 = time.time()
    tot = dict(ok=0, nand=0, ret=0, cross=0, minN=10 ** 9, minR=10 ** 9, big=None, maxP=0, tap1=0, pol1=0)
    fails = []
    for seed in range(n_seeds):
        rng = random.Random(seed)
        n, m = rng.randrange(2, 7), rng.randrange(5, 31)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        pc = random_pcat(rng)
        lay, g, res = run3(n, gates, outs, xs, pc, ring=True)
        ok = verdict3(res, m, nret_of(lay), True)
        tot["ok"] += ok
        if not ok:
            fails.append(seed)
        tot["nand"] += res["nand"]
        tot["ret"] += res["ret"]
        tot["cross"] += res["cross"]
        tot["minN"] = min([tot["minN"]] + res["slack_nand"])
        tot["minR"] = min([tot["minR"]] + res["slack_ret"])
        tot["maxP"] = max(tot["maxP"], res["maxP"])
        tot["tap1"] += sum(1 for t, r in g.values() if r[0] == "tpad" and r[2] == 1)
        tot["pol1"] += sum(1 for k, v in lay.psinks().items() if v[2] == 0)
        st = pstats(lay, g)
        if tot["big"] is None or st["cells"] > tot["big"][2]:
            tot["big"] = (st["width"], st["height"], st["cells"], n, m, st["blocks"], res["maxP"])
        if seed % 200 == 199:
            print(f"   ... {seed + 1} seeds, {tot['ok']} ok, {time.time() - t0:.0f} s", flush=True)
    out(f"  pass {tot['ok']}/{n_seeds} (failing seeds {fails[:10]}); NAND tiles {tot['nand']}, retimers {tot['ret']}, "
        f"blocks {tot['cross']}; taps behind an odd number of crossings (WIRE_SN padding) {tot['tap1']}; read-outs "
        f"with flipped polarity {tot['pol1']}")
    out(f"  min slot lateness S - W: NANDs {tot['minN']}, retimers {tot['minR']} hops (>= 0 needed); max P {tot['maxP']}")
    b = tot["big"]
    out(f"  largest physical grid {b[0]} x {b[1]} (n {b[3]}, m {b[4]}): {b[2]} non-empty cells, {b[5]} blocks; max P "
        f"{b[6]}  ({time.time() - t0:.0f} s)")
    save()
    assert tot["ok"] == n_seeds


def ring_off_census(n_seeds=300):
    out("")
    out(f"== ring switch off (wc 2): {n_seeds} random circuits, real catalogue; semantics and timing must pass, the "
        f"placement rule P is reported ==")
    pc0 = phys_cat()
    sem = 0
    hits = {}
    for seed in range(n_seeds):
        rng = random.Random(50_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 25)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        lay, g, res = run3(n, gates, outs, xs, pc0, ring=False)
        res2 = dict(res)
        res2["adj"] = {k: v for k, v in res["adj"].items() if k not in ("P", "A5")}
        sem += verdict3(res2, m, nret_of(lay), False)
        for h in res["adj"]["P"]:
            key = (h[1], h[3])
            hits[key] = hits.get(key, 0) + 1
    out(f"  semantics, timing, A0-A4: pass {sem}/{n_seeds}; placement-rule hits by kind (what faces the block): "
        + ", ".join(f"{k[0]} {k[1]} {v}" for k, v in sorted(hits.items(), key=lambda x: -x[1])))
    save()


def mutations(n_try=200):
    out("")
    out(f"== mutations ({n_try} random circuits each, random catalogue and block latencies, ring on; each must be "
        f"detected) ==")
    det, app = {}, {}

    def note(k, applicable, detected):
        app[k] = app.get(k, 0) + applicable
        det[k] = det.get(k, 0) + (applicable and detected)

    for seed in range(n_try):
        rng = random.Random(10_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 25)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        pc = random_pcat(rng)
        base = Layout3(n, gates, outs, xs, pc)
        g0 = base.pgrid()
        rets = [j for j in range(m) if base.has_ret(j)]
        bad = lambda res, lay: not verdict3(res, m, nret_of(lay), True)
        if rets:
            j = rng.choice(rets)
            lay, g, res = run3(n, gates, outs, xs, pc, const_override={j: 1})
            note("constant of one retimer = 1 tile", 1, bad(res, lay) and res["tile_cond"] != [])
        j = rng.randrange(m)
        try:
            lay, g, res = run3(n, gates, outs, xs, pc, copy_drop=j)
            used = (n + j) in outs or any(n + j in gg for gg in gates)
            note("one output copy tile -> plain wire", used, bad(res, lay))
        except AssertionError:
            note("one output copy tile -> plain wire", 1, True)
        nbl = sum(1 for t, _ in g0.values() if t == "CROSS2")
        for e, nm in ((("W", "E"), "block W->E parity flipped in the checker"),
                      (("S", "N"), "block S->N parity flipped in the checker")):
            pc2 = {k: dict(v) for k, v in pc.items()}
            lat, par = pc[("CROSS2")][e]
            pc2["CROSS2"][e] = (lat, 1 - par)
            lay, g, res = run3(n, gates, outs, xs, pc, check_pcat=pc2)
            note(nm, nbl > 0, bad(res, lay))
        # a slower block than the layout was built for (exactness at the retimer / bound)
        pc3 = {k: dict(v) for k, v in pc.items()}
        pc3["CROSS2"][("S", "N")] = (pc["CROSS2"][("S", "N")][0] + 3, pc["CROSS2"][("S", "N")][1])
        lay, g, res = run3(n, gates, outs, xs, pc, check_pcat=pc3)
        kcross = any(r[0] == "cross" and r[2][0] == "k" for t, r in g0.values() if t == "CROSS2")
        note("block S->N 3 hops slower than the layout assumes (a constant crosses)", kcross, bad(res, lay))
        taps = [(r[1], r[0]) for t, r in g0.values() if r[0] == "tpad"]
        tp = [(base.cell(*c)[1][1], c[0]) for c, p in [(r[1], r[2]) for t, r in g0.values() if r[0] == "tpad"]]
        if tp:
            s, i = rng.choice(tp)
            lay, g, res = run3(n, gates, outs, xs, pc, pad_flip=(s, i))
            note("one tap padding of the wrong kind (bus parity ignored)", 1, bad(res, lay))
        pol = [s for k, (kind, s, p) in base.psinks().items() if base.cross_par(s, base.Wlast + 1)]
        if pol:
            lay, g, res = run3(n, gates, outs, xs, pc, polarity_naive=True)
            outodd = [s for s in pol if s in outs]
            # an odd-crossing read-out is wrong under naive polarity; an unused sink carries no claim
            note("read-out polarity without the crossings (odd output bus)", bool(outodd), bad(res, lay))
        if rets:
            j = rng.choice(rets)
            key = (base.c(j), base.y0(j), "S")              # abstract key, mapped by psources()
            lay, g, res = run3(n, gates, outs, xs, pc, src_flip=key)
            note("one constant source spacer flipped", 1, bad(res, lay))
        # ring / placement: a wire put into an empty ring cell of one block
        bl = [c for c, (t, r) in g0.items() if t == "CROSS2"]
        if bl:
            a = rng.choice(bl)
            free = [(a[0] + dx, a[1] + dy) for dx in range(-1, 3) for dy in range(-1, 3)
                    if not (0 <= dx <= 1 and 0 <= dy <= 1) and (a[0] + dx, a[1] + dy) not in g0
                    and (dx, dy) not in ((-1, 0), (2, 0), (0, -1), (0, 2))]
            c = rng.choice(free)
            for typ in ("WIRE_WE", "WIRE_SN"):
                g2 = dict(g0)
                g2[c] = (typ, ("dummy",))
                adj = adjacency3(g2, base.psources(), base.psinks(), pc, ring=True)
                note(f"a {typ} in an empty ring cell (A5)", 1, adj["A5"] != [])
                adj = adjacency3(g2, base.psources(), base.psinks(), pc, ring=False)
                # without the ring only the certified placement P and A0 apply: report, not required
                note(f"INFO: same, ring off: caught by A0/P", 1, bool(adj["A0"] or adj["P"]))
            # a TURN_SE in place of the straight wire that feeds the block's W port (port neighbour)
            w = (a[0] - 1, a[1])
            if g0.get(w, (None,))[0] == "WIRE_WE":
                g2 = dict(g0)
                g2[w] = ("FANOUT", ("dummy",))
                adj = adjacency3(g2, base.psources(), base.psinks(), pc, ring=True)
                note("block W port fed by a non-straight tile (P)", 1, adj["P"] != [])
        ks = [c_ for c_, (t, _) in g0.items() if t == "CONST"]
        if ks:
            c_ = rng.choice(ks)
            g2 = dict(g0)
            g2[(c_[0], c_[1] - 1)] = ("WIRE_WE", ("dummy",))
            adj = adjacency3(g2, base.psources(), base.psinks(), pc)
            note("a tile under a constant tile (A1)", 1, adj["A1"] != [])
        if rets:
            j = rets[0]
            lay, g, res = run3(n, gates, outs, xs, pc, const_override={j: base.N(j) - 1})
            note("INFO: one constant one tile shorter", 1, bad(res, lay))
    for k in app:
        out(f"  {k:64s}: detected {det[k]} of {app[k]} applicable")
    save()
    return det, app


def growth():
    out("")
    out("== growth (real catalogue, ring on): input chain gate j = NAND(x_j, g_{j-1}), deep chain gate j = "
        "NAND(g_{j-1}, g_{j-2}) ==")
    pc = phys_cat()
    for kind in ("input chain", "deep chain"):
        for m in (5, 10, 20, 40):
            if kind == "input chain":
                n = m + 1
                gates = [(0, 1)] + [(j + 1, n + j - 1) for j in range(1, m)]
                xs = [1] * n
            else:
                n = 2
                gates = [(0, 1), (0, 2)] + [(n + j - 1, n + j - 2) for j in range(2, m)]
                xs = [1, 0]
            lay, g, res = run3(n, gates, [n + m - 1], xs, pc)
            st = pstats(lay, g)
            out(f"  {kind:11s} m {m:3d}: physical {st['width']:4d} x {st['height']:5d} = {st['width'] * st['height']:8d} "
                f"cells, {st['cells']:6d} non-empty, {st['blocks']} blocks, max P {res['maxP']:6d}, "
                f"ok {verdict3(res, m, nret_of(lay))}")
    save()


# ---------------------------------------------------------------- the real block and island instantiation

CACHE = os.path.join(tempfile.gettempdir(), "layout3-block-cache.json")   # plain numbers only (JSON)


def real_block():
    """block #1 of tiles_cross2 (search about 1 min, the result is cached in the system temp dir).
    tiles_cross2.out appends to its own output file, so it is silenced here."""
    TC2.out = lambda s="": None
    G, outn = TC2.gadget(3, 3)
    import numpy as np
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as fh:
            d = json.load(fh)
        t = np.array(d["t"])
        ends = {k: (v[0], [np.array(p) for p in v[1]]) for k, v in d["ends"].items()}
    else:
        ok, G, outn = TC2.probe_snap_goal("2x2", 20, (3, 3), r_ok=0.3, n_t=25, budget=120, out_=lambda s="": None)
        t, w, ends = ok[TC2.KEEP]
        with open(CACHE, "w", encoding="utf-8") as fh:
            json.dump(dict(t=[float(x) for x in t],
                           ends={k: [v[0], [[float(a) for a in p] for p in v[1]]] for k, v in ends.items()}), fh)
    tl = TC2.assemble(G, outn, t, ends, name="cross 2x2 #1", cells=(2, 2), port_cells=BLOCK_PC)
    assert np.allclose(tl.t, (12.56805081, 12.00005081), atol=1e-4), tl.t
    return tl


def real_tiles3():
    """catalogue tiles under the names of certify_local3 (so the fixed thresholds apply by name)"""
    from certify_local3 import build_catalogue
    import tiles_cross as TC
    TC.out = lambda s="": None
    cat = build_catalogue()
    tl = {"WIRE_WE": cat["wire W->E"], "WIRE_SN": cat["wire S->N"], "TURN_WN": cat["turn W->N"],
          "TURN_SE": cat["turn S->E"], "FANOUT": cat["fan-out W->E,N"], "COPY_SN": cat["parity S->N"],
          "NAND": cat["NAND"], "CONST one": cat["const one"], "CONST zero": cat["const zero"]}
    return tl


TYPE_NAME = {"WIRE_WE": "wire W->E", "WIRE_SN": "wire S->N", "TURN_WN": "turn W->N", "TURN_SE": "turn S->E",
             "FANOUT": "fan-out W->E,N", "COPY_SN": "parity S->N", "NAND": "NAND", "CROSS2": "cross 2x2 #1"}


def fast_class():
    """ClockedConst whose finish skips the dense float J matrix (not used by the ideal trace or by the
    local certificate here) and finds the closest pair with a k-d tree"""
    from compose_inv import ClockedConst
    import numpy as np
    from scipy.spatial import cKDTree

    class C(ClockedConst):
        def finish(self, cycles):
            n = len(self.nm)
            P = np.array(self.pos)
            d, _ = cKDTree(P).query(P, k=2)
            self.dmin = float(d[:, 1].min())
            assert self.dmin >= 0.7, self.dmin
            self.J = None
            self.inputs = sorted({self.copy.get(x, x) for k, x in enumerate(self.nm) if self.fn[k] is None})
            self.inputs = [x for x in self.inputs if x not in self.CONST]
            self.cycles = cycles
            self.steps = []
            for _ in range(cycles):
                self.steps += list(self.schedule)
            for k in range(n):
                same = [x for x in self.ins[k] if self.lat[self.idx[x]] == self.lat[k]]
                assert not same or len(self.ins[k]) == 1
            self.depth = {}
            for k in range(n):
                self._d(k)
    return C


def snap4(lay, g, tl, blk):
    """island network of the physical grid: names t<X>_<Y>_<island>; sources src_<X>_<Y>_<edge>"""
    import numpy as np
    import tiles
    from certify_gates import ANG
    C = fast_class()
    R = tiles.R_FIELD
    c = C(alpha=tiles.ALPHA, E=tiles.E_FIELD, R=R, angles=ANG,
          schedule=[("B", -R), ("A", tiles.E_FIELD), ("C", -R), ("B", tiles.E_FIELD), ("A", -R), ("C", tiles.E_FIELD)])
    srcs = lay.psources()
    it = items_of(g)
    tile_at, pc_at = {}, {}
    for a, (typ, role, cells) in it.items():
        if typ == "CROSS2":
            tile_at[a], pc_at[a] = blk, BLOCK_PC
        elif typ == "CONST":
            lab = srcs[(a[0], a[1], "S")][0]
            tile_at[a], pc_at[a] = tl["CONST " + lab], {e: (0, 0) for e in "WSEN"}
        else:
            tile_at[a], pc_at[a] = tl[typ], {e: (0, 0) for e in "WSEN"}
    owner = {}
    for a, t in tile_at.items():
        for e, nm in t.outs.items():
            p = pc_at[a][e]
            owner[(a[0] + p[0], a[1] + p[1], e)] = f"t{a[0]}_{a[1]}_{nm}"
    OWN_OUT.clear()
    OWN.clear()
    OWN_K.clear()
    for a, t in tile_at.items():
        if getattr(t, "frozen", None):
            OWN_K.add((a[0], a[1], "S"))
    for (x, y, e), nm in owner.items():
        OWN_OUT[(x, y, e)] = nm
        di, dj = NEIGH[e]
        OWN[(x + di, y + dj, OPP[e])] = nm
    cell_of = {}
    for a, t in tile_at.items():
        for e in t.ins:
            p = pc_at[a][e]
            ci, cj = a[0] + p[0], a[1] + p[1]
            di, dj = NEIGH[e]
            key = (ci + di, cj + dj, OPP[e])
            if key not in owner:
                assert (ci, cj, e) in srcs, ("unconnected input without a source", (ci, cj, e))
                nm = f"src_{ci}_{cj}_{e}"
                c.add(nm, "A", np.array([ci * tiles.S, cj * tiles.S]) + tiles.PORT[e], copy_of=srcs[(ci, cj, e)][0])
                owner[key] = nm
                cell_of[nm] = a
    for a, t in tile_at.items():
        off = np.array([a[0] * tiles.S, a[1] * tiles.S])
        fz = getattr(t, "frozen", {})
        for nm in t.order:
            cls, pos, fn, ins = t.isl[nm]
            full = f"t{a[0]}_{a[1]}_{nm}"
            cell_of[full] = a
            if nm in fz:
                c.add(full, cls, off + pos, copy_of=fz[nm])
                continue
            rins = []
            for x in ins:
                if x.startswith("@"):
                    e = x[1:]
                    p = pc_at[a][e]
                    di, dj = NEIGH[e]
                    rins.append(owner[(a[0] + p[0] + di, a[1] + p[1] + dj, OPP[e])])
                else:
                    rins.append(f"t{a[0]}_{a[1]}_{x}")
            c.add(full, cls, off + pos, fn=fn, ins=rins)
    return c, cell_of, tile_at


def cross_clear(c, cell_of):
    """closest pair of islands in different cells (items) that are not hop neighbours"""
    import numpy as np
    from scipy.spatial import cKDTree
    P = np.array(c.pos)
    tr = cKDTree(P)
    best = (np.inf, None)
    for a, b in tr.query_pairs(2.5):
        if cell_of[c.nm[a]] == cell_of[c.nm[b]] or c.nm[a] in c.ins[b] or c.nm[b] in c.ins[a]:
            continue
        d = float(np.linalg.norm(P[a] - P[b]))
        if d < best[0]:
            best = (d, (c.nm[a], c.nm[b]))
    return best


def trace_paths3(t):
    return L2.trace_paths(t)


def inst_interface3(tl, blk):
    out("== real tiles: interface read back by hop tracing (certify_local3 catalogue + tiles_cross2 block #1) ==")
    pc = phys_cat()
    ok = True
    from certify_gates import ID
    for typ, t in tl.items():
        if typ.startswith("CONST"):                   # frozen island k at the S port -> N port
            nm, hops, par = t.outs["N"], 0, 0
            while t.isl[nm][3]:
                hops += 1
                par ^= 0 if t.isl[nm][2] is ID else 1
                nm = t.isl[nm][3][0]
            got = {("S", "N"): (hops, par)}
            same = got == pc["CONST"] and t.isl[nm][1].tolist() == list(__import__("tiles").PORT["S"])
            out(f"  {typ:10s}: {got}, frozen island at the S port; equals the physical catalogue: {same}")
            ok &= same
            continue
        tp = trace_paths3(t)
        if typ == "NAND":
            got = dict(aW=tp[("slot", "W")][0], aS=tp[("slot", "S")][0], gO=tp[("gate", "N")][0],
                       piW=tp[("slot", "W")][1], piS=tp[("slot", "S")][1], piO=tp[("gate", "N")][1])
            same = got == pc["NAND"]
        else:
            got = dict(tp)
            same = got == pc[typ]
        out(f"  {typ:10s}: {got}; equals the physical catalogue: {same}")
        ok &= same
    bp = TC2.tile_paths(blk)
    same = bp == {("W", "E"): BLOCK_WE, ("S", "N"): BLOCK_SN}
    out(f"  CROSS2    : {bp}, {len(blk.order)} islands, ports ins {blk.ins} outs {sorted(blk.outs)}; equals "
        f"BLOCK_WE / BLOCK_SN: {same}")
    ok &= same
    assert ok
    return ok


XOR = (2, [(0, 1), (0, 2), (1, 2), (3, 4)], [5])


def instantiate3(n, gates, outs, tl, blk, ring=True, pc=None):
    """snap the physical layout with the real tiles and the real block; spacer state from the closed form;
    compare the abstract (P, spacer, value) at every port island with phase_pos, compose_sched.spacers
    and the ideal trace, for every input; read-out against CVP"""
    from tiles_gate import chain_ends
    from compose_sched import spacers, set_spacer_state, phase_pos
    pc = pc or phys_cat()
    lay = Layout3(n, gates, outs, [0] * n, pc, ring=ring)
    g = lay.pgrid()
    t0 = time.time()
    c, cell_of, tile_at = snap4(lay, g, tl, blk)
    nt = tl["NAND"]
    slot_sp = {}
    for j in range(lay.m):
        a, b = lay.ops(j)
        X, Y = lay.Xp(lay.c(j)), lay.Yp(lay.R(j))
        if not lay.is_gate(a):
            slot_sp[f"t{X}_{Y}_" + nt.slots["early"]] = 1
        if not lay.is_gate(b):
            slot_sp[f"t{X}_{Y}_" + nt.slots["late"]] = 0
        if lay.has_ret(j):
            slot_sp[f"t{X}_{lay.Yp(lay.R(j) - 2)}_" + nt.slots["late"]] = 0
    for e in chain_ends(c):
        slot_sp.setdefault(e, 0)
    sp = spacers(c, slot_sp)
    set_spacer_state(c, sp)
    P = phase_pos(c)
    c.finish(cycles=max(math.ceil(v / 3) for v in P.values()) + 3)
    tb = time.time() - t0
    mism_P = mism_sp = mism_v = 0
    nports = 0
    readouts = {}
    pin = {}
    it = items_of(g)
    for a, (typ, role, cells) in it.items():
        for dx, dy, e in tile_ports(pc, typ)[0]:
            pin[(a[0] + dx, a[1] + dy, e)] = a
    t1 = time.time()
    for xs in itertools.product((0, 1), repeat=n):
        lx = Layout3(n, gates, outs, list(xs), pc, ring=ring)
        res = check3(g, lx.psources(), lx.psinks(), pc, n, gates, outs, list(xs), lay=lx, ring=ring)
        assert verdict3(res, lay.m, nret_of(lay), ring), "abstract check failed"
        assign = {f"x{k}": xs[k] for k in range(n)}
        assign.update({f"n{k}": 1 - xs[k] for k in range(n)})
        assign = {k: v for k, v in assign.items() if k in c.inputs}
        tr = c.ideal_trace(assign)
        last = {}
        for lat_ in "ABC":
            last[lat_] = max(t for t, (l_, h) in enumerate(c.steps) if l_ == lat_ and h > 0)
        fv = lambda nm: int(tr[last[c.lat[c.idx[nm]]]][c.idx[nm]])
        for (x, y, e), (v, s_, Pp) in res["port_sig"].items():
            src_nm = f"src_{x}_{y}_{e}"
            isl = (src_nm if src_nm in c.idx else f"t{x}_{y}_k" if (x, y, e) in OWN_K else OWN[(x, y, e)])
            nports += 1
            mism_P += P[isl] != Pp
            if not c.is_input(c.idx[isl]):
                mism_sp += sp[isl] != s_
                mism_v += fv(isl) != v
        for key, s_ in res["sink"].items():
            if key[0] == "out":
                (x, y, e) = [k for k, v in lx.psinks().items() if v == key][0]
                isl = OWN_OUT[(x, y, e)]
                readouts[xs] = (fv(isl) ^ key[2], cvp_eval(n, gates, xs)[key[1]])
    info = dict(lay=lay, g=g, islands=len(c.nm), ports=nports, mism_P=mism_P, mism_sp=mism_sp, mism_v=mism_v,
                readouts=readouts, cycles=c.cycles, build_s=tb, cmp_s=time.time() - t1, inputs=list(c.inputs))
    return c, sp, P, cell_of, tile_at, info


OWN = {}        # (X, Y, edge of the reading port) -> island name of the driving output port
OWN_OUT = {}    # (X, Y, edge) of an output port -> island name
OWN_K = set()   # S ports of const tiles (their frozen island k is the source)


def draw_layout(lay, g, fname):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    col = {"WIRE_WE": "#9ecae1", "WIRE_SN": "#a1d99b", "COPY_SN": "#31a354", "TURN_WN": "#fdae6b",
           "TURN_SE": "#fd8d3c", "FANOUT": "#e6550d", "NAND": "#de2d26", "CONST": "#756bb1", "CROSS2": "#636363"}
    xs_ = [c[0] for c in g]
    ys_ = [c[1] for c in g]
    W, Hh = max(xs_) - min(xs_) + 3, max(ys_) - min(ys_) + 3
    fig, ax = plt.subplots(figsize=(max(4, W * 0.32), max(6, Hh * 0.18)))
    for (x, y), (typ, role) in g.items():
        if typ == "PART":
            continue
        w = 2 if typ == "CROSS2" else 1
        ax.add_patch(Rectangle((x, y), w, w, facecolor=col.get(typ, "w"), edgecolor="k", lw=0.3))
        if typ in ("NAND", "CROSS2"):
            ax.text(x + w / 2, y + w / 2, "N" if typ == "NAND" else "X", ha="center", va="center", fontsize=6,
                    color="w")
    for (x, y, e), (lab, v, sp) in lay.psources().items():
        ax.plot(x + (0 if e == "W" else 0.5), y + (0.5 if e == "W" else 0), "k*", ms=4)
    ax.set_xlim(min(xs_) - 1, max(xs_) + 2)
    ax.set_ylim(min(ys_) - 1, max(ys_) + 2)
    ax.set_aspect("equal")
    ax.set_title("layout3 XOR, ring on: N NAND, X crossing block (2x2), purple constants, dark green COPY_SN",
                 fontsize=8)
    handles = [Rectangle((0, 0), 1, 1, facecolor=v) for v in col.values()]
    ax.legend(handles, list(col), fontsize=5, loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.savefig(fname, dpi=130, bbox_inches="tight")
    plt.close(fig)


def inst(ring=True, picture=True):
    tl = real_tiles3()
    blk = real_block()
    inst_interface3(tl, blk)
    out("")
    n, gates, outs = XOR
    out(f"== XOR at island level (gates {gates}, ring {'on' if ring else 'off'}) ==")
    lay = Layout3(n, gates, outs, [0] * n, phys_cat(), ring=ring)
    g = lay.pgrid()
    c, sp, P, cell_of, tile_at, info = instantiate3(n, gates, outs, tl, blk, ring=ring)
    st = pstats(lay, g)
    cl = cross_clear(c, cell_of)
    ro = info["readouts"]
    out(f"  physical {st['width']} x {st['height']}, {st['cells']} cells {st['types']}; islands {info['islands']}, "
        f"inputs {info['inputs']}, cycles {info['cycles']}  (build {info['build_s']:.0f} s)")
    out(f"  ports compared {info['ports']} (all 4 inputs): P mismatches {info['mism_P']}, spacer mismatches "
        f"{info['mism_sp']}, ideal value mismatches {info['mism_v']}; read-out (ideal trace, polarity applied) = "
        f"XOR for all inputs: {all(a == b for a, b in ro.values())} {ro}; min cross-cell clearance {cl[0]:.3f} "
        f"{cl[1]}  ({info['cmp_s']:.0f} s)")
    # block spacers: front at the block outputs
    bl = [a for a, (t, r, cl_) in items_of(g).items() if t == "CROSS2"]
    sps = []
    for a in bl:
        sps.append((a, sp[f"t{a[0]}_{a[1]}_" + blk.outs["E"]], sp[f"t{a[0]}_{a[1]}_" + blk.outs["N"]]))
    out(f"  block output spacers (E, N) per block, island network: {sps}")
    _, _, r0 = run3(n, gates, outs, [0] * n, phys_cat(), ring=ring)
    out("  block inputs (abstract checker): " + "; ".join(
        f"{a}: spacer W {r0['port_sig'][(a[0], a[1], 'W')][1]}, S {r0['port_sig'][(a[0], a[1], 'S')][1]}, "
        f"offset P(S) - P(W) = {r0['port_sig'][(a[0], a[1], 'S')][2] - r0['port_sig'][(a[0], a[1], 'W')][2]}"
        for a in sorted(bl)))
    save()
    if picture:
        draw_layout(lay, g, "layout3-xor.png")
        out("  picture: layout3-xor.png")
    return c, sp, P, cell_of, tile_at, info, tl, blk


# ---------------------------------------------------------------- the local certificate on every island

def load_fixed_hc(path="certify-local3-2026-12-09.txt"):
    """the fixed thresholds hc of certify_local3 (table at the end of its output file); hc as the
    exact rational of the printed binary64 value, in units of 1e-30"""
    from certify_exact import SC
    HC = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if " | hc " not in line:
                continue
            parts = [x.strip() for x in line.split(" | ")]
            typ, loc = parts[0], parts[1]
            hc = parts[2].split()[1]
            if hc == "None":
                continue
            HC[(typ, loc)] = int(Fr(float(hc)) * SC)
    return HC


def make_lc(c, sp, shift=0, base=None):
    """LocalCert2 for a large design: exact couplings only for pairs inside a patch (lazily, from a
    two-island ExactCert, the same arithmetic), far sum from the float couplings x (1 + 1e-6) + 1 unit.
    Labels exactly as LocalCert2 (structural sigma, phase_pos)."""
    import numpy as np
    from certify_exact import ExactCert, SC
    from certify_gates import ANG
    from certify_local import step_states
    from certify_local2 import LocalCert2, structural_sigma
    import compose_sched as cs

    class Stub:
        pass

    def stub(idx):
        s = Stub()
        s.nm = [c.nm[i] for i in idx]
        s.lat = [c.lat[i] for i in idx]
        s.pos = [c.pos[i] for i in idx]
        s.alpha, s.E, s.frozen, s.steps = c.alpha, c.E, c.frozen, c.steps[:6]
        return s

    X0 = ExactCert(stub([0, 1]), ANG, "dyadic")
    cache = {}

    class Row:
        def __init__(self, i, hi):
            self.i, self.hi = i, hi

        def __getitem__(self, j):
            key = (min(self.i, j), max(self.i, j))
            if key not in cache:
                X = ExactCert(stub([key[0], key[1]]), ANG, "dyadic")
                cache[key] = (X.Jl[0][1], X.Jh[0][1], X.Jl[1][0], X.Jh[1][0])
            v = cache[key]
            if self.i == key[0]:
                return v[1] if self.hi else v[0]
            return v[3] if self.hi else v[2]

    class LazyX:
        pass

    LX = LazyX()
    LX.Jl = type("M", (), {"__getitem__": lambda self, i: Row(i, False)})()
    LX.Jh = type("M", (), {"__getitem__": lambda self, i: Row(i, True)})()
    LX.frozen = X0.frozen
    LX.hdot = X0.hdot
    from certify_exact import exact_rational
    LX.steps = None

    POS = np.array(c.pos)
    AXV = {k: np.array([math.cos(math.radians(a)), math.sin(math.radians(a))]) for k, a in ANG.items()}
    AXA = np.array([AXV[l] for l in c.lat])

    class Far:
        last = (None, None)

        def __getitem__(self, k):
            if self.last[0] == k:
                return self.last[1]
            self.last = (k, self.row(k))
            return self.last[1]

        def row(self, k):
            rv = POS[k] - POS
            r = np.linalg.norm(rv, axis=1)
            r[k] = np.inf
            uk = AXV[c.lat[k]]
            a = rv @ uk
            b = np.sum(rv * AXA, axis=1)
            uu = AXA @ uk
            J = np.abs(c.alpha * (3 * a * b / r ** 5 - uu / r ** 3))
            return [int(x * SC * (1 + 1e-6)) + 1 for x in J]

    class LC(LocalCert2):
        def __init__(self):
            self.shift = shift
            self.base = base
            cc = c
            if shift:
                cc = copy.copy(c)
                cc.cycles = c.cycles + shift // 3
                cc.steps = c.steps + c.steps[:6] * (shift // 3)
            self.c = cc
            self.farmode = "hull"
            self.n = len(cc.nm)
            LX.steps = [(lat, exact_rational(h)) for lat, h in cc.steps]
            self.X = LX
            self.SS = step_states(cc)
            rep = {}
            self.rep = [rep.setdefault((lat, kind, tuple(b[cl] == "R" and a[cl] == "R" for cl in "ABC")), t)
                        for t, (lat, kind, b, a) in enumerate(self.SS)]
            self.trs = None
            self.pos = POS
            self.src = {k: cc.copy.get(cc.nm[k], cc.nm[k]) for k in range(self.n) if cc.is_input(k)}
            self.start = {k: (1 if cc.nm[k] in getattr(cc, "init_one", set()) else 0)
                          for k in range(self.n) if not cc.is_input(k)}
            self.Jabs = Far()
            self.hp = {}
            for lat, kind, b, a in self.SS:
                h = [hh for ll, hh in LX.steps if ll == lat and ((hh < 0) == (kind == "reset"))][0]
                for cl in "ABC":
                    v = h * LX.hdot[(cl, lat)][0] * SC
                    assert v.denominator == 1
                    self.hp[(lat, kind, cl)] = int(v)
            self.const = dict(getattr(cc, "CONST", {}))
            P0 = cs.phase_pos(cc)
            self.sig_meas = {nm: v for nm, v in sp.items()}
            self.sigma, self.incons = structural_sigma(cc, P0, self.start, self.const)
            self.sig_disagree = []
            self.P = {nm: (v + shift if not cc.is_input(cc.idx[nm]) else v) for nm, v in P0.items()}

        def patch(self, k, r):
            D = np.linalg.norm(self.pos - self.pos[k], axis=1)
            return [int(j) for j in np.nonzero(D <= r + 1e-9)[0]]

    return LC()


def lc_all(c, sp, cell_of, tile_at, tl, blk, R=3.0, check_pairs=24):
    """LC(k, 3) at shift 3 (absolute patches at shift 0) on every island, grouped by patch signature:
    one representative per signature class is certified, every member gets its own far sum. A sample of
    classes is re-certified at a second member and must agree."""
    import numpy as np
    from certify_exact import SC
    from certify_local import INF
    from certify_local3 import sig3
    t0 = time.time()
    L0 = make_lc(c, sp, 0)
    L3 = make_lc(c, sp, 3, base=L0)
    out(f"  labels: (S) inconsistent {L0.incons or 'none'}; structural sigma vs compose_sched spacers: "
        f"{sum(1 for nm, v in sp.items() if L0.sigma.get(nm) is not None and L0.sigma[nm] != v)} disagreements over "
        f"{sum(1 for nm in sp if L0.sigma.get(nm) is not None)} islands with a pre-arrival index")
    comp = [k for k in range(len(c.nm)) if not c.is_input(k)]
    groups = {}
    for k in comp:
        s_ = sig3(L3, k, R)
        free = L3.src_free(L3.patch(k, R))
        key = (s_, None if free else L3.P[c.nm[k]])
        groups.setdefault(key, []).append(k)
    out(f"  {len(comp)} computed islands, {len(groups)} patch-signature classes "
        f"({sum(1 for k in groups if k[1] is not None)} absolute)  ({time.time() - t0:.0f} s)")
    save()
    near = {}
    t1 = time.time()
    for i, k in enumerate(comp):                      # every island directly (no reuse across a class)
        v = L3.certify_island(k, R)
        v.pop("configs", None)
        near[k] = v
        if i % 500 == 499:
            print(f"   ... {i + 1}/{len(comp)} islands, {time.time() - t1:.0f} s", flush=True)
    out(f"  every computed island certified directly in {time.time() - t1:.0f} s")
    # consistency of the class argument: members of one signature class give the same near bounds
    dev = 0.0
    for key, ks in groups.items():
        v1 = near[ks[0]]
        for k in ks[1:]:
            v2 = near[k]
            for f in ("on", "off", "lower", "upper"):
                a, b = v1[f], v2[f]
                if a is None or b is None or a in (INF, -INF) or b in (INF, -INF):
                    dev = max(dev, 0 if a == b else float("inf"))
                else:
                    dev = max(dev, abs(a - b) / SC)
    out(f"  within every signature class the near bounds agree up to {dev:.2e} (field units)")
    HC = load_fixed_hc()
    rows = []
    for key, ks in groups.items():
        for k in ks:
            v = near[k]
            nm = c.nm[k]
            a = cell_of[nm]
            t = tile_at[a]
            loc = nm.split("_", 2)[2]
            typ = "cross 2x2 #1" if t is blk else ("const one" if t is tl["CONST one"] else
                                                   "const zero" if t is tl["CONST zero"] else
                                                   [TYPE_NAME[x] for x, tt in tl.items() if tt is t][0])
            Nk = set(L3.patch(k, R))
            row = L3.Jabs[k]
            f = sum(row[j] for j in range(len(c.nm)) if j not in Nk)
            rows.append(dict(nm=nm, typ=typ, loc=loc, v=v, far=f, cell=a))
    # fixed thresholds (catalogue islands) and own-threshold LC (all islands)
    nfix = fails = l1 = 0
    worst = None
    missing = []
    wmin = mmin = None
    for rw in rows:
        v, f = rw["v"], rw["far"]
        l1 += v["l1_bad"]
        if v["on"] is not None and v["off"] is not None:
            w = v["on"] - v["off"] - 2 * f
            wmin = (w, rw["nm"]) if wmin is None or w < wmin[0] else wmin
        if not v["frozen_k"] and v["upper"] != INF:
            mg = (v["upper"] - f) - max(v["lower"] + f, 0)
            mmin = (mg, rw["nm"]) if mmin is None or mg < mmin[0] else mmin
        if rw["typ"].startswith("cross"):
            continue
        key = (rw["typ"], rw["loc"])
        if key not in HC:
            missing.append(rw["nm"])
            continue
        h = HC[key]
        s_ = min(h - v["lower"] - f, v["upper"] - f - h, h)
        nfix += 1
        if s_ <= 0 or v["l1_bad"]:
            fails += 1
        if worst is None or s_ < worst[0]:
            worst = (s_, rw["nm"], rw["typ"], rw["loc"])
    out(f"  LC(k, 3), own thresholds and own far sum, every computed island ({len(rows)}): smallest window "
        f"{float(Fr(wmin[0], SC)):+.6f} ({wmin[1]}), smallest margin {float(Fr(mmin[0], SC)):+.6f} ({mmin[1]}), "
        f"local L1 failures {l1}")
    out(f"  fixed hc of certify_local3, own far sum: {nfix} catalogue islands checked, failing {fails}, without a "
        f"threshold {len(missing)} {missing[:4]}; smallest slack {float(Fr(worst[0], SC)):+.6f} at {worst[1]} "
        f"({worst[2]} {worst[3]})")
    # block islands: one fixed hc per block island over every block of the layout
    by = {}
    for rw in rows:
        if rw["typ"].startswith("cross"):
            by.setdefault(rw["loc"], []).append(rw)
    tol = None
    empty = []
    for loc, lst in by.items():
        lo = max(max(r["v"]["lower"] + r["far"], 0) for r in lst)
        up = min(r["v"]["upper"] - r["far"] for r in lst)
        t_ = (up - lo) // 2
        if t_ <= 0:
            empty.append(loc)
        tol = (t_, loc) if tol is None or t_ < tol[0] else tol
    out(f"  block islands: {len(by)} island names x {len(next(iter(by.values())))} blocks; one hc per block island "
        f"(midpoint of the intersection of [lower + far, upper - far] over the blocks): empty intersections "
        f"{empty or 'none'}; smallest half-width {float(Fr(tol[0], SC)):+.6f} ({tol[1]})")
    # the tightest block islands, per block: [lower + far, upper - far] and the own window
    tight = sorted(by, key=lambda loc: min((r["v"]["upper"] - r["far"]) - max(r["v"]["lower"] + r["far"], 0)
                                            for r in by[loc]))[:3]
    for loc in tight:
        parts = []
        for r in sorted(by[loc], key=lambda r: r["cell"]):
            v, f = r["v"], r["far"]
            lo, up = max(v["lower"] + f, 0), v["upper"] - f
            w = v["on"] - v["off"] - 2 * f if v["on"] is not None and v["off"] is not None else None
            parts.append(f"block {r['cell']}: [{float(Fr(lo, SC)):.6f}, {float(Fr(up, SC)):.6f}], window "
                         f"{float(Fr(w, SC)) if w is not None else float('nan'):+.6f}, far {float(Fr(f, SC)):.6f}")
        out(f"    {loc}: " + "; ".join(parts))
    # where the blocks sit: what feeds and reads them
    g = info_grid[0]
    it = items_of(g)
    for a, (typ, role, cells) in sorted(it.items()):
        if typ != "CROSS2":
            continue
        up_w = OWN.get((a[0], a[1], "W"), "?")
        up_s = OWN.get((a[0], a[1], "S"), "?")
        feeders = []
        for nm_ in (up_w, up_s):
            cell = cell_of.get(nm_)
            feeders.append(f"{it[cell][0] if cell in it else '?'} at {cell}")
        rd = [g.get((a[0] + 2, a[1]), (None,))[0], g.get((a[0], a[1] + 2), (None,))[0]]
        out(f"    block {a}: role {role}; W fed by {feeders[0]}, S fed by {feeders[1]}; E read by {rd[0]}, N read by {rd[1]}; "
            f"W wire fed by a block: {g.get((a[0] - 2, a[1]), (None,))[0] == 'PART' or g.get((a[0] - 3, a[1]), (None,))[0] == 'CROSS2'}")
    out(f"  ({time.time() - t0:.0f} s)")
    save()
    return rows


info_grid = [None]


def main():
    args = sys.argv[1:]
    if len(args) and args[-1].endswith(".txt"):
        OUTFILE[0] = args.pop()
    out(f"layout3.py: CVP (NAND circuits) -> physical grid with the real 2x2 crossing block; checker; "
        f"{time.strftime('%Y-%m-%d %H:%M')}")
    out("")
    if not args or "tests" in args:
        tests(int(os.environ.get("L3_SEEDS", "2000")))
        ring_off_census()
        mutations()
        growth()
    if "inst" in args or "lc" in args:
        out("")
        c, sp, P, cell_of, tile_at, info, tl, blk = inst(picture="inst" in args)
        info_grid[0] = info["g"]
        if "lc" in args:
            out("")
            out("== local certificate LC(k, 3), D = 3 (certify_local3) on every island of the XOR layout ==")
            lc_all(c, sp, cell_of, tile_at, tl, blk)
    save()


if __name__ == "__main__":
    main()
