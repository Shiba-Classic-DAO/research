"""farfield_exact.py -- the far-field hypothesis (H_far) with outward-rounded arithmetic.

For every island k of every legal layout of the catalogue tiles of certify_local3 and of the crossing
block (both variants CROSS_S0 / CROSS_S1 of certify_cross2), rules A0 to A5 and KEEP_CLEAR, this script
computes an upper bound Phi_far(k) on

    sum over j outside N(k, r_k) of |J_kj|

that is rigorous: every floating-point operation is rounded outward (IEEE 754 binary64, one ulp per
operation, numpy.nextafter), the cell sums are added in exact rationals (fractions.Fraction), and the
tail beyond 8 rings is a closed-form rational bound with no truncation. It then compares Phi_far(k)
with a rational LOWER bound of the island's tolerance Phi_tol(k) (imported from certify_local3 /
certify_cross / certify_cross2, rounded down) and prints the verdict. Lemma and proof: farfield_exact.md.

Legality (which tile or block quarter may sit in which neighbour cell) is NOT re-derived: the masks are
the ones certify_cross.far_x builds from A0 to A5, KEEP_CLEAR and the block facing rules. The float
values far_x returns are used as a comparator (asserted to agree to 1e-8).

    python farfield_exact.py            # everything, writes farfield-exact-2026-12-09.txt (about 10 min)
    python farfield_exact.py quick      # NAND reader and the block's two tightest islands only, no file

Optional: FE_CACHE=<path> pickles far_x's masks there (scratch use only; never inside the repo).
"""
import math
import os
import pickle
import re
import sys
import time
from fractions import Fraction as Fr

import numpy as np

import certify_local3 as C3
import certify_cross as X
import certify_cross2 as X2

OUT = "farfield-exact-2026-12-09.txt"
LINES = []
M = 8                       # rings computed cell by cell
EPS = 1e-9                  # every island position is known to within EPS per coordinate
AX_EPS = 1e-12              # every axis component is known to within AX_EPS
K_TAIL = 200                # tail: exact rational sum for n = M .. K_TAIL - 1, closed form beyond


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- outward interval arithmetic (numpy)
# IEEE 754 binary64 rounds +, -, *, /, sqrt correctly (round to nearest): the exact result of one
# operation on binary64 inputs lies within one ulp of the returned value. Moving the lower end one ulp
# down and the upper end one ulp up therefore encloses the exact result. numpy's elementwise ufuncs on
# x86-64 use SSE2/AVX scalar or vector instructions (no x87 extended precision, no fused multiply-add
# contraction in elementwise ufuncs), so each ufunc call is one correctly rounded operation.

INF = np.inf


def dn(x):
    return np.nextafter(x, -INF)


def up(x):
    return np.nextafter(x, INF)


def iadd(a, b):
    return dn(a[0] + b[0]), up(a[1] + b[1])


def isub(a, b):
    return dn(a[0] - b[1]), up(a[1] - b[0])


def imul(a, b):
    p1, p2, p3, p4 = a[0] * b[0], a[0] * b[1], a[1] * b[0], a[1] * b[1]
    lo = np.minimum(np.minimum(p1, p2), np.minimum(p3, p4))
    hi = np.maximum(np.maximum(p1, p2), np.maximum(p3, p4))
    return dn(lo), up(hi)


def isq(a):
    lo2, hi2 = a[0] * a[0], a[1] * a[1]
    hi = up(np.maximum(lo2, hi2))
    lo = np.where((a[0] <= 0) & (a[1] >= 0), 0.0, dn(np.minimum(lo2, hi2)))
    return np.maximum(lo, 0.0), hi


def widen(x, e):
    """[x - e, x + e] outward"""
    return dn(x - e), up(x + e)


# ---------------------------------------------------------------- constants (exact or enclosed)

ALPHA_HI = float(np.nextafter(0.03, INF))          # >= 3/100 and >= the binary64 0.03
assert Fr(ALPHA_HI) >= Fr(3, 100) and Fr(ALPHA_HI) >= Fr(0.03)


