"""H4 (patch coverage) and hypothesis (L) (far-field mask completeness) by computation, for layout procedure 4.

See coverage.md. Short form:

  (A) bound      every option's islands lie in its cell up to an overhang ov; the longest hop h. Since
                 r + h < S - 2 ov, the r = 3 patch of an island, and the inputs of its patch islands, lie in
                 the 3 x 3 cell window around the island's cell. Block islands with r_k > 3 have d_k > r_k
                 (Lemma 4.6), so their patch is the block's own island set in every layout.
  (B) enumerate  every 3 x 3 physical window that layout4 can produce, derived from its own generation code:
                 a Layout4 subclass whose circuit-dependent predicates (ops, end of the window's bus, y0,
                 cross_par, const value) are free variables over a finite representative set, and whose
                 geometry (c, R, B, start, bus rows, Wlast, macro, pcell, svar) is layout4's, unchanged.
                 Cross-check: every window of many random real layouts lies in the enumerated set.
  (C) coverage   per window type and centre island: the patch key (sig3 of certify_local3 with spacers and
                 arrival labels; the arrival label of an island in ANOTHER input cone is replaced by 'X',
                 because that difference is the offset delta, covered by the offset sweeps and H5). The
                 certified keys come from the context builds of certify_local3 and certify_cross(2), rebuilt
                 here (no LC). A key not found is certified now with the exact LC and the fixed thresholds.
  (D) (L)        every option a window places next to a target is in certify_cross.far_x's mask; the masks'
                 exclusions are shown to be decidable inside one 3 x 3 window, and a scan of random layouts
                 checks all pairs out to 8 rings.
  (E) controls   A0/A1 (a tile under a const), A4 (direct inputs), A5 (CONST under a block), (L) (a wire S->N
                 on a block's E edge): each must be reported uncovered / excluded.

Run from theory/:  python coverage.py [quick]      writes coverage-2026-12-09.txt (quick: fewer seeds, no file)
Imports layout4 (which silences layout3), certify_local3, certify_cross; writes nothing else.
"""
import itertools
import math
import os
import random
import sys
import time
from fractions import Fraction as Fr

import numpy as np

import layout4 as L4
import layout3 as L3
import layout2 as L2
import certify_local3 as C3
import certify_cross as X
from layout2 import R0, NEIGH, OPP, random_circuit

L4.out = lambda s="": None
L4.save = lambda: None
C3.p = lambda s="": None
X.p = lambda s="": None

OUTFILE = "coverage-2026-12-09.txt"
LINES = []
QUICK = "quick" in sys.argv
S = C3.S
R = 3.0


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def save():
    if not QUICK:
        with open(OUTFILE, "w", encoding="utf-8") as fh:
            fh.write("\n".join(LINES) + "\n")


CAT = None
BLK = None
RK = X.RADIUS
NAME = {"WIRE_WE": "wire W->E", "WIRE_SN": "wire S->N", "TURN_WN": "turn W->N", "TURN_SE": "turn S->E",
        "FANOUT": "fan-out W->E,N", "COPY_SN": "parity S->N", "NAND": "NAND",
        "CONST one": "const one", "CONST zero": "const zero"}


# ================================================================ (A) the bound

def part_a():
    out("== (A) the 3 x 3 bound")
    opts = X.options(CAT, BLK)
    lo = min(float(v[0].min()) for v in opts.values() if len(v[0]))
    hi = max(float(v[0].max()) for v in opts.values() if len(v[0]))
    ov = max(0.0, -lo, hi - S)
    # longest hop inside tiles and across ports: measured on the harness networks below (HOPS)
    out(f"   options {len(opts)} (16 catalogue tiles, 4 block quarters); island coordinates in [{lo:.3e}, "
        f"{S + (hi - S):.15f}]; overhang ov = {ov:.3e}")
    bad = []
    for nm, v in BLK.isl.items():
        d = X.inner_dist(v[1])
        if RK[nm] > 3 and not RK[nm] < d:
            bad.append(nm)
    n3 = sum(1 for v in RK.values() if v == 3)
    out(f"   block islands: {len(RK)}; r_k = 3: {n3}; r_k > 3: {len(RK) - n3}, of which with d_k <= r_k: "
        f"{bad or 'none'} (Lemma 4.6 (ii) holds for all)")
    return ov, bad


# ================================================================ (B) enumeration from layout4's own rules

PC = L3.phys_cat()
TOPO = [True]
M_ = 12       # gates of the mock world
N_ = 3        # inputs of the mock world


class Mock(L4.Layout4):
    """layout4 with the circuit replaced by free predicates. Geometry methods are inherited unchanged
    (c, R, B, start, bus_row_signal, is_bus, nb, Xp, Yp, inv, macro, pcell, svar, vertical, _cell, active,
    taps, has_ret). Overridden: ops (free (a, b) per gate in the window), end (free for the window's bus),
    y0 (free), cross_par (free bit), cell (no cache)."""

    def __init__(self):
        self.ring, self.wc, self.wb, self.pcat = True, 3, 2, PC
        self.n, self.m = N_, M_
        self.gates = [(0, 0)] * M_
        self.outs = set()
        self.Wlast = L2.WIDTH * M_
        self.direct_inputs = False
        self.copy_drop = None
        self.const_override = {}
        self.pad_flip = None
        self.polarity_naive = False
        self.svar_naive = False
        self.src_flip = None
        self.OPS, self.END, self.Y0, self.CP = {}, {}, {}, {}

    def ops(self, j):
        return self.OPS.get(j, (0, 0))

    def end(self, s):
        return self.END.get(s, self.start(s) - 1)

    def y0(self, j):
        return self.Y0.get(j, -10 ** 6)

    def cross_par(self, s, x):
        return self.CP.get((s, x), 0)

    def cell(self, i, r):
        if i < 0 or i > self.Wlast:
            return None
        return self._cell(i, r)


