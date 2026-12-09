"""H5 as a lemma: the offset plateau of the local certificate LC(k, r) (see plateau.md).

Lemma (window signature). For an island k with patch N = N(k, r), boundary B (computed islands
outside N that feed a computed patch island), patch depth D (longest chain of computed patch
islands), W = D + 3 and T = D + 6, define for every field step t with latest evaluation index a_t

    kappa(t) = ( stepkey(t),  a_t if a_t < T else 'T',
                 ( min(max(a_t - P(j), 0), W) for j in B, ordered by position relative to k ),
                 [a_t >= P(k)] )

and Phi_k = { kappa(t) : t in the schedule }. The configuration set, the four near bounds and
the L1 count that LC(k, r) returns are functions of Phi_k, of the patch geometry and of the
sigma labels alone (proof in plateau.md). An offset change moves the labels of one input cone
uniformly; Phi_k is invariant under it once the moving cone's first transition lies at least 3
indices after the fixed cone's last transition and after the start transient. That gives the
explicit thresholds d_+(k), d_-(k) computed here.

What the script does:
  (1) labels    at a reference offset and +3 (resp. -3): per island the moving / fixed split
                (measured: P moves by exactly 3 or 0; asserted, matched by position), D, W, T,
                and d(k) = the formula; d_+ / d_- = max over the tile's islands.
  (2) Phi sweep every offset of a dense range and the layout extremes: Phi_k(delta) == Phi_k(d)
                for every delta beyond d, every island, every sigma pair; sigma labels equal.
  (3) exact LC  at d, d + 3 .. d + 12 and the layout extremes (NAND +285, +300; block -291, -273,
                +273, +291): configuration sets (canonical order), on, off, lower, upper, L1
                equal to the set at d.
  controls      a wrong (too small) d gives a different LC set; a non-uniform label shift
                changes Phi (the check can fail); Phi-equal implies LC-equal on every tested pair.

Run from theory/:  python plateau.py          (writes plateau-2026-12-09.txt)
                   python plateau.py quick    (NAND only, no file)
"""
import sys
sys.setrecursionlimit(20000)
import time

import numpy as np

from certify_exact import ExactCert, SC
from certify_gates import ANG
from certify_local import step_states, TAU0, INF
from certify_local2 import LocalCert2, structural_sigma
from compose_sched import phase_pos
import certify_local3 as C3
import certify_cross as CX

OUT = "plateau-2026-12-09.txt"
LCSTAT = []
TAIL = []          # end - max label - W per (island, offset): >= 3 means every saturated state occurs
LINES = []


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- labels exactly as LocalCert2 sees them

class Labels:
    """P, sigma, start and step states for shift 0 (base) and shift 3 (L3) without the exact couplings"""

    def __init__(self, c):
        self.c = c
        n = len(c.nm)
        self.start = {k: (1 if c.nm[k] in getattr(c, "init_one", set()) else 0) for k in range(n) if not c.is_input(k)}
        self.const = dict(getattr(c, "CONST", {}))
        P0 = phase_pos(c)
        self.sigma, self.incons = structural_sigma(c, P0, self.start, self.const)
        per = len(c.steps) // c.cycles
        assert per * c.cycles == len(c.steps)
        self.SS = {0: step_states(c)}
        ext = type("S", (), dict(steps=c.steps + c.steps[:per]))()
        self.SS[3] = step_states(ext)                 # cc.finish(cycles + 1) in LocalCert2
        self.P = {0: dict(P0), 3: {nm: (v + 3 if not c.is_input(c.idx[nm]) else v) for nm, v in P0.items()}}
        self.pos = np.array(c.pos)

    def patch(self, k, r):
        D = np.linalg.norm(self.pos - self.pos[k], axis=1)
        return [j for j in range(len(self.c.nm)) if D[j] <= r + 1e-9]

    def src_free(self, N):
        c = self.c
        Nset = set(N)
        for j in N:
            if c.is_input(j) or self.sigma.get(c.nm[j]) is None:
                return False
            for x in c.ins[j]:
                i = c.idx[x]
                if c.is_input(i) or (i not in Nset and self.sigma.get(x) is None):
                    return False
        return True


def rel(L, k, j):
    return tuple(float(x) + 0.0 for x in np.round(L.pos[j] - L.pos[k], 6))