def axis_boxes():
    """axis of each class as a box that contains the binary64 value AND the true unit vector"""
    true = {"A": (Fr(1), 0.0), "B": (Fr(1, 2), math.sqrt(3) / 2), "C": (Fr(-1, 2), math.sqrt(3) / 2)}
    out = {}
    for c, v in C3.AXV.items():
        # true y component sqrt(3)/2: math.sqrt is correctly rounded, so |fl - true| <= 2^-53; the
        # binary64 axis differs from fl(sqrt(3)/2) by a few ulp at most (checked below); AX_EPS >> both
        assert abs(Fr(float(v[0])) - true[c][0]) < Fr(AX_EPS) / 4, (c, v)
        assert abs(float(v[1]) - true[c][1]) < AX_EPS / 4, (c, v)
        out[c] = (widen(np.float64(v[0]), AX_EPS), widen(np.float64(v[1]), AX_EPS))
    return out


AXB = axis_boxes()


def class_of_vec(v):
    for c, a in C3.AXV.items():
        if np.allclose(a, v):
            return c
    raise ValueError(v)


# ---------------------------------------------------------------- |J| upper bounds

def jabs_up(pk, ck, Q, Qc, rad):
    """upper bounds on |J| between island k (position pk, class ck) and islands at positions Q (n, 2)
    (binary64 values of exact quantities known to within EPS, already enclosed: Q is a pair (lo, hi)
    of (n, 2) arrays) with classes Qc (n,) strings. Returns (Jup, far) where far[i] is False only if
    island i is CERTAINLY within distance rad (so inside the patch N(k, rad))."""
    pkx = widen(np.float64(pk[0]), EPS)
    pky = widen(np.float64(pk[1]), EPS)
    dx = isub(pkx, (Q[0][:, 0], Q[1][:, 0]))
    dy = isub(pky, (Q[0][:, 1], Q[1][:, 1]))
    r2 = iadd(isq(dx), isq(dy))
    uk = AXB[ck]
    vx = (np.array([AXB[c][0][0] for c in Qc]), np.array([AXB[c][0][1] for c in Qc]))
    vy = (np.array([AXB[c][1][0] for c in Qc]), np.array([AXB[c][1][1] for c in Qc]))
    a = iadd(imul(dx, uk[0]), imul(dy, uk[1]))
    b = iadd(imul(dx, vx), imul(dy, vy))
    uu = iadd(imul(uk[0], vx), imul(uk[1], vy))
    ab3 = imul(imul(a, b), (3.0, 3.0))
    num = isub(ab3, imul(uu, r2))
    nabs = np.maximum(np.abs(num[0]), np.abs(num[1]))
    far = r2[1] > rad * rad
    r2lo = np.where(far, np.maximum(r2[0], 0.0), 1.0)
    assert np.all(r2lo > 0), "an island pair at distance 0 outside the patch"
    r5lo = dn(dn(r2lo * r2lo) * dn(np.sqrt(r2lo)))
    J = up(up(ALPHA_HI * nabs) / r5lo)
    return np.where(far, J, 0.0), far, r2


def src_up(pk, P, rad):
    """Lemma 0 bound 2 alpha / max(r, rad)^3 on frozen sources (any class) at positions P (lo, hi)"""
    pkx = widen(np.float64(pk[0]), EPS)
    pky = widen(np.float64(pk[1]), EPS)
    dx = isub(pkx, (P[0][:, 0], P[1][:, 0]))
    dy = isub(pky, (P[0][:, 1], P[1][:, 1]))
    r2 = iadd(isq(dx), isq(dy))
    far = r2[1] > rad * rad
    rlo = np.maximum(dn(np.sqrt(np.maximum(r2[0], 0.0))), rad)
    v = up(up(2.0 * ALPHA_HI) / dn(dn(rlo * rlo) * rlo))
    return np.where(far, v, 0.0)


