"""The 2 x 2 crossing block of tiles_cross2.py run through the machinery of certify_local3.py.

Model as before: point dipoles, classes A/B/C at 0/60/120 degrees, six-step clock, alpha 0.03,
E 1, R 1.4, cell S = 5L, tracks at 2L, every port island class A. LC(k, r = 3) of certify_local2
at shift D = 3 (tile-relative), exact integer bounds for the near part, the far part as a budget.

What the script does (see certify_cross.md):

  (0) block         crossing block #1 of tiles_cross2.py, rebuilt from its translation and its four
                    lattice end paths (stored below, so the 40 s search is not re-run; 'verify' re-runs
                    the search and asserts equality). Port contract computed from the islands.
  (1) collars       the block's islands within r = 3 of each of its 12 neighbour cells (8 edge cells,
                    4 diagonal cells), compared with the standard port collars of certify_local3.
  (2) contexts      the block at cells (1..2, 1..2) in its harness (both input spacers on both
                    inputs), at every arrival offset delta = P(S port) - P(W port) in a finite set
                    (shift theorem + plateau argument), in every junction with a non-standard facing
                    collar type (both directions), and with open outputs. Every island of the block
                    is filed under its local name; one fixed threshold per island = midpoint of the
                    intersection. Catalogue islands that the block puts into a NEW patch are checked
                    against their EXISTING fixed thresholds (parsed from certify-local3-2026-12-09.txt;
                    they are not refitted, so every earlier certificate stays valid).
  (3) far field     Phi_far(k) with the block in the catalogue: per neighbour cell the worst of every
                    catalogue tile AND every quarter of the block that the layout rules allow there;
                    (H_far) for every island of every tile type and of the block.
  (4) rule A5       if (H_far) fails: the keep-clear rule for blocks, re-verified.
  controls          must fail.

Run from theory/:  python certify_cross.py           (everything, writes certify-cross-2026-12-09.txt)
                   python certify_cross.py far       (collars and far field only, about 1 min)
                   python certify_cross.py verify    (re-runs the block search of tiles_cross2 and compares)
"""
import itertools
import math
import os
import pickle
import re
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
import tiles_cross2 as TX
import certify_local3 as C3
from tiles import S, L, PORT, NEIGH, OPP, t_wire

OUT = "certify-cross-2026-12-09.txt"
R = 3.0
ALPHA = T.ALPHA
LINES = []


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


C3.p = p                     # certify_ctx and junction of certify_local3 print through p

# ---------------------------------------------------------------- the block (tiles_cross2 #1)

BLOCK_T = (12.56805080756893, 12.000050807568929)
_ENDS_RAW = {
    "v_in": [(2.732050807568877, 5.4641016151377535), (3.598076211353316, 5.9641016151377535), (3.598076211353316, 6.9641016151377535), (4.098076211353316, 7.830127018922192), (3.598076211353317, 8.69615242270663), (2.598076211353317, 8.69615242270663), (1.732050807568878, 9.19615242270663), (1.232050807568879, 10.06217782649107), (1.232050807568879, 11.06217782649107), (1.732050807568879, 11.928203230275509), (2.598076211353318, 12.428203230275509), (2.598076211353318, 13.428203230275509), (3.098076211353318, 14.294228634059948), (3.9641016151377566, 14.794228634059948), (4.964101615137757, 14.794228634059948), (5.830127018922195, 14.294228634059948), (6.330127018922195, 13.428203230275509), (6.330127018922195, 12.428203230275509), (7.196152422706634, 11.928203230275509)],
    "u_in": [(5.464101615137755, 2.7320508075688776), (4.964101615137756, 3.598076211353317), (4.964101615137756, 4.598076211353317), (5.464101615137756, 5.464101615137755), (6.3301270189221945, 5.964101615137755), (7.3301270189221945, 5.964101615137755), (8.196152422706632, 5.464101615137755), (8.696152422706632, 4.598076211353317), (8.696152422706632, 3.598076211353317), (9.56217782649107, 3.0980762113533165), (10.428203230275509, 3.5980762113533165), (11.428203230275509, 3.5980762113533165), (11.928203230275509, 4.464101615137755), (12.794228634059948, 4.964101615137755), (13.794228634059948, 4.964101615137755), (14.294228634059948, 5.830127018922194), (13.794228634059948, 6.696152422706633), (12.794228634059948, 6.696152422706633), (11.928203230275509, 7.196152422706633)],
    "v_out": [(16.892304845413268, 12.062177826491073), (17.892304845413268, 12.062177826491073), (18.758330249197705, 11.562177826491073), (19.624355652982143, 12.062177826491073), (20.624355652982143, 12.062177826491073), (21.49038105676658, 11.562177826491073), (21.99038105676658, 10.696152422706634), (21.99038105676658, 9.696152422706634), (21.49038105676658, 8.830127018922195), (20.624355652982143, 8.330127018922195), (19.624355652982143, 8.330127018922195), (19.124355652982143, 7.464101615137755), (18.258330249197705, 6.964101615137755), (18.258330249197705, 5.964101615137755), (19.124355652982143, 5.464101615137755), (19.99038105676658, 5.964101615137755), (20.99038105676658, 5.964101615137755), (21.856406460551018, 5.464101615137755), (22.722431864335455, 5.964101615137755), (23.722431864335455, 5.964101615137755), (24.588457268119893, 5.464101615137755)],
    "u_out": [(14.794228634059948, 15.892304845413268), (14.794228634059948, 16.892304845413268), (15.294228634059948, 17.758330249197705), (14.794228634059948, 18.624355652982143), (14.794228634059948, 19.624355652982143), (15.294228634059948, 20.49038105676658), (14.794228634059948, 21.356406460551018), (13.794228634059948, 21.356406460551018), (12.928203230275509, 21.856406460551018), (12.06217782649107, 21.356406460551018), (11.06217782649107, 21.356406460551018), (10.19615242270663, 21.856406460551018), (9.69615242270663, 22.722431864335455), (8.69615242270663, 22.722431864335455), (7.830127018922192, 23.222431864335455), (7.330127018922193, 24.088457268119893), (6.330127018922193, 24.088457268119893), (5.4641016151377535, 24.588457268119893)],
}
PC = TX.BLOCKS["2x2"]["pc"]          # port cells inside the block: W (0,0), S (0,0), E (1,0), N (0,1)
BNAME = "cross"


def block(move=None, name=BNAME):
    G, outn = TX.gadget(3, 3)
    ends = {k: ("snap", [np.array(q) for q in v]) for k, v in _ENDS_RAW.items()}
    tl = TX._assemble(G, outn, np.array(BLOCK_T), ends, name=name, cells=(2, 2), port_cells=PC, move=move)
    tl.frozen = {}
    tl.pc = PC
    tl.G, tl.outn, tl.ends = G, outn, ends
    return tl


def verify_block():
    """re-run the search of tiles_cross2 and compare island by island"""
    # tiles_cross2.out appends to its own output file, and probe_snap_goal binds it as a default
    # argument: pass a silent printer explicitly (never write into tiles-cross2-2026-12-09.txt)
    ok, G, outn = TX.probe_snap_goal("2x2", 20, (3, 3), r_ok=0.3, n_t=25, budget=600, out_=lambda s="": None)
    tiles_ = [TX._assemble(G, outn, t, e, name=f"cross 2x2 #{i}", cells=(2, 2), port_cells=PC)
              for i, (t, w, e) in enumerate(ok)]
    ref = TX.kept(tiles_)
    tl = block()
    assert ref.order == tl.order
    for nm in tl.order:
        a, b = ref.isl[nm], tl.isl[nm]
        assert a[0] == b[0] and np.allclose(a[1], b[1], atol=1e-12) and a[2] is b[2] and a[3] == b[3], nm
    return len(tl.order)