def stepkey(lat, kind, b, a):
    return (lat, kind, tuple(b[cl] == "R" and a[cl] == "R" for cl in "ABC"))


def patch_info(L, k, r):
    c = L.c
    N = L.patch(k, r)
    Nset = set(N)
    comp = [j for j in N if not c.is_input(j)]
    bnd = sorted({c.idx[x] for j in comp for x in c.ins[j]
                  if c.idx[x] not in Nset and not c.is_input(c.idx[x])}, key=lambda j: rel(L, k, j))
    dep = {}

    def dp(j):
        if j not in dep:
            dep[j] = 1 + max([dp(c.idx[x]) for x in c.ins[j] if c.idx[x] in Nset and not c.is_input(c.idx[x])],
                             default=0)
        return dep[j]
    D = max(dp(j) for j in comp)
    shift = 3 if L.src_free(N) else 0
    return N, comp, bnd, D, shift


def phi(L, k, r):
    """the window signature Phi_k (a frozenset) and the data of the threshold formula"""
    c = L.c
    N, comp, bnd, D, sh = patch_info(L, k, r)
    W, T = D + 3, D + 6
    P = L.P[sh]
    Pk = P[c.nm[k]]
    Pb = [P[c.nm[j]] for j in bnd]
    out = set()
    for lat, kind, b, a in L.SS[sh]:
        at = max(v for v in a.values() if v != "R")
        out.add((stepkey(lat, kind, b, a), at if at < T else "T",
                 tuple(min(max(at - x, 0), W) for x in Pb), at >= Pk))
    end = max(max(v for v in a.values() if v != "R") for _, _, _, a in L.SS[sh])
    sig = tuple(L.sigma.get(c.nm[j]) for j in bnd) + (L.sigma.get(c.nm[k]),)
    return frozenset(out), dict(bnd=bnd, D=D, W=W, T=T, Pk=Pk, Pb=Pb, end=end, shift=sh, sig=sig,
                                rels=tuple(rel(L, k, j) for j in bnd), tail=end - max(Pb + [Pk]) - W)


