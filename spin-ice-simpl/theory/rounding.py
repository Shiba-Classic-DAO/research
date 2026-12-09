"""rounding.py -- hypothesis H6: exact geometry of the instance and couplings rounded to b bits.

What the instance carries (rounding.md, Definition R1):
  * island positions on the lattice  Lambda = (Z/1000 + Z/2 sqrt3)^2  (each coordinate a + b sqrt3, a in Z/1000, b in Z/2);
    the cell pitch is S = 5 + 5 sqrt3, so cell (i, j) adds (5i + 5i sqrt3, 5j + 5j sqrt3) exactly;
  * couplings J~_ij in 2^-b Z with |J~_ij - J_ij| <= 2^-b, computed from the exact positions of the
    unordered pair {i, j} (so J~_ij = J~_ji).

What this script measures (all from theory/, imports change no file):
  (1) every island and port position of the 16 catalogue tiles and of the crossing block snaps to a
      UNIQUE lattice point within 1e-11 (S itself snaps to 5 + 5 sqrt3), with the largest binary64
      deviation from it; at cell (10^6, 10^6) binary64 can no longer hold the points (control).
  (2) three certificate harnesses (NAND reader r, wire W->E island w14, block Xu3 / Xv3 in CROSS_S0):
      the couplings are recomputed EXACTLY from the lattice points translated to cell (10^6, 10^6)
      (Q(sqrt3) arithmetic, enclosures of width <= 2e-30) and compared with the certificate's couplings
      (exact, from the binary64 harness coordinates); the local certificate LC (certify_local2, D = 3)
      is re-run on the target island with the far-away exact couplings; and the binary64 couplings at
      the far cell are measured as a control.
  (3) the same LC with every coupling rounded to the grid 2^-b, for a range of b: the shift of the
      near bounds is asserted <= sum over the patch of |J~ - J|, the harness slack against the exact
      far bound Phi_far is printed, and small b must break it (control).
  (4) the formula eps(b, N) = (N - 1) 2^-b + delta_geo and the choice b = ceil(log2 N) + 13 against
      the margins +0.000278 (NAND reader) and +0.001671 (block Xv3), for N up to the layout bound.

Run from theory/:  python rounding.py      (writes rounding-2026-12-09.txt, a few minutes)
"""
import functools
import math
import sys
import time
from fractions import Fraction as Fr

import numpy as np

import certify_exact as CE
from certify_exact import ExactCert, SC, qadd, qdot, qmul, qscale, q_encl, sqrt_encl, floor_int, ceil_int
from certify_gates import ANG
from certify_local2 import LocalCert2
import certify_local3 as C3
import certify_cross as X
import certify_cross2 as X2

OUT = "rounding-2026-12-09.txt"
LINES = []
FAR = 10 ** 6                       # the far-away cell (FAR, FAR)
SQ3 = 3 ** 0.5
MARGIN_NAND = Fr("0.00027829")      # farfield_exact.md, exact slack of the NAND reader (rounded down)
MARGIN_XV3 = Fr("0.0016711")        # farfield_exact.md, block Xv3 in CROSS_S0


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- (1) the lattice

DEN = 1000                          # a in Z/1000, b in Z/2 (the block was placed with 3-decimal constants)
BMAX = 800                          # |2b| <= BMAX searched


@functools.lru_cache(maxsize=None)
def snap(x, tol=1e-11):
    """the unique a + b sqrt3 with a in Z/DEN, b in Z/2 within tol of the float x (asserted unique)"""
    hits = []
    for b2 in range(-BMAX, BMAX + 1):
        b = Fr(b2, 2)
        a = Fr(round((x - b2 / 2 * SQ3) * DEN), DEN)
        lo, hi = q_encl((a, b))
        if abs(float(lo) - x) < tol and abs(float(hi) - x) < tol:
            hits.append((a, b))
    assert len(hits) == 1, f"coordinate {x!r}: {len(hits)} lattice candidates"
    return hits[0]


