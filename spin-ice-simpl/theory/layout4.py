"""Layout procedure 4: layout3 with a spacer contract on the S input of every crossing block.

See layout4.md. Short form:

* Geometry, timing, parity handling and the ring are layout3's, unchanged (layout4 imports layout3
  and edits nothing). What is new is the CONTRACT on the S input spacer of every block:
    a crossing block at abstract (i, B) whose vertical is a branch ('a' or 'b') sees sigma(S) = 1,
    a crossing block whose vertical is a constant column ('k') sees sigma(S) = 0.
  This is a closed form of the vertical's kind (vertical(i, r) of layout2, O(log m) bits), proved by a
  parity count (layout4.md, section 2). The layout DECLARES the variant of every block in its role:
  ('cross', s, v, sigma_S), so the island instantiation picks CONTRACT_CROSS_S0 or CONTRACT_CROSS_S1
  (certify_cross2) and its fixed thresholds HX_S0 / HX_S1 per block.
* The checker propagates (value, spacer, P) through the physical items as layout3's does and then
  asserts at every block: propagated sigma(S port) == declared variant ('s_contract'), and the S
  feeder of every block is a straight WIRE_SN (certify_cross rule A5: CONST is not a certified
  feeder; layout3's rule P allowed it).

Run from theory/:  python layout4.py [tests] [inst] [lc] [ha] [thr] [<out>.txt]
  tests  hand circuits, pcell = expansion, random circuits (L4_SEEDS, default 1000), mutations
  inst   XOR at island level (real tiles + block), port comparison, measured sigma(S) per block,
         harness convention check against certify_cross.build_x, picture layout4-xor.png
  lc     LC(k, r_k) at D = 3 on every island (block islands at certify_cross.RADIUS, catalogue at 3),
         per-island results dumped to JSON (L4_LCJSON), fixed thresholds per block variant
  ha     the same for the half adder (no picture)
  thr    fixed thresholds only, on the JSON dumps of earlier lc / ha runs (L4_LCDIR, default temp dir)
"""
import contextlib
import itertools
import json
import os
import random
import sys
import tempfile
import time
from fractions import Fraction as Fr

import layout3 as L3

# layout3 writes its own output file and picture through save()/draw_layout(): never let it.
L3.OUTFILE[0] = os.path.join(tempfile.gettempdir(), "layout4-silenced-layout3.txt")
L3.save = lambda: None
L3.out = lambda s="": None

from layout2 import random_circuit, hand_circuits, cvp_eval

OUT_LINES = []
OUTFILE = ["layout4-2026-12-09.txt"]


def out(s=""):
    print(s, flush=True)
    OUT_LINES.append(s)


