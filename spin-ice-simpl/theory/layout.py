"""Layout procedure: NAND circuit (CVP instance) -> grid of tiles, plus an independent checker.

See layout.md for the scheme, the formulas and the logspace argument. Short form:

* Signals: inputs s = 0..n-1, gates s = n + j (j = 0..m-1, topological order). Signal s owns the
  horizontal bus on row 2s + 1. Even rows carry no bus.
* Gate j owns the five columns 5j + t, t = 0..4, and its row G_j = 2(n + j) + 1:
    t = 0  vertical branch of operand a (tap on a's bus, up to G_j), TURN_SE at G_j
    t = 1  a-branch fixer on row G_j (PAR_H if pi_W + pi_S = 1, else WIRE_WE)
    t = 2  vertical branch of operand b (tap, up to G_j), the NAND (W = a, S = b) at G_j
    t = 3  constant column from the bottom margin (row -M_j) up to the inverter at G_j
           (inverter = NAND tile, W = g' from the NAND, S = late constant 1 with spacer 0)
    t = 4  bus fixer (PAR_H if pi_E + pi_S = 1, else WIRE_WE); gate j's bus starts here
* Every NAND input carries spacer 0 (value-correct), so rule (R) holds at every NAND whatever the
  timing. The only timing condition is "constant no earlier than g'" at each inverter. It is met
  with a margin length M_j given by a closed-form potential bound (no recursion over depth).

Tile semantics are abstract: every port is class A; a path has a latency (hops, multiple of 3) and
a parity. A signal at a port is (value, spacer, P). A path of parity p maps (v, s, P) to
(v ^ p, s ^ p, P + lat). A NAND tile maps its ports to slots (latency a_X = 1 mod 3, parity
pi_X), computes g = NAND, spacer = NAND of slot spacers, P_g = max slot P + 1, and drives E with
(g ^ pi_E, sp ^ pi_E, P_g + b_E).

Run from theory/:  python layout.py [tests] [inst] [cert]   (writes layout-2026-12-08.txt)
"""
import functools
import itertools
import random
import sys
import time

OUT_LINES = []
OUTFILE = "layout-2026-12-08.txt"


def out(s=""):
    print(s, flush=True)
    OUT_LINES.append(s)


def save():
    with open(OUTFILE, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT_LINES) + "\n")


NEIGH = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}
OPP = {"W": "E", "E": "W", "S": "N", "N": "S"}

# ---------------------------------------------------------------- catalogue (abstract interface)

# real tiles of tiles.py (latency in hops, parity), measured there (tiles-2026-12-08.txt) and
# re-read from tiles.catalogue() by inst_check()
REAL = {
    "WIRE_WE": {("W", "E"): (15, 0)},
    "WIRE_SN": {("S", "N"): (15, 1)},
    "TURN_WN": {("W", "N"): (18, 0)},
    "TURN_SE": {("S", "E"): (15, 0)},
    "FANOUT": {("W", "E"): (15, 0), ("W", "N"): (18, 0)},
}
PLACEHOLDER = ("NAND", "CROSS", "PAR_H")


def catalogue(aW=16, aS=22, bE=13, piW=0, piS=0, xh=18, xv=18, ph=18):
    """abstract catalogue; NAND (also used as the inverter), CROSS and PAR_H are placeholders with
    the interface of tiles.md / tiles_gate.py. piE = piW (tiles_gate: pi_out + pi_W even)."""
    cat = {k: dict(v) for k, v in REAL.items()}
    cat["CROSS"] = {("W", "E"): (xh, 0), ("S", "N"): (xv, 1)}
    cat["PAR_H"] = {("W", "E"): (ph, 1)}
    cat["NAND"] = {"a": {"W": aW, "S": aS}, "pi": {"W": piW, "S": piS}, "bE": bE, "piE": piW}
    return cat


def check_interface(cat):
    """assert the placeholder interface the layout relies on"""
    for k, paths in cat.items():
        if k == "NAND":
            continue
        for (a, b), (lat, par) in paths.items():
            assert lat % 3 == 0 and lat > 0, (k, a, b, lat)
    assert cat["CROSS"][("W", "E")][1] == 0 and cat["CROSS"][("S", "N")][1] == 1, "CROSS must match the wires it replaces"
    assert cat["WIRE_WE"][("W", "E")][1] == 0 and cat["WIRE_SN"][("S", "N")][1] == 1
    assert cat["PAR_H"][("W", "E")][1] == 1
    nd = cat["NAND"]
    assert nd["a"]["W"] % 3 == 1 and nd["a"]["S"] % 3 == 1 and nd["bE"] % 3 == 1, "gate in C, slots in B"
    assert (nd["piE"] + nd["pi"]["W"]) % 2 == 0, "pi_E + pi_W even (g' even into the inverter's W)"
    for k in ("TURN_WN", "TURN_SE"):
        assert all(p == 0 for _, p in cat[k].values())
    assert all(p == 0 for _, p in cat["FANOUT"].values())