def gap():
    """min over 0 < k <= 2*BMAX of the distance of k sqrt3 / 2 to Z/DEN: two representations of one value
    within tol would need this gap < 2 tol"""
    g = min(abs(k * Fr(sqrt_encl(3)[0]) / 2 * DEN - round(k * Fr(sqrt_encl(3)[0]) / 2 * DEN)) / DEN
            for k in range(1, 2 * BMAX + 1))
    return float(g)


def snap_dev(x):
    """(lattice point, |binary64 - exact|) for one coordinate"""
    q = snap(float(x))
    lo, hi = q_encl(q)
    return q, float(max(abs(Fr(float(x)) - lo), abs(Fr(float(x)) - hi)))


def section_lattice(cat, tl):
    p(f"== (1) positions on the lattice (Z/{DEN} + Z/2 sqrt3)^2")
    p(f"   uniqueness gap: min over 0 < |2b| <= {2 * BMAX} of dist(b sqrt3, Z/{DEN}) = {gap():.3e} >> 2 tol = 2e-11")
    sq = snap(C3.S)
    p(f"   S = {C3.S!r} snaps to {sq[0]} + {sq[1]} sqrt3; L = {C3.L!r} snaps to {snap(C3.L)[0]} + {snap(C3.L)[1]} sqrt3")
    assert sq == (Fr(5), Fr(5)), sq
    n = 0
    dmax = 0.0
    amax = 0
    for name, t in list(cat.items()) + [("block", tl)]:
        for nm in t.order:
            for x in t.isl[nm][1]:
                q, d = snap_dev(x)
                n += 1
                dmax = max(dmax, d)
                amax = max(amax, abs(2 * q[0]), abs(2 * q[1]))
    for e, q in C3.PORT.items():
        for x in q:
            qq, d = snap_dev(x)
            n += 1
            dmax = max(dmax, d)
    p(f"   {n} coordinates (16 tiles, the block, the 4 port positions; tol 1e-11): every one has a UNIQUE lattice point "
      f"within 1e-11 (asserted); largest |binary64 - lattice| = {dmax:.2e}; "
      f"largest |2a|, |2b| = {amax}")
    # translation: exact on the lattice, inexact in binary64
    pr = cat["NAND"].isl["r"][1]
    qx, qy = snap(float(pr[0])), snap(float(pr[1]))
    for cell in ((1, 1), (10 ** 3, 10 ** 3), (FAR, FAR)):
        ex = (qadd(qx, (Fr(5 * cell[0]), Fr(5 * cell[0]))), qadd(qy, (Fr(5 * cell[1]), Fr(5 * cell[1]))))
        fl = (np.float64(pr[0]) + np.float64(cell[0]) * np.float64(C3.S),
              np.float64(pr[1]) + np.float64(cell[1]) * np.float64(C3.S))
        dev = max(float(abs(Fr(float(fl[i])) - q_encl(ex[i])[0])) for i in range(2))
        bits = max(abs(2 * v).numerator.bit_length() for c_ in ex for v in c_)
        p(f"   NAND r at cell {cell}: lattice coordinates x = {ex[0][0]} + {ex[0][1]} sqrt3, "
          f"y = {ex[1][0]} + {ex[1][1]} sqrt3 ({bits} bits per integer); binary64 p + cell*S is off by {dev:.2e}")
    p("")
    return dmax


# ---------------------------------------------------------------- (2) exact couplings from lattice points

def exact_pos(c, cell):
    """lattice points of the harness islands, translated by `cell` cells"""
    out = []
    for q in c.pos:
        x, y = snap(float(q[0])), snap(float(q[1]))
        out.append((qadd(x, (Fr(5 * cell[0]), Fr(5 * cell[0]))), qadd(y, (Fr(5 * cell[1]), Fr(5 * cell[1])))))
    return out


