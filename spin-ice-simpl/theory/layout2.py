"""Layout procedure 2: NAND circuit (CVP instance) -> grid of REAL-interface tiles, plus an
independent checker and an island-level instantiation of the crossing-free cases.

See layout2.md for the scheme, the formulas, the proofs and the logspace argument. Short form:

* Real NAND tile (tiles_gate.py): inputs W (slot +aW = 7, parity 0, early) and S (slot +aS = 13,
  parity 0, late, spacer 0), gate +1, output N (+gO = 10, parity 1). Tile condition:
  P(S port) >= P(W port) - e with e = aS - aW = 6.
* Inputs are local frozen sources at the NAND ports (no input buses). Orientation: a = min(ops)
  on W, b = max(ops) on S (so an input operand is on W whenever the other one is a gate).
* Gate j (c_j = 3j + 2, R_j = R0 + 6j, R0 = 2) owns the columns c_j - 2 .. c_j:
    col c_j - 2: a-branch (tap on a's bus row, up to R_j - 1), TURN_SE at R_j
    col c_j - 1: WIRE_WE at R_j (a-branch into W); b-branch (tap, up to R_j - 3), TURN_SE at R_j - 2
    col c_j    : constant column (rows y0_j .. R_j - 3), RETIMER = NAND tile at R_j - 2
                 (W = b from its bus, S = late constant 1), COPY_SN at R_j - 1, the NAND at R_j,
                 COPY_SN at R_j + 1, TURN_SE at R_j + 2 = B(j); gate j's bus runs east from c_j + 1.
  The retimer is only built when b is a gate; an input operand is a frozen source at the port.
* Parity is fixed by the row arithmetic (stride 6) and the two S->N copy tiles of tiles_cross.py;
  no W->E NOT tile is needed. Timing: the retimer's constant column is sized by a closed-form
  potential bound, which makes the S input late at the retimer AND at the NAND above it.

Run from theory/:  python layout2.py [tests] [inst] [cert1] [cert2] [exact]
  tests  abstract layout + checker on hand circuits, random circuits, mutations, growth
  inst   real tiles: interface read back by hop tracing, crossing-free enumeration, snapping,
         abstract P / spacer / value against the island network (no certificate)
  cert1  certificate of the 1-gate circuit; cert2  of the 2-gate chain (slow); exact: StrictExact too
"""
import itertools
import math
import random
import sys
import time

OUT_LINES = []
OUTFILE = ["layout2-2026-12-09.txt"]


def out(s=""):
    print(s, flush=True)
    OUT_LINES.append(s)


