"""geo.py -- H6-geo computed: delta_geo over every certified context (9 December 2026).

delta_geo(k) is the change of the near couplings of island k between the certificate's binary64 harness
coordinates and the lattice points of the instance (rounding.md section 3). rounding.md bounded it by

    delta_geo(k) <= n_k * 7 alpha * 2 sqrt2 delta_c / (r_min - 2 sqrt2 delta_c)^4

with n_k, r_min and delta_c measured on four patches only. Here the three quantities are computed for
EVERY filed island of EVERY certified context build:

  * the context builds are exactly those of coverage.certified_keys() (112 builds of certify_local3,
    134 of certify_cross / certify_cross2; open-output builds that certify_local3 does not certify are
    not filed, as there). This is the set whose keys cover the 479 layout keys of coverage.md (C).
  * block islands are taken at their own r_k (certify_cross.RADIUS, up to 8), not only the r_k = 3 ones
    coverage keys; catalogue islands of block contexts are all taken at r = 3 (a superset of coverage).
  * delta_c(k) = max over the patch of |binary64 coordinate - its lattice point| (exact, Q(sqrt3)
    enclosures); the lattice point is the unique a + b sqrt3, a in Z/1000, b in Z/2, within 1e-11.

Two bounds per island: ROW (partners j of k, n_k, r_min = min |p_k - p_j|: the k-row term of epsilon_k as
rounding.md defines it) and PATCH (every pair inside the patch, n = |patch| - 1, r_min = smallest pair
distance in the patch, i.e. the largest row sum of any patch member: covers the internal couplings that
drive the patch's configuration set). Check per island:  max over contexts of the bound + 2^-13 < slack
of THAT island (farfield-exact-2026-12-09.txt per-island table, slack = Phi_tol LB - Phi_far UB).

Cross-check: for a handful of islands the row change is computed directly (exact couplings from the
dyadic harness coordinates vs exact couplings from the lattice points) and compared with the bound.
Control: delta_c replaced by a large value must break the inequality.

Run from theory/:  python geo.py     (writes geo-2026-12-09.txt, a few minutes)
"""
import math
import sys
import time
from fractions import Fraction as Fr

import numpy as np

import coverage as CV
import certify_local3 as C3
import certify_cross as X
from certify_exact import q_encl, qadd, qdot, qscale, exact_axis, exact_rational
from certify_gates import ANG
import rounding as RD

OUT = "geo-2026-12-09.txt"
LINES = []
SQ3 = 3 ** 0.5
DEN = 1000
TOL = 1e-11
EPS13 = Fr(1, 2 ** 13)


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- lattice snap (fast, exact verdict)

_SNAP = {}
B2 = np.arange(-800, 801)


def snap(x):
    """(a, b) with a in Z/1000, b in Z/2, |a + b sqrt3 - x| < 1e-11 (unique, asserted) and the exact
    deviation |x - (a + b sqrt3)| as an upper bound (Fraction)"""
    x = float(x)
    if x in _SNAP:
        return _SNAP[x]
    a = np.round((x - B2 / 2 * SQ3) * DEN) / DEN
    cand = np.nonzero(np.abs(a + B2 / 2 * SQ3 - x) < 1e-8)[0]
    hits = []
    xf = Fr(x)
    for i in cand:
        q = (Fr(int(round(a[i] * DEN)), DEN), Fr(int(B2[i]), 2))
        lo, hi = q_encl(q)
        dev = max(abs(xf - lo), abs(xf - hi))
        if dev < TOL:
            hits.append((q, dev))
    assert len(hits) == 1, f"coordinate {x!r}: {len(hits)} lattice candidates"
    _SNAP[x] = hits[0]
    return hits[0]


# ---------------------------------------------------------------- slack table