def threshold(info, moving_b, moving_k, ref, sign):
    """d(k) from the formula: the smallest offset (multiple of 3, on the side `sign`) at which
    lo(M) - max(hi(F) + 1, T) >= 3, where a boundary label j is in transition for a in
    [P(j) + 1, P(j) + W - 1] and k's flag flips at a = P(k). Labels in M move by 3 per offset step."""
    W, T = info["W"], info["T"]
    lo_m, hi_f = [], []
    for x, mv in zip(info["Pb"], moving_b):
        (lo_m if mv else hi_f).append(x + 1 if mv else x + W - 1)
    (lo_m if moving_k else hi_f).append(info["Pk"])
    if not lo_m:
        return None, "fixed only"
    need = max(max(hi_f) + 1 if hi_f else -10 ** 9, T) + 3
    gap = min(lo_m) - need
    steps = 0 if gap >= 0 else -(-(-gap) // 3)
    kind = "two cones" if hi_f and any(moving_b) or (hi_f and moving_k) else "moving only"
    if any(moving_b) and any(not m for m in moving_b):
        kind = "two cones"
    return ref + sign * 3 * steps, kind


# ---------------------------------------------------------------- the tiles

def nand_build(cat, delta, sg=None):
    assert delta >= -6 and delta % 3 == 0
    ext = {"S": delta // 3} if delta > 0 else ({"W": -delta // 3} if delta < 0 else {})
    c, cm, sp, P = C3.build(cat, "NAND", ext=ext)
    ks = [(k, 3.0) for k, nm in enumerate(c.nm) if nm.startswith("t11_") and not c.is_input(k)]
    return c, ks


def cross_build(cat, tl, delta, sg):
    ext = {"S": delta // 3} if delta > 0 else ({"W": -delta // 3} if delta < 0 else {})
    c, cm, sp, P = CX.build_x(cat, tl, sig=sg, ext=ext)
    assert CX.port_delta(c, P) == delta, (CX.port_delta(c, P), delta)
    pre = f"t{CX.BI}{CX.BJ}_"
    ks = [(k, float(CX.RADIUS[nm[len(pre):]])) for k, nm in enumerate(c.nm) if nm.startswith(pre) and not c.is_input(k)]
    return c, ks


def moving_split(Lr, Ls, k, r, info_r):
    """moving / fixed per boundary label and for k, measured between the reference build and the build
    one offset step further (islands matched by absolute position); asserts the shift is 0 or 3"""
    def pmap(L, sh):
        return {tuple(np.round(L.pos[j], 6)): L.P[sh][L.c.nm[j]] for j in range(len(L.c.nm)) if not L.c.is_input(j)}
    sh = info_r["shift"]
    a, b = pmap(Lr, sh), pmap(Ls, sh)
    key = lambda j: tuple(np.round(Lr.pos[j], 6))
    mv = []
    for j in info_r["bnd"] + [k]:
        dlt = b[key(j)] - a[key(j)]
        assert dlt in (0, 3), (Lr.c.nm[j], dlt)
        mv.append(dlt == 3)
    return mv[:-1], mv[-1]


def name_of(c, k):
    return c.nm[k].split("_", 1)[1]


def side_thresholds(build, ref, sign, sg):
    c, ks = build(ref, sg)
    c2, _ = build(ref + 3 * sign, sg)
    Lr, Ls = Labels(c), Labels(c2)
    out = {}
    for k, r in ks:
        ph, info = phi(Lr, k, r)
        mb, mk = moving_split(Lr, Ls, k, r, info)
        d, kind = threshold(info, mb, mk, ref, sign)
        out[name_of(c, k)] = dict(d=d, kind=kind, D=info["D"], W=info["W"], nb=len(info["bnd"]),
                                  nm=sum(mb), mk=mk, shift=info["shift"])
    return out


def phi_all(build, delta, sg):
    c, ks = build(delta, sg)
    L = Labels(c)
    res = {}
    for k, r in ks:
        ph, info = phi(L, k, r)
        res[name_of(c, k)] = (ph, info["sig"], info["rels"])
        TAIL.append(info["tail"])
    return res, L.incons


def lc_all(build, delta, sg, only=None):
    c, ks = build(delta, sg)
    X = ExactCert(c, ANG, "dyadic")
    L0 = LocalCert2(c, X, 0)
    L3 = LocalCert2(c, X, 3, base=L0)
    Lb = Labels(c)
    res = {}
    for k, r in ks:
        nm = name_of(c, k)
        if only is not None and nm not in only:
            continue
        v = L3.certify_island(k, r)
        near = [j for j in L3.patch(k, r) if j != k]
        perm = sorted(range(len(near)), key=lambda i: rel(Lb, k, near[i]))
        conf = frozenset((t, kind, sk, tuple(codes[i] for i in perm)) for t, kind, sk, codes in v["configs"])
        J = tuple((X.Jl[k][near[i]], X.Jh[k][near[i]]) for i in perm)
        res[nm] = (conf, v["on"], v["off"], v["lower"], v["upper"], v["l1_bad"], J)
    return res, L0.incons, len(c.nm)


# ---------------------------------------------------------------- one tile, one side

def run_side(title, build, ref, sign, sg, phi_deltas, lc_extra, ctrl_delta, out):
    t0 = time.time()
    th = side_thresholds(build, ref, sign, sg)
    ds = {k: v["d"] for k, v in th.items() if v["d"] is not None}
    two = sorted(k for k, v in th.items() if v["kind"] == "two cones")
    dtile = max(ds.values(), key=lambda x: x * sign)
    arg = max(ds, key=lambda x: ds[x] * sign)
    dtwo = max((th[k]["d"] for k in two), key=lambda x: x * sign) if two else None
    p(f"   {title}: {len(th)} islands; two-cone {len(two)}, moving only {sum(v['kind'] == 'moving only' for v in th.values())}, "
      f"fixed only {sum(v['kind'] == 'fixed only' for v in th.values())}; D {min(v['D'] for v in th.values())}.."
      f"{max(v['D'] for v in th.values())}; d = {dtile:+d} (at {arg}, D {th[arg]['D']}, |B| {th[arg]['nb']}, "
      f"{th[arg]['kind']}); max over two-cone islands {dtwo:+d}" if dtwo is not None else "")
    # Phi sweep
    base, inc0 = phi_all(build, dtile, sg)
    assert not inc0
    nphi = 0
    meas = {}
    for dl in phi_deltas:
        cur, inc = phi_all(build, dl, sg)
        assert not inc, (dl, inc)
        meas[dl] = cur
        beyond = (dl - dtile) * sign >= 0
        for nm, (ph, sg_, rl) in cur.items():
            if beyond:
                assert sg_ == base[nm][1] and rl == base[nm][2], (dl, nm, "labels or geometry differ")
                assert ph == base[nm][0], (dl, nm, "Phi differs beyond d")
                nphi += 1
    # where Phi actually stabilises (per tile)
    order = sorted(meas, key=lambda x: x * sign)
    stab = next(dl for dl in order if all(meas[e][nm][0] == meas[dl][nm][0] for e in order if (e - dl) * sign >= 0
                                          for nm in meas[dl]))
    p(f"      Phi sweep: {len(phi_deltas)} offsets {min(phi_deltas):+d} .. {max(phi_deltas):+d}; "
      f"{nphi} (island, offset) pairs beyond d, all Phi equal to Phi(d) and sigma labels equal; "
      f"Phi measured constant from {stab:+d} on")
    # exact LC
    lcd = [dtile + sign * 3 * i for i in range(5)] + list(lc_extra)
    ref_lc, inc, n0 = lc_all(build, dtile, sg)
    nlc, dbound, dJ = 0, 0, 0
    for dl in lcd[1:]:
        cur, inc, n = lc_all(build, dl, sg)
        assert not inc
        for nm in ref_lc:
            a, b = cur[nm], ref_lc[nm]
            assert a[0] == b[0] and a[5] == b[5], (dl, nm, "LC configuration set or L1 differs beyond d")
            for x, y in zip(a[1:5], b[1:5]):
                if (x is None) != (y is None) or (x in (INF, -INF)) != (y in (INF, -INF)):
                    raise AssertionError((dl, nm, "bound existence differs"))
                if x is not None and x not in (INF, -INF):
                    dbound = max(dbound, abs(x - y))
            dJ = max([dJ] + [max(abs(p_[0] - q_[0]), abs(p_[1] - q_[1])) for p_, q_ in zip(a[6], b[6])])
            nlc += 1
    LCSTAT.append((dbound, dJ))
    wmin = min((v[1] - v[2], nm) for nm, v in ref_lc.items() if v[1] is not None and v[2] is not None)
    l1 = sum(v[5] for v in ref_lc.values())
    p(f"      exact LC at {', '.join(f'{x:+d}' for x in lcd)}: {nlc} (island, offset) comparisons, configuration sets, "
      f"and L1 identical to delta = {dtile:+d}; on/off/lower/upper differ by at most "
      f"{dbound / SC:.1e}, the near couplings by at most {dJ / SC:.1e} (binary64 coordinates of the longer feeder, H6) "
      f"(L1 fails {l1}, smallest near window {wmin[0] / SC:+.6f} at {wmin[1]})")
    # control: a wrong, too small d
    cur, inc, n = lc_all(build, ctrl_delta, sg)
    diff = sorted(nm for nm in ref_lc if cur[nm][0] != ref_lc[nm][0])
    phd = sorted(nm for nm in meas.get(ctrl_delta, phi_all(build, ctrl_delta, sg)[0]) if
                 meas.get(ctrl_delta, None) is not None and meas[ctrl_delta][nm][0] != base[nm][0])
    p(f"      CONTROL wrong d = {ctrl_delta:+d}: LC configuration sets differ from the plateau at {len(diff)} islands "
      f"{diff[:5]}; Phi differs at {len(phd)}")
    out.append(dict(title=title, d=dtile, nphi=nphi, nlc=nlc, ctrl=len(diff), stab=stab, two=len(two), arg=arg,
                    t=time.time() - t0))
    return dtile, th, ref_lc


def implication_check(build, sg, deltas):
    """on every pair of tested offsets: Phi equal => LC equal (the lemma's direction), per island"""
    ph = {dl: phi_all(build, dl, sg)[0] for dl in deltas}
    lc = {dl: lc_all(build, dl, sg)[0] for dl in deltas}
    eq_phi = eq_both = bad = 0
    for i, a in enumerate(deltas):
        for b in deltas[i + 1:]:
            for nm in lc[a]:
                if ph[a][nm] == ph[b][nm]:
                    eq_phi += 1
                    if lc[a][nm][0] == lc[b][nm][0] and lc[a][nm][5] == lc[b][nm][5]:
                        eq_both += 1
                    else:
                        bad += 1
    return eq_phi, eq_both, bad


def nonuniform_control(build, delta, sg):
    """move ONE moving boundary label by +3 alone: Phi must change somewhere (the check can fail)"""
    c, ks = build(delta, sg)
    L = Labels(c)
    k, r = next((k, r) for k, r in ks if name_of(c, k) == "g") if any(name_of(c, k) == "g" for k, r in ks) else ks[0]
    ph, info = phi(L, k, r)
    hit = 0
    for j in info["bnd"]:
        L.P[info["shift"]][c.nm[j]] += 3
        ph2, _ = phi(L, k, r)
        L.P[info["shift"]][c.nm[j]] -= 3
        hit += ph2 != ph
    return name_of(c, k), len(info["bnd"]), hit


def main():
    quick = "quick" in sys.argv
    T0 = time.time()
    p("plateau.py -- H5: offset plateau of LC(k, r) as a lemma, thresholds from the formula, exact check")
    p("LC = certify_local2.LocalCert2 at D = 3 (shift 3, base shift 0), exact integer bounds; r = 3 for the NAND,")
    p("r_k of certify_cross.RADIUS for the block. W = D + 3, T = D + 6, D = patch depth.")
    p("")
    cat = C3.build_catalogue()
    tl = CX.block()
    out = []
    p("== (1) NAND tile, delta >= -6 (the S cone moves; the gate is late-driven)")
    nb = lambda dl, sg: nand_build(cat, dl)
    phd = list(range(-6, 61, 3)) + [99, 150, 225, 285, 300, 498]
    dN, thN, _ = run_side("NAND +", nb, 3, +1, None, phd, [285, 300], 3, out)
    p("")
    e, b_, bad = implication_check(nb, None, [-6, -3, 0, 3, 6, 9, 12, 24])
    p(f"   lemma direction on NAND offsets -6 .. +24: {e} (island, pair) with equal Phi, sigma and geometry; LC configuration set and L1 equal on {b_}, violations {bad}")
    g, nbd, hit = nonuniform_control(nb, dN, None)
    p(f"   CONTROL non-uniform shift: at {g} ({nbd} boundary labels) moving one label alone by +3 changes Phi in {hit} of {nbd} cases")
    p("")
    if not quick:
        p("== (2) crossing block, both sides, all four spacer pairs (variants CROSS_S0: sigma(S) 0, CROSS_S1: sigma(S) 1)")
        for sg in CX.SIGMAS:
            xb = lambda dl, s: cross_build(cat, tl, dl, s)
            phd_p = list(range(3, 76, 3)) + [204, 273, 291, 498]
            phd_m = list(range(-3, -76, -3)) + [-219, -273, -291, -498]
            run_side(f"block sigma W {sg[0]} S {sg[1]} +", xb, 3, +1, sg, phd_p, [273, 291], 36, out)
            run_side(f"block sigma W {sg[0]} S {sg[1]} -", xb, -3, -1, sg, phd_m, [-273, -291], -24, out)
        e, b_, bad = implication_check(lambda dl, s: cross_build(cat, tl, dl, s), (0, 0), [-30, -27, -24, 24, 36, 39, 42])
        p(f"   lemma direction on block offsets (sigma 0, 0): {e} (island, pair) with equal Phi, sigma and geometry; LC configuration set and L1 equal on {b_}, violations {bad}")
        p("")
    p(f"== horizon: end - max(P labels of B and k) - W over every (island, offset) of the Phi sweeps: min {min(TAIL)} "
      f"(>= 3 required, so a longer clock adds no window state)")
    assert min(TAIL) >= 3
    p("")
    p("== summary")
    for o in out:
        p(f"   {o['title']:28s} d {o['d']:+5d} (at {o['arg']}); Phi constant from {o['stab']:+d}; Phi pairs {o['nphi']}, "
          f"LC comparisons {o['nlc']}, control differs at {o['ctrl']} islands  [{o['t']:.0f} s]")
    p(f"total {time.time() - T0:.0f} s")
    if not quick:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