def osum(cols):
    """outward (upward) sum of nonnegative columns, one correctly rounded add at a time"""
    acc = np.zeros(cols.shape[0])
    for i in range(cols.shape[1]):
        acc = up(acc + cols[:, i])
    return acc


def fsum_exact(vals):
    return sum((Fr(float(v)) for v in vals), Fr(0))


# ---------------------------------------------------------------- geometry of the options

def enclose_pos(P, off):
    """enclosure of P + off (P binary64 (n, 2), off = (a, b) integer cell offset times S)"""
    ox = (dn(np.float64(off[0]) * C3.S), up(np.float64(off[0]) * C3.S))
    oy = (dn(np.float64(off[1]) * C3.S), up(np.float64(off[1]) * C3.S))
    x = iadd((P[:, 0], P[:, 0]), ox)
    y = iadd((P[:, 1], P[:, 1]), oy)
    x = widen(x[0], EPS)[0], widen(x[1], EPS)[1]
    y = widen(y[0], EPS)[0], widen(y[1], EPS)[1]
    return np.stack([x[0], y[0]], 1), np.stack([x[1], y[1]], 1)


def option_data(cat, tl):
    opts = X.options(cat, tl)
    data = {}
    for o, (P, Cv) in opts.items():
        cls = [class_of_vec(v) for v in Cv] if len(P) else []
        data[o] = (np.asarray(P, float).reshape(-1, 2), cls)
    return data


def overhang(data):
    """largest distance by which an option island (cell coordinates) lies outside its cell [0, S]^2"""
    d = 0.0
    for P, _ in data.values():
        if len(P):
            d = max(d, float(-P.min()), float(P.max() - C3.S))
    return max(d, 0.0)


# ---------------------------------------------------------------- the tail beyond M rings

def tail_bound(nmax, block, S_eff):
    """2 alpha_hi * nmax * sum_{m >= M+1} c(m) / ((m - 1) S_eff)^3, c(m) = 8m (tile) or 8m + 4 (block).
    With n = m - 1 >= M: c = 8/n^2 + 8/n^3 (tile), 8/n^2 + 12/n^3 (block), times 1/S_eff^3.
    sum_{n >= K} 1/n^2 < 1/(K - 1/2) and sum_{n >= K} 1/n^3 < 1/(2 (K - 1/2)^2) (telescoping:
    1/n^2 < 1/(n - 1/2) - 1/(n + 1/2), 2/n^3 < 1/(n - 1/2)^2 - 1/(n + 1/2)^2)."""
    c3 = Fr(12) if block else Fr(8)
    s2 = sum((Fr(1, n * n) for n in range(M, K_TAIL)), Fr(0)) + 1 / (Fr(K_TAIL) - Fr(1, 2))
    s3 = sum((Fr(1, n ** 3) for n in range(M, K_TAIL)), Fr(0)) + 1 / (2 * (Fr(K_TAIL) - Fr(1, 2)) ** 2)
    return 2 * Fr(ALPHA_HI) * nmax * (8 * s2 + c3 * s3) / S_eff ** 3


# ---------------------------------------------------------------- the far bound per island