def slacks():
    """(kind, type-or-variant, local) -> exact slack Phi_tol LB - Phi_far UB, from farfield_exact's output"""
    S = {}
    mode = None
    with open("farfield-exact-2026-12-09.txt", encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.rstrip("\n")
            if ln.startswith("== per island (catalogue)"):
                mode = "cat"
                continue
            if ln.startswith("== per island (block)"):
                mode = "blk"
                continue
            if ln.startswith("=="):
                mode = None
                continue
            if mode is None or "|" not in ln:
                continue
            f = [x.strip() for x in ln.split("|")]
            if mode == "cat" and len(f) == 5:
                S[("cat", f[0], f[1])] = Fr(f[3]) - Fr(f[2])
            elif mode == "blk" and len(f) == 6:
                S[("blk", f[0], f[1])] = Fr(f[4]) - Fr(f[3])
    n_cat = sum(1 for k in S if k[0] == "cat")
    n_blk = sum(1 for k in S if k[0] == "blk")
    assert n_cat == 326 and n_blk == 210, (n_cat, n_blk)     # 326 catalogue, 105 + 105 block (farfield_exact.md)
    return S


# ---------------------------------------------------------------- per island measurement

REC = {}          # slack key -> dict(maxima, worst context)
CTXS = []
SAMPLES = []      # (ctx, c, k) for the direct cross-check
STATS = {"islands": 0, "coords": 0}
DC_ALL = [Fr(0)]
ALPHA = None
NEED = {"ctx": None}


def bound(n, dc, rmin):
    """n * 7 alpha * 2 sqrt2 dc / (rmin - 2 sqrt2 dc)^4, rigorous upper bound with sqrt2 < 1.41422"""
    s2 = Fr(141422, 100000)
    m = 2 * s2 * dc
    assert rmin > m
    return n * 7 * ALPHA * m / (rmin - m) ** 4


def measure(c, cellmap, ctx):
    pos = np.array(c.pos, float)
    devs = []
    for q in c.pos:
        devs.append(max(snap(q[0])[1], snap(q[1])[1]))
    DC_ALL[0] = max(DC_ALL[0], max(devs))
    STATS["coords"] += 2 * len(c.pos)
    for k, nm in enumerate(c.nm):
        if c.is_input(k):
            continue
        pre, loc = nm.split("_", 1)
        typ = cellmap.get(pre, (None,))[0]
        if typ is None or typ in ("ext", "spectator"):
            continue
        if typ.startswith("cross"):
            r = X.RADIUS[loc]
            key = ("blk", typ.split()[1], loc)
        else:
            r = CV.R
            key = ("cat", typ, loc)
        D = np.linalg.norm(pos - pos[k], axis=1)
        N = [j for j in range(len(pos)) if D[j] <= r + 1e-9]          # LocalCert.patch
        part = [j for j in N if j != k]
        if not part:
            continue
        n_row = len(part)
        rmin_row = float(min(D[j] for j in part))
        sub = pos[N]
        dd = np.linalg.norm(sub[:, None, :] - sub[None, :, :], axis=2)
        dd[np.arange(len(N)), np.arange(len(N))] = np.inf
        rmin_patch = float(dd.min())
        dc = max(devs[j] for j in N)
        # distances are binary64 norms: subtract 1e-12 for a lower bound
        b_row = bound(n_row, dc, Fr(rmin_row) - Fr(1, 10 ** 12))
        b_patch = bound(len(N) - 1, dc, Fr(rmin_patch) - Fr(1, 10 ** 12))
        STATS["islands"] += 1
        R_ = REC.setdefault(key, {"n": 0, "rmin_row": math.inf, "rmin_patch": math.inf, "dc": Fr(0),
                                  "b_row": Fr(0), "b_patch": Fr(0), "ctx": None, "uses": 0})
        R_["uses"] += 1
        R_["n"] = max(R_["n"], len(N) - 1)
        R_["rmin_row"] = min(R_["rmin_row"], rmin_row)
        R_["rmin_patch"] = min(R_["rmin_patch"], rmin_patch)
        R_["dc"] = max(R_["dc"], dc)
        R_["b_row"] = max(R_["b_row"], b_row)
        if b_patch > R_["b_patch"]:
            R_["b_patch"] = b_patch
            R_["ctx"] = ctx
        if key in (("cat", "NAND", "r"), ("cat", "wire W->E", "w14"), ("blk", "S0", "Xv3"),
                   ("blk", "S0", "Xu3"), ("cat", "turn W->N", "w14")) and not any(s[3] == key for s in SAMPLES):
            SAMPLES.append((ctx, c, k, key, part, b_row))


def file_net(c, sp, P, cellmap, store, ctx, pick):
    """replaces coverage.file_net: same builds, measure instead of key"""
    CTXS.append(ctx)
    measure(c, cellmap, ctx)
    return 0


# ---------------------------------------------------------------- direct cross-check

def direct_row(c, k, part):
    """sum over partners of |J(dyadic harness coords) - J(lattice points)|, both exact enclosures
    (outer: upper bound of the difference)"""
    alpha = exact_rational(c.alpha)
    tot = Fr(0)
    mx = Fr(0)
    for j in part:
        ui, uj = exact_axis(ANG[c.lat[k]]), exact_axis(ANG[c.lat[j]])
        pd = [((Fr(float(c.pos[i][0])), Fr(0)), (Fr(float(c.pos[i][1])), Fr(0))) for i in (k, j)]
        pl = [(snap(c.pos[i][0])[0], snap(c.pos[i][1])[0]) for i in (k, j)]
        lo1, hi1 = RD.j_encl(alpha, ui, uj, pd[0], pd[1])
        lo2, hi2 = RD.j_encl(alpha, ui, uj, pl[0], pl[1])
        d = Fr(max(abs(hi1 - lo2), abs(hi2 - lo1)), RD.SC)
        tot += d
        mx = max(mx, d)
    return tot, mx


# ---------------------------------------------------------------- main

def main():
    global ALPHA
    t0 = time.time()
    p(f"geo.py: H6-geo computed over every certified context; {time.strftime('%Y-%m-%d %H:%M')}")
    p("")
    SL = slacks()
    CV.CAT = C3.build_catalogue()
    CV.BLK = X.block()
    ALPHA = exact_rational(C3.ALPHA)
    CV.file_net = file_net
    CV.out = lambda s="": None
    CV.certified_keys()
    n_local = sum(1 for x in CTXS if not x.startswith("cross"))
    n_cross = len(CTXS) - n_local
    p(f"== (1) contexts: {n_local} certify_local3 builds + {n_cross} certify_cross(2) builds "
      f"(the builds of coverage.certified_keys; coverage.md: 112 + 134)")
    assert (n_local, n_cross) == (112, 134), (n_local, n_cross)
    p(f"   {STATS['islands']} (context, island) records, {len(REC)} distinct islands (slack keys); "
      f"{STATS['coords']} coordinates snapped, each to a UNIQUE lattice point within 1e-11 (asserted)")
    p(f"   alpha = {ALPHA}; largest |binary64 - lattice| over all coordinates delta_c = {float(DC_ALL[0]):.3e}")
    p(f"   [{time.time() - t0:.0f} s]")
    p("")
    missing = [k for k in REC if k not in SL]
    p(f"== (2) per island: max over its contexts of n, delta_c, r_min (row / patch), delta_geo bound "
      f"(row / patch), against its own slack;  missing slack rows: {len(missing)} {missing[:5]}")
    fails_row = fails_patch = 0
    tight = None
    rows = []
    for key in sorted(REC, key=lambda k: (k[0], k[1], k[2])):
        R_ = REC[key]
        sl = SL.get(key)
        ok_row = sl is not None and R_["b_row"] + EPS13 < sl
        ok_patch = sl is not None and R_["b_patch"] + EPS13 < sl
        fails_row += not ok_row
        fails_patch += not ok_patch
        if sl is not None:
            m = sl - EPS13 - R_["b_patch"]
            if tight is None or m < tight[0]:
                tight = (m, key, sl)
        rows.append(f"   {key[0]} | {key[1]} | {key[2]} | ctx {R_['uses']} | n {R_['n']} | dc {float(R_['dc']):.2e} | "
                    f"rmin {R_['rmin_row']:.4f} / {R_['rmin_patch']:.4f} | dgeo {float(R_['b_row']):.2e} / "
                    f"{float(R_['b_patch']):.2e} | slack {float(sl) if sl is not None else float('nan'):+.7f} | "
                    f"{'holds' if ok_row and ok_patch else 'FAILS'}")
    mx = lambda f: max(REC.values(), key=f)
    p(f"   max n (patch size - 1) {max(r['n'] for r in REC.values())}; min r_min row {min(r['rmin_row'] for r in REC.values()):.4f}, "
      f"patch {min(r['rmin_patch'] for r in REC.values()):.4f}; max delta_c {float(max(r['dc'] for r in REC.values())):.3e}")
    br = mx(lambda r: r["b_row"])
    bp = mx(lambda r: r["b_patch"])
    p(f"   max delta_geo bound: row {float(br['b_row']):.3e}, patch {float(bp['b_patch']):.3e} (context: {bp['ctx']})")
    p(f"   islands checked {len(REC)}: row check fails {fails_row}, patch check fails {fails_patch}")
    p(f"   thinnest: {tight[1]} slack {float(tight[2]):+.7f}; slack - 2^-13 - delta_geo(patch) = {float(tight[0]):+.7f}")
    VERDICT = (fails_row == 0 and fails_patch == 0 and not missing)
    p(f"   VERDICT H6-geo: {'HOLDS for every island of every certified context' if VERDICT else 'NOT CLOSED'}")
    p("")
    p("== (3) cross-check: direct row change (exact J from dyadic harness coordinates vs exact J from lattice points)")
    for ctx, c, k, key, part, b_row in SAMPLES:
        tot, m1 = direct_row(c, k, part)
        assert tot <= b_row, (key, tot, b_row)
        p(f"   {key[1]} {key[2]} in '{ctx}': {len(part)} partners; measured sum {float(tot):.2e} (max {float(m1):.2e}) "
          f"<= bound {float(b_row):.2e}  (asserted)")
    p("")
    p("== (4) control: delta_c forced large must break the per-island check")
    th = None
    for e in range(-13, 0):
        dc = Fr(1, 10 ** (-e))
        nb = 0
        for key, R_ in REC.items():
            sl = SL[key]
            m = 2 * Fr(141422, 100000) * dc
            rm = Fr(R_["rmin_patch"]) - Fr(1, 10 ** 12)
            if rm <= m or bound(R_["n"], dc, rm) + EPS13 >= sl:
                nb += 1
        p(f"   delta_c = 1e{e}: islands failing {nb}/{len(REC)}")
        if nb and th is None:
            th = e
    assert th is not None, "control never fails"
    p(f"   first failing delta_c: 1e{th} (measured delta_c {float(DC_ALL[0]):.1e}): the check can fail")
    p("")
    p(f"== per island: kind | type/variant | local | contexts | n | delta_c | r_min row / patch | delta_geo row / patch | slack | verdict")
    for r in rows:
        p(r)
    p("")
    p(f"total {time.time() - t0:.0f} s")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")
    return VERDICT


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