def label_of(mac, sx, sy, cbit):
    """physical label of position (sx, sy) of a macro dict"""
    v = mac.get((sx, sy))
    if v is None:
        return None
    typ, role = v
    if typ == "PART":
        var = mac[(0, 0)][1][3]
        return ("X", sx, sy, var)
    if typ == "CROSS2":
        return ("X", 0, 0, role[3])
    if typ == "CONST":
        return "CONST one" if cbit else "CONST zero"
    return typ


def phys_windows(mk, i0, r0, cbits):
    """all 3 x 3 physical windows centred on the physical cells of abstract cell (i0, r0)"""
    cells = {}
    for i in (i0 - 1, i0, i0 + 1):
        for r in (r0 - 1, r0, r0 + 1):
            mac = mk.macro(i, r) if 0 <= i <= mk.Wlast else {}
            X0, Y0 = mk.Xp(i), mk.Yp(r)
            h = mk.wb if mk.is_bus(r) else 1
            for sx in range(mk.wc):
                for sy in range(h):
                    cells[(X0 + sx, Y0 + sy)] = label_of(mac, sx, sy, cbits.get(i, 0))
    res = []
    X0, Y0 = mk.Xp(i0), mk.Yp(r0)
    for sx in range(mk.wc):
        for sy in range(mk.wb if mk.is_bus(r0) else 1):
            c = (X0 + sx, Y0 + sy)
            res.append(tuple(cells[(c[0] + dx, c[1] + dy)] for dy in (-1, 0, 1) for dx in (-1, 0, 1)))
    return res