class Far:
    def __init__(self, cat, tl, masks, onames, pitch=None, all_allowed=False):
        self.cat, self.tl, self.masks, self.onames = cat, tl, masks, onames
        self.pitch = pitch          # control only: a cell pitch other than S
        self.all_allowed = all_allowed
        self.data = option_data(cat, tl)
        self.nmax = max(len(P) for P, _ in self.data.values()) + 2
        self.delta = overhang(self.data)
        S = C3.S if pitch is None else pitch
        g = Fr(2 * self.delta) + 2 * Fr(EPS) + Fr(1, 10 ** 6)
        self.S_eff = Fr(float(S)) - g / M        # (m-1) S - g >= (m-1) (S - g/M) for m - 1 >= M
        self.tail = {False: tail_bound(self.nmax, False, self.S_eff), True: tail_bound(self.nmax, True, self.S_eff)}

    def scale(self, P):
        if self.pitch is None:
            return P
        return P * (self.pitch / C3.S)

    def off_pos(self, P, ab):
        if self.pitch is None:
            return enclose_pos(P, ab)
        o = (np.float64(ab[0]) * self.pitch, np.float64(ab[1]) * self.pitch)
        lo = np.stack([dn(P[:, 0] + o[0]), dn(P[:, 1] + o[1])], 1) - 1e-6
        hi = np.stack([up(P[:, 0] + o[0]), up(P[:, 1] + o[1])], 1) + 1e-6
        return lo, hi

    def cells(self, pk, ck, offs_l, mask, rad):
        """per cell: upper bound of the worst allowed option; returns array (len offs_l,) and argmax"""
        best = np.zeros(len(offs_l))
        arg = np.full(len(offs_l), -1)
        # all offsets stacked per option
        for oi, o in enumerate(self.onames):
            P, cls = self.data[o]
            if not len(P):
                continue
            Qlo, Qhi = [], []
            for ab in offs_l:
                lo, hi = self.off_pos(P, ab)
                Qlo.append(lo)
                Qhi.append(hi)
            Qlo, Qhi = np.concatenate(Qlo), np.concatenate(Qhi)
            J, _, _ = jabs_up(pk, ck, (Qlo, Qhi), cls * len(offs_l), rad)
            per = osum(J.reshape(len(offs_l), len(P)))
            ok = mask[:, oi] if not self.all_allowed else np.ones(len(offs_l), bool)
            v = np.where(ok, per, 0.0)
            better = v > best
            best = np.where(better, v, best)
            arg = np.where(better, oi, arg)
        return best, arg

    def own(self, t, nm, rad):
        ck, pk = t.isl[nm][0], t.isl[nm][1]
        others = [q for q in t.order if q != nm]
        if not others:
            return Fr(0), 0
        P = np.array([t.isl[q][1] for q in others], float)
        J, far, r2 = jabs_up(pk, ck, enclose_pos(P, (0, 0)), [t.isl[q][0] for q in others], rad)
        border = int(np.sum((r2[0] <= (rad + 1e-6) ** 2) & (r2[1] >= (rad - 1e-6) ** 2)))
        return fsum_exact(J), border

    def sources(self, pk, cells, rad):
        pts = []
        for ab in cells:
            for e in "WS":
                pts.append(np.asarray(C3.PORT[e], float))
        P = np.array(pts)
        offs = np.repeat(np.array(cells, float), 2, axis=0)
        if self.pitch is None:
            lo, hi = [], []
            for i, ab in enumerate(np.repeat(np.array(cells), 2, axis=0)):
                l_, h_ = enclose_pos(P[i:i + 1], tuple(ab))
                lo.append(l_)
                hi.append(h_)
            Q = (np.concatenate(lo), np.concatenate(hi))
        else:
            v = P + offs * self.pitch
            Q = (v - 1e-6, v + 1e-6)
        return fsum_exact(src_up(pk, Q, rad))

    def tile_island(self, tname, nm):
        t = self.cat[tname]
        ck, pk = t.isl[nm][0], np.asarray(t.isl[nm][1], float)
        offs_l = [(a, b) for a in range(-M, M + 1) for b in range(-M, M + 1) if (a, b) != (0, 0)]
        own, border = self.own(t, nm, X.R)
        best, arg = self.cells(pk, ck, offs_l, self.masks[tname], X.R)
        srcc = [(a, b) for a in range(-M, M + 1) for b in range(-M, M + 1)]
        src = self.sources(pk, srcc, X.R)
        cellsum = fsum_exact(best)
        inner = own + cellsum + src
        return dict(own=own, cells=cellsum, src=src, inner=inner, tail=self.tail[False],
                    total=inner + self.tail[False], border=border, best=best, arg=arg, offs=offs_l)

    def block_island(self, nm, rad, rules):
        tl = self.tl
        ck, pk = tl.isl[nm][0], np.asarray(tl.isl[nm][1], float)
        offs_l = [(a, b) for a in range(-M, M + 2) for b in range(-M, M + 2) if (a, b) not in X.BLOCK_CELLS]
        own, border = self.own(tl, nm, rad)
        best, arg = self.cells(pk, ck, offs_l, self.masks[X.BNAME], rad)
        srcc = [(a, b) for a in range(-M, M + 2) for b in range(-M, M + 2) if (a, b) not in X.BLOCK_CELLS[1:]]
        if rules.a5 is not None:
            srcc = [ab for ab in srcc if not (ab in rules.a5 and not rules.a5[ab])]
        src = self.sources(pk, srcc, rad)
        cellsum = fsum_exact(best)
        inner = own + cellsum + src
        return dict(own=own, cells=cellsum, src=src, inner=inner, tail=self.tail[True],
                    total=inner + self.tail[True], border=border, best=best, arg=arg, offs=offs_l)


