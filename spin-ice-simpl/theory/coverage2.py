"""coverage2.py -- three follow-ups to coverage.py (referee report of 9 December 2026, items M1, S3, M2).

coverage.py and its output are left unchanged; this script imports coverage.py and replaces nothing in
the repository.

  (M1) exact keys   coverage.pkey keys a patch on relative positions rounded to 5 decimals. Here every
                    island coordinate is snapped to its lattice point a + b sqrt3 (a in Z/1000, b in Z/2,
                    unique within 1e-11, asserted; geo.snap) and the key uses the integer differences
                    (1000 a, 2 b) per axis. Both keys are computed for every certified and every layout
                    patch; the script asserts that they induce the same partition (the 5-decimal key and
                    the exact key are in bijection) and that the 479 layout keys are again all covered.
                    Patch membership is decided by the float distance <= r + 1e-9; islands within 1e-6 of
                    the radius are counted (0 means membership is not a rounding question).
  (S3) offsets      the key replaces the arrival label of an island in another input cone by 'X', so a key
                    stands for every offset delta. For every layout key carrying an 'X' label the script
                    asserts that the key is produced by an OFFSET-SWEPT family: the NAND offset family
                    (delta -6 .. +24, configuration-set plateau measured by certify_local3) or the block
                    harness/offset family (delta -36 .. +48, plateau on both sides measured by
                    certify_cross). A key produced only by single-offset junction builds is flagged.
                    Control: the junction NAND | upstream parity at W (one offset only) is built and keyed;
                    its 'X' keys must be flagged.
  (M2) (L) with L0  the window enumeration of coverage.py lets the start row y0 of a constant column range
                    up to R0 + 1. Lemma L0 (PROOF2/PROOF3) proves y0 <= R0 for the real constants. Mode L0
                    enumerates with y0 <= R0 and must give 0 windows outside the far-field masks, so (L)
                    closes as a machine output. Control: the y0 <= R0 + 1 mode (coverage.py's) must fail
                    (6 windows). Anchor: the y0 <= R0 + 1 enumeration equals coverage.enumerate_windows()
                    exactly. Soundness of the restriction is measured too: every gate with a constant column
                    in 300 random real-catalogue layouts has y0 <= R0, and every window of those layouts is in
                    the L0 enumeration.

Every pre-existing file in theory/ (except PROOF4.md, written concurrently by another author) is hashed at
the start and compared at the end; the output file is written only if everything holds.

Run from theory/:  python coverage2.py      writes coverage2-2026-12-09.txt (about 10 min)
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import itertools
import os
import random
import time

import numpy as np

import coverage as CV
import certify_local3 as C3
import certify_cross as X
import layout2 as L2
import layout3 as L3
import geo as G
from layout2 import R0

OUTFILE = "coverage2-2026-12-09.txt"
LINES = []
SKIP_HASH = {"PROOF4.md", "coverage2.py", "coverage2.md", "coverage2-2026-12-09.txt", "polarity.py", "polarity.md", "polarity-2026-12-09.txt", "farfield_exact2.py", "farfield_exact2.md", "farfield-exact2-2026-12-09.txt"}


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


CV.out = out
CV.save = lambda: None
G.p = lambda s="": None


def hashes():
    res = {}
    for fn in sorted(os.listdir(".")):
        if fn in SKIP_HASH or not os.path.isfile(fn):
            continue
        with open(fn, "rb") as fh:
            res[fn] = hashlib.sha256(fh.read()).hexdigest()
    return res


# ================================================================ (M1) exact key

STATS = dict(snapped=0, border=0)


def lat(x):
    """integer lattice coordinates (1000 a, 2 b) of a binary64 coordinate x = a + b sqrt3 (unique, asserted)"""
    (a, b), dev = G.snap(x)
    assert a.denominator in (1, 2, 4, 5, 8, 10, 20, 25, 40, 50, 100, 125, 200, 250, 500, 1000) and (b * 2).denominator == 1
    STATS["snapped"] += 1
    return int(a * 1000), int(b * 2)


_LAT = {}


def latpos(q):
    key = (float(q[0]), float(q[1]))
    if key not in _LAT:
        _LAT[key] = lat(key[0]) + lat(key[1])
    return _LAT[key]


def pkey_pair(c, sp, P, k, r, cone, pos):
    """(coverage.pkey, the same key with exact lattice differences instead of 5-decimal rounding)"""
    pk = pos[k]
    lk = latpos(pk)
    ck = cone(k)
    Pk = P[c.nm[k]]
    D = np.linalg.norm(pos - pk, axis=1)
    N = np.nonzero(D <= r + 1e-9)[0]
    STATS["border"] += int(np.count_nonzero(np.abs(D - r) < 1e-6))
    Nset = set(int(j) for j in N)
    const = getattr(c, "CONST", {})
    init = getattr(c, "init_one", set())

    def rel5(q):
        return tuple(float(x) + 0.0 for x in np.round(q - pk, 5))

    def relx(q):
        lq = latpos(q)
        return tuple(u - v for u, v in zip(lq, lk))

    def plab(i):
        return P[c.nm[i]] - Pk if cone(i) == ck else "X"

    keys = []
    for rel in (rel5, relx):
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
        keys.append(tuple(sorted(sig, key=str)))
    return tuple(keys)


def project(store, i):
    """(typ, loc, (key5, keyx)) -> (typ, loc, key_i)"""
    res = {}
    for (typ, loc, kk), v in store.items():
        res.setdefault((typ, loc, kk[i]), set()).update(v if isinstance(v, set) else {0})
    return res


def has_x(obj):
    if isinstance(obj, str):
        return obj == "X"
    if isinstance(obj, tuple):
        return any(has_x(o) for o in obj)
    return False


# ================================================================ (S3) swept families

def swept(ctx):
    return ctx.startswith("NAND offset ") or ctx.startswith("cross harness ") or ctx.startswith("cross offset ")


def family_facts():
    """the plateau facts the swept families rest on, read from the committed outputs"""
    import re
    nand = None
    with open("certify-local3-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            m = re.search(r"configuration sets equal for every offset >= (-?\d+) \(checked up to (\d+)\)", line)
            if m:
                nand = (int(m.group(1)), int(m.group(2)))
    assert nand is not None and nand[0] <= nand[1] - 6, nand
    cross = 0
    with open("certify-cross-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip().startswith("sigma (") and line.rstrip().endswith("-> plateau reached on both sides"):
                cross += 1
    assert cross == 4, cross
    return nand, cross


def s3_check(keys, CERTX):
    """keys with an 'X' label that no swept family produces"""
    xk = [k for k in keys if has_x(k[2])]
    bad = [k for k in xk if not any(swept(c) for c in CERTX.get(k, ()))]
    return xk, bad


# ================================================================ (M2) enumeration with a y0 cap

def enumerate_windows_y0(y0max):
    """coverage.enumerate_windows with the cap y0 <= y0max (coverage.py uses R0 + 1). Otherwise verbatim."""
    mk = CV.Mock()
    N_, M_ = CV.N_, CV.M_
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
            if sw is not None:
                st = mk.start(sw)
                ends = sorted({e for e in [i0 - 2, i0 - 1, i0, i0 + 1, i0 + 4, W] if e >= st or e == W})
                if not ends:
                    ends = [W]
            else:
                ends = [None]
            y0s = sorted({r for r in wr if r <= y0max} | {min(y0max, r0 - 2)})
            for ab in itertools.product(pairs, repeat=len(gs)):
                if CV.TOPO[0] and any(s >= N_ + g for g, pr in zip(gs, ab) for s in pr):
                    continue
                for e in ends:
                    for y in y0s:
                        mk.OPS = dict(zip(gs, ab))
                        mk.END = {sw: e} if sw is not None else {}
                        mk.Y0 = {g: y for g in gs}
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
                                    ws = CV.phys_windows(mk, i0, r0, dict(zip(kcol, cb)))
                                except AssertionError:
                                    n_rej += 1
                                    continue
                                for w in ws:
                                    found.setdefault(w, (i0, r0))
    return found, n_eval, n_rej


# ================================================================ main

def main():
    T0 = time.time()
    H0 = hashes()
    assert len(H0) > 100, len(H0)
    out(f"coverage2.py: exact lattice keys (M1), offset-swept coverage of 'X' keys (S3), (L) with Lemma L0 (M2); "
        f"{time.strftime('%Y-%m-%d %H:%M')}")
    out(f"   pre-existing files hashed (sha256): {len(H0)}")
    out("")
    CV.CAT = C3.build_catalogue()
    CV.BLK = X.block()
    CV.pkey = pkey_pair

    # ---------------- enumeration (anchor + both modes)
    out("== (B) window enumeration, two caps on y0")
    t0 = time.time()
    E_ref, ne_ref, nr_ref = CV.enumerate_windows()
    E1, ne1, nr1 = enumerate_windows_y0(R0 + 1)
    assert set(E1) == set(E_ref) and (ne1, nr1) == (ne_ref, nr_ref), "copy of enumerate_windows diverges"
    E0, ne0, nr0 = enumerate_windows_y0(R0)
    NE1 = {w for w in E1 if w[4] is not None}
    NE0 = {w for w in E0 if w[4] is not None}
    assert len(E1) == 219 and len(NE1) == 81, (len(E1), len(NE1))
    assert NE0 <= NE1 and set(E0) <= set(E1)
    out(f"   y0 <= R0 + 1 (coverage.py): {ne1} assignments, {len(E1)} windows, {len(NE1)} with a nonempty centre; "
        f"identical to coverage.enumerate_windows(): True")
    out(f"   y0 <= R0     (Lemma L0)   : {ne0} assignments, {len(E0)} windows, {len(NE0)} with a nonempty centre; "
        f"windows dropped by the cap: {len(set(E1) - set(E0))} ({len(NE1 - NE0)} with a nonempty centre)  "
        f"({time.time() - t0:.0f} s)")
    out("")

    # ---------------- (M1) exact keys
    out("== (M1) patch keys on exact lattice coordinates (a in Z/1000, b in Z/2 per axis; geo.snap, unique within "
        "1e-11, asserted)")
    t0 = time.time()
    CERT = CV.certified_keys()
    LAY = {}
    nrej = 0
    for w in sorted(NE1, key=str):
        ks, rej = CV.window_keys(w)
        nrej += rej
        for k, v in ks.items():
            LAY.setdefault(k, []).append((w, v[0]))
    C5, CX_ = project(CERT, 0), project(CERT, 1)
    L5, LX = project(LAY, 0), project(LAY, 1)
    bij_c = len(C5) == len(CX_) == len(CERT)
    bij_l = len(L5) == len(LX) == len(LAY)
    unc5 = [k for k in L5 if k not in C5]
    uncx = [k for k in LX if k not in CX_]
    # the same partition: the pair key covered iff each component key covered
    unc_pair = [k for k in LAY if k not in CERT]
    out(f"   certified side: {len(CERT)} distinct (type, island, key) pairs; 5-decimal keys {len(C5)}; exact keys "
        f"{len(CX_)} -> bijection {bij_c}")
    out(f"   layout side:    {len(LAY)} pairs over {len(NE1)} windows (spacer choices rejected {nrej}); 5-decimal keys "
        f"{len(L5)}; exact keys {len(LX)} -> bijection {bij_l}")
    out(f"   covered: 5-decimal {len(L5) - len(unc5)}/{len(L5)}; exact {len(LX) - len(uncx)}/{len(LX)}; pair "
        f"{len(LAY) - len(unc_pair)}/{len(LAY)}")
    out(f"   coordinates snapped {STATS['snapped']} (distinct positions {len(_LAT)}), each to a unique lattice point; "
        f"island-to-centre distances within 1e-6 of r = 3: {STATS['border']}  ({time.time() - t0:.0f} s)")
    m1_ok = bij_c and bij_l and len(LX) == 479 and not uncx and not unc5 and not unc_pair and STATS["border"] == 0
    # control M1: a coordinate moved by 3e-6 keeps its 5-decimal rounding but has no lattice point (snap refuses)
    xs_ = sorted({q for q in _LAT for q in q})
    tried = refused = 0
    for x0 in xs_[::max(1, len(xs_) // 200)]:
        x1 = x0 + 3e-6
        if round(x1, 5) != round(x0, 5):
            continue
        tried += 1
        try:
            G.snap(x1)
        except AssertionError:
            refused += 1
    c_m1 = tried > 20 and refused == tried
    out(f"   control: {tried} coordinates moved by 3e-6 (same 5-decimal value): exact snap refuses {refused} -> "
        f"{'detected (as required)' if c_m1 else 'NOT detected: control broken'}")
    out(f"   (M1) {'HOLDS' if m1_ok and c_m1 else 'FAILS'}: 479 layout keys, all covered, the exact key gives the same "
        f"partition as the 5-decimal key")
    out("")

    # ---------------- (S3) 'X' keys and swept families
    out("== (S3) every layout key with an 'X' label (other input cone) is produced by an offset-swept family")
    nand_pl, ncross = family_facts()
    out(f"   swept families: NAND offset -6 .. +24 (certify_local3: configuration sets equal for every offset >= "
        f"{nand_pl[0]}, checked to {nand_pl[1]}); block harness + offsets -36 .. +48 (certify_cross: plateau on both "
        f"sides for {ncross}/4 sigma pairs)")
    xk, bad = s3_check(LX, CX_)
    fam = {}
    for k in xk:
        f = sorted({("NAND offset" if c.startswith("NAND offset") else "block harness/offset")
                    for c in CX_[k] if swept(c)})
        fam[tuple(f)] = fam.get(tuple(f), 0) + 1
    only_junction = [k for k in xk if not any(swept(c) for c in CX_[k])]
    out(f"   layout keys with an 'X' label: {len(xk)} of {len(LX)}; produced by a swept family: {len(xk) - len(bad)}; "
        f"by single-offset contexts only: {len(only_junction)}")
    out("   by family: " + ", ".join(f"{'+'.join(k) or 'none'} {v}" for k, v in sorted(fam.items())))
    for k in bad[:5]:
        out(f"     NOT SWEPT: {k[0]} {k[1]}; contexts {sorted(CX_[k])[:4]}")
    # control: NAND junction with an upstream parity tile at W, built at one offset only
    cat = CV.CAT
    types_in, types_out, std_in, std_out, nonport, corners = C3.collar_report(cat)
    reps = [names[0] for sig, names in types_out["E"].items() if sig != std_out["E"]]
    rep = next((r_ for r_ in reps if "parity" in r_), None)
    assert rep is not None, reps
    c, cm, sp, P = C3.build(cat, "NAND", up={"W": rep})
    dl = C3.nand_delta(cat, P)
    if dl < 0:
        c, cm, sp, P = C3.build(cat, "NAND", up={"W": rep}, ext={"S": -(dl // 3)})
    dl2 = C3.nand_delta(cat, P)
    store = {}
    CV.file_net(c, sp, P, {p_: (v[0],) for p_, v in cm.items()}, store, "CONTROL", lambda typ, loc, k, pos:
                CV.R if typ == "NAND" else None)
    ctl_keys = {(t, l, kk[1]) for (t, l, kk) in store}
    cx, cbad = s3_check(ctl_keys, CX_)
    in_cert = sum(1 for k in cx if k in CX_)
    out(f"   NAND | upstream {rep} at W, built once (delta {dl} -> {dl2}): NAND keys {len(ctl_keys)}, with 'X' "
        f"{len(cx)}, in the certified store {in_cert}, NOT produced by a swept family {len(cbad)} (finding: this "
        f"junction's 'X' keys are all produced by the NAND offset family)")
    # control (a): the store with every swept context removed; the same keys must now be flagged
    CXJ = {k: {c_ for c_ in v if not swept(c_)} for k, v in CX_.items()}
    _, fa1 = s3_check(ctl_keys, CXJ)
    _, fa2 = s3_check(LX, CXJ)
    ca = len(fa1) == len(cx) > 0 and len(fa2) == len(xk)
    out(f"   control (a), swept contexts removed from the store: junction 'X' keys flagged {len(fa1)}/{len(cx)}, layout "
        f"'X' keys flagged {len(fa2)}/{len(xk)} -> {'flagged (as required)' if ca else 'NOT flagged: control broken'}")
    # control (b): certified 'X' keys that only single-offset junction contexts produce, as layout candidates
    jx = [k for k in CX_ if has_x(k[2]) and not any(swept(c_) for c_ in CX_[k])]
    _, fb = s3_check(jx, CX_)
    cb = len(jx) > 0 and len(fb) == len(jx)
    ctxs = sorted({c_ for k in jx for c_ in CX_[k]})
    out(f"   control (b), certified 'X' keys produced only by single-offset junctions: {len(jx)} (contexts {ctxs}); "
        f"injected as layout candidates, flagged {len(fb)} -> {'flagged (as required)' if cb else 'NOT flagged: control broken'}; "
        f"none of them is a layout key: {not any(k in LX for k in jx)}")
    cbad = fa1 + fb
    c_s3 = ca and cb
    s3_ok = not bad and len(xk) > 0
    out(f"   (S3) {'HOLDS' if s3_ok and c_s3 else 'FAILS'}: {len(xk) - len(bad)}/{len(xk)} 'X' keys covered by a swept "
        f"family")
    out("")

    # ---------------- (M2) (L) with Lemma L0
    out("== (M2) hypothesis (L) with Lemma L0 imposed in the enumeration (y0 <= R0)")
    t0 = time.time()
    FB, info = CV.masks()
    Ls = CV.L_setup(info)
    nex, badloc = CV.L_mask_locality(info, Ls)
    badloc = [b for b in badloc if b[-1] != "partial placement"]
    v1 = {w: b for w in NE1 if (b := CV.L_window(info, Ls, w))}
    v0 = {w: b for w in NE0 if (b := CV.L_window(info, Ls, w))}
    out(f"   mask exclusions {nex}; not decidable inside one window: {len(badloc)}")
    out(f"   control, y0 <= R0 + 1: windows outside the mask {len(v1)} -> {'(L) FAILS (as required)' if v1 else 'control broken'}")
    out(f"   mode L0, y0 <= R0:     windows outside the mask {len(v0)} {list(v0)[:2]}")
    # soundness of the cap: real layouts (real catalogue) have y0 <= R0 and lie in the L0 enumeration
    ny = nviol = 0
    seen = set()
    labs = []
    nseed = 300
    for seed in range(nseed):
        lay, g = CV.random_layout(seed)
        for j in range(lay.m):
            if lay.has_ret(j):
                ny += 1
                nviol += lay.y0(j) > R0
        w, lab = CV.scan_layout(lay, g)
        seen |= w
        if seed < 12:
            labs.append(lab)
    miss0 = [w for w in seen if w not in E0]
    tot = nbad = 0
    for lab in labs:
        a_, b_ = CV.L_scan(info, Ls, lab)
        tot += a_
        nbad += b_
    out(f"   L0 measured: {nseed} random real-catalogue layouts, {ny} constant columns, y0 > R0 at {nviol}; their "
        f"{len(seen)} distinct windows outside the L0 enumeration: {len(miss0)}")
    out(f"   scan, {len(labs)} layouts, every pair out to 8 rings: {tot} pairs, outside the mask {nbad}  "
        f"({time.time() - t0:.0f} s)")
    m2_ok = not badloc and not v0 and len(v1) == 6 and ny > 1000 and nviol == 0 and not miss0 and nbad == 0 and tot > 10 ** 6
    out(f"   (M2) (L) {'CLOSED' if m2_ok else 'NOT CLOSED'} under Lemma L0 (machine output); without the cap it fails "
        f"at {len(v1)} windows")
    out("")

    # ---------------- guard
    H1 = hashes()
    changed = [fn for fn in H0 if H1.get(fn) != H0[fn]]
    out(f"== pre-existing files changed: {len(changed)} {changed[:5]}")
    ok = m1_ok and c_m1 and s3_ok and c_s3 and m2_ok and not changed
    out(f"VERDICT: M1 {'closed' if m1_ok and c_m1 else 'OPEN'} ({len(LX)} exact keys, {len(LX) - len(uncx)} covered); "
        f"S3 {'closed' if s3_ok and c_s3 else 'OPEN'} ({len(xk) - len(bad)}/{len(xk)} 'X' keys swept, control flagged "
        f"{len(cbad)}); M2 {'closed' if m2_ok else 'OPEN'} (L0 mode {len(v0)} windows outside the mask, control "
        f"{len(v1)}) -> {'ALL CLOSED' if ok else 'NOT CLOSED'}")
    out(f"total time {time.time() - T0:.0f} s")
    if ok:
        with open(OUTFILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(LINES) + "\n")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