def j_encl(alpha, ui, uj, pi, pj):
    """integer enclosure (10^-30 units) of J for exact Q(sqrt3) positions, as certify_exact.ExactCert"""
    rv = (qadd(pi[0], qscale(pj[0], -1)), qadd(pi[1], qscale(pj[1], -1)))
    r2 = qdot(rv, rv)
    r2_lo, r2_hi = q_encl(r2)
    assert r2_lo > 0
    num = qadd(qscale(qmul(qdot(ui, rv), qdot(uj, rv)), 3), qscale(qmul(qdot(ui, uj), r2), -1))
    n_lo, n_hi = q_encl(num)
    d_lo = r2_lo * r2_lo * sqrt_encl(r2_lo)[0]
    d_hi = r2_hi * r2_hi * sqrt_encl(r2_hi)[1]
    cand = [n_lo / d_lo, n_lo / d_hi, n_hi / d_lo, n_hi / d_hi]
    return floor_int(alpha * min(cand) * SC), ceil_int(alpha * max(cand) * SC)


class Shell:
    """the certificate's ExactCert with other couplings Jl / Jh (steps, axes, alpha unchanged)"""

    def __init__(self, base, Jl, Jh):
        self.__dict__.update(base.__dict__)
        self.Jl, self.Jh = Jl, Jh


def exact_far(c, Xd, rows, cell=(FAR, FAR)):
    """J recomputed from the lattice points at cell (FAR, FAR) for every pair touching `rows`
    (the target islands and their patches); the other pairs keep the certificate's values (they enter
    only the far budget of LocalCert2's Jabs, which is not used for the verdict)."""
    P = exact_pos(c, cell)
    Jl = [list(r) for r in Xd.Jl]
    Jh = [list(r) for r in Xd.Jh]
    done = set()
    for i in rows:
        for j in range(Xd.n):
            if i == j or (min(i, j), max(i, j)) in done:
                continue
            done.add((min(i, j), max(i, j)))
            a, b = min(i, j), max(i, j)
            lo, hi = j_encl(Xd.alpha, Xd.ax[c.lat[a]], Xd.ax[c.lat[b]], P[a], P[b])
            Jl[a][b] = Jl[b][a] = lo
            Jh[a][b] = Jh[b][a] = hi
    return Shell(Xd, Jl, Jh), len(done)


def float_far(c, i, j):
    """binary64 coupling with coordinates p + FAR*S in binary64 (control)"""
    o = np.float64(FAR) * np.float64(C3.S)
    pi = np.array(c.pos[i], float) + o
    pj = np.array(c.pos[j], float) + o
    r = pi - pj
    ui, uj = C3.AXV[c.lat[i]], C3.AXV[c.lat[j]]
    r2 = r @ r
    return c.alpha * (3 * (ui @ r) * (uj @ r) - (ui @ uj) * r2) / r2 ** 2.5


def rounded(J, b):
    """every coupling to the grid 2^-b (nearest grid point of the enclosure's midpoint, i < j computed once
    and mirrored: symmetric); returns a Shell with exact grid values (as integer enclosures)"""
    n = len(J.Jl)
    Jl = [[0] * n for _ in range(n)]
    Jh = [[0] * n for _ in range(n)]
    g = Fr(1, 2 ** b)
    for i in range(n):
        for j in range(i + 1, n):
            mid = Fr(J.Jl[i][j] + J.Jh[i][j], 2 * SC)
            v = round(mid / g) * g
            lo, hi = floor_int(v * SC), ceil_int(v * SC)
            Jl[i][j] = Jl[j][i] = lo
            Jh[i][j] = Jh[j][i] = hi
    return Shell(J, Jl, Jh)


def lc(c, J, k, r):
    L0 = LocalCert2(c, J, 0)
    L3 = LocalCert2(c, J, 3, base=L0)
    v = L3.certify_island(k, r)
    return v, L3


def mid(J, i, j):
    return Fr(J.Jl[i][j] + J.Jh[i][j], 2 * SC)


def fr(x, d=7):
    return f"{float(x):+.{d}f}"