# ---------------------------------------------------------------- tolerances (imported, rounded down)

def tol_down_repr(x):
    """x is a printed repr of float(exact): exact lies within one ulp; subtract two"""
    return Fr(float(np.nextafter(np.nextafter(x, -INF), -INF)))


def load_tolerances():
    HC3 = X.parse_c3()
    tol = {}
    for key, h in HC3.items():
        if h["tol"] is not None:
            tol[key] = tol_down_repr(h["tol"])
    # catalogue islands whose r = 3 patch contains block islands (certify_cross section 5): min(old, new)
    rx = re.compile(r"^\s+(.+?)\s{2,}(\S+)\s*: old Phi_tol (\S+), slack of the old hc in the new patches (\S+) -> Phi_tol (\S+)$")
    n = 0
    with open("certify-cross-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            m = rx.match(line.rstrip("\n"))
            if m:
                typ, loc, old, new, res = m.groups()
                n += 1
                key = (typ.strip(), loc)
                assert key in tol, key
                if Fr(new) < Fr(old):          # the new contexts are tighter: 6-decimal value, round down
                    tol[key] = min(tol[key], Fr(new) - Fr(5, 10 ** 7))
    assert n == 21, n
    blk = {"S0": {}, "S1": {}}
    for v in ("S0", "S1"):
        for loc, f in X2._TOL[v].items():
            blk[v][loc] = tol_down_repr(f)
    assert len(blk["S0"]) == len(X.RADIUS) == len(blk["S1"]), (len(blk["S0"]), len(X.RADIUS))
    return tol, blk, HC3


def all_ctx_tol():
    """certify_cross all-contexts tolerances (control): '   smallest Phi_tol: Xu3 0.004430 ...' (6 decimals)"""
    with open("certify-cross-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            if line.strip().startswith("smallest Phi_tol: Xu3"):
                return Fr(line.split()[3])
    raise RuntimeError("all-contexts tolerance line not found")


# ---------------------------------------------------------------- masks from certify_cross.far_x

def masks_for(cat, tl, rules, tag):
    cache = os.environ.get("FE_CACHE")
    fn = f"{cache}.{tag}.pkl" if cache else None
    if fn and os.path.exists(fn):
        with open(fn, "rb") as fh:
            return pickle.load(fh)
    X.p = lambda s="": None
    FB, info = X.far_x(cat, tl, rules, dict(X.RADIUS))
    res = (FB, info)
    if fn:
        with open(fn, "wb") as fh:
            pickle.dump(res, fh)
    return res


def ring_a5_rules():
    """layout3's ring INTERSECTED with A5: (0, -1) only wire S->N (A5), the other ring cells as ring_rules"""
    ring = X2.ring_rules()
    for cell, allowed in X.A5.items():
        ring[cell] = tuple(n for n in ring[cell] if n in allowed)
    return X.Rules(ring)


# ---------------------------------------------------------------- main

def fmt(x):
    return f"{float(x):+.7f}"


def main():
    quick = "quick" in sys.argv
    T0 = time.time()
    p("farfield_exact.py -- (H_far) with outward-rounded arithmetic, every island of the catalogue and the crossing block")
    p(f"mode: {'quick (NAND reader, Xu3, Xv3; no file)' if quick else 'full'}")
    p(f"constants: alpha_hi = {Fr(ALPHA_HI)} (binary64 next above 0.03, >= 3/100); EPS {EPS} per coordinate; "
      f"axis boxes +-{AX_EPS}; M = {M} rings exact; tail closed form (K = {K_TAIL})")
    cat = C3.build_catalogue()
    tl = X.block()
    RK = dict(X.RADIUS)
    tol, blk_tol, HC3 = load_tolerances()
    rules = X.Rules(X.A5)
    t0 = time.time()
    FB, info = masks_for(cat, tl, rules, "a5")
    p(f"masks: certify_cross.far_x(Rules(A5)) rebuilt in {time.time() - t0:.0f} s; options {len(info['onames'])}")
    F = Far(cat, tl, info["allowed"], info["onames"])
    p(f"N_max {F.nmax} (most islands in one option {F.nmax - 2} + 2 port sources); overhang delta {F.delta:.3e}; "
      f"S = {C3.S!r}, S_eff (tail) = {float(F.S_eff):.12f}")
    p(f"tail beyond {M} rings: tile {float(F.tail[False]):.9f} (float far_x {info['tail_tile']:.9f}), "
      f"block {float(F.tail[True]):.9f} (float far_x {info['tail_block']:.9f})")
    p("")

    # ---------------- catalogue islands
    p("== (1) catalogue islands: Phi_far (exact upper bound) vs Phi_tol (rounded down), rules A0 to A5")
    rows = []
    maxdev = 0.0
    nborder = 0
    targets = [(tn, nm) for tn, t in cat.items() for nm in t.order if (tn, nm) in tol]
    if quick:
        targets = [("NAND", "r")]
    t0 = time.time()
    for tn, nm in targets:
        r = F.tile_island(tn, nm)
        fl_inner = (FB[(tn, nm)] - info["tail_tile"]) / (1 + 1e-6)
        dev = float(r["inner"]) - fl_inner
        assert dev > -1e-12, (tn, nm, dev)
        assert dev < 1e-8, (tn, nm, dev)
        maxdev = max(maxdev, dev)
        nborder += r["border"]
        s = tol[(tn, nm)] - r["total"]
        rows.append((s, tn, nm, r, tol[(tn, nm)], FB[(tn, nm)]))
    p(f"   {len(rows)} islands in {time.time() - t0:.0f} s; exact inner sum minus float inner sum: max {maxdev:.2e} "
      f"(asserted in [-1e-12, 1e-8]); own-tile pairs within 1e-6 of r = 3: {nborder}")
    worst = {}
    for row in rows:
        if row[1] not in worst or row[0] < worst[row[1]][0]:
            worst[row[1]] = row
    p("   tile                 | tightest | Phi_far (exact UB)  | Phi_tol (LB)        | slack (exact)  | float slack | verdict")
    cat_ok = all(r[0] > 0 for r in rows)
    for tn in sorted(worst, key=lambda k: worst[k][0]):
        s, _, nm, r, tl_, fb = worst[tn]
        p(f"   {tn:20s} | {nm:8s} | {float(r['total']):.12f} | {float(tl_):.12f} | {fmt(s)} | {float(tl_) - fb:+.7f} | "
          f"{'holds' if s > 0 else 'FAILS'}")
    nfail = sum(r[0] <= 0 for r in rows)
    p(f"   catalogue: {len(rows) - nfail}/{len(rows)} islands hold")
    p("")

    # ---------------- block islands
    p("== (2) block islands (r_k), one far sum, both variants' tolerances")
    blk_rows = []
    bt = list(tl.order) if not quick else ["Xu3", "Xv3"]
    maxdev_b = 0.0
    for nm in bt:
        r = F.block_island(nm, RK[nm], rules)
        fl_inner = (FB[(X.BNAME, nm)] - info["tail_block"]) / (1 + 1e-6)
        dev = float(r["inner"]) - fl_inner
        assert -1e-12 < dev < 1e-8, (nm, dev)
        maxdev_b = max(maxdev_b, dev)
        for v in ("S0", "S1"):
            s = blk_tol[v][nm] - r["total"]
            blk_rows.append((s, v, nm, r, blk_tol[v][nm]))
    blk_rows.sort(key=lambda x: x[0])
    p(f"   {len(bt)} islands x 2 variants; exact minus float inner: max {maxdev_b:.2e}")
    for s, v, nm, r, tl_ in blk_rows[:8]:
        p(f"   {v} {nm:6s} (r {RK[nm]}) | Phi_far {float(r['total']):.12f} (own {float(r['own']):.6f}, cells "
          f"{float(r['cells']):.6f}, sources {float(r['src']):.6f}, tail {float(r['tail']):.6f}) | Phi_tol "
          f"{float(tl_):.12f} | slack {fmt(s)} | {'holds' if s > 0 else 'FAILS'}")
    blk_ok = all(x[0] > 0 for x in blk_rows)
    for v in ("S0", "S1"):
        vv = [x for x in blk_rows if x[1] == v]
        p(f"   variant {v}: {sum(x[0] > 0 for x in vv)}/{len(vv)} hold, thinnest {vv[0][2]} {fmt(vv[0][0])}")
    p("")

    # ---------------- thinnest
    thin = min(rows, key=lambda x: x[0])
    s, tn, nm, r, tl_, fb = thin
    p("== (3) the thinnest island")
    p(f"   {tn} {nm}: Phi_tol >= {tl_}")
    p(f"            Phi_far <= {float(r['total']):.15f} (exact rational; float shown, denominator "
      f"{len(str(r['total'].denominator))} digits)")
    p(f"            exact slack as a rational >= {Fr(math.floor(s * 10 ** 12), 10 ** 12)} (rounded down to 1e-12)")
    p(f"   = own {float(r['own']):.12f} + cells {float(r['cells']):.12f} + sources {float(r['src']):.12f} "
      f"+ tail {float(r['tail']):.12f}")
    p(f"   exact slack >= {fmt(s)}  ({float(s):.3e}); float slack of certify_cross2 {float(tl_) - fb:+.7f}")
    top = sorted(range(len(r['offs'])), key=lambda i: -r['best'][i])[:6]
    p("   largest cells: " + "; ".join(f"{r['offs'][i]} {r['best'][i]:.6f} ({info['onames'][r['arg'][i]]})" for i in top))
    p("")

    if quick:
        p(f"quick mode done in {time.time() - T0:.0f} s")
        return

    # ---------------- optional ring (informative)
    p("== (4) optional: layout3's ring INTERSECTED with A5 (not used by the verdict)")
    t0 = time.time()
    FBr, infor = masks_for(cat, tl, ring_a5_rules(), "ring")
    Fr_ = Far(cat, tl, infor["allowed"], infor["onames"])
    rr = Fr_.tile_island("NAND", "r")
    p(f"   NAND r: Phi_far {float(rr['total']):.12f}, slack {fmt(tol[('NAND', 'r')] - rr['total'])}")
    for nm in ("Xu3", "Xv3"):
        rb = Fr_.block_island(nm, RK[nm], ring_a5_rules())
        p(f"   {nm}: Phi_far {float(rb['total']):.12f}, slack S0 {fmt(blk_tol['S0'][nm] - rb['total'])}, "
          f"S1 {fmt(blk_tol['S1'][nm] - rb['total'])}")
    p(f"   ({time.time() - t0:.0f} s)")
    p("")

    # ---------------- controls (must fail)
    p("== (5) controls (each must FAIL; a passing control means the harness is broken)")
    ctrl = []
    # C1: drop A0/A1/A5 for catalogue targets: every option in every neighbour cell
    F1 = Far(cat, tl, info["allowed"], info["onames"], all_allowed=True)
    fails1 = []
    for tn, nm in [("NAND", "r"), ("NAND", "g"), ("parity S->N", "w17"), ("wire S->N", "w14")]:
        r1 = F1.tile_island(tn, nm)
        fails1.append((tol[(tn, nm)] - r1["total"], tn, nm))
    fails1.sort()
    c1 = fails1[0][0] <= 0
    ctrl.append(c1)
    p(f"   C1 no edge rules (A0, A1, A5 dropped; any option in every cell): " + "; ".join(
        f"{tn} {nm} {fmt(s)}" for s, tn, nm in fails1) + f" -> {'FAILS (as required)' if c1 else 'PASSES: control broken'}")
    # C2: block islands at r = 3 instead of r_k
    r2 = F.block_island("Xu3", 3.0, rules)
    s2 = min(blk_tol["S0"]["Xu3"], blk_tol["S1"]["Xu3"]) - r2["total"]
    c2 = s2 <= 0
    ctrl.append(c2)
    p(f"   C2 block island Xu3 with patch radius 3 instead of r_k = {RK['Xu3']}: Phi_far {float(r2['total']):.6f} -> slack "
      f"{fmt(s2)} -> {'FAILS (as required)' if c2 else 'PASSES: control broken'}")
    # C3: all-contexts tolerance of certify_cross for Xu3 (one threshold set for both variants)
    rx3 = F.block_island("Xu3", RK["Xu3"], rules)
    s3 = all_ctx_tol() - Fr(5, 10 ** 7) - rx3["total"]
    c3 = s3 <= 0
    ctrl.append(c3)
    p(f"   C3 Xu3 with the all-contexts tolerance of certify_cross (no sigma(S) contract): slack {fmt(s3)} -> "
      f"{'FAILS (as required)' if c3 else 'PASSES: control broken'}")
    # C4: tighter packing, pitch 4.5 L instead of 5 L (same masks)
    F4 = Far(cat, tl, info["allowed"], info["onames"], pitch=4.5 * C3.L)
    r4 = F4.tile_island("NAND", "r")
    s4 = tol[("NAND", "r")] - r4["total"]
    c4 = s4 <= 0
    ctrl.append(c4)
    p(f"   C4 tighter packing, cell pitch 4.5 L (masks unchanged): NAND r Phi_far {float(r4['total']):.6f} -> slack "
      f"{fmt(s4)} -> {'FAILS (as required)' if c4 else 'PASSES: control broken'}")
    p("")

    # ---------------- per-island table
    p("== per island (catalogue): type | local | Phi_far exact UB | Phi_tol LB | slack")
    for s, tn, nm, r, tl_, fb in sorted(rows, key=lambda x: (x[1], x[2])):
        p(f"{tn} | {nm} | {float(r['total']):.12f} | {float(tl_):.12f} | {fmt(s)}")
    p("== per island (block): variant | local | r_k | Phi_far exact UB | Phi_tol LB | slack")
    for s, v, nm, r, tl_ in sorted(blk_rows, key=lambda x: (x[1], x[2])):
        p(f"{v} | {nm} | {RK[nm]} | {float(r['total']):.12f} | {float(tl_):.12f} | {fmt(s)}")
    p("")
    ok = cat_ok and blk_ok and all(ctrl)
    p(f"VERDICT: (H_far) {'HOLDS' if cat_ok and blk_ok else 'FAILS'} exactly for every island "
      f"({len(rows)} catalogue, {len(bt)} block x 2 variants); thinnest {thin[1]} {thin[2]} {fmt(thin[0])}; controls "
      f"{sum(ctrl)}/{len(ctrl)} fail as required -> {'CERTIFIED' if ok else 'NOT CERTIFIED'}")
    p(f"total time {time.time() - T0:.0f} s")
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