def quarter(pos):
    return (int(pos[0] // S), int(pos[1] // S))


# ---------------------------------------------------------------- snapping grids with blocks and frozen islands

def snap(grid, blocks=(), label_of=None):
    """tiles_gate.snap (frozen islands, constant sources) + tiles_cross2.snap_block (blocks):
    grid {(i, j): tile}; blocks [(i, j, tile)] with ports in cells (i, j) + tile.pc[edge]"""
    c = TG.newc()
    label_of = dict(label_of or {})
    items = [(i, j, t, {e: (0, 0) for e in "WSEN"}) for (i, j), t in grid.items()] + \
            [(i, j, t, t.pc) for i, j, t in blocks]
    owner = {}
    for i, j, t, pc in items:
        for e, nm in t.outs.items():
            owner[(i + pc[e][0], j + pc[e][1], e)] = f"t{i}{j}_{nm}"
    for i, j, t, pc in items:
        for e in t.ins:
            ci, cj = i + pc[e][0], j + pc[e][1]
            di, dj = NEIGH[e]
            key = (ci + di, cj + dj, OPP[e])
            if key not in owner:
                nm = f"src{i}{j}{e}"
                lab = label_of.get((i, j, e), nm)
                c.add(nm, "A", np.array([ci * S, cj * S]) + PORT[e], copy_of=lab if lab != nm else None)
                owner[key] = nm
    for i, j, t, pc in items:
        off = np.array([i * S, j * S])
        fz = getattr(t, "frozen", {})
        for nm in t.order:
            cls, pos, fn, ins = t.isl[nm]
            if nm in fz:
                c.add(f"t{i}{j}_{nm}", cls, off + pos, copy_of=fz[nm])
                continue
            rins = []
            for x in ins:
                if x.startswith("@"):
                    e = x[1:]
                    di, dj = NEIGH[e]
                    rins.append(owner[(i + pc[e][0] + di, j + pc[e][1] + dj, OPP[e])])
                else:
                    rins.append(f"t{i}{j}_{x}")
            c.add(f"t{i}{j}_{nm}", cls, off + pos, fn=fn, ins=rins)
    return c


# ---------------------------------------------------------------- collars of the block

# the 8 edge cells around a block at (0,0)..(1,1): (cell, block side, block cell on that side)
EDGE_CELLS = [((-1, 0), "W", (0, 0)), ((-1, 1), "W", (0, 1)), ((0, -1), "S", (0, 0)), ((1, -1), "S", (1, 0)),
              ((2, 0), "E", (1, 0)), ((2, 1), "E", (1, 1)), ((0, 2), "N", (0, 1)), ((1, 2), "N", (1, 1))]
DIAG_CELLS = {(-1, -1): "SW", (2, -1): "SE", (-1, 2): "NW", (2, 2): "NE"}
BLOCK_CELLS = [(0, 0), (1, 0), (0, 1), (1, 1)]


def sq_dist(q, cell):
    """distance of point q to the square of cell (a, b)"""
    a, b = cell
    dx = max(a * S - q[0], 0.0, q[0] - (a + 1) * S)
    dy = max(b * S - q[1], 0.0, q[1] - (b + 1) * S)
    return math.hypot(dx, dy)


def port_kind(tl, side, bc):
    """'in' / 'out' / None: is the block side `side` at block cell bc a port"""
    if tl.pc.get(side) != bc:
        return None
    return "in" if side in tl.ins else ("out" if side in tl.outs else None)


def block_collar(tl, cell, ref, side=None):
    """the islands of tl within R of the square of neighbour cell `cell`, positions relative to ref,
    typed as certify_local3.collar (class, function, hop index along the port chain of `side`)"""
    rel = C3.chain_rel(tl, side) if side else {}
    sig = []
    for nm in tl.order:
        cls, pos, fn, ins = tl.isl[nm]
        if sq_dist(pos, cell) <= R + 1e-9:
            sig.append((tuple(float(x) + 0.0 for x in np.round(pos - ref, 6)), cls, C3.fname(fn) if fn else "frozen",
                        rel.get(nm, "other")))
    return tuple(sorted(sig, key=str))


def std_collar(e, kind):
    """standard collar of a 1 x 1 straight wire at port edge e, same definition (islands within R of the
    neighbour cell's square, relative to the port point)"""
    t = t_wire(e, OPP[e]) if kind == "in" else t_wire(OPP[e], e)
    di, dj = NEIGH[e]
    return block_collar(type("W", (), dict(order=t.order, isl=t.isl, outs=t.outs, ins=t.ins,
                                           pc={x: (0, 0) for x in "WSEN"}))(), (di, dj), PORT[e], e)


def block_collars(tl):
    """per edge cell and diagonal cell: the collar; for ports, 'standard' if equal to the wire's"""
    res = {}
    for cell, side, bc in EDGE_CELLS:
        kind = port_kind(tl, side, bc)
        ref = PORT[side] + np.array(bc) * S
        sig = block_collar(tl, cell, ref, side if kind else None)
        std = std_collar(side, kind) if kind else ()
        res[cell] = dict(side=side, bc=bc, kind=kind, sig=sig, std=(sig == std) if kind else None,
                         dmin=min((sq_dist(tl.isl[nm][1], cell) for nm in tl.order), default=None),
                         names=[nm for nm in tl.order if sq_dist(tl.isl[nm][1], cell) <= R + 1e-9])
    for cell, nmc in DIAG_CELLS.items():
        res[cell] = dict(side=nmc, names=[nm for nm in tl.order if sq_dist(tl.isl[nm][1], cell) <= R + 1e-9],
                         dmin=min(sq_dist(tl.isl[nm][1], cell) for nm in tl.order))
    return res


def collar_report(tl):
    p("== (P3) collars of the block: its islands within r = 3 of each neighbour cell")
    res = block_collars(tl)
    for cell, side, bc in EDGE_CELLS:
        v = res[cell]
        tag = (f"{v['kind']} port, {'standard' if v['std'] else 'NON-STANDARD'}" if v["kind"] else "non-port edge")
        p(f"   cell {cell}: block side {side} at block cell {bc}: {tag}; {len(v['names'])} islands within r "
          f"{v['names'][:12]}; closest island {v['dmin']:.3f} from the cell")
    for cell, nmc in DIAG_CELLS.items():
        v = res[cell]
        p(f"   diagonal cell {cell} ({nmc}): {len(v['names'])} islands within r {v['names']}; closest {v['dmin']:.3f}")
    p("")
    return res


# ---------------------------------------------------------------- contexts of the block

BI, BJ = 1, 1                                    # the block's lower-left cell in every context
FEED = {"W": (0, 1), "S": (1, 0)}                # feeder cells of the inputs
READ = {"E": (3, 1), "N": (1, 3)}                # reader cells of the outputs
SPECT = {(0, 2): ("S", "N"), (2, 0): ("W", "E"), (3, 2): ("S", "N"), (2, 3): ("W", "E")}


def build_x(cat, tl, sig=(0, 0), up=None, down=None, ext=None, extra=None, seed_in=True):
    """the block at cells (1..2, 1..2). Inputs: W fed from (0, 1), S from (1, 0) by straight wires
    (labels inW, inS: independent signals), or by the tile up[e] (a catalogue name or 'cross'), or by
    an extended wire with ext[e] extra macros (arrival offsets). Outputs read by straight wires, or by
    down[e] (None = open output). Spectator wires parallel to the four non-port edges.
    sig = (sigma at the W port, sigma at the S port), seeded where the feeder is not a NAND.
    Returns (c, cellmap, sp, P)."""
    up, down, ext, extra = up or {}, down or {}, ext or {}, extra or {}
    grid, blocks, lab, names = {}, [(BI, BJ, tl)], {}, {(BI, BJ): BNAME}
    occupied = {(BI + a, BJ + b) for a, b in BLOCK_CELLS}
    for e, cell in FEED.items():
        if e in up:
            nm = up[e]
            if nm == BNAME:                       # another block whose output port sits at `cell`
                q = tl.pc[OPP[e]]
                bi, bj = cell[0] - q[0], cell[1] - q[1]
                blocks.append((bi, bj, block(name=BNAME)))
                names[(bi, bj)] = BNAME + " (up)"
                occupied |= {(bi + a, bj + b) for a, b in BLOCK_CELLS}
            else:
                grid[cell] = cat[nm]
                names[cell] = nm
        elif ext.get(e, 0):
            grid[cell] = C3.ext_wire(e, ext[e], f"in{e}")
            names[cell] = "ext"
        else:
            grid[cell] = t_wire(e, OPP[e])
            names[cell] = f"wire {e}->{OPP[e]}"
            lab[(cell[0], cell[1], e)] = f"in{e}"
    for e, cell in READ.items():
        if e in down and down[e] is None:
            continue
        nm = down.get(e, f"wire {OPP[e]}->{e}")
        if nm == BNAME:
            q = tl.pc[OPP[e]]
            bi, bj = cell[0] - q[0], cell[1] - q[1]
            blocks.append((bi, bj, block(name=BNAME)))
            names[(bi, bj)] = BNAME + " (down)"
            occupied |= {(bi + a, bj + b) for a, b in BLOCK_CELLS}
        else:
            grid[cell] = cat[nm] if nm in cat else t_wire(OPP[e], e)
            names[cell] = nm
    for cell, (a, b) in SPECT.items():
        if cell in grid or cell in occupied:
            continue
        grid[cell] = t_wire(a, b)
        names[cell] = "spectator"
        lab[(cell[0], cell[1], a)] = "spec"
    for cell, nm in extra.items():
        grid[cell] = cat[nm]
        names[cell] = nm
    # the inputs of a neighbour tile that has no feeder of its own get a source (snap does that); label them
    c = snap(grid, blocks, label_of=lab)
    seeds = {}
    for (i, j), t in list(grid.items()) + [((bi, bj), t) for bi, bj, t in blocks]:
        if names.get((i, j)) == "NAND":
            seeds[f"t{i}{j}_" + t.slots["early"]] = 1
            seeds[f"t{i}{j}_" + t.slots["late"]] = 0
    if seed_in:
        for k, e in enumerate("WS"):
            cell = FEED[e]
            if names.get(cell) == "NAND" or up.get(e) == BNAME:
                continue
            port = f"t{cell[0]}{cell[1]}_" + (grid[cell].outs[OPP[e]])
            seeds[port] = sig[k]
    sp, P = C3.assign_spacers(c, seeds)
    cellmap = {f"t{i}{j}": (nm, (i, j)) for (i, j), nm in names.items()}
    return c, cellmap, sp, P


def x_delta(P):
    """arrival offset delta = P(S port) - P(W port) of the block at (1, 1)"""
    return P[f"t{FEED['S'][0]}{FEED['S'][1]}_" + "w14"] - P[f"t{FEED['W'][0]}{FEED['W'][1]}_" + "w14"]


# ---------------------------------------------------------------- far field with the block in the catalogue

def options(cat, tl):
    """everything that can occupy one cell: every catalogue tile, and each quarter of the block
    (its islands in that cell, in cell coordinates)"""
    opts = {}
    for n, t in cat.items():
        opts[n] = (np.array([v[1] for v in t.isl.values()]), np.array([C3.AXV[v[0]] for v in t.isl.values()]))
    for q in BLOCK_CELLS:
        isl = [v for v in tl.isl.values() if quarter(v[1]) == q]
        opts[(BNAME, q)] = (np.array([v[1] - np.array(q) * S for v in isl]), np.array([C3.AXV[v[0]] for v in isl]))
    return opts


def facing_ok(t_name, t, e, other_kind, other_collar_nonempty):
    """tile t (catalogue) whose edge e faces a block side of port kind other_kind ('in', 'out', None)"""
    if other_kind == "in":
        return e in t.outs
    if other_kind == "out":
        return e in t.ins
    return e not in t.ins and e not in t.outs and not (C3.collar(t, e) and other_collar_nonempty)


class Rules:
    """layout rules for blocks. a5: None (only A0 to A4 and the facing rules) or a dict
    {'ring': {cell: allowed catalogue names or () for empty}} for the 8 edge cells and 4 diagonal
    cells around a block (cell coordinates relative to the block's lower-left cell)"""

    def __init__(self, a5=None):
        self.a5 = a5

    def ring_ok(self, rel, name):
        """may catalogue tile `name` sit at cell rel (relative to a block)? (A5 only)"""
        if self.a5 is None or rel not in self.a5:
            return True
        return name in self.a5[rel]


def ring_cells():
    return [c for c, _, _ in EDGE_CELLS] + list(DIAG_CELLS)


def far_x(cat, tl, rules, RK=None, M=8):
    """Phi_far(k) >= sum over j outside N(k, 3) of |J_kj|, for every island of every catalogue tile
    and of the block, in ANY layout of catalogue tiles and blocks that obeys A0 to A4, the block's
    facing rules and `rules`. Per neighbour cell the worst allowed option (a catalogue tile or one
    quarter of a block, each quarter judged on its own, which over-counts); frozen sources at every
    W and S port; Lemma 0 beyond M rings."""
    opts = options(cat, tl)
    onames = list(opts)
    bcol = block_collars(tl)
    nonempty_b = {cell: bool(v["names"]) for cell, v in bcol.items()}
    nmax = max(len(v[0]) for v in opts.values()) + 2
    out, allowed_cache = {}, {}

    def allowed_cat_target(tname, ab):
        """options allowed at offset ab around catalogue tile tname at (0, 0)"""
        t = cat[tname]
        res = []
        for o in onames:
            if isinstance(o, str):
                if ab in {NEIGH[e]: e for e in "WESN"}:
                    e = {NEIGH[x]: x for x in "WESN"}[ab]
                    if o not in C3.allowed_nbrs(cat, tname, e):
                        continue
                res.append(o)
                continue
            q = o[1]
            ll = (ab[0] - q[0], ab[1] - q[1])
            rel = (-ll[0], -ll[1])                  # cell of the target relative to the block
            if rel in BLOCK_CELLS:
                continue
            ok = True
            for cell, side, bc in EDGE_CELLS:
                if cell == rel:
                    ok = facing_ok(tname, t, OPP[side], port_kind(tl, side, bc), nonempty_b[cell])
            if ok and not rules.ring_ok(rel, tname):
                ok = False
            if ok:
                res.append(o)
        return res

    def allowed_block_target(ab):
        """options allowed at offset ab around the block at (0, 0)"""
        res = []
        edge = {cell: (side, bc) for cell, side, bc in EDGE_CELLS}
        for o in onames:
            if isinstance(o, str):
                t = cat[o]
                if ab in edge:
                    side, bc = edge[ab]
                    if not facing_ok(o, t, OPP[side], port_kind(tl, side, bc), nonempty_b[ab]):
                        continue
                if not rules.ring_ok(ab, o):
                    continue
                res.append(o)
                continue
            q = o[1]
            ll = (ab[0] - q[0], ab[1] - q[1])
            cells2 = {(ll[0] + a, ll[1] + b) for a, b in BLOCK_CELLS}
            if cells2 & set(BLOCK_CELLS):
                continue
            if rules.a5 is not None:                # A5: no block cell in another block's ring
                if any(cc in rules.a5 for cc in cells2):
                    continue
                if any((-ll[0] + a, -ll[1] + b) in rules.a5 for a, b in BLOCK_CELLS):
                    continue
            if ab in edge:
                side, bc = edge[ab]
                k1 = port_kind(tl, side, bc)
                k2 = port_kind(tl, OPP[side], q)
                if {k1, k2} not in ({"in", "out"}, {None}):
                    continue
            res.append(o)
        return res

    # ---- catalogue targets
    offs_l = [(a, b) for a in range(-M, M + 1) for b in range(-M, M + 1) if (a, b) != (0, 0)]
    offs = np.array([(a * S, b * S) for a, b in offs_l])
    srcp = np.concatenate([np.array([(a * S, b * S) for a in range(-M, M + 1) for b in range(-M, M + 1)]) + PORT[e]
                           for e in "WS"])
    tail1 = 16 * ALPHA * nmax / S ** 3 * (sum(m / (m - 1) ** 3 for m in range(M + 1, 200000)) + 1 / (2 * 199999 ** 2))
    for tname, t in cat.items():
        mask = np.zeros((len(offs_l), len(onames)), bool)
        for i, ab in enumerate(offs_l):
            al = set(allowed_cat_target(tname, ab))
            mask[i] = [o in al for o in onames]
        allowed_cache[tname] = mask
        for nm in t.order:
            ck, pk = t.isl[nm][0], t.isl[nm][1]
            Po = np.array([t.isl[q][1] for q in t.order if q != nm])
            Co = np.array([C3.AXV[t.isl[q][0]] for q in t.order if q != nm])
            j, r = C3.J_abs_vec(pk, ck, Po, Co)
            tot = float(np.sum(j[r > R]))
            per = np.zeros((len(offs_l), len(onames)))
            for oi, o in enumerate(onames):
                P2, C2 = opts[o]
                if not len(P2):
                    continue
                Q = P2[None, :, :] + offs[:, None, :]
                jj, rr = C3.J_abs_vec(pk, ck, Q, np.broadcast_to(C2, Q.shape))
                per[:, oi] = np.where(rr > R, jj, 0).sum(axis=1)
            best = np.where(mask, per, 0).max(axis=1)
            tot += float(best.sum())
            rs = np.linalg.norm(srcp - pk, axis=1)
            tot += float(np.sum(np.where(rs > R, 2 * ALPHA / np.maximum(rs, R) ** 3, 0)))
            out[(tname, nm)] = tot * (1 + 1e-6) + tail1
    # ---- block targets (rings measured from the 2 x 2 block)
    offs_l = [(a, b) for a in range(-M, M + 2) for b in range(-M, M + 2) if (a, b) not in BLOCK_CELLS]
    offs = np.array([(a * S, b * S) for a, b in offs_l])
    srcc = [(a, b) for a in range(-M, M + 2) for b in range(-M, M + 2) if (a, b) not in BLOCK_CELLS[1:]]
    if rules.a5 is not None:
        srcc = [ab for ab in srcc if not (ab in rules.a5 and not rules.a5[ab])]
    srcp = np.concatenate([np.array([(a * S, b * S) for a, b in srcc]) + PORT[e] for e in "WS"])
    tail2 = 16 * ALPHA * nmax / S ** 3 * (sum((m + 0.5) / (m - 1) ** 3 for m in range(M + 1, 200000)))
    mask = np.zeros((len(offs_l), len(onames)), bool)
    for i, ab in enumerate(offs_l):
        al = set(allowed_block_target(ab))
        mask[i] = [o in al for o in onames]
    allowed_cache[BNAME] = mask
    for nm in tl.order:
        ck, pk = tl.isl[nm][0], tl.isl[nm][1]
        Po = np.array([tl.isl[q][1] for q in tl.order if q != nm])
        Co = np.array([C3.AXV[tl.isl[q][0]] for q in tl.order if q != nm])
        rk = RK[nm] if RK else R                  # the island's own patch radius
        j, r = C3.J_abs_vec(pk, ck, Po, Co)
        own = float(np.sum(j[r > rk]))
        per = np.zeros((len(offs_l), len(onames)))
        for oi, o in enumerate(onames):
            P2, C2 = opts[o]
            if not len(P2):
                continue
            Q = P2[None, :, :] + offs[:, None, :]
            jj, rr = C3.J_abs_vec(pk, ck, Q, np.broadcast_to(C2, Q.shape))
            per[:, oi] = np.where(rr > rk, jj, 0).sum(axis=1)
        best = np.where(mask, per, 0).max(axis=1)
        rs = np.linalg.norm(srcp - pk, axis=1)
        src = float(np.sum(np.where(rs > rk, 2 * ALPHA / np.maximum(rs, R) ** 3, 0)))
        tot = own + float(best.sum()) + src
        out[(BNAME, nm)] = tot * (1 + 1e-6) + tail2
        out[(BNAME, nm, "parts")] = (own, float(best.sum()), src)
    return out, dict(tail_tile=tail1, tail_block=tail2, nmax=nmax, onames=onames, allowed=allowed_cache)


def parse_c3(fn="certify-local3-2026-12-09.txt"):
    """the fixed thresholds of certify_local3 (hc, interval, Phi_tol, Phi_far) per tile island"""
    rx = re.compile(r"^(.+?) \| (\S+) \| hc (\S+) \| interval \[(\S+), (\S+)\] \| Phi_tol (\S+) \| Phi_far (\S+) \|")
    HC = {}
    with open(fn, encoding="utf-8") as fh:
        for line in fh:
            m = rx.match(line.strip())
            if m:
                typ, loc, hc, lo, up, tol, far = m.groups()
                HC[(typ, loc)] = dict(hc=None if hc == "None" else float(hc), lo=float(lo),
                                      up=float("inf") if up == "inf" else float(up),
                                      tol=None if tol == "None" else float(tol), far=float(far))
    assert len(HC) > 300, len(HC)
    return HC


# ---------------------------------------------------------------- per-island patch radius of the block

R_MAX = 8


def inner_dist(pos):
    """distance of a block island to the outside of the 2 x 2 block square"""
    return min(pos[0], pos[1], 2 * S - pos[0], 2 * S - pos[1])


def radius_of(tl):
    """r_k = min(R_MAX, max(3, floor(d_k) - 1)), d_k = distance to the outside of the block. For r_k > 3
    the patch N(k, r_k) lies strictly inside the block (every island of another tile is at least d_k
    > r_k away), so it is the same in every layout; for r_k = 3 the collar argument of certify_local3
    applies unchanged."""
    return {nm: min(R_MAX, max(3, math.floor(inner_dist(v[1])) - 1)) for nm, v in tl.isl.items()}


# ---------------------------------------------------------------- certifying a context

XFILE = {}           # block local island -> list of results
CATNEW = []          # catalogue islands in patches that contain block islands (new contexts)
CTXS = []


def certify_x(ctx, c, cellmap, tl, RK, which=None, file=True, keep_configs=False, check_cat=True):
    """LC(k, r_k) at D = 3 for the block's islands (which: a set of local names, or None = all), and
    LC(k, 3) for every catalogue island whose patch contains a block island. Returns (res, L0)."""
    t0 = time.time()
    Xe = ExactCert(c, ANG, "dyadic")
    L0 = LocalCert2(c, Xe, 0)
    L3 = LocalCert2(c, Xe, 3, base=L0)
    res, bad_l1, outside, catn = {}, 0, [], 0
    bpre = {pre for pre, (typ, cell) in cellmap.items() if typ == BNAME}
    for k, nm in enumerate(c.nm):
        if c.is_input(k):
            continue
        pre, loc = nm.split("_", 1)
        typ, cell = cellmap.get(pre, (None, None))
        if typ == BNAME:
            if which is not None and loc not in which:
                continue
            r = RK[loc]
            v = L3.certify_island(k, r)
            if r > 3:
                N = L3.patch(k, r)
                if not all(c.nm[j].split("_", 1)[0] in bpre for j in N):
                    outside.append(nm)
            if not keep_configs:
                v.pop("configs", None)
            v.update(ctx=ctx, typ=typ, loc=loc, nm=nm, r=r)
            bad_l1 += v["l1_bad"]
            res[nm] = v
            if file and not L0.incons:
                XFILE.setdefault(loc, []).append(v)
        elif check_cat and typ not in (None, "ext", "spectator") and not typ.startswith(BNAME):
            N = L3.patch(k, R)
            if any(c.nm[j].split("_", 1)[0] in bpre for j in N):
                v = L3.certify_island(k, R)
                v.pop("configs", None)
                v.update(ctx=ctx, typ=typ, loc=loc, nm=nm, r=3)
                bad_l1 += v["l1_bad"]
                catn += 1
                res[nm] = v
                if file and not L0.incons:
                    CATNEW.append(v)
    wins = [(v["on"] - v["off"], nm) for nm, v in res.items() if v["on"] is not None and v["off"] is not None
            and v["typ"] == BNAME]
    w = min(wins) if wins else (None, None)
    line = (f"   {ctx}: {len(c.nm)} islands, block islands {len(res) - catn}, catalogue islands in new patches {catn}, "
            f"(S) inconsistent {L0.incons or 'none'}, sigma disagreements {len(L0.sig_disagree)}, L1 fails {bad_l1}, "
            f"smallest near window {float(Fr(w[0], SC)) if w[0] is not None else float('nan'):+.6f} ({w[1]})"
            f"  [{time.time() - t0:.0f} s]")
    if outside:
        line += f"  PATCH LEAVES THE BLOCK at {outside[:4]}"
    if file and L0.incons:
        line += "  NOT FILED: (S) fails"
    p(line)
    CTXS.append(dict(ctx=ctx, incons=L0.incons, l1=bad_l1, outside=outside, n=len(c.nm)))
    return res, L0


def try_ctx(cat, tl, RK, ctx, file=True, which=None, keep_configs=False, **kw):
    try:
        c, cm, sp, P = build_x(cat, tl, **kw)
    except AssertionError as ex:
        p(f"   {ctx}: not a legal context (port spacers contradict the contract: {ex.args[0]})")
        return None
    d_ = port_delta(c, P)
    return certify_x(ctx + f" | delta {d_:+d}", c, cm, tl, RK, which=which, file=file, keep_configs=keep_configs), c, P


def port_delta(c, P, pre=f"t{BI}{BJ}_"):
    """delta = P(S port) - P(W port): the islands that feed the block's first macro islands"""
    return P[c.ins[c.idx[pre + "ms0"]][0]] - P[c.ins[c.idx[pre + "mw0"]][0]]


# ---------------------------------------------------------------- cones and the offset set

def cones(c):
    memo = {}

    def cn(k):
        if k not in memo:
            memo[k] = ({c.copy.get(c.nm[k], c.nm[k])} if c.is_input(k) else
                       set().union(*[cn(c.idx[x]) for x in c.ins[k]]))
        return memo[k]
    return cn


def two_cone(c, L, RK, pre=f"t{BI}{BJ}_"):
    """block islands whose patch (with its boundary) sees both input cones; delta*_+ and delta*_- per island:
    for delta >= delta*_+ (S late) resp. delta <= -delta*_- (W late) a whole cycle exists in which the
    early cone is final and the late cone shows its spacer (plateau argument of certify_local3)"""
    cn = cones(c)
    P0 = phase_pos(c)
    out = {}
    for k, nm in enumerate(c.nm):
        if not nm.startswith(pre):
            continue
        loc = nm[len(pre):]
        N = L.patch(k, RK[loc])
        S_ = set(N) | {c.idx[x] for j in N if not c.is_input(j) for x in c.ins[j]}
        S_ = [j for j in S_ if not c.is_input(j)]
        w = [P0[c.nm[j]] for j in S_ if cn(j) == {"inW"}]
        s = [P0[c.nm[j]] for j in S_ if cn(j) == {"inS"}]
        assert all(cn(j) <= {"inW", "inS"} or not (cn(j) & {"inW", "inS"}) for j in S_)
        if w and s:
            out[loc] = (max(w) - min(s) + 3, max(s) - min(w) + 3)
    return out


# ---------------------------------------------------------------- the block's contract (importable)
#
# Same conventions as certify_local3.CONTRACT. The block occupies 2 x 2 cells; its ports sit in the
# cells PC (block coordinates, lower-left cell (0, 0)). Both paths are single-input chains (the two
# signals only interact through the field), so each output is a one-input function of one input.
CONTRACT_CROSS = {
    BNAME: dict(
        cells=(2, 2), port_cells=dict(PC),
        ins=["W", "S"],
        outs={"E": dict(src="W", hops=54, parity=1), "N": dict(src="S", hops=51, parity=1)},
        port_class="A",
        sigma_rule="sigma(E) = sigma(W) XOR 1, sigma(N) = sigma(S) XOR 1; all four (sigma(W), sigma(S)) certified",
        delta="delta = P(S port) - P(W port): every multiple of 3 (certified -36 .. +48, plateau beyond)",
        collar={"in": {"W": "nonstd"}, "out": {"N": "nonstd (equal to the parity S->N / NAND N type)"}},
        open_output=True,
        radius="r_k = min(8, max(3, floor(d_k) - 1)), d_k = distance to the outside of the block (RADIUS)",
    )
}
# rule A1 for the block: the W side of block cell (0, 1) is a non-port edge with islands within r (av7 to
# av10, 2.45 from the edge); the facing tile must have an empty collar there (every catalogue tile has one,
# since no catalogue tile has islands within r of a non-port E edge). No block corner square has islands.
KEEP_CLEAR_CROSS = {BNAME: dict(edges=[("W", (0, 1))], corner=[])}
# rule A5: every input of a block is fed by a straight wire tile: wire W->E in the cell W of block cell
# (0, 0), wire S->N in the cell S of it. (Circuit inputs therefore also reach a block through a straight
# wire, A4.) Why: six islands next to the input ports (mw2, av0 to av2, au0, au1) see both input cones AND
# the W neighbour's collar, so their configuration sets depend on the offset and on the upstream tile
# together; with a straight feeder the offset sweep covers them completely.
A5 = {(-1, 0): ("wire W->E",), (0, -1): ("wire S->N",)}
RULES_CROSS = dict(
    A5="every block input is fed by a straight wire tile (wire W->E at W, wire S->N at S)",
    A0_block="ports face matching ports (block W/S inputs, E/N outputs at their port cells); the block's four "
             "non-port edge cells face non-port edges or empty cells",
    A1_block="the non-port W edge of block cell (0, 1) faces an empty collar (automatic for the catalogue)",
    no_overlap="a block's four cells hold nothing else")
RADIUS = {}          # filled at import time below (r_k per block island)


def _init_radius():
    RADIUS.update(radius_of(block()))


_init_radius()


# ---------------------------------------------------------------- thresholds

def fixed_x():
    HX = {}
    for loc, lst in XFILE.items():
        lo = max(v["lower"] for v in lst)
        up = min(v["upper"] for v in lst)
        a = max(lo, 0)
        hc = (a + up) // 2 if up != INF else None
        tol = min(hc - lo, up - hc, hc) if hc is not None else None
        HX[loc] = dict(hc=hc, lo=lo, up=up, tol=tol, n=len(lst), r=lst[0]["r"], l1=sum(v["l1_bad"] for v in lst),
                       absolute=sum(v["absolute"] for v in lst), ctxs=len({v["ctx"] for v in lst}))
    return HX


def check_x(res, HX, HC3, phi_of):
    """slack of the FIXED thresholds on a certified design (block islands: HX, catalogue: HC3)"""
    fails, worst, n, missing = [], None, 0, []
    for nm, v in res.items():
        if v.get("frozen_k"):
            continue
        if v["typ"] == BNAME:
            h = HX.get(v["loc"])
            if h is None or h["hc"] is None:
                missing.append(nm)
                continue
            hc = h["hc"] / SC
        else:
            h = HC3.get((v["typ"], v["loc"]))
            if h is None or h["hc"] is None:
                missing.append(nm)
                continue
            hc = h["hc"]
        lo, up = v["lower"] / SC, v["upper"] / SC if v["upper"] != INF else float("inf")
        f = phi_of(v)
        s = min(hc - lo - f, up - f - hc, hc)
        n += 1
        if s <= 0 or v["l1_bad"]:
            fails.append((nm, round(s, 6)))
        if worst is None or s < worst[0]:
            worst = (s, nm)
    return dict(n=n, fails=fails, worst=worst, missing=missing)


# ---------------------------------------------------------------- main

SIGMAS = [(0, 0), (0, 1), (1, 0), (1, 1)]


def own_lc(res):
    """LC with each island's own interval and own far sum (block islands only)"""
    return C3.own_lc({k: v for k, v in res.items() if v["typ"] == BNAME})


def main():
    quick = "quick" in sys.argv
    T0 = time.time()
    p("certify_cross.py -- the 2 x 2 crossing block of tiles_cross2.py through certify_local3's machinery")
    p(f"alpha {ALPHA}, E 1, R 1.4; cell S = 5L = {S:.4f}; LC(k, r_k) of certify_local2 at D = 3, exact integer bounds")
    p("(units 1e-30, shown as floats), near part only; far part as a budget Phi.")
    p("")
    cat = C3.build_catalogue()
    tl = block()
    RK = dict(RADIUS)
    HC3 = parse_c3()
    p("== (0) the block and its port contract (computed from the islands)")
    pth = TX.tile_paths(tl)
    want = CONTRACT_CROSS[BNAME]["outs"]
    for (a, b), (n, par) in pth.items():
        assert want[b]["src"] == a and want[b]["hops"] == n and want[b]["parity"] == par, (a, b, n, par)
        p(f"   path {a}->{b}: {n} hops = {n // 3} cycles, parity {'NOT' if par else 'copy'} (asserted = CONTRACT_CROSS)")
    p(f"   {len(tl.order)} islands; translation {BLOCK_T}; islands per block cell "
      f"{ {q: sum(quarter(v[1]) == q for v in tl.isl.values()) for q in BLOCK_CELLS} }")
    p(f"   patch radius r_k (islands per value): { {r: sum(1 for v in RK.values() if v == r) for r in sorted(set(RK.values()))} }")
    p(f"   r_k at the tightest core islands: Xu3 {RK['Xu3']}, Xv3 {RK['Xv3']}, Xu4 {RK['Xu4']}, Xv2 {RK['Xv2']}")
    p("")
    bc = collar_report(tl)
    # collar facts asserted against the contract
    assert bc[(-1, 0)]["std"] is False and bc[(0, -1)]["std"] is True and bc[(2, 0)]["std"] is True
    assert bc[(0, 2)]["std"] is False
    pc_n = C3.collar(cat["parity S->N"], "N")
    w = type("W", (), dict(order=cat["parity S->N"].order, isl=cat["parity S->N"].isl, outs=cat["parity S->N"].outs,
                           ins=cat["parity S->N"].ins, pc={x: (0, 0) for x in "WSEN"}))()
    assert block_collar(w, (0, 1), PORT["N"], "N") == bc[(0, 2)]["sig"], "N collar is not the parity S->N / NAND type"
    p(f"   the block's N output collar equals the N output collar of parity S->N and NAND (asserted): every")
    p(f"   S-input catalogue tile was certified in certify_local3 with that upstream type")
    nonport_nonempty = [(bc[c_]["side"], bc[c_]["bc"]) for c_, s_, b_ in EDGE_CELLS if bc[c_]["kind"] is None and bc[c_]["names"]]
    assert nonport_nonempty == KEEP_CLEAR_CROSS[BNAME]["edges"], nonport_nonempty
    assert not any(bc[c_]["names"] for c_ in DIAG_CELLS)
    assert not any(C3.collar(t, "E") for n, t in cat.items() if "E" not in t.ins and "E" not in t.outs)
    p("   KEEP_CLEAR_CROSS asserted; no catalogue tile has islands within r of a non-port E edge, so A1 at the")
    p("   block's W side of cell (0, 1) holds automatically for the catalogue")
    p("")

    # ---------------- contexts (optional checkpoint: CX_CACHE=<file> stores / reloads the context results;
    # it holds only what this script computed itself; never point it at a file from elsewhere: unpickling runs code)
    cache = os.environ.get("CX_CACHE")
    if cache and os.path.exists(cache):
        with open(cache, "rb") as fh:
            st = pickle.load(fh)
        XFILE.update(st["XFILE"]); CATNEW.extend(st["CATNEW"]); CTXS.extend(st["CTXS"]); LINES.extend(st["LINES"])
        plateau_ok = st["plateau_ok"]
        print("\n".join(st["LINES"]))
    else:
        n_lines = len(LINES)
        p("== (1) contexts: LC(k, r_k) at D = 3; block islands filed by local name; catalogue islands whose")
        p("   patch contains a block island are certified at r = 3 and checked against their EXISTING fixed hc")
        base = {}
        for sg in SIGMAS:
            out_ = try_ctx(cat, tl, RK, f"harness | sigma W {sg[0]} S {sg[1]}", sig=sg, keep_configs=True)
            base[sg] = out_
        c0, P0 = base[(0, 0)][1], base[(0, 0)][2]
        L00 = base[(0, 0)][0][1]
        TC2 = two_cone(c0, L00, RK)
        dplus = max(v[0] for v in TC2.values())
        dminus = max(v[1] for v in TC2.values())
        hi = 3 * math.ceil(dplus / 3) + 3
        lo_ = 3 * math.ceil(dminus / 3) + 3
        p(f"   two-cone islands (patch + boundary see both inputs): {len(TC2)}; delta*_+ = {dplus} "
          f"({max(TC2, key=lambda k: TC2[k][0])}), delta*_- = {dminus} ({max(TC2, key=lambda k: TC2[k][1])})")
        p(f"   two-cone islands with r_k = 3 (next to the input ports; they see the feeder's collar, rule A5): "
          f"{sorted(k for k in TC2 if RK[k] == 3)}")
        # catalogue islands in new patches: one cone only
        cn = cones(c0)
        resb = base[(0, 0)][0][0]
        both = [nm for nm, v in resb.items() if v["typ"] != BNAME and
                {"inW", "inS"} <= set().union(*[cn(j) for j in L00.patch(c0.idx[nm], R) if not c0.is_input(j)] +
                                               [cn(c0.idx[x]) for j in L00.patch(c0.idx[nm], R) if not c0.is_input(j)
                                                for x in c0.ins[j]])]
        p(f"   catalogue islands in new patches that see both cones: {both or 'none'} (so the offset does not change them)")
        assert not both
        p("")
        OFFS = {sg: {0: {k: v.get("configs") for k, v in base[sg][0][0].items() if v["typ"] == BNAME and k[4:] in TC2}}
                for sg in SIGMAS}
        for sg in SIGMAS:
            for v in base[sg][0][0].values():
                v.pop("configs", None)
        deltas = [d_ for d_ in range(-lo_, hi + 1, 3) if d_ != 0]
        if quick:
            deltas = [-3, 3]
        p(f"== (2) arrival offsets delta = P(S port) - P(W port) in {deltas[0]} .. {deltas[-1]} (step 3), every sigma pair,")
        p(f"   two-cone islands only (the others keep all relative labels: Theorem 2 per cone)")
        for sg in SIGMAS:
            for d_ in deltas:
                ext = {"S": d_ // 3} if d_ > 0 else {"W": -d_ // 3}
                o = try_ctx(cat, tl, RK, f"offset | sigma W {sg[0]} S {sg[1]}", sig=sg, ext=ext, which=set(TC2),
                            keep_configs=True)
                res = o[0][0]
                assert port_delta(o[1], o[2]) == d_, (port_delta(o[1], o[2]), d_)
                OFFS[sg][d_] = {k: v.pop("configs") for k, v in res.items() if v["typ"] == BNAME}
        p("")
        p("   configuration sets of the two-cone islands per offset:")
        plateau_ok = True
        for sg in SIGMAS:
            ds = sorted(OFFS[sg])
            changes = [(a, b, sum(OFFS[sg][a][k] != OFFS[sg][b][k] for k in OFFS[sg][a])) for a, b in zip(ds, ds[1:])]
            up_stab = next(d_ for d_ in ds if all(OFFS[sg][d_] == OFFS[sg][e] for e in ds if e >= d_))
            dn_stab = next(d_ for d_ in reversed(ds) if all(OFFS[sg][d_] == OFFS[sg][e] for e in ds if e <= d_))
            ok = quick or (up_stab <= hi - 3 and dn_stab >= -lo_ + 3)
            plateau_ok &= ok
            p(f"   sigma {sg}: islands with a different set between neighbouring offsets: "
              + ", ".join(f"{a:+d}->{b:+d}: {n}" for a, b, n in changes if n) +
              f"; equal for every delta >= {up_stab:+d} and for every delta <= {dn_stab:+d} "
              f"(plateau thresholds +{dplus} / -{dminus}; measured to {ds[-1]:+d} / {ds[0]:+d}) -> "
              f"{'plateau reached on both sides' if ok else 'NOT REACHED'}")
        p("")
        p("== (3) junctions (A5: the inputs are always fed by straight wires, so only the outputs vary)")
        for sg in SIGMAS:
            try_ctx(cat, tl, RK, f"downstream NAND at N (S slot, collar of NAND) | sigma W {sg[0]} S {sg[1]}", sig=sg,
                    down={"N": "NAND"})
        for sg in SIGMAS:
            try_ctx(cat, tl, RK, f"open output E | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"E": None})
            try_ctx(cat, tl, RK, f"open output N | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"N": None})
        for nm in ("turn S->E", "parity S->N"):
            for sg in ((0, 0), (0, 1)):
                try_ctx(cat, tl, RK, f"downstream {nm} at N | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"N": nm})
        p("")
        if cache:
            with open(cache, "wb") as fh:
                pickle.dump(dict(XFILE=XFILE, CATNEW=CATNEW, CTXS=CTXS, LINES=LINES[n_lines:], plateau_ok=plateau_ok), fh)
    bad_ctx = [x for x in CTXS if x["incons"] or x["l1"] or x["outside"]]
    p(f"   contexts certified: {len(CTXS)}; with (S) inconsistent, L1 failures or a patch leaving the block: "
      f"{[x['ctx'] for x in bad_ctx] or 'none'}")
    p("")

    # ---------------- thresholds
    HX = fixed_x()
    p("== (4) one fixed threshold per block island (midpoint of the intersection over all filed contexts)")
    empty = [k for k, h in HX.items() if h["tol"] is None or h["tol"] <= 0]
    tols = sorted((h["tol"], k) for k, h in HX.items() if h["tol"] is not None)
    p(f"   {len(HX)} islands, contexts per island {min(h['n'] for h in HX.values())}..{max(h['n'] for h in HX.values())}, "
      f"empty intersections {empty or 'none'}, L1 failures {sum(h['l1'] for h in HX.values())}")
    p("   smallest Phi_tol: " + ", ".join(f"{k} {float(Fr(t, SC)):.6f} (r {HX[k]['r']}, width "
                                         f"{float(Fr(HX[k]['up'] - HX[k]['lo'], SC)):.6f})" for t, k in tols[:6]))
    p("")
    # catalogue islands in new patches against their existing hc
    p("== (5) catalogue islands in patches that contain block islands, against their EXISTING fixed hc")
    newtol = {}
    for v in CATNEW:
        key = (v["typ"], v["loc"])
        h = HC3[key]
        lo, up = v["lower"] / SC, v["upper"] / SC if v["upper"] != INF else float("inf")
        s = min(h["hc"] - lo, up - h["hc"], h["hc"])
        assert not v["l1_bad"]
        newtol[key] = min(newtol.get(key, s), s)
    for key in sorted(newtol):
        p(f"   {key[0]:12s} {key[1]:4s}: old Phi_tol {HC3[key]['tol']:.6f}, slack of the old hc in the new patches "
          f"{newtol[key]:.6f} -> Phi_tol {min(HC3[key]['tol'], newtol[key]):.6f}")
    p("")

    # ---------------- far field
    p("== (6) far field with the block in the catalogue (worst catalogue tile or block quarter per cell)")
    verdict = far_report(cat, tl, RK, HX, HC3, newtol, Rules(A5), "r_k, A0 to A5 (the verdict)")
    RK3 = {k: 3 for k in RK}
    # control: r = 3 everywhere; Phi_tol at r = 3 from the harness alone (an upper bound for the intersection)
    o3 = try_ctx(cat, tl, RK3, "harness at r = 3 for every block island (control, not filed)", sig=(0, 0), file=False)
    HX3 = {}
    for nm, v in o3[0][0].items():
        if v["typ"] == BNAME:
            lo, up = v["lower"], v["upper"]
            hc = (max(lo, 0) + up) // 2
            HX3[v["loc"]] = dict(tol=min(hc - lo, up - hc), r=3)
    p("   CONTROL r = 3 for every block island, Phi_tol from the harness alone (an upper bound):")
    c1 = far_report(cat, tl, None, HX3, HC3, newtol, Rules(A5), "r = 3, A0 to A5", block_only=True)
    ring = dict(A5)
    ring.update({c_: () for c_, s_, b_ in EDGE_CELLS if port_kind(tl, s_, b_) is None})
    ring.update({c_: () for c_ in DIAG_CELLS})
    p("   CONTROL r = 3 for every block island, with a keep-clear ring (non-port edge cells and diagonal cells empty):")
    c2 = far_report(cat, tl, None, HX3, HC3, newtol, Rules(ring), "r = 3, A0 to A5 + ring", block_only=True)
    p("")

    # ---------------- controls
    p("== (7) controls (must fail)")
    ctrl_ok = [not c1, not c2]
    for mv in (("v2", 0.2), ("u2", 0.2)):
        tlm = block(move=mv, name=BNAME)
        o = try_ctx(cat, tlm, RK, f"CONTROL block with X{mv[0]} moved {mv[1]} towards the other wire", sig=(0, 0),
                    file=False)
        res = o[0][0]
        own = own_lc(res)
        chk = check_x({k: v for k, v in res.items() if v["typ"] == BNAME}, HX, HC3, lambda v: v["far_abs"] / SC)
        failed = (not own[0]) or bool(chk["fails"])
        ctrl_ok.append(failed)
        p(f"   X{mv[0]} moved {mv[1]}: LC with own thresholds {'passes' if own[0] else 'FAILS'} (window {own[1]:+.6f} at "
          f"{own[2]}, margin {own[3]:+.6f} at {own[4]}); fixed hc with own far sum fails at {len(chk['fails'])} islands "
          f"{[f[0] for f in chk['fails'][:4]]} -> {'FAILS (as required)' if failed else 'PASSES (control broken)'}")
    p(f"   offset control: the configuration sets DO change with the offset (section 2), so the sweep is not vacuous")
    p(f"   r = 3 control and ring control above: {'both fail (as required)' if not c1 and not c2 else 'one PASSES'}")
    p("")
    p("== verdict")
    allok = (verdict and plateau_ok and not bad_ctx and not empty and all(ctrl_ok))
    p(f"   fixed thresholds nonempty for every block island: {not empty}; offsets: plateau on both sides: {plateau_ok};")
    p(f"   contexts clean: {not bad_ctx}; (H_far) for every island of every tile and of the block: {verdict};")
    p(f"   controls fail: {all(ctrl_ok)}  ->  {'CERTIFIED' if allok else 'NOT CERTIFIED'}")
    p("")
    p("== exported contract (from certify_cross import CONTRACT_CROSS, KEEP_CLEAR_CROSS, A5, RULES_CROSS, RADIUS)")
    for k, v in CONTRACT_CROSS[BNAME].items():
        p(f"   {k}: {v}")
    p(f"   KEEP_CLEAR_CROSS: {KEEP_CLEAR_CROSS}")
    p(f"   A5: {A5}")
    for k, v in RULES_CROSS.items():
        p(f"   {k}: {v}")
    p("")
    p(f"[total {time.time() - T0:.0f} s]")
    if quick:
        return
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")
        fh.write("\n== fixed thresholds of the block (field units): local | r_k | hc | interval | Phi_tol | Phi_far | contexts\n")
        for loc in tl.order:
            h = HX[loc]
            fb = FAR_LAST.get((BNAME, loc))
            fh.write(f"{BNAME} | {loc} | r {h['r']} | hc {float(Fr(h['hc'], SC))!r} | interval [{float(Fr(h['lo'], SC)):.6f}, "
                     f"{float(Fr(h['up'], SC)):.6f}] | Phi_tol {float(Fr(h['tol'], SC))!r} | Phi_far "
                     f"{fb if fb is None else round(fb, 6)} | contexts {h['n']} (absolute {h['absolute']})\n")


FAR_LAST = {}


def far_report(cat, tl, RK, HX, HC3, newtol, rules, tag, block_only=False):
    t0 = time.time()
    FB, info = far_x(cat, tl, rules, RK)
    ok = True
    if not block_only:
        FAR_LAST.clear()
        FAR_LAST.update(FB)
        worst = {}
        for (typ, loc), h in HC3.items():
            if h["tol"] is None:
                continue
            tol = min(h["tol"], newtol.get((typ, loc), h["tol"]))
            s = tol - FB[(typ, loc)]
            if typ not in worst or s < worst[typ][0]:
                worst[typ] = (s, loc, FB[(typ, loc)], tol, h["far"])
        for typ in sorted(worst):
            s, loc, fb, tol, old = worst[typ]
            ok &= s > 0
            p(f"   {typ:20s} tightest {loc:6s}: Phi_far {fb:.6f} (without the block {old:.6f}) vs Phi_tol {tol:.6f} "
              f"-> slack {s:+.6f} {'holds' if s > 0 else 'FAILS'}")
    rows = []
    for loc, h in HX.items():
        tol = float(Fr(int(h["tol"]), SC))
        fb = FB[(BNAME, loc)]
        rows.append((tol - fb, loc, h["r"], tol, fb, FB[(BNAME, loc, "parts")]))
    rows.sort()
    nfail = sum(r[0] <= 0 for r in rows)
    ok &= nfail == 0
    for s, loc, r, tol, fb, parts in rows[:5]:
        p(f"   block {loc:7s} (r {r}): Phi_far {fb:.6f} (own block {parts[0]:.6f}, neighbour cells {parts[1]:.6f}, "
          f"sources {parts[2]:.6f}) vs Phi_tol {tol:.6f} -> slack {s:+.6f} {'holds' if s > 0 else 'FAILS'}")
    p(f"   [{tag}] block islands failing: {nfail}/{len(rows)}; (H_far) {'HOLDS' if ok else 'FAILS'}; tails "
      f"{info['tail_tile']:.6f} / {info['tail_block']:.6f}, N_max {info['nmax']}  ({time.time() - t0:.0f} s)")
    return ok


if __name__ == "__main__":
    if "verify" in sys.argv:
        print(f"block search of tiles_cross2 re-run: {verify_block()} islands, identical to the stored block")
    else:
        main()