def harness(label, c, targets, BS, results):
    """targets: list of (island name, radius, hc int, Phi_far Fraction, margin Fraction)"""
    t0 = time.time()
    Xd = ExactCert(c, ANG, "dyadic")                       # the certificate's couplings
    idx = [c.idx[nm] for nm, *_ in targets]
    L0 = LocalCert2(c, Xd, 0)
    L3 = LocalCert2(c, Xd, 3, base=L0)
    rows = set()
    for k, (nm, r, *_r) in zip(idx, targets):
        rows |= set(L3.patch(k, r))
    Jf, npairs = exact_far(c, Xd, sorted(rows))
    Xi, _ = exact_far(c, Xd, sorted(rows), (0, 0))         # lattice points at the harness cell
    p(f"== (2) {label}: {len(c.nm)} islands; {npairs} pairs recomputed exactly at cell ({FAR}, {FAR})  "
      f"[{time.time() - t0:.0f} s]")
    for k, (nm, r, hc, phi, margin) in zip(idx, targets):
        N = [j for j in L3.patch(k, r) if j != k]
        width = max(Jf.Jh[k][j] - Jf.Jl[k][j] for j in N)
        geo = [abs(mid(Jf, k, j) - mid(Xd, k, j)) for j in N]
        trans = max(abs(mid(Jf, k, j) - mid(Xi, k, j)) for j in N)
        flt = [abs(Fr(float(float_far(c, k, j))) - mid(Jf, k, j)) for j in N]
        nearabs = sum(abs(mid(Jf, k, j)) for j in N)
        v0, _ = lc(c, Xd, k, r)
        v1, _ = lc(c, Jf, k, r)
        dlo, dup = abs(v1["lower"] - v0["lower"]), abs(v1["upper"] - v0["upper"])
        sgeo = sum(geo)
        assert Fr(max(dlo, dup), SC) <= sgeo + Fr(2 * len(N) + 2, SC), (nm, dlo, dup, sgeo)
        tolh = lambda v: Fr(min(hc - v["lower"], v["upper"] - hc, hc), SC)
        p(f"   {nm} (patch r = {r}, {len(N)} near couplings, sum |J| = {float(nearabs):.6f}, "
          f"smallest distance {min(np.linalg.norm(np.array(c.pos[j]) - np.array(c.pos[k])) for j in N):.4f})")
        p(f"      exact enclosure width at the far cell: {width} x 1e-30; far lattice J vs lattice J at the harness "
          f"cell (translation): max {float(trans):.1e}")
        p(f"      far lattice J vs certificate J (binary64 harness coordinates): max {float(max(geo)):.2e}, "
          f"sum over the patch {float(sgeo):.2e}  = delta_geo of this island")
        p(f"      control, binary64 coordinates at the far cell: max |J_float - J| {float(max(flt)):.2e}, "
          f"sum {float(sum(flt)):.2e}")
        p(f"      LC near bounds: certificate lower {fr(Fr(v0['lower'], SC), 12)} upper {fr(Fr(v0['upper'], SC), 12)}; "
          f"far lattice: shift {float(Fr(max(dlo, dup), SC)):.2e} (asserted <= delta_geo); configs and L1 "
          f"{'identical' if (v0['l1_bad'], v0.get('configs')) == (v1['l1_bad'], v1.get('configs')) else 'DIFFER'} "
          f"({len(v0.get('configs') or ())} configurations)")
        p(f"      harness tolerance with hc = {float(Fr(hc, SC)):.9f}: {float(tolh(v1)):.9f}; Phi_far (exact UB) "
          f"{float(phi):.9f}; harness slack {fr(tolh(v1) - phi)}; certified (all contexts) margin {fr(margin)}")
        p(f"      rounded J~ in 2^-b Z (patch shift vs bound sum|J~ - J|; harness slack; margin minus bound):")
        row = []
        for b in BS:
            Jb = rounded(Jf, b)
            vb, _ = lc(c, Jb, k, r)
            dl = max(abs(vb["lower"] - v1["lower"]), abs(vb["upper"] - v1["upper"]))
            bound = sum(abs(mid(Jb, k, j) - mid(Jf, k, j)) for j in N)
            assert Fr(dl, SC) <= bound + Fr(2 * len(N) + 2, SC), (nm, b, dl, bound)
            sl = tolh(vb) - phi
            row.append((b, sl, bound))
            p(f"         b = {b:2d}: shift {float(Fr(dl, SC)):.3e} <= {float(bound):.3e}; harness slack {fr(sl)} "
              f"({'holds' if sl > 0 else 'BREAKS'}); certified margin - patch bound {fr(margin - bound)}")
        results[nm] = dict(sgeo=sgeo, flt=sum(flt), nearabs=nearabs, n=len(N), rows=row, margin=margin, h0=tolh(v1) - phi)
    p("")