def potential(cat):
    """(H, V, D): every signal port satisfies P <= Phi + 1 with Phi(W port of (i, r)) = H i + V r,
    Phi(S port of (i, r)) = H i + V r + D"""
    nd = cat["NAND"]
    wv = cat["WIRE_SN"][("S", "N")][0]
    V = max(wv, cat["CROSS"][("S", "N")][0])
    D = max(0, cat["TURN_WN"][("W", "N")][0] - V, cat["FANOUT"][("W", "N")][0] - V)
    H = max(cat["WIRE_WE"][("W", "E")][0], cat["FANOUT"][("W", "E")][0], cat["CROSS"][("W", "E")][0],
            cat["PAR_H"][("W", "E")][0], cat["TURN_SE"][("S", "E")][0] + D,
            nd["a"]["W"] + 1 + nd["bE"],                 # NAND, W -> E
            nd["a"]["S"] + 1 + nd["bE"] + D,             # NAND, S -> E
            nd["a"]["W"] + wv + nd["bE"])                # inverter: constant within wv - 1 of its target
    return H, V, D


# ---------------------------------------------------------------- circuits

def cvp_eval(n, gates, xs):
    """independent evaluator: gates = [(a, b)] with signal ids (< n inputs, n + j gate j)"""
    v = list(xs)
    for a, b in gates:
        v.append(1 - (v[a] & v[b]))
    return v


def random_circuit(rng, n, m):
    gates = []
    for j in range(m):
        k = n + j
        # bias towards recent signals so the circuits are deep
        a = rng.randrange(k) if rng.random() < 0.5 else rng.randrange(max(0, k - 3), k)
        b = rng.randrange(k) if rng.random() < 0.5 else rng.randrange(max(0, k - 3), k)
        gates.append((a, b))
    outs = sorted({n + m - 1} | {n + rng.randrange(m) for _ in range(rng.randrange(3))})
    return gates, outs


def hand_circuits():
    # XOR: n1 = NAND(a,b), p = NAND(a,n1), q = NAND(b,n1), x = NAND(p,q)
    xor = (2, [(0, 1), (0, 2), (1, 2), (3, 4)], [5], lambda x: [x[0] ^ x[1]])
    # half adder: sum = XOR, carry = NAND(n1, n1)
    ha = (2, [(0, 1), (0, 2), (1, 2), (3, 4), (2, 2)], [5, 6], lambda x: [x[0] ^ x[1], x[0] & x[1]])
    # majority: p1 = NAND(a,b), p2 = NAND(a,c), p3 = NAND(b,c), u = NAND(p2,p3), w = NAND(u,u), maj = NAND(p1,w)
    maj = (3, [(0, 1), (0, 2), (1, 2), (4, 5), (6, 6), (3, 7)], [8],
           lambda x: [int(x[0] + x[1] + x[2] >= 2)])
    return {"XOR": xor, "half adder": ha, "majority": maj}


# ---------------------------------------------------------------- the layout procedure (per cell)