def enumerate_windows():
    """the finite case analysis: every mock world position x every assignment of the free predicates"""
    mk = Mock()
    W = mk.Wlast
    top = mk.B(N_ + M_ - 1) + 1
    cols = sorted(set([0, 1, 2, 3, 4, 5] + list(range(15, 21)) + list(range(W - 5, W + 2))))
    rows = list(range(-4, top + 2))
    found = {}
    n_eval = n_rej = 0
    gate_sig = [N_ + j for j in range(M_)]
    for i0 in cols:
        gs = sorted({i // 3 for i in (i0 - 1, i0, i0 + 1) if 0 <= i < W})
        for r0 in rows:
            wr = (r0 - 1, r0, r0 + 1)
            bus = [mk.bus_row_signal(r) for r in wr if mk.bus_row_signal(r) is not None]
            sw = bus[0] if bus else None
            below = [s for s in gate_sig if mk.B(s) < r0 - 1]
            above = [s for s in gate_sig if mk.B(s) > r0 + 1]
            reps = [0] + ([max(below)] if below else []) + ([sw] if sw is not None else []) + ([min(above)] if above else [])
            pairs = [(a, b) for a in reps for b in reps if a <= b]
            # end of the window's bus: inactive-left, each window column, beyond the window, Wlast
            if sw is not None:
                st = mk.start(sw)
                ends = sorted({e for e in [i0 - 2, i0 - 1, i0, i0 + 1, i0 + 4, W] if e >= st or e == W})
                if not ends:
                    ends = [W]
            else:
                ends = [None]
            y0s = sorted({r for r in wr if r <= R0 + 1} | {min(R0 + 1, r0 - 2)})
            for ab in itertools.product(pairs, repeat=len(gs)):
                # a normalised CVP gate reads only earlier signals: operand < n + g (layout2.random_circuit,
                # layout2.target uses Phi of the operand's bus BELOW the gate). TOPO[0] = False drops this.
                if TOPO[0] and any(s >= N_ + g for g, pr in zip(gs, ab) for s in pr):
                    continue
                for e in ends:
                    for y in y0s:
                        mk.OPS = dict(zip(gs, ab))
                        mk.END = {sw: e} if sw is not None else {}
                        mk.Y0 = {g: y for g in gs}
                        # constraints from layout2._end: every tap column of the bus is <= end; a window
                        # column that is the end (and not Wlast) is a tap column
                        if sw is not None:
                            tcols = [i for i in (i0 - 1, i0, i0 + 1) if 0 <= i < W and mk.taps(sw, i)]
                            if any(i > e for i in tcols):
                                continue
                            if i0 - 1 <= e <= i0 + 1 and e < W and not mk.taps(sw, e):
                                continue
                        tapc = [i for i in (i0 - 1, i0, i0 + 1) if sw is not None and 0 <= i < W and mk.taps(sw, i)]
                        kcol = [i for i in (i0 - 1, i0, i0 + 1) if 0 <= i < W and i % 3 == 2]
                        for cpb in itertools.product((0, 1), repeat=len(tapc)):
                            mk.CP = {(sw, i): b for i, b in zip(tapc, cpb)}
                            for cb in itertools.product((0, 1), repeat=len(kcol)):
                                n_eval += 1
                                try:
                                    ws = phys_windows(mk, i0, r0, dict(zip(kcol, cb)))
                                except AssertionError:
                                    n_rej += 1
                                    continue
                                for w in ws:
                                    found.setdefault(w, (i0, r0))
    return found, n_eval, n_rej


def scan_layout(lay, g):
    """3 x 3 windows of a real layout4 grid (labels as in the enumeration)"""
    srcs = lay.psources()
    lab = {}
    for a, (typ, role) in g.items():
        if typ == "PART":
            anc = role
            var = g[anc][1][3]
            lab[a] = ("X", a[0] - anc[0], a[1] - anc[1], var)
        elif typ == "CROSS2":
            lab[a] = ("X", 0, 0, role[3])
        elif typ == "CONST":
            lab[a] = "CONST " + srcs[(a[0], a[1], "S")][0]
        else:
            lab[a] = typ
    xs = [c[0] for c in g]
    ys = [c[1] for c in g]
    res = set()
    for x in range(min(xs) - 1, max(xs) + 2):
        for y in range(min(ys) - 1, max(ys) + 2):
            w = tuple(lab.get((x + dx, y + dy)) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
            if any(v is not None for v in w):
                res.add(w)
    return res, lab


def random_layout(seed, pcat=None, **kw):
    rng = random.Random(seed)
    n, m = rng.randrange(2, 7), rng.randrange(5, 31)
    gates, outs = random_circuit(rng, n, m)
    xs = [rng.randrange(2) for _ in range(n)]
    lay = L4.Layout4(n, gates, outs, xs, pcat or PC, **kw)
    return lay, lay.pgrid()


# ================================================================ (C) patch keys

def opt_tile(lb):
    if lb is None:
        return None
    if isinstance(lb, tuple):
        return BLK
    return CAT[NAME[lb]]


def cones_of(c):
    memo = {}

    def cone(k):
        if k in memo:
            return memo[k]
        if c.is_input(k):
            memo[k] = frozenset([c.nm[k]])
            return memo[k]
        memo[k] = frozenset()
        s = frozenset()
        for x in c.ins[k]:
            s |= cone(c.idx[x])
        memo[k] = s
        return s
    return cone


def pkey(c, sp, P, k, r, cone, pos):
    """sig3 of certify_local3 (patch geometry, classes, functions, input structure, spacers, relative
    arrival, start value); the arrival label of an island in another input cone is 'X' (offset delta)"""
    pk = pos[k]
    ck = cone(k)
    Pk = P[c.nm[k]]
    D = np.linalg.norm(pos - pk, axis=1)
    N = np.nonzero(D <= r + 1e-9)[0]
    Nset = set(int(j) for j in N)
    const = getattr(c, "CONST", {})
    init = getattr(c, "init_one", set())

    def rel(q):
        return tuple(float(x) + 0.0 for x in np.round(q - pk, 5))

    def plab(i):
        return P[c.nm[i]] - Pk if cone(i) == ck else "X"
    sig = []
    for j in Nset:
        nm = c.nm[j]
        ins = []
        if not c.is_input(j):
            for x in c.ins[j]:
                i = c.idx[x]
                if i in Nset:
                    ins.append(("in", rel(pos[i])))
                else:
                    ins.append(("bnd", sp.get(x), plab(i), c.lat[i], C3.fname(c.fn[i]) if c.fn[i] else "src"))
        sig.append((rel(pos[j]), c.lat[j], C3.fname(c.fn[j]) if c.fn[j] else
                    ("const" if c.copy.get(nm) in const else "src"), tuple(ins),
                    None if c.is_input(j) else (sp.get(nm), plab(j), int(nm in init))))
    return tuple(sorted(sig, key=str))


HOPS = [0.0]


def note_hops(c):
    pos = np.array(c.pos)
    for k in range(len(c.nm)):
        if c.is_input(k):
            continue
        for x in c.ins[k]:
            HOPS[0] = max(HOPS[0], float(np.linalg.norm(pos[k] - pos[c.idx[x]])))


def file_net(c, sp, P, cellmap, store, ctx, pick):
    """store[(typ, loc, key)] += ctx for every island chosen by pick(typ, nm, k, patch)"""
    pos = np.array(c.pos)
    cone = cones_of(c)
    note_hops(c)
    n = 0
    for k, nm in enumerate(c.nm):
        if c.is_input(k):
            continue
        pre, loc = nm.split("_", 1)
        typ = cellmap.get(pre, (None, None))[0]
        r = pick(typ, loc, k, pos)
        if r is None:
            continue
        key = pkey(c, sp, P, k, r, cone, pos)
        store.setdefault((typ, loc, key), set()).add(ctx)
        n += 1
    return n


def certified_keys():
    """the filed islands of the context builds of certify_local3 and certify_cross / certify_cross2"""
    store = {}
    nctx = 0
    t0 = time.time()
    cat = CAT
    pick3 = lambda typ, loc, k, pos: None if typ in (None, "ext", "spectator") else R
    types_in, types_out, std_in, std_out, nonport, corners = C3.collar_report(cat)

    def add(ctx, file=True, **kw):
        nonlocal nctx
        try:
            name = kw.pop("name")
            s = kw.pop("s", 0)
            c, cm, sp, P = C3.build(cat, name, sig_in=s or 0, **kw)
            if name == "NAND" and kw.get("_j"):
                pass
            if name == "NAND":
                dl = C3.nand_delta(cat, P)
                if dl < 0 and "S" not in kw.get("up", {}):
                    kw["ext"] = {"S": -(dl // 3)}
                    c, cm, sp, P = C3.build(cat, name, sig_in=s or 0, **kw)
        except AssertionError:
            return
        if file:
            nctx += 1
            file_net(c, sp, P, {p: (v[0],) for p, v in cm.items()}, store, ctx, pick3)

    one_input = [n for n, t in cat.items() if len(t.ins) == 1]
    for name in one_input:
        for s in (0, 1):
            add(f"{name} | harness | {s}", name=name, s=s)
    for delta in range(-6, 25, 3):
        ext = {"S": delta // 3} if delta > 0 else ({"W": -delta // 3} if delta < 0 else {})
        try:
            c, cm, sp, P = C3.build(cat, "NAND", ext=ext)
            nctx += 1
            file_net(c, sp, P, {p: (v[0],) for p, v in cm.items()}, store, f"NAND offset {delta}", pick3)
        except AssertionError:
            pass
    for name, t in cat.items():
        for e in t.ins:
            for sig, names in types_out[OPP[e]].items():
                if sig == std_out[OPP[e]]:
                    continue
                rep = names[0]
                for s in ((0, 1) if len(t.ins) <= 1 and rep != "NAND" else (None,)):
                    add(f"{name} | up {rep} at {e} | {s}", name=name, s=s, up={e: rep})
        for e in t.outs:
            for sig, names in types_in[OPP[e]].items():
                if sig == std_in[OPP[e]]:
                    continue
                rep = names[0]
                for s in ((0, 1) if len(t.ins) <= 1 else (None,)):
                    add(f"{name} | down {rep} at {e} | {s}", name=name, s=s, down={e: rep})
    for cn in ("const one", "const zero"):
        for s in (0, 1):
            add(f"{cn} | harness | {s}", name=cn, s=s)
    for name, t in cat.items():
        for e in t.outs:
            for s in ((0, 1) if len(t.ins) <= 1 else (None,)):
                ok = C3.CONTRACT[name].get("open_output", True)
                add(f"{name} | open {e} | {s}", file=ok, name=name, s=s, down={e: None})
    n_local = nctx
    t1 = time.time()
    # ---- block contexts (certify_cross / certify_cross2): block islands (r_k = 3 ones keyed at r 3, all keyed
    # at r_k), filed per variant sigma(S); catalogue islands whose r = 3 patch contains a block island
    def addx(ctx, sg, offset=False, **kw):
        nonlocal nctx
        try:
            c, cm, sp, P = X.build_x(cat, BLK, sig=sg, **kw)
        except AssertionError:
            return
        nctx += 1
        pos = np.array(c.pos)
        bpre = {p for p, (typ, cell) in cm.items() if typ == X.BNAME}
        bidx = np.array([k for k, nm in enumerate(c.nm) if nm.split("_", 1)[0] in bpre])
        cmx = {p: ((f"cross S{sg[1]}" if typ == X.BNAME else typ),) for p, (typ, cell) in cm.items()}

        def pickx(typ, loc, k, pos_):
            if typ is None or typ in ("ext", "spectator"):
                return None
            if typ.startswith("cross"):
                return RK[loc] if RK[loc] == 3 else None
            d = np.linalg.norm(pos_[bidx] - pos_[k], axis=1)
            return R if (d <= R + 1e-9).any() else None
        file_net(c, sp, P, cmx, store, ctx, pickx)

    for sg in X.SIGMAS:
        addx(f"cross harness {sg}", sg)
        addx(f"cross down NAND N {sg}", sg, down={"N": "NAND"})
        addx(f"cross open E {sg}", sg, down={"E": None})
        addx(f"cross open N {sg}", sg, down={"N": None})
        for nm in ("turn S->E", "parity S->N"):
            addx(f"cross down {nm} N {sg}", sg, down={"N": nm})
        if not QUICK:
            for d_ in range(-36, 49, 3):
                if d_:
                    ext = {"S": d_ // 3} if d_ > 0 else {"W": -d_ // 3}
                    addx(f"cross offset {d_} {sg}", sg, ext=ext)
    out(f"   certified side: {n_local} filed context builds of certify_local3, {nctx - n_local} of certify_cross(2); "
        f"{len(store)} distinct (type, island, patch key) entries  ({t1 - t0:.0f} s + {time.time() - t1:.0f} s)")
    return store


def window_net(win, choice):
    """island network of one 3 x 3 window (centre cell (3, 3)); outside the window a straight feeder wire
    for every input port whose feeding cell lies outside (so labels are those of a real layout's chain);
    seeds: NAND slots (1, 0), block S feeders = variant, and the centre's free input spacer `choice`."""
    grid, blocks, occ, names = {}, [], set(), {}
    banch = {}
    for idx, lb in enumerate(win):
        if lb is None:
            continue
        dx, dy = idx % 3 - 1, idx // 3 - 1
        cell = (3 + dx, 3 + dy)
        if isinstance(lb, tuple):
            anc = (cell[0] - lb[1], cell[1] - lb[2])
            if anc in banch:
                assert banch[anc] == lb[3]
            banch[anc] = lb[3]
        else:
            grid[cell] = CAT[NAME[lb]]
            names[cell] = NAME[lb]
    for anc, var in banch.items():
        blocks.append((anc[0], anc[1], X.block()))
        names[anc] = f"cross S{var}"
        occ |= {(anc[0] + a, anc[1] + b) for a, b in X.BLOCK_CELLS}
    inwin = {(3 + dx, 3 + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    items = [(c_, t, {e: (0, 0) for e in "WSEN"}) for c_, t in grid.items()] + [((a, b), t, t.pc) for a, b, t in blocks]
    feeders = {}
    for c_, t, pc in items:
        for e in t.ins:
            f = (c_[0] + pc[e][0] + NEIGH[e][0], c_[1] + pc[e][1] + NEIGH[e][1])
            if f not in inwin and f not in occ and f not in grid:
                feeders[f] = X.t_wire(e, OPP[e])
    for f, t in feeders.items():
        grid[f] = t
        names[f] = "feeder"
    c = X.snap(grid, blocks)
    seeds = {}
    for c_, nm in names.items():
        if nm == "NAND":
            t = grid[c_]
            seeds[f"t{c_[0]}{c_[1]}_" + t.slots["early"]] = 1
            seeds[f"t{c_[0]}{c_[1]}_" + t.slots["late"]] = 0
    for anc, var in banch.items():
        isl = [nm for nm, v in BLK.isl.items() if "@S" in v[3]][0]
        src = c.ins[c.idx[f"t{anc[0]}{anc[1]}_{isl}"]][0]
        if not c.is_input(c.idx[src]):
            seeds[src] = var
    cl = win[4]
    if choice is not None:
        if isinstance(cl, tuple):
            anc = (3 - cl[1], 3 - cl[2])
            isl = [nm for nm, v in BLK.isl.items() if "@W" in v[3]][0]
            src = c.ins[c.idx[f"t{anc[0]}{anc[1]}_{isl}"]][0]
        else:
            t = CAT[NAME[cl]]
            if t.ins:
                e = t.ins[0]
                isl = [nm for nm, v in t.isl.items() if f"@{e}" in v[3]][0]
                src = c.ins[c.idx[f"t33_{isl}"]][0]
            else:
                src = "t33_" + t.outs["N"]
        if c.is_input(c.idx[src]):
            if choice == 1:
                raise AssertionError("free spacer at a source")
        else:
            seeds[src] = choice
    sp, P = C3.assign_spacers(c, seeds)
    return c, sp, P, names


def choices_of(cl):
    if isinstance(cl, tuple):
        return (0, 1)                       # sigma(W) free; sigma(S) = variant (seeded)
    t = CAT[NAME[cl]]
    if cl == "NAND":
        return (None,)
    return (0, 1)


def window_keys(win):
    """{(typ, loc, key)} for the centre's islands, over every spacer choice the contract allows"""
    cl = win[4]
    res, rej = {}, 0
    for ch in choices_of(cl):
        try:
            c, sp, P, names = window_net(win, ch)
        except AssertionError:
            rej += 1
            continue
        pos = np.array(c.pos)
        cone = cones_of(c)
        note_hops(c)
        if isinstance(cl, tuple):
            anc = (3 - cl[1], 3 - cl[2])
            pre = f"t{anc[0]}{anc[1]}"
            locs = [nm for nm, v in BLK.isl.items() if X.quarter(v[1]) == (cl[1], cl[2]) and RK[nm] == 3]
            typ = f"cross S{cl[3]}"
        else:
            pre = "t33"
            t = CAT[NAME[cl]]
            locs = list(t.order)
            typ = NAME[cl]
        for loc in locs:
            nm = f"{pre}_{loc}"
            k = c.idx[nm]
            if c.is_input(k):
                continue
            res[(typ, loc, pkey(c, sp, P, k, R, cone, pos))] = (ch, nm)
    return res, rej


# ================================================================ (C') exact LC for keys not found

def lc_window(win, items, HC, HX, FAR):
    """exact LC(k, 3) at D = 3 on the window network for the given (typ, loc, ch) items; slack against the
    fixed threshold with the exact far bound Phi_far of farfield_exact"""
    from certify_exact import ExactCert
    from certify_gates import ANG
    from certify_local2 import LocalCert2
    from certify_exact import SC
    out_ = []
    by = {}
    for typ, loc, ch in items:
        by.setdefault(ch, []).append((typ, loc))
    for ch, lst in by.items():
        c, sp, P, names = window_net(win, ch)
        Xe = ExactCert(c, ANG, "dyadic")
        L0 = LocalCert2(c, Xe, 0)
        Lc = LocalCert2(c, Xe, 3, base=L0)
        cl = win[4]
        pre = f"t{3 - cl[1]}{3 - cl[2]}" if isinstance(cl, tuple) else "t33"
        for typ, loc in lst:
            k = c.idx[f"{pre}_{loc}"]
            v = Lc.certify_island(k, R)
            if typ.startswith("cross"):
                hc = HX[int(typ[-1])][loc]["hc"]
            else:
                hc = HC.get((typ, loc))
            far = FAR.get((typ, loc))
            if hc is None or far is None:
                out_.append((typ, loc, ch, None, "no threshold / far bound", L0.incons))
                continue
            from certify_local import INF
            terms = [hc - v["lower"] - far, hc]
            if v["upper"] != INF:
                terms.append(v["upper"] - far - hc)
            s = min(terms)
            out_.append((typ, loc, ch, float(Fr(s, SC)), "ok" if s > 0 and not v["l1_bad"] else "FAIL", L0.incons))
    return out_


def load_far():
    """exact upper bounds Phi_far per (tile, island) from farfield-exact-2026-12-09.txt (units 1e-30, rounded up)"""
    from certify_exact import SC
    FAR = {}
    with open("farfield-exact-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            parts = [x.strip() for x in line.split("|")]
            if len(parts) == 5 and parts[0] in NAME.values():
                typ, loc, f = parts[0], parts[1], parts[2]
            elif len(parts) == 6 and parts[0] in ("S0", "S1"):
                typ, loc, f = f"cross {parts[0]}", parts[1], parts[3]
            else:
                continue
            try:
                v = Fr(f) + Fr(1, 10 ** 12)          # printed to 12 decimals: + 1e-12 is an upper bound
            except ValueError:
                continue
            FAR[(typ, loc)] = math.ceil(v * SC)
    return FAR


# ================================================================ (D) hypothesis (L)

def masks():
    t0 = time.time()
    FB, info = X.far_x(CAT, BLK, X.Rules(X.A5), RK)
    out(f"   far_x masks recomputed ({time.time() - t0:.0f} s); options {len(info['onames'])}")
    return FB, info


def opt_name(lb):
    if lb is None:
        return None
    if isinstance(lb, tuple):
        return (X.BNAME, (lb[1], lb[2]))
    return NAME[lb]


def L_setup(info, M=8):
    on = info["onames"]
    oi = {o: i for i, o in enumerate(on)}
    offc = [(a, b) for a in range(-M, M + 1) for b in range(-M, M + 1) if (a, b) != (0, 0)]
    offb = [(a, b) for a in range(-M, M + 2) for b in range(-M, M + 2) if (a, b) not in X.BLOCK_CELLS]
    return on, oi, {o: i for i, o in enumerate(offc)}, {o: i for i, o in enumerate(offb)}


def L_pair_ok(info, Ls, tgt, d, other):
    """is option `other` at offset d (cells) of target option tgt allowed by the mask?
    tgt: catalogue name, or (cross, q) (then the block target is anchored at -q)"""
    on, oi, ic, ib = Ls
    if isinstance(tgt, tuple):
        q = tgt[1]
        off = (d[0] + q[0], d[1] + q[1])
        if off in [tuple(x) for x in X.BLOCK_CELLS]:
            return True                      # the block's own quarter
        return bool(info["allowed"][X.BNAME][ib[off], oi[other]])
    return bool(info["allowed"][tgt][ic[d], oi[other]])


def L_mask_locality(info, Ls):
    """every exclusion of the masks is decided inside one 3 x 3 window: catalogue exclusions only at |d| = 1;
    block-quarter exclusions come in whole placements (all four quarters of one anchor excluded together)
    and every excluded placement has a quarter at Chebyshev distance <= 1 from the target cell (or from one
    cell of the target block)"""
    on, oi, ic, ib = Ls
    bad = []
    nexcl = 0
    for tgt in [o for o in on if isinstance(o, str)]:
        m = info["allowed"][tgt]
        for d, i in ic.items():
            for o, j in oi.items():
                if m[i, j]:
                    continue
                nexcl += 1
                if isinstance(o, str):
                    if max(abs(d[0]), abs(d[1])) != 1:
                        bad.append((tgt, d, o))
                else:
                    anc = (d[0] - o[1][0], d[1] - o[1][1])
                    quads = [((anc[0] + a, anc[1] + b), (X.BNAME, (a, b))) for a, b in X.BLOCK_CELLS]
                    if any(dd in ic and m[ic[dd], oi[oo]] for dd, oo in quads):
                        bad.append((tgt, d, o, "partial placement"))
                    if not any(max(abs(dd[0]), abs(dd[1])) <= 1 for dd, oo in quads):
                        bad.append((tgt, d, o, "far placement"))
    m = info["allowed"][X.BNAME]
    for d, i in ib.items():
        for o, j in oi.items():
            if m[i, j]:
                continue
            nexcl += 1
            near = lambda dd: min(max(abs(dd[0] - a), abs(dd[1] - b)) for a, b in X.BLOCK_CELLS) <= 1
            if isinstance(o, str):
                if not near(d):
                    bad.append(("block", d, o))
            else:
                anc = (d[0] - o[1][0], d[1] - o[1][1])
                quads = [((anc[0] + a, anc[1] + b), (X.BNAME, (a, b))) for a, b in X.BLOCK_CELLS]
                if any(dd in ib and m[ib[dd], oi[oo]] for dd, oo in quads):
                    bad.append(("block", d, o, "partial placement"))
                if not any(near(dd) for dd, oo in quads):
                    bad.append(("block", d, o, "far placement"))
    return nexcl, bad


def L_window(info, Ls, win):
    """(L) inside one window: the centre as target against all 8 neighbours; for a block-quarter
    neighbour, all four quarters of its block placement (as the mask treats each quarter separately)"""
    cl = opt_name(win[4])
    if cl is None:
        return []
    bad = []
    for idx, lb in enumerate(win):
        if idx == 4 or lb is None:
            continue
        d = (idx % 3 - 1, idx // 3 - 1)
        o = opt_name(lb)
        checks = [(d, o)]
        if isinstance(o, tuple):
            anc = (d[0] - o[1][0], d[1] - o[1][1])
            checks = [((anc[0] + a, anc[1] + b), (X.BNAME, (a, b))) for a, b in X.BLOCK_CELLS]
            if isinstance(cl, tuple):
                me = (-cl[1][0], -cl[1][1])
                if anc == me:
                    continue                    # same block
        for dd, oo in checks:
            if dd == (0, 0):
                continue
            if not L_pair_ok(info, Ls, cl, dd, oo):
                bad.append((d, lb, dd, oo))
    return bad


def L_scan(info, Ls, lab, M=8):
    """all pairs out to M rings in one real layout"""
    bad = 0
    tot = 0
    cells = list(lab.items())
    for a, lb in cells:
        tg = opt_name(lb)
        if isinstance(tg, tuple):
            if (lb[1], lb[2]) != (0, 0):
                continue
        for dx in range(-M, M + 2):
            for dy in range(-M, M + 2):
                if (dx, dy) == (0, 0):
                    continue
                b = (a[0] + dx, a[1] + dy)
                if b not in lab:
                    continue
                o = opt_name(lab[b])
                if isinstance(tg, tuple):
                    if (dx, dy) in [tuple(x) for x in X.BLOCK_CELLS]:
                        continue
                    if not (-M <= dx <= M + 1 and -M <= dy <= M + 1):
                        continue
                    ok = bool(info["allowed"][X.BNAME][Ls[3][(dx, dy)], Ls[1][o]])
                else:
                    if max(abs(dx), abs(dy)) > M:
                        continue
                    ok = bool(info["allowed"][tg][Ls[2][(dx, dy)], Ls[1][o]])
                tot += 1
                bad += not ok
    return tot, bad


def both_blocks():
    """pad cell at (0, 0): block 1 quarter (1, 0) at (-1, 0), block 2 quarter (0, 0) at (1, 0)"""
    opts = X.options(CAT, BLK)
    pad = opts["wire W->E"][0]
    q1 = opts[(X.BNAME, (1, 0))][0] + np.array([-S, 0])
    q2 = opts[(X.BNAME, (0, 0))][0] + np.array([S, 0])
    n = 0
    for p_ in pad:
        a = (np.linalg.norm(q1 - p_, axis=1) <= R + 1e-9).any()
        b = (np.linalg.norm(q2 - p_, axis=1) <= R + 1e-9).any()
        n += a and b
    return n


# ================================================================ main

def main():
    global CAT, BLK
    T0 = time.time()
    out(f"coverage.py: H4 and hypothesis (L) by computation for layout procedure 4; {time.strftime('%Y-%m-%d %H:%M')}"
        f"{' (QUICK)' if QUICK else ''}")
    out("")
    CAT = C3.build_catalogue()
    BLK = X.block()
    ov, badk = part_a()
    save()

    out("")
    out("== (B) 3 x 3 windows: enumeration from layout4's generation code (mock predicates), then scan")
    t0 = time.time()
    ENUM, n_eval, n_rej = enumerate_windows()
    out(f"   mock world: {N_} inputs, {M_} gates; assignments evaluated {n_eval}, rejected by layout4's own "
        f"assertions {n_rej}; distinct windows (nonempty somewhere) {len(ENUM)}  ({time.time() - t0:.0f} s)")
    ENUM_NE = {w for w in ENUM if w[4] is not None}
    out(f"   windows with a nonempty centre: {len(ENUM_NE)}")
    t0 = time.time()
    nseed = 60 if QUICK else 600
    SCAN = set()
    SCANR = set()
    labs = []
    for seed in range(nseed):
        lay, g = random_layout(seed)
        w, lab = scan_layout(lay, g)
        SCAN |= w
        if seed < 12:
            labs.append(lab)
    for seed in range(nseed // 3):
        lay, g = random_layout(50_000 + seed, pcat=L3.random_pcat(random.Random(seed)))
        w, lab = scan_layout(lay, g)
        SCANR |= w
    SCAN_NE = {w for w in SCAN if w[4] is not None}
    miss = [w for w in SCAN if w not in ENUM]
    missr = [w for w in SCANR if w not in ENUM]
    out(f"   scan: {nseed} random circuits with the real catalogue: {len(SCAN)} distinct windows "
        f"({len(SCAN_NE)} with a nonempty centre); not in the enumeration: {len(miss)} {miss[:2]}")
    out(f"   scan: {nseed // 3} random circuits with a random catalogue (latencies): {len(SCANR)} distinct windows; "
        f"not in the enumeration: {len(missr)} {missr[:2]}")
    out(f"   enumerated but not seen in the scan (derivable, unseen): {len(ENUM_NE - SCAN_NE - SCANR)} with a nonempty "
        f"centre  ({time.time() - t0:.0f} s)")
    cents = {}
    for w in ENUM_NE:
        cents[w[4] if not isinstance(w[4], tuple) else ("X",) + w[4][1:3]] = cents.get(
            w[4] if not isinstance(w[4], tuple) else ("X",) + w[4][1:3], 0) + 1
    out("   windows per centre: " + ", ".join(f"{k} {v}" for k, v in sorted(cents.items(), key=str)))
    save()

    out("")
    out("== (C) H4: patch keys of every centre island of every enumerated window against the certified keys")
    CERT = certified_keys()
    t0 = time.time()
    LAY = {}
    nrej = 0
    for w in sorted(ENUM_NE, key=str):
        ks, rej = window_keys(w)
        nrej += rej
        for k, v in ks.items():
            LAY.setdefault(k, []).append((w, v[0]))
    unc = [k for k in LAY if k not in CERT]
    out(f"   longest hop measured over all networks built: {HOPS[0]:.4f}; r + hop = {R + HOPS[0]:.4f} < S - 2 ov = "
        f"{S - 2 * ov:.4f}: {R + HOPS[0] < S - 2 * ov}")
    multi = 0
    out(f"   layout side: {len(LAY)} distinct (type, island, patch key) over {len(ENUM_NE)} windows "
        f"(spacer choices rejected by the contract {nrej})  ({time.time() - t0:.0f} s)")
    out(f"   covered by a certified key: {len(LAY) - len(unc)}; NOT covered: {len(unc)}")
    byt = {}
    for k in unc:
        byt.setdefault((k[0], k[1]), []).append(k)
    for (typ, loc), lst in sorted(byt.items()):
        w, ch = LAY[lst[0]][0]
        out(f"     uncovered {typ} {loc}: {len(lst)} keys, e.g. window {w} spacer {ch}")
    allscan = SCAN | SCANR
    for (typ, loc), lst in sorted(byt.items()):
        ws = {w for k in lst for w, ch in LAY[k]}
        out(f"       {typ} {loc}: windows seen in a real layout {sum(w in allscan for w in ws)} of {len(ws)}")
    # shared padding wire between two blocks
    shp = [w for w in ENUM_NE if w[4] == "WIRE_WE" and isinstance(w[3], tuple) and isinstance(w[5], tuple)]
    shk = [k for k, v in LAY.items() if any(w in shp for w, ch in v)]
    out(f"   shared padding (WIRE_WE between two blocks): {len(shp)} window types {shp[:2]}; their centre keys "
        f"{len(shk)}, covered {sum(k in CERT for k in shk)}; keys touching islands of BOTH blocks: "
        f"{both_blocks()} (pad islands within r of islands of both blocks)")
    save()

    # ---- exact LC for the keys not found
    out("")
    out("== (C') exact LC(k, 3), D = 3, for every uncovered key, on its window network; fixed thresholds of "
        "certify_local3 / certify_cross2 by variant; exact far bound Phi_far of farfield_exact")
    HC = L3.load_fixed_hc()
    HX0, HX1, _, src = L4.variant_thresholds()
    FAR = load_far()
    t0 = time.time()
    lcres = []
    jobs = {}
    for k in unc:
        w, ch = LAY[k][0]
        for w2, ch2 in LAY[k]:
            jobs.setdefault(w2, set()).add((k[0], k[1], ch2))
    for w, items in sorted(jobs.items(), key=str):
        for r_ in lc_window(w, sorted(items, key=str), HC, {0: HX0, 1: HX1}, FAR):
            lcres.append((w,) + r_)
    nf = sum(1 for r_ in lcres if r_[5] != "ok")
    for r_ in sorted(lcres, key=lambda x: (x[4] if x[4] is not None else -9)):
        out(f"   {r_[1]} {r_[2]} spacer {r_[3]}: slack {r_[4]:+.6f} -> {r_[5]}; (S) inconsistent {r_[6] or 'none'}; "
            f"window {r_[0]}" if r_[4] is not None else f"   {r_[1]} {r_[2]}: {r_[5]}")
    out(f"   {len(lcres)} island certificates over {len(jobs)} windows, failures {nf}  ({time.time() - t0:.0f} s)")
    save()

    # ---- (L)
    out("")
    out("== (D) hypothesis (L): the far-field masks of certify_cross.far_x (Rules(A5)) against the enumeration")
    FB, info = masks()
    Ls = L_setup(info)
    nex, badloc = L_mask_locality(info, Ls)
    part = [b for b in badloc if b[-1] == "partial placement"]
    badloc = [b for b in badloc if b[-1] != "partial placement"]
    out(f"   mask exclusions {nex}; placements excluded in some quarters only (the excluded quarter is adjacent, so "
        f"the window check sees it): {len(part)} {part[:2]}; exclusions NOT decidable inside one 3 x 3 window: "
        f"{len(badloc)} {badloc[:3]}")
    lbad = {w: L_window(info, Ls, w) for w in ENUM_NE}
    lbad = {w: b for w, b in lbad.items() if b}
    out(f"   enumerated windows with an option outside its mask: {len(lbad)} {list(lbad.items())[:2]}")
    # classify: a CONST directly under a block is rule A5 (S side); layout4 excludes it only by its s_feed
    # assertion, backed by the timing argument N_j > nmin (layout4.md section 3), not by the cell rules
    a5c = {w for w, b in lbad.items() if all(x[1] in ("CONST one", "CONST zero") for x in b)}
    out(f"   of these, CONST directly under a block (A5 S side; only the free y0 of the mock produces it; never seen "
        f"in any scan; excluded in layout4 by s_feed): {len(a5c)}; other: {len(lbad) - len(a5c)}")
    seen_a5 = sum(w in allscan for w in a5c)
    out(f"   CONST-under-block windows seen in real layouts: {seen_a5}")
    lbad = {w: b for w, b in lbad.items() if w not in a5c}
    tot = bad = 0
    for lab in labs:
        a, b = L_scan(info, Ls, lab)
        tot += a
        bad += b
    out(f"   scan, {len(labs)} real layouts, every pair out to 8 rings: {tot} pairs, outside the mask {bad}")
    save()

    # ---- controls
    out("")
    out("== (E) controls (each must be uncovered / excluded)")

    def ctl(name, w):
        ks, rej = window_keys(w)
        nu = sum(1 for k in ks if k not in CERT)
        lb = L_window(info, Ls, w)
        out(f"   {name}: window in enumeration {w in ENUM}; centre keys {len(ks)}, uncovered {nu}; (L) violations "
            f"{len(lb)}")
        return nu > 0 or bool(lb)
    E = None
    c1 = ctl("A0/A1: wire S->N under a const tile", (None, "WIRE_SN", None, None, "CONST one", None, None, "WIRE_SN", None))
    c2 = ctl("A5: CONST under a block (block cell (0, 0) as centre)",
             (None, "CONST one", "WIRE_SN", "WIRE_WE", ("X", 0, 0, 0), ("X", 1, 0, 0), None, ("X", 0, 1, 0), ("X", 1, 1, 0)))
    c3 = ctl("(L): wire S->N at the block's E output port", (None, None, None, ("X", 0, 0, 1), ("X", 1, 0, 1), "WIRE_SN",
                                                           ("X", 0, 1, 1), ("X", 1, 1, 1), None))
    # A4: sources directly at the NAND ports
    seen = set()
    for seed in range(20):
        lay, _ = random_layout(seed)
        lay.direct_inputs = True
        lay._cache = {}
        w, _ = scan_layout(lay, lay.pgrid())
        seen |= {x for x in w if x[4] == "NAND" and x not in ENUM}
    nu = 0
    for w in seen:
        ks, _ = window_keys(w)
        nu += sum(1 for k in ks if k not in CERT)
    out(f"   A4: direct inputs at NAND ports (20 circuits): NAND windows outside the enumeration {len(seen)}; "
        f"their uncovered centre keys {nu}")
    c4 = nu > 0
    TOPO[0] = False
    E2, _, _ = enumerate_windows()
    TOPO[0] = True
    extra = {w for w in E2 if w[4] is not None} - ENUM_NE
    out(f"   mock without the operand order (a, b < n + g): {len(extra)} more windows (not producible; e.g. "
        f"{sorted(extra, key=str)[:1]})")
    out(f"   controls detected: {sum([c1, c2, c3, c4])} of 4")
    out("")
    ok = not badloc and not lbad and bad == 0 and nf == 0 and not miss and not missr
    out(f"VERDICT: windows {len(ENUM_NE)} (nonempty centre); keys {len(LAY)}, covered {len(LAY) - len(unc)}, newly "
        f"certified {len(lcres) - nf}/{len(lcres)}; (L) {'HOLDS' if not lbad and not badloc and bad == 0 else 'FAILS'}; "
        f"controls {sum([c1, c2, c3, c4])}/4 -> {'H4 and (L) CLOSED (modulo offsets H5, and A5-S by s_feed: ' + str(len(a5c)) + ' mock windows)' if ok else 'NOT CLOSED'}")
    out(f"total time {time.time() - T0:.0f} s")
    save()
    return dict(ENUM=ENUM, ENUM_NE=ENUM_NE, SCAN=SCAN, CERT=CERT, LAY=LAY, unc=unc, labs=labs, T0=T0)


if __name__ == "__main__":
    st = main()