def main():
    T0 = time.time()
    p("rounding.py -- H6: exact lattice geometry and couplings rounded to b bits (9 December 2026)")
    p(f"far cell ({FAR}, {FAR}); margins: NAND reader {float(MARGIN_NAND)}, block Xv3 {float(MARGIN_XV3)}")
    p("")
    cat = C3.build_catalogue()
    tl = X.block()
    dmax = section_lattice(cat, tl)
    HC3 = X.parse_c3()
    BS = [3, 4, 5, 6, 8, 10, 13, 16, 20, 24]
    res = {}

    def hc_of(key):
        return round(Fr(repr(HC3[key]["hc"])) * SC)

    c, cm, sp, P = C3.build(cat, "NAND")
    harness("NAND harness (certify_local3.build, offset +0)", c,
            [("t11_r", 3.0, hc_of(("NAND", "r")), Fr("0.012628822415"), MARGIN_NAND)], BS, res)
    c, cm, sp, P = C3.build(cat, "wire W->E")
    harness("wire W->E harness", c,
            [("t11_w14", 3.0, hc_of(("wire W->E", "w14")), Fr("0.013215070444"), Fr("0.0081014"))], BS, res)
    c, cm, sp, P = X.build_x(cat, tl, sig=(0, 0))
    names = {nm.split("_", 1)[1]: nm for nm in c.nm if "_" in nm}
    harness("crossing block harness (certify_cross.build_x, sigma W 0, S 0 = CROSS_S0)", c,
            [(names["Xv3"], X.RADIUS["Xv3"], X2._EXACT["S0"]["Xv3"], Fr("0.005599436872"), MARGIN_XV3),
             (names["Xu3"], X.RADIUS["Xu3"], X2._EXACT["S0"]["Xu3"], Fr("0.005613450703"), Fr("0.0021530"))], BS, res)

    # ---------------------------------------------------------------- (4) eps(b, N) and the choice of b
    p("== (4) eps(b, N) = (N - 1) 2^-b + delta_geo against the margins, b = ceil(log2 N) + 13")
    dgeo = max(v["sgeo"] for v in res.values())
    p(f"   delta_geo (largest patch sum of |J_lattice - J_certificate| measured above): {float(dgeo):.2e}")
    for m in (1, 10, 10 ** 3, 10 ** 6, 10 ** 9):
        N = 50 * (9 * m + 3) * (34 * m + 40)
        b = math.ceil(math.log2(N)) + 13
        eps = Fr(N - 1, 2 ** b) + dgeo
        eps_small = Fr(N - 1, 2 ** (b - 4)) + dgeo
        p(f"   m = {m:>10d}: N <= {N:.3e}, b = {b:3d}: eps <= {float(eps):.3e} < {float(MARGIN_NAND)} "
          f"({'ok' if eps < MARGIN_NAND else 'FAILS'}); control b - 4 = {b - 4}: eps bound {float(eps_small):.3e} "
          f"({'ok' if eps_small < MARGIN_NAND else 'exceeds the margin'})")
        assert eps < MARGIN_NAND and eps_small > MARGIN_NAND
    p("")
    p("== summary")
    for nm, v in res.items():
        brk = [b for b, sl, _ in v["rows"] if sl <= 0]
        p(f"   {nm}: delta_geo {float(v['sgeo']):.2e}; binary64-at-far-cell control {float(v['flt']):.2e}; harness slack "
          f"exact {fr(v['h0'])}; breaks at b in {brk or 'none'}; certified margin {fr(v['margin'])}")
    p(f"   total {time.time() - T0:.0f} s")
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