def save():
    with open(OUTFILE[0], "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT_LINES) + "\n")


NEIGH = {"W": (-1, 0), "E": (1, 0), "S": (0, -1), "N": (0, 1)}
OPP = {"W": "E", "E": "W", "S": "N", "N": "S"}

# ---------------------------------------------------------------- abstract catalogue (real values)

# The port contract is imported from certify_local3 (measured there); the island tiles are traced
# again by inst_interface(). CONST = the constant-source tile ('const one' / 'const zero'): an S->N
# wire whose S port holds the frozen island; in the abstract grid it is a cell with that frozen
# source at its S port.
from certify_local3 import CONTRACT, KEEP_CLEAR, RULES

CNAME = {"WIRE_WE": "wire W->E", "WIRE_SN": "wire S->N", "TURN_WN": "turn W->N", "TURN_SE": "turn S->E",
         "FANOUT": "fan-out W->E,N", "COPY_SN": "parity S->N", "CONST": "const one", "NAND": "NAND",
         "PAR_WE": "parity W->E", "PAR_EW": "parity E->W"}


def _paths(name):
    ct = CONTRACT[name]
    ins = ct["ins"] or ["S"]                     # const: the frozen island sits at the S port
    return {(a, b): (v["hops"], v["parity"]) for a in ins for b, v in ct["outs"].items()}


REAL = {k: _paths(CNAME[k]) for k in ("WIRE_WE", "WIRE_SN", "TURN_WN", "TURN_SE", "FANOUT", "COPY_SN", "CONST")}
assert _paths("const zero") == REAL["CONST"]
_NC = CONTRACT["NAND"]["outs"]["N"]
NAND_GO = 10                                     # gate -> N port; the contract gives port-to-port only;
                                                 # the split is re-read from the tile by hop tracing
NAND_REAL = dict(aW=_NC["hops_from_W"] - 1 - NAND_GO, aS=_NC["hops_from_S"] - 1 - NAND_GO, gO=NAND_GO,
                 piW=0, piS=0, piO=1)
assert NAND_REAL["aS"] - NAND_REAL["aW"] == -_NC["delta_min"], "contract delta_min vs hop split"
assert (_NC["sigma_W"], _NC["sigma_S"], _NC["sigma_N"]) == (1, 0, 0) and _NC["fn"] == "NAND(W,S) XOR 1"


def catalogue(xh=18, xv=18, aW=NAND_REAL["aW"], aS=NAND_REAL["aS"], gO=NAND_REAL["gO"],
              cp=REAL["COPY_SN"][("S", "N")][0]):
    """CROSS is the only placeholder: W->E (xh, even), S->N (xv, odd), independent paths"""
    cat = {k: dict(v) for k, v in REAL.items()}
    cat["COPY_SN"] = {("S", "N"): (cp, 0)}
    cat["CROSS"] = {("W", "E"): (xh, 0), ("S", "N"): (xv, 1)}
    cat["NAND"] = dict(aW=aW, aS=aS, gO=gO, piW=0, piS=0, piO=1)
    return cat


def check_interface(cat):
    for k, paths in cat.items():
        if k == "NAND":
            continue
        for (a, b), (lat, par) in paths.items():
            assert lat % 3 == 0 and lat > 0, (k, a, b, lat)
    assert cat["CROSS"][("W", "E")][1] == 0 and cat["CROSS"][("S", "N")][1] == 1
    assert cat["COPY_SN"][("S", "N")][1] == 0 and cat["WIRE_SN"][("S", "N")][1] == 1
    nd = cat["NAND"]
    assert nd["aW"] % 3 == 1 and nd["aS"] % 3 == 1 and nd["gO"] % 3 == 1, "slots class B, gate C, port A"
    assert (nd["piW"], nd["piS"], nd["piO"]) == (0, 0, 1), "parities of the real NAND tile"
    assert nd["aS"] >= nd["aW"], "e = aS - aW >= 0 (two direct sources: S slot no earlier than W)"


R0 = 2          # row of gate 0's NAND
C0 = 2          # column of gate 0's NAND
STRIDE = 6      # rows per gate
WIDTH = 3       # columns per gate


def potential(cat):
    """(H, V, D, consts): every signal port satisfies P <= Phi + 1 with
    Phi_W(i, r) = H (i - C0) + V (r - R0), Phi_S(i, r) = Phi_W(i, r) + D.
    The constraints are derived in layout2.md; V is chosen to minimise 3H + 6V (growth per gate)."""
    nd = cat["NAND"]
    aW, aS, gO = nd["aW"], nd["aS"], nd["gO"]
    cp = cat["COPY_SN"][("S", "N")][0]
    e = aS - aW
    delta = aS + 1 + gO + cp                      # retimer S port -> NAND S port (exact)
    K = 15 - e + delta + aS + gO + cp             # NAND N port after a retimed S input (see md)
    vmin = max(cat["WIRE_SN"][("S", "N")][0], cat["CROSS"][("S", "N")][0])
    hmin = max(cat["WIRE_WE"][("W", "E")][0], cat["FANOUT"][("W", "E")][0], cat["CROSS"][("W", "E")][0])
    wn = max(cat["TURN_WN"][("W", "N")][0], cat["FANOUT"][("W", "N")][0])
    se = cat["TURN_SE"][("S", "E")][0]
    best = None
    for V in range(vmin, vmin + 200):
        D = max(0, wn - V,
                aW + 1 + gO + cp - 2 * V,              # (a) W input is the later one
                max(aW, aS) + 1 + gO + cp - 2 * V,     # both inputs are sources (P = 1)
                K - 4 * V,                             # (b1) constant sized by the retimer term
                K - delta - 2 * V,                     # (b2) constant sized by the NAND term
                delta + aS + 1 + gO + cp - 5 * V)      # (b3) constant at its minimum length
        H = max(hmin, se + D)
        key = 3 * H + 6 * V
        if best is None or key < best[0]:
            best = (key, H, V, D)
    _, H, V, D = best
    return H, V, D, dict(e=e, delta=delta, K=K)


# ---------------------------------------------------------------- circuits

def cvp_eval(n, gates, xs):
    v = list(xs)
    for a, b in gates:
        v.append(1 - (v[a] & v[b]))
    return v


def random_circuit(rng, n, m):
    gates = []
    for j in range(m):
        k = n + j
        a = rng.randrange(k) if rng.random() < 0.5 else rng.randrange(max(0, k - 3), k)
        b = rng.randrange(k) if rng.random() < 0.5 else rng.randrange(max(0, k - 3), k)
        gates.append((a, b))
    outs = sorted({n + m - 1} | {n + rng.randrange(m) for _ in range(rng.randrange(3))})
    return gates, outs


def hand_circuits():
    xor = (2, [(0, 1), (0, 2), (1, 2), (3, 4)], [5], lambda x: [x[0] ^ x[1]])
    ha = (2, [(0, 1), (0, 2), (1, 2), (3, 4), (2, 2)], [5, 6], lambda x: [x[0] ^ x[1], x[0] & x[1]])
    maj = (3, [(0, 1), (0, 2), (1, 2), (4, 5), (6, 6), (3, 7)], [8], lambda x: [int(x[0] + x[1] + x[2] >= 2)])
    return {"XOR": xor, "half adder": ha, "majority": maj}


# ---------------------------------------------------------------- the layout procedure (per cell)

class Layout:
    """cell(i, r) is computed from counters only (see layout2.md, Logspace); _memo is a cache."""

    def __init__(self, n, gates, outs, xs, cat, const_override=None, copy_drop=None, src_flip=None,
                 direct_inputs=False):
        self.direct_inputs = direct_inputs           # mutation: sources directly at the NAND ports (breaks A4)
        check_interface(cat)
        self.n, self.gates, self.outs, self.xs, self.cat = n, gates, set(outs), list(xs), cat
        self.m = len(gates)
        self.H, self.V, self.D, self.k = potential(cat)
        self.nd = cat["NAND"]
        self.cp = cat["COPY_SN"][("S", "N")][0]
        self.xv = cat["CROSS"][("S", "N")][0]
        self.Wlast = WIDTH * self.m                  # last column (bus ends of outputs, read-out)
        self.const_override = const_override or {}   # mutation: j -> N_j
        self.copy_drop = copy_drop                   # mutation: j whose upper COPY_SN becomes WIRE_SN
        self.src_flip = src_flip                     # mutation: source key whose spacer is flipped
        self._cache = {}

    # --- geometry (closed forms)
    def ops(self, j):
        a, b = self.gates[j]
        return min(a, b), max(a, b)

    def is_gate(self, s):
        return s >= self.n

    def c(self, j):
        return WIDTH * j + C0

    def R(self, j):
        return R0 + STRIDE * j

    def B(self, s):                                  # bus row of a gate signal
        return self.R(s - self.n) + 2

    def start(self, s):
        return self.c(s - self.n) + 1

    def _memo(self, kind, k, f):
        key = (kind, k)
        if key not in self._cache:
            self._cache[key] = f(k)
        return self._cache[key]

    def end(self, s):
        """largest tap column of gate signal s, Wlast if s is an output, start - 1 if unused"""
        return self._memo("end", s, self._end)

    def _end(self, s):
        e = self.Wlast if s in self.outs else self.start(s) - 1
        for j in range(self.m):                      # one loop with a running maximum
            a, b = self.ops(j)
            if a == s and self.is_gate(a):
                e = max(e, self.c(j) - 2)
            if b == s and self.is_gate(b):
                e = max(e, self.c(j) - 1)
        if e < self.start(s):
            e = self.Wlast            # unused gate: its bus runs to the east edge (A0: no open output facing a tile)
        return e

    def bus_row_signal(self, r):
        if r < R0 + 2 or (r - R0 - 2) % STRIDE:
            return None
        j = (r - R0 - 2) // STRIDE
        return self.n + j if j < self.m else None

    def active(self, s, i):
        return self.start(s) <= i <= self.end(s)

    def taps(self, s, i):
        """which branch taps bus s at column i: 'a', 'b' or None"""
        if i >= self.Wlast:
            return None
        j, t = divmod(i, WIDTH)
        a, b = self.ops(j)
        if t == 0 and a == s and self.is_gate(a):
            return "a"
        if t == 1 and b == s and self.is_gate(b):
            return "b"
        return None

    def X(self, j):
        """active buses crossed by the constant column of gate j (rows below R_j - 2)"""
        return self._memo("X", j, self._X)

    def _X(self, j):
        x = 0
        for r in range(R0 + 2, self.R(j) - 2):
            s = self.bus_row_signal(r)
            if s is not None and self.active(s, self.c(j)):
                x += 1
        return x

    def Phi_W(self, i, r):
        return self.H * (i - C0 + 1) + self.V * (r - R0 + 1)

    def target(self, j):
        """t_j: the smallest admissible arrival of the constant at the retimer's S port"""
        a, _ = self.ops(j)
        e, delta = self.k["e"], self.k["delta"]
        PWbound = (self.Phi_W(self.c(j), self.R(j)) + 1 if self.is_gate(a)
                   else 1 + self.cat["WIRE_WE"][("W", "E")][0])          # source -> input wire
        return max(self.Phi_W(self.c(j), self.R(j) - 2) + 1 - e, PWbound - e - delta)

    def N(self, j):
        """length of the constant column (cells), closed form"""
        if j in self.const_override:
            return self.const_override[j]
        X = self.X(j)
        nmin = self.R(j) - R0 - 3                    # reach row R0 + 1, below every bus row
        need = max(0, -(-(self.target(j) - 1 - self.xv * X) // 15))
        return max(nmin, X + need)

    def Pk(self, j):
        """arrival of the constant at the retimer's S port (exact)"""
        if j in self.const_override:
            return None
        X = self.X(j)
        return 1 + 15 * (self.N(j) - X) + self.xv * X

    def y0(self, j):
        return self.R(j) - 2 - self.N(j)

    def has_ret(self, j):
        return self.is_gate(self.ops(j)[1])

    # --- verticals of gate j = i // 3 (branches and constant column)
    def vertical(self, i, r):
        """('a' | 'b' | 'k', j) if a vertical of gate i // 3 passes (i, r) (not its end cells)"""
        if i >= self.Wlast:
            return None
        j, t = divmod(i, WIDTH)
        a, b = self.ops(j)
        if t == 0 and self.is_gate(a) and self.B(a) < r <= self.R(j) - 1:
            return ("a", j)
        if t == 1 and self.is_gate(b) and self.B(b) < r <= self.R(j) - 3:
            return ("b", j)
        if t == 2 and self.has_ret(j) and self.y0(j) <= r <= self.R(j) - 3:
            return ("k", j)
        return None

    def cell(self, i, r):
        return self._memo("cell", (i, r), lambda k: self._cell(*k))

    def _cell(self, i, r):
        s = self.bus_row_signal(r)
        v = self.vertical(i, r)
        if s is not None and i == self.c(s - self.n):
            return ("TURN_SE", ("out", s - self.n))
        if s is not None and self.active(s, i):
            tp = self.taps(s, i)
            if tp is not None:
                return ("FANOUT" if i < self.end(s) else "TURN_WN", ("tap", s, tp))
            if v is not None:
                return ("CROSS", ("cross", s, v))
            return ("WIRE_WE", ("bus", s))
        if v is not None:
            if v[0] == "k" and r == self.y0(v[1]):
                return ("CONST", ("const", v[1], "k"))
            return ("WIRE_SN", ("const" if v[0] == "k" else "branch", v[1], v[0]))
        if i >= self.Wlast:
            return None
        j, t = divmod(i, WIDTH)
        a, b = self.ops(j)
        R = self.R(j)
        if t == 0 and r == R and self.is_gate(a):
            return ("TURN_SE", ("aturn", j))
        if t == 1 and r == R and self.is_gate(a):
            return ("WIRE_WE", ("ain", j))
        if t == 1 and r == R and not self.is_gate(a) and not self.direct_inputs:
            return ("WIRE_WE", ("inW", j))                          # A4: input enters through a wire
        if t == 2 and r == R - 1 and not self.is_gate(b) and not self.direct_inputs:
            return ("WIRE_SN", ("inS", j))
        if t == 1 and r == R - 2 and self.is_gate(b):
            return ("TURN_SE", ("bturn", j))
        if t == 2:
            if r == R:
                return ("NAND", ("gate", j))
            if r == R + 1:
                return ("WIRE_SN" if self.copy_drop == j else "COPY_SN", ("ocopy", j))
            if self.has_ret(j) and r == R - 1:
                return ("COPY_SN", ("rcopy", j))
            if self.has_ret(j) and r == R - 2:
                return ("NAND", ("ret", j))
        return None

    def sources(self):
        """(i, r, edge) -> (label, value, spacer); value/spacer as seen at the port"""
        src = {}
        for j in range(self.m):
            a, b = self.ops(j)
            c, R = self.c(j), self.R(j)
            if not self.is_gate(a):                                  # W slot (x_a, spacer 1)
                key = (c, R, "W") if self.direct_inputs else (c - 1, R, "W")
                src[key] = (f"x{a}", self.xs[a], 1)                  # wire W->E is even
            if not self.is_gate(b):                                  # S slot (x_b, spacer 0)
                if self.direct_inputs:
                    src[(c, R, "S")] = (f"x{b}", self.xs[b], 0)
                else:
                    src[(c, R - 1, "S")] = (f"n{b}", 1 - self.xs[b], 1)   # wire S->N is odd: source NOT x_b
            if self.has_ret(j):
                q = self.N(j) % 2                                    # every column cell is odd
                src[(c, self.y0(j), "S")] = ("one" if 1 ^ q else "zero", 1 ^ q, q)
        if self.src_flip in src:
            lab, v, sp = src[self.src_flip]
            src[self.src_flip] = (lab, v, 1 - sp)
        return src

    def sinks(self):
        sk = {}
        for j in range(self.m):
            s = self.n + j
            if s in self.outs:
                sk[(self.Wlast, self.B(s), "E")] = ("out", s, 1)    # the bus carries NOT g
            elif self.end(s) == self.Wlast:
                sk[(self.Wlast, self.B(s), "E")] = ("unused", s, 1)
        return sk

    def top(self):
        return self.B(self.n + self.m - 1) + 1

    def bottom(self):
        return min([self.y0(j) for j in range(self.m) if self.has_ret(j)] + [0])

    def grid(self):
        g = {}
        for i in range(self.Wlast + 1):
            for r in range(self.bottom(), self.top()):
                x = self.cell(i, r)
                if x is not None:
                    g[(i, r)] = x
        return g


# ---------------------------------------------------------------- checker (independent of the formulas)

def ports(cat, typ):
    if typ == "NAND":
        return ["W", "S"], ["N"]
    p = cat[typ]
    return sorted({a for a, _ in p}), sorted({b for _, b in p})


def check(grid, sources, sinks, cat, n, gates, outs, xs, lay=None):
    """propagate (value, spacer, P) using only tile semantics and adjacency; the circuit is used only
    for the CVP values. Structural errors raise AssertionError; everything else is reported."""
    ins_of, outs_of = {}, {}
    for c, (typ, _) in grid.items():
        ins_of[c], outs_of[c] = ports(cat, typ)
    for (i, r), ins in ins_of.items():
        for e in ins:
            di, dr = NEIGH[e]
            nb = (i + di, r + dr)
            fn = nb in grid and OPP[e] in outs_of[nb]
            fs = (i, r, e) in sources
            assert fn + fs == 1, f"input {e} of {(i, r)} {grid[(i, r)]}: neighbour {fn}, source {fs}"
    for (i, r), os_ in outs_of.items():
        for e in os_:
            di, dr = NEIGH[e]
            nb = (i + di, r + dr)
            tn = nb in grid and OPP[e] in ins_of[nb]
            ts = (i, r, e) in sinks
            assert tn + ts == 1, f"output {e} of {(i, r)} {grid[(i, r)]}: neighbour {tn}, sink {ts}"
    for (i, r, e) in sources:
        assert (i, r) in grid and e in ins_of[(i, r)], ("source not at an input port", (i, r, e))
    sig = {k: (v, sp, 1) for k, (lab, v, sp) in sources.items()}   # a class-A source has P = 1
    ready = [c for c in grid if all((c[0], c[1], e) in sig for e in ins_of[c])]
    done = set()
    val = cvp_eval(n, gates, xs)
    nd = cat["NAND"]
    res = dict(R_viol=[], tile_cond=[], spacer_viol=[], slot_mismatch=[], P_mod=[], sink={}, nand=0, ret=0,
               maxP=0, bound_viol=[], exact_viol=[], slack_nand=[], slack_ret=[], port_sig={})
    while ready:
        c = ready.pop()
        if c in done:
            continue
        done.add(c)
        typ, role = grid[c]
        outv = {}
        for e in ins_of[c]:
            res["port_sig"][(c[0], c[1], e)] = sig[(c[0], c[1], e)]
        if typ == "NAND":
            PW, PS = sig[(c[0], c[1], "W")][2], sig[(c[0], c[1], "S")][2]
            sl = {}
            for e in ("W", "S"):
                v, sp, P = sig[(c[0], c[1], e)]
                p = nd["pi" + e]
                sl[e] = (v ^ p, sp ^ p, P + nd["a" + e])
            (vw, sw, pw), (vs, ss, ps) = sl["W"], sl["S"]
            if pw > ps and sw != 0 or ps > pw and ss != 0 or pw == ps and sw == 1 and ss == 1:
                res["R_viol"].append((c, role, sl))
            # tile convention of tiles_gate: S slot spacer 0 and no earlier than W (P(S) >= P(W) - e)
            if ss != 0 or ps < pw:
                res["tile_cond"].append((c, role, PS - PW))
            g, gs = 1 - (vw & vs), 1 - (sw & ss)
            if gs != 1:
                res["spacer_viol"].append((c, role))
            Pg = max(pw, ps) + 1
            outv["N"] = (g ^ nd["piO"], gs ^ nd["piO"], Pg + nd["gO"])
            kind, j = role
            a, b = min(gates[j]), max(gates[j])
            if kind == "gate":
                res["nand"] += 1
                res["slack_nand"].append(ps - pw)
                res.setdefault("slack_nand_ret" if b >= n else ("slack_nand_src2" if a < n else "slack_nand_srcW"),
                               []).append(ps - pw)
                # W slot: value of a (spacer 1 from a gate's even path or a source); S slot: (b, 0)
                if (vw, sw, vs, ss) != (val[a], 1, val[b], 0):
                    res["slot_mismatch"].append((c, role, sl))
            else:
                res["ret"] += 1
                res["slack_ret"].append(ps - pw)
                if (vw, sw, vs, ss) != (val[b], 1, 1, 0):
                    res["slot_mismatch"].append((c, role, sl))
                if lay is not None and lay.Pk(j) is not None:
                    if PS != lay.Pk(j) or not lay.target(j) <= PS <= lay.target(j) + 14:
                        res["exact_viol"].append((c, j, "Pk"))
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
    # potential bound on every signal port (constant column, retimer output path excluded: exact there)
    if lay is not None:
        H, V, D = lay.H, lay.V, lay.D
        for (i, r, e), (v, sp, P) in res["port_sig"].items():
            typ, role = grid[(i, r)]
            if role[0] in ("const", "rcopy", "ocopy"):      # inside the gate block; bounded at its exit
                continue
            if role[0] == "ret" and e == "S" or role[0] == "gate" and e == "S" and lay.has_ret(role[1]):
                continue
            if role[0] == "cross" and e == "S" and role[2][0] == "k":
                continue
            phi = H * (i - C0 + 1) + V * (r - R0 + 1) + (D if e == "S" else 0)
            if P > phi + 1:
                res["bound_viol"].append(((i, r, e), P, phi))
        for j in range(lay.m):
            if lay.has_ret(j) and lay.Pk(j) is not None:
                c_ = (lay.c(j), lay.R(j))
                PS = res["port_sig"][(c_[0], c_[1], "S")][2]
                if PS != lay.Pk(j) + lay.k["delta"]:
                    res["exact_viol"].append((c_, j, "NAND S"))
    res["adj"] = adjacency(grid, sources, sinks, cat)
    res["out_val"] = {}
    for key, s_ in res["sink"].items():
        if key[0] == "out":
            res["out_val"][key[1]] = s_[0] ^ key[2]
    res["outputs_ok"] = sorted(res["out_val"]) == sorted(outs) and all(res["out_val"][o] == val[o] for o in outs)
    res["val"] = val
    return res


def adjacency(grid, sources, sinks, cat):
    """rules A0-A4 of certify_local3.RULES; KEEP_CLEAR edges are checked conservatively (the cell
    across must be empty)"""
    v = {k: [] for k in ("A0", "A1", "A2", "A3", "A4")}
    pt = {c: ports(cat, t) for c, (t, _) in grid.items()}
    for (i, r), (typ, _) in grid.items():
        ins, outs_ = pt[(i, r)]
        name = CNAME.get(typ)
        kc = KEEP_CLEAR.get(name, {"edges": [], "corner": []})
        for e in "WESN":
            di, dr = NEIGH[e]
            nb = (i + di, r + dr)
            mine = "in" if e in ins else "out" if e in outs_ else None
            if nb in grid:
                o = OPP[e]
                th = "in" if o in pt[nb][0] else "out" if o in pt[nb][1] else None
                if not (mine is None and th is None or {mine, th} == {"in", "out"}):
                    v["A0"].append(((i, r), e, typ, grid[nb][0]))
                if e in kc["edges"]:
                    v["A1"].append(((i, r), e, typ, grid[nb][0]))
            else:
                if mine == "in" and (i, r, e) not in sources:
                    v["A0"].append(((i, r), e, typ, "open input"))
                if mine == "out" and (i, r, e) not in sinks:
                    v["A0"].append(((i, r), e, typ, "open output"))
                if mine == "out" and name in CONTRACT and CONTRACT[name].get("open_output") is False:
                    v["A3"].append(((i, r), e, typ))
        for cn in kc["corner"]:
            dx = 1 if "E" in cn else -1
            dy = 1 if "N" in cn else -1
            nb = (i + dx, r + dy)
            if nb in grid:
                kc2 = KEEP_CLEAR.get(CNAME.get(grid[nb][0]), {"corner": []})
                opp = ("N" if dy < 0 else "S") + ("W" if dx > 0 else "E")
                if opp in kc2["corner"]:
                    v["A2"].append(((i, r), nb))
    for (i, r, e), (lab, _, _) in sources.items():
        typ = grid[(i, r)][0]
        if lab in ("one", "zero"):
            if not (typ == "CONST" and e == "S"):
                v["A4"].append(((i, r, e), lab, typ, "constant not in a CONST tile"))
        elif not (typ == "WIRE_WE" and e == "W" or typ == "WIRE_SN" and e == "S"):
            v["A4"].append(((i, r, e), lab, typ))
    return v


def verdict(res, m, nret):
    return (not any(res.get("adj", {}).values()) and not res["R_viol"] and not res["tile_cond"] and not res["spacer_viol"] and not res["slot_mismatch"]
            and not res["P_mod"] and not res["bound_viol"] and not res["exact_viol"] and res["outputs_ok"]
            and res["nand"] == m and res["ret"] == nret)


def run_one(n, gates, outs, xs, cat, check_cat=None, **kw):
    lay = Layout(n, gates, outs, xs, cat, **kw)
    g = lay.grid()
    res = check(g, lay.sources(), lay.sinks(), check_cat or cat, n, gates, outs, xs, lay=lay)
    return lay, g, res


def nret_of(lay):
    return sum(lay.has_ret(j) for j in range(lay.m))


def stats(lay, g):
    types = {}
    for typ, _ in g.values():
        types[typ] = types.get(typ, 0) + 1
    return dict(width=lay.Wlast + 1, height=lay.top() - lay.bottom(), cells=len(g), types=types,
                margin=R0 + 1 - lay.bottom())


def random_cat(rng):
    r3 = lambda lo, hi, off: rng.choice([x for x in range(lo, hi + 1) if x % 3 == off])
    aW, aS = sorted((r3(4, 40, 1), r3(4, 40, 1)))
    return catalogue(xh=r3(12, 36, 0), xv=r3(12, 36, 0), aW=aW, aS=aS, gO=r3(4, 40, 1), cp=r3(12, 36, 0))


# ---------------------------------------------------------------- tests

def tests(n_seeds=2000):
    cat0 = catalogue()
    H, V, D, k = potential(cat0)
    out("== potential of the default catalogue (real tiles, CROSS placeholder W->E 18 / S->N 18) ==")
    out(f"  e = aS - aW = {k['e']}, delta = retimer S->N + copy = {k['delta']}, K = {k['K']}; "
        f"H = {H}, V = {V}, D = {D} (growth per gate 3H + 6V = {3 * H + 6 * V} hops)")
    out("")
    out("== hand-written circuits, every input assignment ==")
    for name, (n, gates, outs, f) in hand_circuits().items():
        oks, slk, slr = [], [], []
        for xs in itertools.product((0, 1), repeat=n):
            lay, g, res = run_one(n, gates, outs, list(xs), cat0)
            want = f(list(xs))
            okf = [res["out_val"][o] for o in outs] == want
            oks.append(verdict(res, len(gates), nret_of(lay)) and okf)
            slk += res["slack_nand"]
            slr += res["slack_ret"]
        st = stats(lay, g)
        out(f"  {name:11s}: n {n}, m {len(gates)}, ok {sum(oks)}/{len(oks)}; grid {st['width']} x {st['height']}, "
            f"{st['cells']} cells ({st['types'].get('CROSS', 0)} CROSS, {st['types'].get('NAND', 0)} NAND tiles, "
            f"{nret_of(lay)} retimers), margin {st['margin']} rows; min slot lateness S - W: NAND {min(slk)}, "
            f"retimer {min(slr) if slr else '-'} hops; max P {res['maxP']}")
        assert all(oks)
    out("")
    out(f"== {n_seeds} random circuits (n 2..6, m 5..50, random catalogue per seed, random inputs) ==")
    t0 = time.time()
    tot = dict(ok=0, nand=0, ret=0, cross=0, minN=10 ** 9, minR=10 ** 9, big=None, maxP=0,
               mins={"slack_nand_ret": 10 ** 9, "slack_nand_src2": 10 ** 9, "slack_nand_srcW": 10 ** 9},
               real_e=10 ** 9)
    fails = []
    for seed in range(n_seeds):
        rng = random.Random(seed)
        n, m = rng.randrange(2, 7), rng.randrange(5, 51)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        cat = random_cat(rng)
        lay, g, res = run_one(n, gates, outs, xs, cat)
        ok = verdict(res, m, nret_of(lay))
        tot["ok"] += ok
        if not ok:
            fails.append(seed)
        tot["nand"] += res["nand"]
        tot["ret"] += res["ret"]
        tot["minN"] = min([tot["minN"]] + res["slack_nand"])
        tot["minR"] = min([tot["minR"]] + res["slack_ret"])
        for k_ in tot["mins"]:
            tot["mins"][k_] = min([tot["mins"][k_]] + res.get(k_, []))
        st = stats(lay, g)
        tot["cross"] += st["types"].get("CROSS", 0)
        tot["maxP"] = max(tot["maxP"], res["maxP"])
        if tot["big"] is None or st["cells"] > tot["big"][2]:
            tot["big"] = (st["width"], st["height"], st["cells"], n, m, st["types"].get("WIRE_SN", 0), res["maxP"])
    out(f"  pass {tot['ok']}/{n_seeds} (failing seeds {fails[:10]}); NAND tiles checked {tot['nand']}, retimers "
        f"{tot['ret']}; CROSS cells {tot['cross']}")
    out(f"  min slot lateness S - W over all NANDs {tot['minN']} hops, over all retimers {tot['minR']} hops "
        f"(>= 0 needed); max P {tot['maxP']}")
    mm = tot["mins"]
    out(f"  by NAND kind: S retimed {mm['slack_nand_ret']} hops; W source + S retimed is included there; "
        f"both operands sources {mm['slack_nand_src2']} hops (= e = aS - aW of the seed's catalogue, 0 when aS = aW)")
    b = tot["big"]
    out(f"  largest grid {b[0]} x {b[1]} (n {b[3]}, m {b[4]}): {b[2]} non-empty cells, {b[5]} WIRE_SN; "
        f"max P there {b[6]}  ({time.time() - t0:.0f} s)")
    assert tot["ok"] == n_seeds
    save()


def mutations(n_try=200):
    """each mutation must be detected by the checker"""
    out("")
    out(f"== mutations ({n_try} random circuits each, random catalogue; each must be detected) ==")
    det, app = {}, {}

    def note(k, applicable, detected):
        app[k] = app.get(k, 0) + applicable
        det[k] = det.get(k, 0) + (applicable and detected)

    for seed in range(n_try):
        rng = random.Random(10_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 30)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        cat = random_cat(rng)
        base = Layout(n, gates, outs, xs, cat)
        rets = [j for j in range(m) if base.has_ret(j)]
        bad = lambda res, lay: not verdict(res, m, nret_of(lay))
        # M1: one retimer's constant without delay (one constant tile)
        if rets:
            j = rng.choice(rets)
            lay, g, res = run_one(n, gates, outs, xs, cat, const_override={j: 1})
            note("constant of one retimer = 1 tile", 1, bad(res, lay) and res["tile_cond"] != [])
        # M2: the copy tile above one NAND replaced by a plain S->N wire (parity)
        j = rng.randrange(m)
        try:
            lay, g, res = run_one(n, gates, outs, xs, cat, copy_drop=j)
            used = (n + j) in outs or any(n + j in gg for gg in gates)    # a consumer reads the value
            note("one output copy tile -> plain wire", used, bad(res, lay))
        except AssertionError:
            note("one output copy tile -> plain wire", 1, True)
        # M3: layout correct, checked with CROSS S->N parity flipped
        cat2 = {k: dict(v) for k, v in cat.items()}
        cat2["CROSS"] = {("W", "E"): cat["CROSS"][("W", "E")], ("S", "N"): (cat["CROSS"][("S", "N")][0], 0)}
        lay, g, res = run_one(n, gates, outs, xs, cat, check_cat=cat2)
        ncross = sum(1 for t, _ in g.values() if t == "CROSS")
        note("checked with CROSS S->N parity flipped", ncross > 0, bad(res, lay))
        # M4: spacer of one constant source flipped
        if rets:
            j = rng.choice(rets)
            key = (base.c(j), base.y0(j), "S")
            lay, g, res = run_one(n, gates, outs, xs, cat, src_flip=key)
            note("one constant source spacer flipped", 1, bad(res, lay))
        # M5: spacer of one S input source flipped (gates with two input operands)
        sk = [k for k, v in base.sources().items() if k[2] == "S" and v[0][0] in "xn"]
        if sk:
            lay, g, res = run_one(n, gates, outs, xs, cat, src_flip=rng.choice(sk))
            note("one S input source spacer flipped", 1, bad(res, lay))
        # M6: constant one tile shorter than the closed form, at the retimer with the least slack
        if rets:
            lay0, g0, res0 = run_one(n, gates, outs, xs, cat)
            j = rets[0]
            lay, g, res = run_one(n, gates, outs, xs, cat, const_override={j: base.N(j) - 1})
            note("INFO: one constant one tile shorter", 1, bad(res, lay))
    # M8: inputs as direct sources at the NAND ports (the pre-contract variant) must break A4
    for seed in range(n_try):
        rng = random.Random(30_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 30)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        cat = random_cat(rng)
        lay, g, res = run_one(n, gates, outs, xs, cat, direct_inputs=True)
        note("inputs as direct sources at the NAND ports (A4)", 1, res["adj"]["A4"] != [] and bad(res, lay))
    # M9: a cell placed under a constant tile (KEEP_CLEAR S edge, A1) - checker only
    for seed in range(n_try):
        rng = random.Random(40_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 30)
        gates, outs = random_circuit(rng, n, m)
        cat = random_cat(rng)
        lay = Layout(n, gates, outs, [0] * n, cat)
        g = lay.grid()
        ks = [c_ for c_, (t, _) in g.items() if t == "CONST"]
        if ks:
            c_ = rng.choice(ks)
            g2 = dict(g)
            g2[(c_[0], c_[1] - 1)] = ("WIRE_WE", ("dummy",))
            v = adjacency(g2, lay.sources(), lay.sinks(), cat)
            note("a tile under a constant tile (A1)", 1, v["A1"] != [])
    # M7: NAND-level tile condition. Constant set from the MEASURED retimer W arrival (smallest N that
    # still satisfies the retimer); wherever that makes P_k + delta < P(W_j) - e the checker must flag
    # the NAND (role 'gate'), not only the retimer.
    for seed in range(n_try):
        rng = random.Random(20_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 30)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        cat = random_cat(rng)
        lay0, g0, res0 = run_one(n, gates, outs, xs, cat)
        e, delta = lay0.k["e"], lay0.k["delta"]
        xv = cat["CROSS"][("S", "N")][0]
        for j in range(m):
            if not (lay0.has_ret(j) and lay0.is_gate(lay0.ops(j)[0])):
                continue
            PretW = res0["port_sig"][(lay0.c(j), lay0.R(j) - 2, "W")][2]
            PW = res0["port_sig"][(lay0.c(j), lay0.R(j), "W")][2]
            X = lay0.X(j)
            N = max(lay0.R(j) - R0 - 3, X + max(0, -(-(PretW - e - 1 - xv * X) // 15)))
            Pk = 1 + 15 * (N - X) + xv * X
            if Pk + delta >= PW - e:
                continue
            lay, g, res = run_one(n, gates, outs, xs, cat, const_override={j: N})
            hit = any(c_ == (lay0.c(j), lay0.R(j)) and role == ("gate", j) for c_, role, _ in res["tile_cond"])
            ret_ok = not any(role == ("ret", j) for c_, role, _ in res["tile_cond"])
            note("constant sized for the retimer only (NAND S early)", 1, hit and ret_ok)
            break
    for k in app:
        out(f"  {k:52s}: detected {det[k]} of {app[k]} applicable")
    save()
    return det, app


def growth():
    out("")
    out("== growth (default catalogue): chain gate j = NAND(x_j, g_{j-1}) and deep chain gate j = NAND(g_{j-1}, g_{j-2}) ==")
    cat = catalogue()
    for kind in ("input chain", "deep chain"):
        for m in (5, 10, 20, 40, 80):
            if kind == "input chain":
                n = m + 1
                gates = [(0, 1)] + [(j + 1, n + j - 1) for j in range(1, m)]
                xs = [1] * n
            else:
                n = 2
                gates = [(0, 1), (0, 2)] + [(n + j - 1, n + j - 2) for j in range(2, m)]
                xs = [1, 0]
            lay, g, res = run_one(n, gates, [n + m - 1], xs, cat)
            st = stats(lay, g)
            out(f"  {kind:11s} m {m:3d}: grid {st['width']:4d} x {st['height']:5d} = {st['width'] * st['height']:8d} "
                f"cells, {st['cells']:6d} non-empty ({st['types'].get('WIRE_SN', 0)} WIRE_SN, "
                f"{st['types'].get('CROSS', 0)} CROSS), margin {st['margin']:5d}, max P {res['maxP']:6d}, "
                f"ok {verdict(res, m, nret_of(lay))}")
    save()


# ---------------------------------------------------------------- crossing-free circuits

def crossing_free_enum(max_m=3, max_n=3):
    """all circuits with m <= max_m gates over n <= max_n inputs, every input used and every gate
    used or an output (only the last gate is an output); keep those whose layout has no CROSS"""
    cat = catalogue()
    found = []
    for m in range(1, max_m + 1):
        for n in range(1, max_n + 1):
            pairs = [[(a, b) for a in range(n + j) for b in range(a, n + j)] for j in range(m)]
            for gates in itertools.product(*pairs):
                used = {s for g in gates for s in g}
                if any(i not in used for i in range(n)) or any(n + j not in used for j in range(m - 1)):
                    continue
                lay = Layout(n, list(gates), [n + m - 1], [0] * n, cat)
                g = lay.grid()
                if any(t == "CROSS" for t, _ in g.values()):
                    continue
                found.append((n, list(gates), len(g), nret_of(lay)))
    return found


# ---------------------------------------------------------------- instantiation with the real tiles

def real_tiles():
    import tiles
    import tiles_gate
    cat = dict(tiles.catalogue())
    tl = {"WIRE_WE": cat["wire W->E"], "WIRE_SN": cat["wire S->N"], "TURN_WN": cat["turn W->N"],
          "TURN_SE": cat["turn S->E"], "FANOUT": cat["fan-out W->E,N"],
          "COPY_SN": tiles.t_route("S", "N", [90, 30, 90, 90, 150, 90], "parity S->N"),
          "NAND": tiles_gate.nand_tile(), "CONST": cat["wire S->N"]}
    return tl


def trace_paths(t):
    """hops and NOT-parity port to port by walking the islands back (ID is copy); for the NAND the
    two slot paths and the gate -> port path"""
    from certify_gates import ID
    res = {}
    names = set(t.order)
    for e, nm in t.outs.items():
        k, hops, par = nm, 0, 0
        while True:
            cls, pos, fn, ins = t.isl[k]
            if len(ins) == 2:
                res[("gate", e)] = (hops, par)
                break
            hops += 1
            par ^= 0 if fn is ID else 1
            x = ins[0]
            if x.startswith("@"):
                res[(x[1:], e)] = (hops, par)
                break
            k = x
    if hasattr(t, "slots"):
        for kind, sl in t.slots.items():
            k, hops, par = sl, 0, 0
            while True:
                cls, pos, fn, ins = t.isl[k]
                hops += 1
                par ^= 0 if fn is ID else 1
                x = ins[0]
                if x.startswith("@"):
                    res[("slot", x[1:])] = (hops, par)
                    break
                k = x
    return res


def inst_interface(tl):
    out("== real tiles: interface read back by hop tracing ==")
    ok = True
    for typ, t in tl.items():
        tp = trace_paths(t)
        if typ == "NAND":
            got = dict(aW=tp[("slot", "W")][0], aS=tp[("slot", "S")][0], gO=tp[("gate", "N")][0],
                       piW=tp[("slot", "W")][1], piS=tp[("slot", "S")][1], piO=tp[("gate", "N")][1])
            same = got == NAND_REAL and sorted(t.ins) == ["S", "W"] and list(t.outs) == ["N"]
            out(f"  NAND: {got}, ins {t.ins}, outs {list(t.outs)}; equals the abstract interface: {same}")
        else:
            got = {k: v for k, v in tp.items()}
            same = got == REAL[typ]
            out(f"  {typ:8s}: {got}; equals REAL: {same}")
        ok &= same
    assert ok
    return ok


def snap3(lay, g, tl):
    """island network of the layout: names t<i>_<r>_<island>, frozen sources src_<i>_<r>_<edge>
    labelled x<k> (inputs) or one/zero (constants)"""
    import numpy as np
    import tiles
    from compose_inv import newc
    c = newc(alpha=tiles.ALPHA, E=tiles.E_FIELD, R=tiles.R_FIELD)
    srcs = lay.sources()
    owner, tile_of = {}, {}
    grid = {k: tl[v[0]] for k, v in g.items()}
    for (i, r), t in grid.items():
        for e, nm in t.outs.items():
            owner[(i, r, e)] = f"t{i}_{r}_{nm}"
    for (i, r), t in grid.items():
        for e in t.ins:
            di, dr = NEIGH[e]
            key = (i + di, r + dr, OPP[e])
            if key not in owner:
                assert (i, r, e) in srcs, ("unconnected input without a source", (i, r, e))
                nm = f"src_{i}_{r}_{e}"
                c.add(nm, "A", np.array([i * tiles.S, r * tiles.S]) + tiles.PORT[e], copy_of=srcs[(i, r, e)][0])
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
    return c, tile_of, grid


def clear3(c, tile_of):
    import numpy as np
    P = np.array(c.pos)
    T = [tile_of[nm] for nm in c.nm]
    best = (np.inf, None)
    for a in range(1, len(P)):
        d = np.linalg.norm(P[:a] - P[a], axis=1)
        for b in np.argsort(d)[:12]:
            if d[b] >= best[0]:
                break
            if T[a] == T[b] or c.nm[a] in c.ins[b] or c.nm[b] in c.ins[a]:
                continue
            best = (float(d[b]), (c.nm[a], c.nm[b]))
    return best


def instantiate(n, gates, outs, tl, cat=None):
    """snap the layout with the real tiles, set the spacer state from the closed form, and compare the
    abstract (P, spacer) at every port island with phase_pos / spacers of the island network, and the
    read-out with the CVP value for every input"""
    from tiles_gate import chain_ends
    from compose_sched import spacers, set_spacer_state, phase_pos
    cat = cat or catalogue()
    xs0 = [0] * n
    lay = Layout(n, gates, outs, xs0, cat)
    g = lay.grid()
    assert not any(t == "CROSS" for t, _ in g.values()), "not crossing-free"
    c, tile_of, grid = snap3(lay, g, tl)
    nt = tl["NAND"]
    slot_sp = {}
    for j in range(lay.m):
        a, b = lay.ops(j)
        if not lay.is_gate(a):
            slot_sp[f"t{lay.c(j)}_{lay.R(j)}_" + nt.slots["early"]] = 1
        if not lay.is_gate(b):
            slot_sp[f"t{lay.c(j)}_{lay.R(j)}_" + nt.slots["late"]] = 0
        if lay.has_ret(j):
            slot_sp[f"t{lay.c(j)}_{lay.R(j) - 2}_" + nt.slots["late"]] = 0
    for e in chain_ends(c):
        slot_sp.setdefault(e, 0)
    sp = spacers(c, slot_sp)
    set_spacer_state(c, sp)
    P = phase_pos(c)
    c.finish(cycles=max(math.ceil(v / 3) for v in P.values()) + 3)
    # abstract versus island network, per input assignment
    mism_P = mism_sp = mism_v = 0
    nports = 0
    readouts = {}
    for xs in itertools.product((0, 1), repeat=n):
        lay_x = Layout(n, gates, outs, list(xs), cat)
        res = check(g, lay_x.sources(), lay_x.sinks(), cat, n, gates, outs, list(xs), lay=lay_x)
        assert verdict(res, lay.m, nret_of(lay)), "abstract check failed"
        assign = {f"x{k}": xs[k] for k in range(n)}
        assign.update({f"n{k}": 1 - xs[k] for k in range(n)})
        tr = c.ideal_trace(assign)
        last = {}
        for lat_ in "ABC":
            last[lat_] = max(t for t, (l_, h) in enumerate(c.steps) if l_ == lat_ and h > 0)
        fv = lambda nm: int(tr[last[c.lat[c.idx[nm]]]][c.idx[nm]])
        for (i, r, e), (v, s_, Pp) in res["port_sig"].items():
            di, dr = NEIGH[e]
            nb = (i + di, r + dr)
            if nb in grid:
                isl = f"t{nb[0]}_{nb[1]}_" + grid[nb].outs[OPP[e]]
            else:
                isl = f"src_{i}_{r}_{e}"
            nports += 1
            mism_P += P[isl] != Pp
            if not isl.startswith("src"):
                mism_sp += sp[isl] != s_
                mism_v += fv(isl) != v
        for key, s_ in res["sink"].items():
            if key[0] == "out":
                (i, r, e) = [k for k, v in lay.sinks().items() if v == key][0]
                isl = f"t{i}_{r}_" + grid[(i, r)].outs[e]
                readouts[xs] = (fv(isl) ^ key[2], cvp_eval(n, gates, xs)[key[1]])
    info = dict(lay=lay, g=g, islands=len(c.nm), ports=nports, mism_P=mism_P, mism_sp=mism_sp, mism_v=mism_v,
                readouts=readouts, cycles=c.cycles, types={t: sum(1 for x, _ in g.values() if x == t) for t in tl})
    return c, sp, P, tile_of, info


def certify3(c, sp, P, tile_of, exact=False, label=""):
    """the certificates of tiles_gate.certify, with the clearance measured per cell (snap3 names)"""
    import numpy as np
    from certify_strict import strict_float, strict_exact, hc_array
    from certify_gates import ANG
    from compose_sched import rule_R, lemma_check, race_total
    from compose_buffer import traces
    t0 = time.time()
    trs = traces(c)
    bad = rule_R(c, sp, P)
    falls, other, _ = race_total(c, trs)
    L1 = lemma_check(c, sp, P, trs)
    comp = [k for k in range(len(c.nm)) if not c.is_input(k)]
    starts = {tuple(c.initial(tr)[comp]) for tr in trs}
    r = c.run_certified()
    Sf = strict_float(c)
    rf = Sf.result()
    c.hc = np.array(hc_array(Sf))
    own = c.check()
    tight = sorted(c.per_island.items(), key=lambda x: x[1])[:3]
    gcl = clear3(c, tile_of)
    out(f"  {label}: {len(c.nm)} islands, inputs {list(c.inputs)}, cycles {c.cycles}; float window "
        f"{float(r['window']):+.4f}; strict ok {rf['ok']} (min slack {float(rf['min_slack']):+.4f}, constant islands "
        f"{len(rf['constant'])}); wrong own {own[0]}/{own[1]}; (R) violations {len(bad)}; race (falls, other) "
        f"({falls}, {other}); L1 {L1}; one start state {len(starts) == 1}; cross-cell clearance {gcl[0]:.3f}; "
        f"tightest " + ", ".join(f"{k} {v:+.4f}" for k, v in tight) + f"  ({time.time() - t0:.0f} s)")
    save()
    if exact:
        t1 = time.time()
        Se = strict_exact(c, ANG, "dyadic")
        re_ = Se.result()
        eta, why = Se.max_eta_strict()
        out(f"    StrictExact [dyadic]: ok {re_['ok']}, window {float(re_['window']):+.6f}, min slack "
            f"{float(re_['min_slack']):+.6f}, max eta {float(eta) if eta is not None else None} ({why})  "
            f"({time.time() - t1:.0f} s)")
        save()


CERT_CIRCUITS = {
    "cert1": ("one NAND, two input operands", 2, [(0, 1)], [2]),
    "cert2": ("chain of two: g1 = NAND(x0, g0), g0 = NAND(x0, x1)", 2, [(0, 1), (0, 2)], [3]),
    "cert3": ("chain of three: g2 = NAND(x0, g1), g1 = NAND(x0, g0), g0 = NAND(x0, x1)", 2, [(0, 1), (0, 2), (0, 3)],
              [4]),
}


def inst(tl=None, which=(), exact=False):
    tl = tl or real_tiles()
    inst_interface(tl)
    out("")
    out("== crossing-free circuits of the scheme (m <= 3, n <= 3, every input used, only the last gate an output) ==")
    t0 = time.time()
    found = crossing_free_enum()
    by_m = {}
    for n, gates, cells, nr in found:
        by_m.setdefault(len(gates), []).append((n, gates, cells, nr))
    for m_, lst in sorted(by_m.items()):
        out(f"  m {m_}: {len(lst)} crossing-free circuits; e.g. " + "; ".join(f"n {n} {gs} ({cells} cells, {nr} retimers)"
                                                                       for n, gs, cells, nr in lst[:4]))
    out(f"  ({time.time() - t0:.0f} s)")
    out("")
    out("== snapping with the real tiles; abstract (P, spacer, value) against the island network ==")
    built = {}
    for key, (name, n, gates, outs) in CERT_CIRCUITS.items():
        t0 = time.time()
        c, sp, P, tile_of, info = instantiate(n, gates, outs, tl)
        built[key] = (c, sp, P, tile_of, info)
        ro = info["readouts"]
        out(f"  {name}: {info['islands']} islands, {len(info['g'])} cells {info['types']}, cycles {info['cycles']}; "
            f"ports compared {info['ports']}: P mismatches {info['mism_P']}, spacer mismatches {info['mism_sp']}, "
            f"ideal value mismatches {info['mism_v']}; read-out (ideal, polarity applied) = CVP for all "
            f"{len(ro)} inputs: {all(a == b for a, b in ro.values())}  ({time.time() - t0:.0f} s)")
        out("    cells: " + ", ".join(f"{k}:{v[0]}" for k, v in sorted(info["g"].items(), key=lambda x: (x[0][1], x[0][0]))))
        save()
    for key in which:
        name = CERT_CIRCUITS[key][0]
        c, sp, P, tile_of, info = built[key]
        out("")
        out(f"== certificate: {name} ==")
        certify3(c, sp, P, tile_of, exact=exact, label=name)
    return built


def inst_all(tl=None):
    """every enumerated crossing-free circuit (m <= 3, n <= 3): snap, compare, clearance"""
    tl = tl or real_tiles()
    out("== every crossing-free circuit of the enumeration, snapped with the real tiles ==")
    t0 = time.time()
    found = crossing_free_enum()
    agg = dict(n=0, P=0, sp=0, v=0, ro=0, ports=0, minclear=9.0, maxisl=0)
    for n, gates, cells, nr in found:
        m = len(gates)
        c, sp, P, tile_of, info = instantiate(n, gates, [n + m - 1], tl)
        cl = clear3(c, tile_of)[0]
        ro = all(a == b for a, b in info["readouts"].values())
        out(f"  n {n} m {m} {gates}: {info['islands']} islands, {cells} cells, {nr} retimers, cycles {info['cycles']}; "
            f"ports {info['ports']}, mismatches P/spacer/value {info['mism_P']}/{info['mism_sp']}/{info['mism_v']}; "
            f"read-out = CVP {ro}; clearance {cl:.3f}")
        agg["n"] += 1
        agg["P"] += info["mism_P"]
        agg["sp"] += info["mism_sp"]
        agg["v"] += info["mism_v"]
        agg["ro"] += ro
        agg["ports"] += info["ports"]
        agg["minclear"] = min(agg["minclear"], cl)
        agg["maxisl"] = max(agg["maxisl"], info["islands"])
        save()
    out(f"  total {agg['n']} circuits, {agg['ports']} port comparisons: P mismatches {agg['P']}, spacer {agg['sp']}, "
        f"value {agg['v']}; read-out = CVP in {agg['ro']}/{agg['n']}; min cross-cell clearance {agg['minclear']:.3f}; "
        f"largest {agg['maxisl']} islands  ({time.time() - t0:.0f} s)")
    save()


def cross_range():
    """for which CROSS latencies is the crossing-free layout of the certified circuits unchanged?"""
    out("== CROSS latency range for which the crossing-free layouts are identical to the default ==")
    ref = {k: Layout(n, g, o, [0] * n, catalogue()).grid() for k, (_, n, g, o) in CERT_CIRCUITS.items()}
    same = []
    for xh in range(3, 61, 3):
        for xv in range(3, 61, 3):
            ok = all(Layout(n, g, o, [0] * n, catalogue(xh=xh, xv=xv)).grid() == ref[k]
                     for k, (_, n, g, o) in CERT_CIRCUITS.items())
            if ok:
                same.append((xh, xv))
    rect = [(a, b) for a in range(3, 22, 3) for b in range(3, 22, 3)]
    out(f"  identical for {len(same)} of {20 * 20} pairs (x_h, x_v) in [3, 60]^2 step 3; every pair with x_h <= 21 "
        f"and x_v <= 21 among them: {all(p in same for p in rect)} ((H, V, D) stays (23, 21, 8) there); the rest: "
        f"{sorted(p for p in same if p not in rect)}")
    save()


def main():
    args = sys.argv[1:]
    if len(args) and args[-1].endswith(".txt"):
        OUTFILE[0] = args.pop()
    out(f"layout2.py: CVP (NAND circuits) -> grid of real-interface tiles; checker; {time.strftime('%Y-%m-%d %H:%M')}")
    out("")
    if not args or "tests" in args:
        tests()
        mutations()
        growth()
    if "install" in args:
        inst_all()
        cross_range()
    if not args or "inst" in args or any(a.startswith("cert") for a in args):
        out("")
        inst(which=[a for a in args if a.startswith("cert")], exact="exact" in args)
    save()


if __name__ == "__main__":
    main()