def save():
    with open(OUTFILE[0], "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT_LINES) + "\n")


# ---------------------------------------------------------------- the layout

class Layout4(L3.Layout3):
    """layout3 plus the declared S-spacer variant of every block (closed form of the vertical's kind)"""

    def __init__(self, *a, svar_naive=False, **kw):
        super().__init__(*a, **kw)
        self.svar_naive = svar_naive          # mutation: the layout declares S0 for every block

    def svar(self, i, r):
        """declared sigma(S) of the block at abstract (i, r): 1 for a branch, 0 for a constant column"""
        v = self.vertical(i, r)
        assert v is not None
        if self.svar_naive:
            return 0
        return 0 if v[0] == "k" else 1

    def macro(self, i, r):
        res = super().macro(i, r)
        if (0, 0) in res and res[(0, 0)][0] == "CROSS2":
            typ, role = res[(0, 0)]
            res[(0, 0)] = (typ, role + (self.svar(i, r),))
        return res


# ---------------------------------------------------------------- checker

def s_feed(grid):
    """certify_cross A5 on the S side: the cell under block cell (0, 0) is a WIRE_SN (not CONST)"""
    bad = []
    for a, (typ, role) in grid.items():
        if typ == "CROSS2":
            f = grid.get((a[0], a[1] - 1), (None,))[0]
            if f != "WIRE_SN":
                bad.append((a, f))
    return bad


def check4(grid, sources, sinks, pcat, n, gates, outs, xs, lay=None, ring=True, invert=False):
    """layout3's checker, then the S-spacer contract at every block (declared variant from the
    block's role in the grid, i.e. the layout's declaration) and the strict S feeder"""
    res = L3.check3(grid, sources, sinks, pcat, n, gates, outs, xs, lay=lay, ring=ring)
    res["s_contract"] = []
    res["svar"] = {0: 0, 1: 0}
    for a, (typ, role) in grid.items():
        if typ != "CROSS2":
            continue
        decl = role[3] ^ (1 if invert else 0)
        got = res["port_sig"][(a[0], a[1], "S")][1]
        res["svar"][role[3]] += 1
        if got != decl:
            res["s_contract"].append((a, role, decl, got))
    res["s_feed"] = s_feed(grid)
    return res


def verdict4(res, m, nret, ring=True, contract=True):
    ok = L3.verdict3(res, m, nret, ring)
    if contract:
        ok = ok and not res["s_contract"] and not res["s_feed"]
    return ok


def run4(n, gates, outs, xs, pcat, check_pcat=None, ring=True, invert=False, **kw):
    lay = Layout4(n, gates, outs, xs, pcat, ring=ring, **kw)
    g = lay.pgrid()
    res = check4(g, lay.psources(), lay.psinks(), check_pcat or pcat, n, gates, outs, xs, lay=lay, ring=ring,
                 invert=invert)
    return lay, g, res


# ---------------------------------------------------------------- tests

def tests(n_seeds=1000):
    pc0 = L3.phys_cat()
    lay = Layout4(2, [(0, 1)], [2], [0, 0], pc0)
    out(f"== potential (unchanged from layout3), ring on: H {lay.H}, V {lay.V}, D {lay.D} "
        f"({3 * lay.H + 6 * lay.V} hops per gate)")
    out("")
    out("== hand-written circuits, every input assignment, ring on ==")
    for name, (n, gates, outs, f) in hand_circuits().items():
        oks, viol, feed = [], 0, 0
        for xs in itertools.product((0, 1), repeat=n):
            lay, g, res = run4(n, gates, outs, list(xs), pc0)
            okf = [res["out_val"][o] for o in outs] == f(list(xs))
            oks.append(verdict4(res, len(gates), L3.nret_of(lay)) and okf)
            viol += len(res["s_contract"])
            feed += len(res["s_feed"])
        st = L3.pstats(lay, g)
        bl = sorted((a, r[2][0], r[3]) for a, (t, r) in g.items() if t == "CROSS2")
        out(f"  {name:11s}: ok {sum(oks)}/{len(oks)}; {st['width']} x {st['height']}, {st['cells']} cells; blocks "
            f"{len(bl)} (S0 {res['svar'][0]}, S1 {res['svar'][1]}); S-contract violations {viol}, non-WIRE_SN S "
            f"feeders {feed}")
        out("     blocks (anchor, vertical kind, declared sigma(S)): " + ", ".join(f"{a} {k} S{v}" for a, k, v in bl))
        assert all(oks), name
    save()
    out("")
    out("== pcell(X, Y) from counters (with the declared variant) equals the expanded grid ==")
    for name, (n, gates, outs, f) in hand_circuits().items():
        lay = Layout4(n, gates, outs, [0] * n, pc0)
        g = lay.pgrid()
        xs_ = [c[0] for c in g]
        ys_ = [c[1] for c in g]
        bad = tot = 0
        for X in range(min(xs_) - 2, max(xs_) + 3):
            for Y in range(min(ys_) - 2, max(ys_) + 3):
                tot += 1
                pc_ = lay.pcell(X, Y)
                if pc_ is not None and pc_[0] == "PART":
                    i, sx, r, sy = lay.inv(X, Y)
                    pc_ = ("PART", (lay.Xp(i), lay.Yp(r)))
                bad += pc_ != g.get((X, Y))
        out(f"  {name:11s}: {tot} cells compared, {bad} differ")
        assert bad == 0
    save()
    out("")
    out(f"== {n_seeds} random circuits (n 2..6, m 5..30, random catalogue and block latencies, random inputs, "
        f"ring on); layout3's checks plus the S-spacer contract and the strict S feeder ==")
    t0 = time.time()
    tot = dict(ok=0, nand=0, ret=0, cross=0, s0=0, s1=0, viol=0, feed=0, kind={})
    fails = []
    for seed in range(n_seeds):
        rng = random.Random(seed)
        n, m = rng.randrange(2, 7), rng.randrange(5, 31)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        pc = L3.random_pcat(rng)
        lay, g, res = run4(n, gates, outs, xs, pc)
        ok = verdict4(res, m, L3.nret_of(lay))
        tot["ok"] += ok
        if not ok:
            fails.append(seed)
        tot["nand"] += res["nand"]
        tot["ret"] += res["ret"]
        tot["cross"] += res["cross"]
        tot["s0"] += res["svar"][0]
        tot["s1"] += res["svar"][1]
        tot["viol"] += len(res["s_contract"])
        tot["feed"] += len(res["s_feed"])
        for a, (t, r) in g.items():
            if t == "CROSS2":
                key = (r[2][0], res["port_sig"][(a[0], a[1], "S")][1])
                tot["kind"][key] = tot["kind"].get(key, 0) + 1
        if seed % 100 == 99:
            print(f"   ... {seed + 1} seeds, {tot['ok']} ok, {time.time() - t0:.0f} s", flush=True)
    out(f"  pass {tot['ok']}/{n_seeds} (failing {fails[:10]}); NAND tiles {tot['nand']}, retimers {tot['ret']}, "
        f"blocks {tot['cross']}: declared S0 {tot['s0']}, S1 {tot['s1']}; S-contract violations {tot['viol']}; "
        f"non-WIRE_SN S feeders {tot['feed']}")
    out("  measured sigma(S) by vertical kind: " + ", ".join(f"{k} sigma {s}: {v}" for (k, s), v in
                                                              sorted(tot["kind"].items())) +
        f"  ({time.time() - t0:.0f} s)")
    save()
    assert tot["ok"] == n_seeds


def mutations(n_try=200):
    out("")
    out(f"== mutations of the S-spacer contract ({n_try} random circuits each, random catalogue and block "
        f"latencies); detection is counted on the NEW checks only (s_contract, s_feed) ==")
    det, app, other = {}, {}, {}

    def note(k, applicable, detected, by_other=False):
        app[k] = app.get(k, 0) + applicable
        det[k] = det.get(k, 0) + (applicable and detected)
        other[k] = other.get(k, 0) + (applicable and by_other)

    for seed in range(n_try):
        rng = random.Random(20_000 + seed)
        n, m = rng.randrange(2, 6), rng.randrange(5, 25)
        gates, outs = random_circuit(rng, n, m)
        xs = [rng.randrange(2) for _ in range(n)]
        pc = L3.random_pcat(rng)
        base = Layout4(n, gates, outs, xs, pc)
        g0 = base.pgrid()
        nret = L3.nret_of(base)
        blocks = [(a, r) for a, (t, r) in g0.items() if t == "CROSS2"]
        branch = [(a, r) for a, r in blocks if r[2][0] in "ab"]
        # (1) physical: two parity tiles around one branch block (WIRE_SN -> COPY_SN two cells below the
        # block and two cells above it). The NAND slots see the same spacers; only the block sees sigma(S) flipped.
        cand = [(a, r) for a, r in branch
                if g0.get((a[0], a[1] - 2), (None, (None,)))[1][0] == "branch"
                and g0.get((a[0], a[1] - 2))[0] == "WIRE_SN"
                and g0.get((a[0], a[1] + 3), (None, (None,)))[1][0] == "branch"
                and g0.get((a[0], a[1] + 3))[0] == "WIRE_SN"]
        if cand:
            a, r = rng.choice(cand)
            g2 = dict(g0)
            g2[(a[0], a[1] - 2)] = ("COPY_SN", ("mut",))
            g2[(a[0], a[1] + 3)] = ("COPY_SN", ("mut",))
            res = check4(g2, base.psources(), base.psinks(), pc, n, gates, outs, xs, lay=base)
            note("two parity tiles around one branch block (sigma(S) flipped only there)", 1,
                 res["s_contract"] != [], not verdict4(res, m, nret, contract=False))
        else:
            note("two parity tiles around one branch block (sigma(S) flipped only there)", 0, False)
        # (2) the checker with the variant table inverted
        lay, g, res = run4(n, gates, outs, xs, pc, invert=True)
        note("checker with the variant table inverted", bool(blocks), res["s_contract"] != [],
             not verdict4(res, m, nret, contract=False))
        # (3) the layout declares S0 for every block (variant ignores the vertical's kind)
        lay, g, res = run4(n, gates, outs, xs, pc, svar_naive=True)
        note("layout declares S0 for every block", bool(branch), res["s_contract"] != [],
             not verdict4(res, m, nret, contract=False))
        # (4) a CONST directly under a block (S feeder not a straight wire)
        if blocks:
            a, r = rng.choice(blocks)
            g2 = dict(g0)
            g2[(a[0], a[1] - 1)] = ("CONST", ("mut",))
            note("CONST directly under a block (A5, S side)", 1, s_feed(g2) != [])
        # control: the unmutated layout passes the new checks
        lay, g, res = run4(n, gates, outs, xs, pc)
        note("CONTROL: unmutated layout passes s_contract and s_feed", 1,
             not res["s_contract"] and not res["s_feed"] and verdict4(res, m, nret))
    for k in app:
        out(f"  {k:72s}: detected {det[k]} of {app[k]} applicable" +
            (f"; also caught by layout3's checks {other[k]}" if not k.startswith(("CONTROL", "CONST")) else ""))
    save()
    return det, app


# ---------------------------------------------------------------- island level

@contextlib.contextmanager
def as_layout4():
    """layout3.instantiate3 constructs Layout3 by name; run it with Layout4 (same geometry, plus roles)"""
    old = L3.Layout3
    L3.Layout3 = Layout4
    try:
        yield
    finally:
        L3.Layout3 = old


def block_tiles():
    """the block as layout3 builds it (cached search) and as certify_cross stores it; assert identity"""
    import numpy as np
    import certify_cross as CX
    blk = L3.real_block()
    ref = CX.block()
    assert blk.order == ref.order
    for nm in blk.order:
        assert np.allclose(blk.isl[nm][1], ref.isl[nm][1], atol=1e-9), nm
    assert set(CX.RADIUS) == set(blk.order)
    return blk, CX


def inst4(circ, picture=None):
    n, gates, outs = circ
    tl = L3.real_tiles3()
    blk, CX = block_tiles()
    out(f"== island level: gates {gates}, ring on (real catalogue tiles of certify_local3, block #1 of tiles_cross2) ==")
    t0 = time.time()
    with as_layout4():
        c, sp, P, cell_of, tile_at, info = L3.instantiate3(n, gates, outs, tl, blk, ring=True)
    lay, g = info["lay"], info["g"]
    assert isinstance(lay, Layout4)
    st = L3.pstats(lay, g)
    ro = info["readouts"]
    cl = L3.cross_clear(c, cell_of)
    out(f"  physical {st['width']} x {st['height']}, {st['cells']} cells, {st['blocks']} blocks; islands "
        f"{info['islands']}, inputs {info['inputs']}, cycles {info['cycles']}  ({time.time() - t0:.0f} s)")
    out(f"  ports compared {info['ports']} (all {2 ** n} inputs): P mismatches {info['mism_P']}, spacer mismatches "
        f"{info['mism_sp']}, ideal value mismatches {info['mism_v']}; read-out = circuit for all inputs: "
        f"{all(a == b for a, b in ro.values())}; min cross-cell clearance {cl[0]:.3f}")
    # measured sigma(S) and sigma(W) at every block (island network) against the declared variant
    blocks = sorted((a, r) for a, (t, r) in g.items() if t == "CROSS2")
    meas = {}
    bad = 0
    for a, r in blocks:
        sS = sp[L3.OWN[(a[0], a[1], "S")]]
        sW = sp[L3.OWN[(a[0], a[1], "W")]]
        fS = tile_at.get((a[0], a[1] - 1))
        meas[a] = (sW, sS)
        bad += sS != r[3]
        out(f"    block {a}: vertical {r[2]}, declared sigma(S) {r[3]}; island network sigma(W) {sW}, sigma(S) {sS}; "
            f"S feeder {[k for k, v in tl.items() if v is fS]}")
    out(f"  declared variant = measured sigma(S) at {len(blocks) - bad} of {len(blocks)} blocks")
    assert bad == 0
    # convention check: certify_cross's harness with sig = (sigma W, sigma S) assigns the same spacers to
    # all 105 block islands as the island network of this layout
    import certify_local3 as C3
    C3.p = lambda s="": None
    cat = C3.build_catalogue()
    hs = {}
    mis = 0
    for a, (sW, sS) in meas.items():
        if (sW, sS) not in hs:
            hc_, cm, sph, Ph = CX.build_x(cat, CX.block(), sig=(sW, sS))
            hs[(sW, sS)] = sph
        sph = hs[(sW, sS)]
        for loc in blk.order:
            mis += sph[f"t{CX.BI}{CX.BJ}_{loc}"] != sp[f"t{a[0]}_{a[1]}_{loc}"]
    out(f"  convention: certify_cross.build_x(sig = (sigma W, sigma S)) and this layout give the same spacer to "
        f"every block island: {mis} mismatches over {len(meas)} x {len(blk.order)} islands")
    assert mis == 0
    save()
    if picture:
        draw4(lay, g, picture)
        out(f"  picture: {picture}")
    return dict(c=c, sp=sp, P=P, cell_of=cell_of, tile_at=tile_at, info=info, tl=tl, blk=blk, CX=CX, meas=meas,
                lay=lay, g=g)


def draw4(lay, g, fname):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    col = {"WIRE_WE": "#9ecae1", "WIRE_SN": "#a1d99b", "COPY_SN": "#31a354", "TURN_WN": "#fdae6b",
           "TURN_SE": "#fd8d3c", "FANOUT": "#e6550d", "NAND": "#de2d26", "CONST": "#756bb1",
           "CROSS2 S0": "#636363", "CROSS2 S1": "#08306b"}
    xs_ = [c[0] for c in g]
    ys_ = [c[1] for c in g]
    W, Hh = max(xs_) - min(xs_) + 3, max(ys_) - min(ys_) + 3
    fig, ax = plt.subplots(figsize=(max(4, W * 0.32), max(6, Hh * 0.18)))
    for (x, y), (typ, role) in g.items():
        if typ == "PART":
            continue
        key = f"CROSS2 S{role[3]}" if typ == "CROSS2" else typ
        w = 2 if typ == "CROSS2" else 1
        ax.add_patch(Rectangle((x, y), w, w, facecolor=col.get(key, "w"), edgecolor="k", lw=0.3))
        if typ in ("NAND", "CROSS2"):
            ax.text(x + w / 2, y + w / 2, "N" if typ == "NAND" else f"S{role[3]}", ha="center", va="center",
                    fontsize=6, color="w")
    ax.set_xlim(min(xs_) - 1, max(xs_) + 2)
    ax.set_ylim(min(ys_) - 1, max(ys_) + 2)
    ax.set_aspect("equal")
    ax.set_title("layout4 XOR, ring on: N NAND, S0/S1 crossing block with declared sigma(S)", fontsize=8)
    handles = [Rectangle((0, 0), 1, 1, facecolor=v) for v in col.values()]
    ax.legend(handles, list(col), fontsize=5, loc="upper left", bbox_to_anchor=(1.01, 1))
    fig.savefig(fname, dpi=130, bbox_inches="tight")
    plt.close(fig)


def lc4(d, json_path):
    """LC(k, r_k) at D = 3 (absolute patches at D = 0 as in layout3) on every computed island; r_k from
    certify_cross.RADIUS for block islands, 3 otherwise. Own far sum = float |J| x (1 + 1e-6) + 1 unit
    over the islands outside N(k, r_k). Dumped per island to json_path."""
    c, sp, cell_of, tile_at, tl, blk, CX = d["c"], d["sp"], d["cell_of"], d["tile_at"], d["tl"], d["blk"], d["CX"]
    t0 = time.time()
    L0 = L3.make_lc(c, sp, 0)
    Lc = L3.make_lc(c, sp, 3, base=L0)
    out(f"  labels: (S) inconsistent {L0.incons or 'none'}; structural sigma vs compose_sched spacers: "
        f"{sum(1 for nm, v in sp.items() if L0.sigma.get(nm) is not None and L0.sigma[nm] != v)} disagreements")
    rows = []
    comp = [k for k in range(len(c.nm)) if not c.is_input(k)]
    leave = []
    for i, k in enumerate(comp):
        nm = c.nm[k]
        a = cell_of[nm]
        t = tile_at[a]
        loc = nm.split("_", 2)[2]
        if t is blk:
            typ = "cross"
            r = CX.RADIUS[loc]
            var = d["g"][a][1][3]
        else:
            typ = ("const one" if t is tl["CONST one"] else "const zero" if t is tl["CONST zero"] else
                   [L3.TYPE_NAME[x] for x, tt in tl.items() if tt is t][0])
            r, var = 3, None
        v = Lc.certify_island(k, r)
        v.pop("configs", None)
        if r > 3:
            N = Lc.patch(k, r)
            if any(cell_of[c.nm[j]] != a for j in N):
                leave.append(nm)
        rows.append(dict(nm=nm, cell=list(a), typ=typ, loc=loc, r=r, var=var,
                         sigW=d["meas"].get(a, (None, None))[0], sigS=d["meas"].get(a, (None, None))[1],
                         lower=v["lower"], upper=v["upper"], on=v["on"], off=v["off"], far=v["far_abs"],
                         l1=v["l1_bad"], frozen_k=v["frozen_k"], absolute=v["absolute"]))
        if i % 500 == 499:
            print(f"   ... {i + 1}/{len(comp)} islands, {time.time() - t0:.0f} s", flush=True)
    from certify_local import INF
    for rw in rows:
        for f in ("lower", "upper", "on", "off"):
            if rw[f] in (INF, -INF):
                rw[f] = "inf" if rw[f] == INF else "-inf"
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(rows, fh)
    out(f"  {len(rows)} computed islands certified in {time.time() - t0:.0f} s; block islands with r_k > 3 whose "
        f"patch leaves their block: {leave or 'none'}; dump {os.path.basename(json_path)}")
    save()
    return rows


# ---------------------------------------------------------------- fixed thresholds

def variant_thresholds():
    """(HX_S0, HX_S1, RADIUS, source). From certify_cross2 if it exists; otherwise split the certify_cross
    contexts (checkpoint L4_CX_CACHE) by sigma(S) parsed from each context string, and take the midpoint
    of the intersection exactly as certify_cross.fixed_x does."""
    try:
        import certify_cross2 as CX2
    except ImportError:
        CX2 = None
    if CX2 is not None and CX2.HX_S0 and CX2.HX_S1:
        # certify_cross2 exports HX_S<v>[loc] as the printed float; the exact integer (units 1e-30) is in the
        # contract's hc_exact, Phi_tol in its tol (float). Use the exact integers.
        from certify_exact import SC
        HX = {}
        for v, C in ((0, CX2.CONTRACT_CROSS_S0["cross_s0"]), (1, CX2.CONTRACT_CROSS_S1["cross_s1"])):
            HX[v] = {loc: dict(hc=C["hc_exact"][loc], tol=int(Fr(C["tol"][loc]) * SC), r=C["radius"][loc])
                     for loc in C["hc_exact"]}
            assert all(float(Fr(HX[v][loc]["hc"], SC)) == (CX2.HX_S0 if v == 0 else CX2.HX_S1)[loc] for loc in HX[v])
        verdict = {v: CX2.CONTRACT_CROSS_S0["cross_s0"]["certified"] if v == 0 else
                   CX2.CONTRACT_CROSS_S1["cross_s1"]["certified"] for v in (0, 1)}
        return HX[0], HX[1], CX2.RADIUS, f"certify_cross2 (its verdicts: S0 certified {verdict[0]}, S1 {verdict[1]})"
    import pickle
    import re
    import certify_cross as CX
    from certify_local import INF
    path = os.environ.get("L4_CX_CACHE")
    assert path and os.path.exists(path), "no certify_cross2 and no L4_CX_CACHE checkpoint"
    # trusted input only: a checkpoint written by certify_cross.py itself (its CX_CACHE), never a foreign file
    with open(path, "rb") as fh:
        st = pickle.load(fh)
    rx = re.compile(r"sigma W ([01]) S ([01])")
    HX = {0: {}, 1: {}}
    for loc, lst in st["XFILE"].items():
        parts = {0: [], 1: []}
        for v in lst:
            m = rx.search(v["ctx"])
            assert m, v["ctx"]
            parts[int(m.group(2))].append(v)
        assert len(parts[0]) + len(parts[1]) == len(lst)
        for s in (0, 1):
            L = parts[s]
            lo = max(v["lower"] for v in L)
            up = min(v["upper"] for v in L)
            hc = (max(lo, 0) + up) // 2 if up != INF else None
            HX[s][loc] = dict(hc=hc, lo=lo, up=up, tol=min(hc - lo, up - hc, hc) if hc is not None else None,
                              n=len(L), r=L[0]["r"])
    return HX[0], HX[1], CX.RADIUS, "own split of the certify_cross checkpoint by sigma(S)"


def thresholds4(rows, label):
    from certify_exact import SC
    INFS = {"inf", "-inf"}
    HX0, HX1, RAD, src = variant_thresholds()
    HXV = {0: HX0, 1: HX1}
    HC = L3.load_fixed_hc()
    out(f"== fixed thresholds on {label}: block islands HX_S<variant> ({src}), catalogue islands certify_local3's "
        f"hc; own far sum (float x (1 + 1e-6)) outside N(k, r_k) ==")
    radius_ok = all(RAD[rw["loc"]] == rw["r"] for rw in rows if rw["typ"] == "cross")
    out(f"  RADIUS of the threshold source equals the radius used here: {radius_ok}")
    f_ = lambda x: float(Fr(x, SC))
    cls = {}
    fails, missing = [], []
    for rw in rows:
        if rw["frozen_k"]:
            continue
        if rw["typ"] == "cross":
            key = f"cross S{rw['var']}"
            h = HXV[rw["var"]].get(rw["loc"])
            hc = None if h is None else h["hc"]
        else:
            key = rw["typ"]
            hc = HC.get((rw["typ"], rw["loc"]))
        if hc is None:
            missing.append(rw["nm"])
            continue
        lo, far = rw["lower"], rw["far"]
        lo = -10 ** 40 if lo == "-inf" else lo
        terms = [hc - lo - far, hc]
        if rw["upper"] not in INFS:
            terms.append(rw["upper"] - far - hc)
        s = min(terms)
        if s <= 0 or rw["l1"]:
            fails.append((rw["nm"], key, f_(s)))
        e = cls.setdefault(key, dict(n=0, worst=None))
        e["n"] += 1
        if e["worst"] is None or s < e["worst"][0]:
            e["worst"] = (s, rw["nm"], rw["loc"])
    for key in sorted(cls):
        e = cls[key]
        out(f"  {key:16s}: {e['n']:5d} islands, smallest slack {f_(e['worst'][0]):+.6f} at {e['worst'][1]}")
    out(f"  failures {len(fails)} {fails[:6]}; islands without a threshold {len(missing)} {missing[:4]}")
    rd = [rw for rw in rows if rw["typ"] == "NAND" and rw["loc"] == "r"]
    if rd:
        sl = []
        for rw in rd:
            hc = HC[("NAND", "r")]
            sl.append((min(hc - rw["lower"] - rw["far"], rw["upper"] - rw["far"] - hc, hc), rw["nm"], rw["far"]))
        s, nm, far = min(sl)
        out(f"  NAND reader r ({len(rd)} instances): smallest slack {f_(s):+.6f} at {nm} (own far sum {f_(far):.6f}); "
            f"this is the in-layout slack with the actual far sum, not certify_cross's 5L-grid budget slack")
    # tightest block islands per variant, with the per-block numbers
    for s_ in (0, 1):
        cand = [rw for rw in rows if rw["typ"] == "cross" and rw["var"] == s_]
        if not cand:
            continue
        def slk(rw):
            h = HXV[s_][rw["loc"]]["hc"]
            t = [h - rw["lower"] - rw["far"], h]
            if rw["upper"] not in INFS:
                t.append(rw["upper"] - rw["far"] - h)
            return min(t)
        cand.sort(key=slk)
        out(f"  S{s_} tightest: " + "; ".join(
            f"{rw['loc']} at {tuple(rw['cell'])} (r {rw['r']}) slack {f_(slk(rw)):+.6f}, far {f_(rw['far']):.6f}, "
            f"Phi_tol {f_(HXV[s_][rw['loc']]['tol']):.6f}" for rw in cand[:4]))
    # layout3's question at r_k: one hc per block island over ALL blocks of this layout, own intervals
    by = {}
    for rw in rows:
        if rw["typ"] == "cross" and rw["upper"] not in INFS:
            by.setdefault(rw["loc"], []).append(rw)
    worst = None
    for loc, lst in by.items():
        lo = max(max(r["lower"] + r["far"], 0) for r in lst)
        up = min(r["upper"] - r["far"] for r in lst)
        hw = (up - lo) // 2
        worst = (hw, loc) if worst is None or hw < worst[0] else worst
    if worst:
        out(f"  own intervals at r_k, one hc per block island over all {len(next(iter(by.values())))} blocks of this "
            f"layout: smallest half-width {f_(worst[0]):+.6f} ({worst[1]})  (layout3 at r = 3: Xv3 -0.000183)")
    save()
    return dict(cls=cls, fails=fails, missing=missing)


# ---------------------------------------------------------------- main

def main():
    args = sys.argv[1:]
    if args and args[-1].endswith(".txt"):
        OUTFILE[0] = args.pop()
    out(f"layout4.py: layout3 with the S-spacer contract of the crossing block; {time.strftime('%Y-%m-%d %H:%M')}")
    out("")
    if not args or "tests" in args:
        tests(int(os.environ.get("L4_SEEDS", "1000")))
        mutations(int(os.environ.get("L4_MUT", "200")))
    jdir = os.environ.get("L4_LCDIR", tempfile.gettempdir())
    for key, circ, pic in (("XOR", L3.XOR, "layout4-xor.png"),
                           ("half adder", (2, [(0, 1), (0, 2), (1, 2), (3, 4), (2, 2)], [5, 6]), None)):
        want = ("inst" in args or "lc" in args) if key == "XOR" else "ha" in args
        if not want:
            continue
        out("")
        d = inst4(circ, picture=pic if "inst" in args else None)
        if "lc" in args or key != "XOR":
            out("")
            out(f"== LC(k, r_k), D = 3, on every island of the {key} layout ==")
            rows = lc4(d, os.path.join(jdir, f"layout4-lc-{key.replace(' ', '-')}.json"))
            out("")
            try:
                thresholds4(rows, f"the {key} layout")
            except (AssertionError, ImportError) as ex:
                out(f"  thresholds not applied ({ex}); run 'python layout4.py thr' once certify_cross2 exists")
    if "thr" in args:                   # thresholds only, on the dumped per-island LC results
        for key in ("XOR", "half adder"):
            path = os.path.join(jdir, f"layout4-lc-{key.replace(' ', '-')}.json")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    rows = json.load(fh)
                out("")
                thresholds4(rows, f"the {key} layout ({os.path.basename(path)})")
    save()


if __name__ == "__main__":
    main()