class Layout:
    """Every quantity is a function of the circuit and index arithmetic. cell(i, r) computes one
    cell with loops over gates and O(1) integer variables; the memo caches only speed it up (a
    logspace machine recomputes them)."""

    def __init__(self, n, gates, outs, xs, cat, orient="index", margin_override=None, drop_fix=None):
        check_interface(cat)
        self.n, self.m, self.gates, self.outs, self.xs, self.cat = n, len(gates), list(gates), set(outs), list(xs), cat
        self.H, self.V, self.D = potential(cat)
        nd = cat["NAND"]
        self.fix_bus = (nd["piE"] + nd["pi"]["S"]) % 2
        self.fix_a = (nd["pi"]["W"] + nd["pi"]["S"]) % 2
        self.orient = orient
        self.margin_override = margin_override or {}
        self.drop_fix = drop_fix
        self.W = 5 * self.m                            # columns 0 .. W-1
        self.Htop = 2 * (n + self.m)                   # rows 0 .. Htop-1 (main area)
        self.memo = {}                                 # per-instance memo of end, X, M (speed only)

    # -- operands, rows, columns
    def ops(self, j):
        """(a, b): a enters the NAND at W (t = 0 branch), b at S (t = 2 branch). orient 'index' puts the
        operand with the larger signal id on S (it tends to arrive later, as tiles_gate assumes)."""
        a, b = self.gates[j]
        if self.orient == "index" and a > b:
            a, b = b, a
        return a, b

    def row(self, s):
        return 2 * s + 1

    def G(self, j):
        return 2 * (self.n + j) + 1

    def start(self, s):
        return 0 if s < self.n else 5 * (s - self.n) + 4

    def end(self, s):
        return self._memo('end', s, self._end)

    def _memo(self, kind, k, f):
        key = (kind, k)
        if key not in self.memo:
            self.memo[key] = f(k)
        return self.memo[key]

    def _end(self, s):
        """last column of s's bus: its last tap, or W-1 for an output; -1 if s has no bus"""
        e = self.W - 1 if s in self.outs else -1
        for j in range(self.m):
            a, b = self.ops(j)
            if a == s:
                e = max(e, 5 * j)
            if b == s:
                e = max(e, 5 * j + 2)
        if s >= self.n and e < 0:
            e = self.start(s)                  # a dead gate: its bus is the fixer cell, output is a sink
        return e

    def bus_at(self, i, r):
        """signal whose bus occupies cell (i, r), or None"""
        if r < 0 or r % 2 == 0 or r >= self.Htop:
            return None
        s = (r - 1) // 2
        if self.end(s) >= 0 and self.start(s) <= i <= self.end(s):
            return s
        return None

    def X(self, j):
        return self._memo('X', j, self._X)

    def _X(self, j):
        """number of buses the constant column of gate j crosses (rows 0 .. G_j - 1)"""
        c = 5 * j + 3
        return sum(1 for r in range(self.G(j)) if self.bus_at(c, r) is not None)

    def margin(self, j):
        return self._memo('M', j, self._margin)

    def _margin(self, j):
        """M_j: rows of plain S->N wire below row 0 in the constant column of gate j; the smallest M
        with P_k + a_S >= Phi(W port of the inverter) + 1 + a_W"""
        if j in self.margin_override:
            return self.margin_override[j]
        nd = self.cat["NAND"]
        wv = self.cat["WIRE_SN"][("S", "N")][0]
        xv = self.cat["CROSS"][("S", "N")][0]
        c, G = 5 * j + 3, self.G(j)
        need = self.H * c + self.V * G + 1 + nd["a"]["W"] - nd["a"]["S"]
        Lmain = wv * (G - self.X(j)) + xv * self.X(j)
        M = max(0, -(-(need - 1 - Lmain) // wv))
        assert M >= 1, "the bound argument in layout.md needs M_j >= 1"
        return M

    def Pk(self, j):
        """closed-form arrival of the constant at the inverter's S port"""
        wv = self.cat["WIRE_SN"][("S", "N")][0]
        xv = self.cat["CROSS"][("S", "N")][0]
        return 1 + wv * (self.margin(j) + self.G(j) - self.X(j)) + xv * self.X(j)

    def const_src(self, j):
        """the frozen constant source at the S port of (5j+3, -M_j): (value, spacer) chosen so the
        inverter's S slot sees value 1, spacer 0. Path parity: one NOT per cell (G_j + M_j cells)."""
        par = (self.G(j) + self.margin(j) + self.cat["NAND"]["pi"]["S"]) % 2
        return 1 ^ par, par

    def input_src(self, s):
        """(value, spacer) of the source of input s at the W port of (0, 2s+1): every slot it feeds is
        reached with parity 1 + pi_S (bus 0, branch 1, plus the a-branch fixer pi_W + pi_S + pi_W)"""
        par = (1 + self.cat["NAND"]["pi"]["S"]) % 2
        return self.xs[s] ^ par, par

    # -- one cell
    def cell(self, i, r):
        """(type, role) or None"""
        return self._cell(i, r)

    def _cell(self, i, r):
        if not (0 <= i < self.W):
            return None
        j, t = divmod(i, 5)
        G = self.G(j)
        a, b = self.ops(j)
        if r < 0:                                         # bottom margin: constant columns only
            if t == 3 and r >= -self.margin(j):
                return ("WIRE_SN", ("const", j))
            return None
        if r >= self.Htop:
            return None
        if r == G:
            if t == 0:
                return ("TURN_SE", ("a", j))
            if t == 1:
                return ("PAR_H" if self.fix_a else "WIRE_WE", ("fix_a", j))
            if t == 2:
                return ("NAND", ("gate", j))
            if t == 3:
                return ("NAND", ("inv", j))
            if t == 4:
                drop = self.drop_fix == j
                return ("PAR_H" if self.fix_bus and not drop else "WIRE_WE", ("fix_bus", j))
        s = self.bus_at(i, r)
        if t in (0, 2) and r < G:
            src = a if t == 0 else b
            rs = self.row(src)
            if r == rs:                                    # the tap
                return ("FANOUT" if i < self.end(src) else "TURN_WN", ("tap", j, t))
            if rs < r:                                     # the vertical branch passes
                return ("CROSS" if s is not None else "WIRE_SN", ("branch", j, t))
        if t == 3 and r < G:                               # constant column passes
            return ("CROSS" if s is not None else "WIRE_SN", ("const", j))
        if s is not None:
            return ("WIRE_WE", ("bus", s))
        return None

    # -- sources and sinks
    def sources(self):
        src = {}
        for s in range(self.n):
            if self.end(s) >= 0:
                v, sp = self.input_src(s)
                src[(0, self.row(s), "W")] = (f"x{s}", v, sp)
        for j in range(self.m):
            v, sp = self.const_src(j)
            src[(5 * j + 3, -self.margin(j), "S")] = (f"one{j}", v, sp)
        return src

    def sinks(self):
        snk = {}
        for s in range(self.n, self.n + self.m):
            if s in self.outs:
                # the bus carries NOT g ^ pi_S (inverter output, bus fixer, no branch): readout polarity
                snk[(self.W - 1, self.row(s), "E")] = ("out", s, (1 + self.cat["NAND"]["pi"]["S"]) % 2)
            elif self.end(s) == self.start(s) and not any(s in self.ops(j) for j in range(self.m)):
                snk[(self.start(s), self.row(s), "E")] = ("dead", s, 0)
        return snk

    def grid(self):
        lo = -max(self.margin(j) for j in range(self.m))
        g = {}
        for i in range(self.W):
            for r in range(lo, self.Htop):
                c = self.cell(i, r)
                if c is not None:
                    g[(i, r)] = c
        return g


# ---------------------------------------------------------------- the checker (independent of the formulas)

def tile_ports(cat, typ):
    if typ == "NAND":
        return ["W", "S"], ["E"]
    paths = cat[typ]
    return sorted({a for a, _ in paths}), sorted({b for _, b in paths})


def check(grid, sources, sinks, cat, n, gates, outs, xs, layout=None):
    """propagate (value, spacer, P) through the grid using only tile semantics and adjacency.
    Returns a dict of findings. Structural errors raise AssertionError."""
    ins_of, outs_of = {}, {}
    for (i, r), (typ, _) in grid.items():
        ins_of[(i, r)], outs_of[(i, r)] = tile_ports(cat, typ)
    # structure: every input port has exactly one driver, every output port exactly one consumer
    driver = {}
    for (i, r), ins in ins_of.items():
        for e in ins:
            di, dr = NEIGH[e]
            nb = (i + di, r + dr)
            from_nb = nb in grid and OPP[e] in outs_of[nb]
            from_src = (i, r, e) in sources
            assert from_nb + from_src == 1, f"input {e} of {(i, r)} {grid[(i, r)]}: neighbour {from_nb}, source {from_src}"
            driver[(i, r, e)] = ("src", (i, r, e)) if from_src else ("nb", nb)
    for (i, r), os_ in outs_of.items():
        for e in os_:
            di, dr = NEIGH[e]
            nb = (i + di, r + dr)
            to_nb = nb in grid and OPP[e] in ins_of[nb]
            to_snk = (i, r, e) in sinks
            assert to_nb + to_snk == 1, f"output {e} of {(i, r)} {grid[(i, r)]}: neighbour {to_nb}, sink {to_snk}"
    for (i, r, e) in sources:
        di, dr = NEIGH[e]
        assert (i, r) in grid and e in ins_of[(i, r)], ("source not at an input port", (i, r, e))
    # propagation (Kahn)
    sig = {}                                       # (i, r, in-edge) -> (v, sp, P)
    for k, (lab, v, sp) in sources.items():
        sig[k] = (v, sp, 1)                        # a frozen class-A source has P = 1
    pending = {c: len(ins) for c, ins in ins_of.items()}
    ready = [c for c in grid if all((c[0], c[1], e) in sig for e in ins_of[c])]
    done = set()
    res = dict(R_viol=[], spacer_viol=[], slot_mismatch=[], inv_not_late=[], P_mod=[], sink={}, nand=0, inv=0,
               S_early=0, maxP=0, bound_viol=[], exact_viol=[], inv_slack=[])
    val = cvp_eval(n, gates, xs)
    H = V = D = None
    if layout is not None:
        H, V, D = layout.H, layout.V, layout.D
    while ready:
        c = ready.pop()
        if c in done:
            continue
        done.add(c)
        typ, role = grid[c]
        outv = {}
        if typ == "NAND":
            nd = cat["NAND"]
            sl = {}
            for e in ("W", "S"):
                v, sp, P = sig[(c[0], c[1], e)]
                p = nd["pi"][e]
                sl[e] = (v ^ p, sp ^ p, P + nd["a"][e])
            (vw, sw, pw), (vs, ss, ps) = sl["W"], sl["S"]
            if pw > ps and sw != 0 or ps > pw and ss != 0 or pw == ps and sw == 1 and ss == 1:
                res["R_viol"].append((c, role, sl))
            g, gs = 1 - (vw & vs), 1 - (sw & ss)
            if gs != 1:
                res["spacer_viol"].append((c, role))
            Pg = max(pw, ps) + 1
            outv["E"] = (g ^ nd["piE"], gs ^ nd["piE"], Pg + nd["bE"])
            kind, j = role
            a, b = gates[j]
            if kind == "gate":
                res["nand"] += 1
                if ps < pw:
                    res["S_early"] += 1
                want = sorted([val[a], val[b]])
                if sorted([vw, vs]) != want or sw or ss:
                    res["slot_mismatch"].append((c, role, sl))
            else:
                res["inv"] += 1
                if (vw, sw, vs, ss) != (val[n + j], 1, 1, 0):
                    res["slot_mismatch"].append((c, role, sl))
                if ps < pw:
                    res["inv_not_late"].append((c, j, ps - pw))
                res["inv_slack"].append(ps - pw)
                if layout is not None:
                    Pw_port = sig[(c[0], c[1], "W")][2]
                    if Pw_port > H * c[0] + V * c[1] + 1:
                        res["bound_viol"].append((c, "inv W port"))
                    if sig[(c[0], c[1], "S")][2] != layout.Pk(j) or outv["E"][2] != layout.Pk(j) + nd["a"]["S"] + 1 + nd["bE"]:
                        res["exact_viol"].append((c, j))
        else:
            for (a_, b_), (lat, par) in cat[typ].items():
                v, sp, P = sig[(c[0], c[1], a_)]
                outv[b_] = (v ^ par, sp ^ par, P + lat)
        for e, s_ in outv.items():
            if s_[2] % 3 != 1:
                res["P_mod"].append((c, e))
            res["maxP"] = max(res["maxP"], s_[2])
            if (c[0], c[1], e) in sinks:
                res["sink"][sinks[(c[0], c[1], e)]] = s_
                continue
            di, dr = NEIGH[e]
            nb = (c[0] + di, c[1] + dr)
            sig[(nb[0], nb[1], OPP[e])] = s_
            if all((nb[0], nb[1], x) in sig for x in ins_of[nb]):
                ready.append(nb)
    assert len(done) == len(grid), f"not every cell evaluated ({len(done)} of {len(grid)}): a cycle or a gap"
    res["out_val"] = {}
    for key, s_ in res["sink"].items():
        if key[0] == "out":
            res["out_val"][key[1]] = s_[0] ^ key[2]
    res["outputs_ok"] = sorted(res["out_val"]) == sorted(outs) and all(res["out_val"][o] == val[o] for o in outs)
    res["val"] = val
    return res


def verdict(res, m):
    return (not res["R_viol"] and not res["spacer_viol"] and not res["slot_mismatch"] and not res["inv_not_late"]
            and not res["P_mod"] and not res["bound_viol"] and not res["exact_viol"] and res["outputs_ok"]
            and res["nand"] == m and res["inv"] == m)


def run_one(n, gates, outs, xs, cat, **kw):
    lay = Layout(n, gates, outs, xs, cat, **kw)
    g = lay.grid()
    res = check(g, lay.sources(), lay.sinks(), cat, n, gates, outs, xs, layout=lay)
    return lay, g, res


def stats(lay, g):
    types = {}
    for typ, _ in g.values():
        types[typ] = types.get(typ, 0) + 1
    lo = min(r for _, r in g)
    return dict(width=lay.W, height=lay.Htop - lo, cells=len(g), types=types, Mmax=-lo)


# ---------------------------------------------------------------- tests

def random_cat(rng):
    r3 = lambda lo, hi, off: rng.choice([x for x in range(lo, hi + 1) if x % 3 == off])
    piW = rng.randrange(2)
    return catalogue(aW=r3(4, 40, 1), aS=r3(4, 40, 1), bE=r3(4, 40, 1), piW=piW, piS=rng.randrange(2),
                     xh=r3(12, 36, 0), xv=r3(12, 36, 0), ph=r3(12, 30, 0))


def tests(n_seeds=2000):
    out("== hand-written circuits (default placeholder catalogue, every input assignment) ==")
    cat0 = catalogue()
    H, V, D = potential(cat0)
    out(f"default catalogue: NAND a_W 16, a_S 22, b_E 13, pi 0; CROSS 18/18; PAR_H 18. Potential H {H}, V {V}, D {D}")
    for name, (n, gates, outs, fn) in hand_circuits().items():
        ok_all, sts = True, None
        for xs in itertools.product((0, 1), repeat=n):
            for cat_name, cat in (("default", cat0), ("odd slots", catalogue(piW=1, piS=0)), ("pi_S 1", catalogue(piS=1))):
                lay, g, res = run_one(n, gates, outs, list(xs), cat)
                vals = [res["out_val"][o] for o in outs]
                good = verdict(res, len(gates)) and vals == fn(xs)
                ok_all &= good
                if cat_name == "default":
                    sts = stats(lay, g)
                    sl = min(res["inv_slack"])
        out(f"  {name:11s} n {n}, m {len(gates)}, outputs {outs}: all {2 ** n} inputs x 3 catalogues ok: {ok_all}; "
            f"grid {sts['width']} x {sts['height']} ({sts['Mmax']} margin rows), {sts['cells']} cells, {sts['types']}; "
            f"min inverter lateness {sl} hops")
    out("")
    out(f"== random circuits: {n_seeds} seeds, n 2..6, m 5..50, random admissible placeholder catalogue per seed ==")
    rng = random.Random(20261208)
    t0 = time.time()
    n_run = n_ok = gates_checked = 0
    worst = dict(cells=0)
    S_early = nand_tot = 0
    S_early_naive = 0
    viol = {}
    slack_min = 10 ** 9
    for seed in range(n_seeds):
        n = rng.randrange(2, 7)
        m = rng.randrange(5, 51)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        cat = random_cat(rng)
        lay, g, res = run_one(n, gates, outs, xs, cat)
        n_run += 1
        ok = verdict(res, m)
        n_ok += ok
        gates_checked += res["nand"]
        nand_tot += m
        S_early += res["S_early"]
        slack_min = min(slack_min, min(res["inv_slack"]))
        if seed % 4 == 0:
            _, _, r2 = run_one(n, gates, outs, xs, cat, orient="naive")
            S_early_naive += r2["S_early"]
        if not ok:
            for k in ("R_viol", "spacer_viol", "slot_mismatch", "inv_not_late", "P_mod", "bound_viol", "exact_viol"):
                if res[k]:
                    viol[k] = viol.get(k, 0) + 1
        st = stats(lay, g)
        if st["cells"] > worst["cells"]:
            worst = dict(st, n=n, m=m, maxP=res["maxP"])
    out(f"  circuits run {n_run} (requested {n_seeds}), all checks pass: {n_ok}; NAND gates checked {gates_checked} "
        f"(total {nand_tot}); violations by kind {viol or 'none'}  ({time.time() - t0:.0f} s)")
    out(f"  min inverter lateness (P_k slot - P_g' slot) over all inverters: {slack_min} hops (>= 0 required)")
    out(f"  NANDs whose S slot arrives before W (tiles_gate assumes S late): {S_early} of {nand_tot} with the "
        f"'larger id on S' orientation; naive orientation on every 4th seed: {S_early_naive}")
    out(f"  largest grid: n {worst['n']}, m {worst['m']}: {worst['width']} x {worst['height']} cells "
        f"({worst['Mmax']} margin rows), {worst['cells']} non-empty, types {worst['types']}, max P {worst['maxP']} hops")
    assert n_run == n_seeds and gates_checked == nand_tot
    out("")
    mutations()
    out("")
    area_table()
    save()


def mutations():
    out("== mutations (each must be detected) ==")
    rng = random.Random(7)
    n_m = 200
    det = {"margin 0 at the last inverter": 0, "CROSS vertical parity flipped": 0, "bus fixer dropped": 0,
           "source spacer flipped": 0}
    app = dict(det)
    for seed in range(n_m):
        n = rng.randrange(2, 7)
        m = rng.randrange(5, 31)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        cat = random_cat(rng)
        # 1: the constant of the last gate starts at row 0 (margin 0)
        lay = Layout(n, gates, outs, xs, cat, margin_override={m - 1: 0})
        g = lay.grid()
        res = check(g, lay.sources(), lay.sinks(), cat, n, gates, outs, xs)
        app["margin 0 at the last inverter"] += 1
        det["margin 0 at the last inverter"] += bool(res["R_viol"] or res["inv_not_late"])
        # 2: layout built with the correct catalogue, checked with CROSS S->N parity flipped
        lay = Layout(n, gates, outs, xs, cat)
        g = lay.grid()
        if any(t == "CROSS" for t, _ in g.values()):
            bad = {k: dict(v) if k != "NAND" else v for k, v in cat.items()}
            lat, par = bad["CROSS"][("S", "N")]
            bad["CROSS"][("S", "N")] = (lat, 1 - par)
            res = check(g, lay.sources(), lay.sinks(), bad, n, gates, outs, xs)
            app["CROSS vertical parity flipped"] += 1
            det["CROSS vertical parity flipped"] += not verdict(res, m)
        # 3: a bus fixer is needed (pi_E + pi_S = 1) and one is dropped (gate whose bus is read)
        cat3 = dict(cat)
        nd = dict(cat["NAND"]); nd["pi"] = {"W": nd["pi"]["W"], "S": 1 - nd["piE"]}
        cat3["NAND"] = nd
        used = [j for j in range(m) if any(n + j in gates[k] for k in range(m))]
        if used:
            lay = Layout(n, gates, outs, xs, cat3, drop_fix=used[0])
            g = lay.grid()
            res = check(g, lay.sources(), lay.sinks(), cat3, n, gates, outs, xs)
            app["bus fixer dropped"] += 1
            det["bus fixer dropped"] += not verdict(res, m)
        # 4: one input source carries the wrong spacer (value kept)
        lay = Layout(n, gates, outs, xs, cat)
        g = lay.grid()
        src = lay.sources()
        k = next(k for k in src if src[k][0].startswith("x"))
        lab, v, sp = src[k]
        src[k] = (lab, v, 1 - sp)
        res = check(g, src, lay.sinks(), cat, n, gates, outs, xs)
        app["source spacer flipped"] += 1
        det["source spacer flipped"] += not verdict(res, m)
    for k in det:
        out(f"  {k:32s}: detected {det[k]} of {app[k]}")


def area_table():
    out("== area and arrival growth (default catalogue, chains: gate j = NAND(s_{j-1}, s_{j-2})) ==")
    cat = catalogue()
    for m in (5, 10, 20, 40, 80):
        n = 2
        gates = [(n + j - 1 if j else 0, n + j - 2 if j > 1 else 1) for j in range(m)]
        lay, g, res = run_one(n, gates, [n + m - 1], [1, 0], cat)
        st = stats(lay, g)
        out(f"  m {m:3d}: grid {st['width']:4d} x {st['height']:5d} = {st['width'] * st['height']:8d} cells, "
            f"{st['cells']:6d} non-empty ({st['types'].get('WIRE_SN', 0)} WIRE_SN), margin {st['Mmax']:5d}, "
            f"max P {res['maxP']:6d} hops, ok {verdict(res, m)}")


# ---------------------------------------------------------------- instantiation with the real tiles of tiles.py

TILE_FOR = {"WIRE_WE": "wire W->E", "WIRE_SN": "wire S->N", "TURN_WN": "turn W->N", "TURN_SE": "turn S->E",
            "FANOUT": "fan-out W->E,N"}


def snap2(grid, label_of=None):
    """tiles.snap with unambiguous island names t<i>_<r>_<name> (tiles.snap writes t<i><j>_, which
    collides once an index has two digits). Unconnected input ports get frozen sources labelled by
    label_of(i, r, edge) (default: a fresh label)."""
    import numpy as np
    import tiles
    from compose_buffer import new
    c = new(alpha=tiles.ALPHA, E=tiles.E_FIELD, R=tiles.R_FIELD)
    owner, srcs, tile_of = {}, {}, {}
    for (i, r), t in grid.items():
        for e, nm in t.outs.items():
            owner[(i, r, e)] = f"t{i}_{r}_{nm}"
    for (i, r), t in grid.items():
        for e in t.ins:
            di, dr = NEIGH[e]
            key = (i + di, r + dr, OPP[e])
            if key not in owner:
                nm = f"src_{i}_{r}_{e}"
                lab = label_of(i, r, e) if label_of else nm
                c.add(nm, "A", np.array([i * tiles.S, r * tiles.S]) + tiles.PORT[e], copy_of=lab if lab != nm else None)
                srcs[(i, r, e)] = nm
                owner[key] = nm
                tile_of[nm] = (i, r)
    for (i, r), t in grid.items():
        off = np.array([i * tiles.S, r * tiles.S])
        for nm in t.order:
            cls, pos, fn, ins = t.isl[nm]
            rins = []
            for x in ins:
                if x.startswith("@"):
                    di, dr = NEIGH[x[1:]]
                    rins.append(owner[(i + di, r + dr, OPP[x[1:]])])
                else:
                    rins.append(f"t{i}_{r}_{x}")
            c.add(f"t{i}_{r}_{nm}", cls, off + pos, fn=fn, ins=rins)
            tile_of[f"t{i}_{r}_{nm}"] = (i, r)
    return c, srcs, tile_of


def clear2(c, tile_of):
    """smallest distance between islands of different cells that are not a hop apart"""
    import numpy as np
    P = np.array(c.pos)
    T = [tile_of[nm] for nm in c.nm]
    best = (np.inf, None)
    for a in range(len(P)):
        d = np.linalg.norm(P[:a] - P[a], axis=1) if a else []
        for b in range(a):
            if d[b] >= best[0] or T[a] == T[b] or c.nm[a] in c.ins[b] or c.nm[b] in c.ins[a]:
                continue
            best = (d[b], (c.nm[a], c.nm[b]))
    return best


def inst_check(do_cert=False):
    """(1) the abstract table of the real tiles equals tiles.catalogue(); (2) snap the real cells of
    the XOR layout into islands, placeholder cells left empty (a frozen source at every input port a
    placeholder would drive), compare hops and NOT-parity port to port per cell, measure the
    cross-tile clearance; (3) optionally certify the smallest real-only region (float, trace-based)."""
    import tiles
    from certify_gates import ID
    out("== instantiation with the real tiles of tiles.py ==")
    t0 = time.time()
    rc = dict(tiles.catalogue())
    out(f"  tiles.catalogue() built in {time.time() - t0:.0f} s")
    same = all(dict(rc[nm].paths) == REAL[typ] for typ, nm in TILE_FOR.items())
    out(f"  abstract table REAL equals t.paths of tiles.catalogue() for all five real tile types: {same}")
    assert same
    n, gates, outs, _ = hand_circuits()["XOR"]
    lay = Layout(n, gates, outs, [1, 0], catalogue())
    g = lay.grid()
    real = {c: v for c, v in g.items() if v[0] in TILE_FOR}
    ph = [v[0] for v in g.values() if v[0] not in TILE_FOR]
    grid = {c: rc[TILE_FOR[v[0]]] for c, v in real.items()}
    out(f"  XOR layout: {len(g)} cells, {len(real)} real, {len(ph)} placeholders "
        f"({ {k: ph.count(k) for k in sorted(set(ph))} })")
    t0 = time.time()
    c, srcs, tile_of = snap2(grid)
    out(f"  snapped: {len(c.nm)} islands, {len(srcs)} frozen sources (layout sources and placeholder "
        f"boundaries)  ({time.time() - t0:.0f} s)")
    bad = checked = 0
    for (i, r), t in grid.items():
        for (a, b), (lat, par) in t.paths.items():
            k = c.idx[f"t{i}_{r}_{t.outs[b]}"]
            hops = p = 0
            while True:
                hops += 1
                p ^= 0 if c.fn[k] is ID else 1
                pred = c.ins[k][0]
                if not pred.startswith(f"t{i}_{r}_"):
                    break
                k = c.idx[pred]
            checked += 1
            bad += (hops, p) != (lat, par)
    out(f"  per real cell, island hops and NOT-parity port to port equal the abstract table: {bad == 0} "
        f"({checked} paths in {len(grid)} cells)")
    t0 = time.time()
    gc = clear2(c, tile_of)
    out(f"  cross-cell clearance of the snapped XOR skeleton: {gc[0]:.3f} {gc[1]}  ({time.time() - t0:.0f} s)")
    save()
    if do_cert:
        cert_region(rc, g)


def cert_region(rc, g):
    """trace certificate (float) of the real cells of the XOR layout in columns 0..2, rows 0..5:
    the operand branches of gate 0 and the input buses; placeholder cells are cut out"""
    import tiles
    from certify_gates import ID
    region = {c: v for c, v in g.items() if 0 <= c[0] <= 2 and 0 <= c[1] <= 5 and v[0] in TILE_FOR}
    grid = {c: rc[TILE_FOR[v[0]]] for c, v in region.items()}
    labels = {}

    def lab(i, r, e):
        k = f"s{len(labels)}"
        labels[(i, r, e)] = k
        return k
    c, srcs, tile_of = snap2(grid, label_of=lab)
    out(f"  region columns 0..2, rows 0..5: cells {sorted((k, v[0]) for k, v in region.items())}")
    out(f"  {len(c.nm)} islands, {len(srcs)} frozen sources (inputs {sorted(labels.values())})")
    t0 = time.time()
    res = tiles.certify_float(c)
    out(f"  float trace certificate (all-zero start, as in tiles.py; no gate in the region): {tiles.fmt(res)}  "
        f"({time.time() - t0:.0f} s)")
    save()


def main():
    args = sys.argv[1:]
    out(f"layout.py: CVP (NAND circuits) -> tile grid; checker; {time.strftime('%Y-%m-%d')}")
    out("")
    if not args or "tests" in args:
        tests()
    if not args or "inst" in args:
        out("")
        inst_check(do_cert="cert" in args)
    save()


if __name__ == "__main__":
    main()
