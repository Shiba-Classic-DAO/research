"""H5-gap and H5-J of PROOF3.md, closed by computation (see gapclose.md).

TASK 1 (H5-gap). The crossing block was certified at the offsets delta = P(S port) - P(W port) in
-36 .. +48 (certify_cross / certify_cross2) and the plateau lemma (plateau.py) proves invariance from
d_+ = +69 and d_- = -48 on. This script runs LC(k, r_k) (certify_cross.certify_x, exact integer near
bounds) for EVERY block island at every multiple of 3 in [-48, -36] and [+48, +69] (the gap plus the two
end points on each side as anchors), all four sigma pairs. Every island's exact interval [lower, upper]
is checked against the FIXED threshold of its variant (HX_S0 if sigma(S) = 0, HX_S1 if sigma(S) = 1,
read exactly from certify_cross2's export) and the exact far-field upper bound Phi_far of
farfield_exact (printed with 12 decimals; one unit of the 12th decimal is added so it stays an upper bound):

    slack = min(hc - lower - Phi_far, upper - Phi_far - hc, hc)   must be > 0, L1 fails 0.

The plateau thresholds are recomputed from plateau.py's formula on the harness (not copied).

TASK 2 (H5-J). For every junction context of certify_cross2 (open output E, open output N, downstream
turn S->E, parity S->N at N, NAND at N for sigma(S) = 1), all its sigma pairs, both sides, combined with
the offset: the plateau threshold d from plateau.py's formula in THAT context, the Phi sweep (Phi_k equal
to Phi_k(d) at d .. d+-12 and at the layout extremes +-204/273/291, every block island), and exact LC at
d, d+-3 and +-291 for the r = 3 two-cone islands plus every block island whose Phi in the junction differs
from its Phi in the harness at the same offset; configuration sets and L1 equal to those at d, and the
fixed-threshold slack check above at every LC offset.

Controls (must fail): the wrong variant's thresholds in the gap contexts; a moved island (Xv2 by 0.2) at a
gap offset; a too-small d in a junction (LC sets differ); a non-uniform label shift changes Phi.

Run from theory/:  python gapclose.py          (writes gapclose-2026-12-09.txt)
                   python gapclose.py quick    (one offset, one junction, no file)
No other file is written: the sha256 of every file in theory/ is asserted equal before and after.
"""
import sys
sys.setrecursionlimit(20000)
import hashlib
import os
import re
import time
from fractions import Fraction as Fr

OUT = "gapclose-2026-12-09.txt"
LINES = []


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


def snapshot():
    h = {}
    for fn in sorted(os.listdir(".")):
        if os.path.isfile(fn) and fn not in (OUT, "geo.py"):
            with open(fn, "rb") as fh:
                h[fn] = hashlib.sha256(fh.read()).hexdigest()
    return h


H0 = snapshot()

import certify_cross as X          # noqa: E402
import certify_cross2 as X2        # noqa: E402
import certify_local3 as C3        # noqa: E402
import plateau as PL               # noqa: E402
from certify_exact import SC       # noqa: E402
from certify_local import INF      # noqa: E402

BN = X.BNAME
PRE = f"t{X.BI}{X.BJ}_"


def var_of(sg):
    return "S0" if sg[1] == 0 else "S1"


def load_far():
    """exact Phi_far upper bounds per block island (variant independent), as Fractions in units 1e-30"""
    rx = re.compile(r"^(S[01]) \| (\S+) \| (\d+) \| (\d+\.\d{12}) \| (\d+\.\d+) \| ")
    far = {}
    with open("farfield-exact-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            m = rx.match(line)
            if m:
                v = (Fr(m.group(4)) + Fr(1, 10 ** 12)) * SC
                assert far.get(m.group(2), v) == v
                far[m.group(2)] = v
    assert set(far) == set(X.RADIUS), (len(far), len(X.RADIUS))
    return far


FAR = load_far()
HCX = {"S0": dict(X2._EXACT["S0"]), "S1": dict(X2._EXACT["S1"])}
assert set(HCX["S0"]) == set(X.RADIUS) == set(HCX["S1"])


def slack_of(v, var, far=FAR, hcx=HCX):
    """exact slack of the fixed threshold of `var` on one LC result (Fraction in units 1e-30)"""
    hc = hcx[var][v["loc"]]
    F = far[v["loc"]]
    lo, up = v["lower"], v["upper"]
    s = min(hc - lo - F, (up - F - hc) if up != INF else Fr(10 ** 40), Fr(hc))
    return s


def check_res(res, var):
    """every block island: (min slack, argmin, failing islands, L1 fails)"""
    worst, fails, l1 = None, [], 0
    for nm, v in res.items():
        if v["typ"] != BN or v.get("frozen_k"):
            continue
        s = slack_of(v, var)
        l1 += v["l1_bad"]
        if s <= 0 or v["l1_bad"]:
            fails.append((v["loc"], float(s / SC)))
        if worst is None or s < worst[0]:
            worst = (s, v["loc"])
    return worst, fails, l1


# ---------------------------------------------------------------- TASK 1

def task1(cat, tl, RK, quick):
    p("== TASK 1 (H5-gap): every block island, exact LC(k, r_k), fixed variant thresholds, exact Phi_far")
    # plateau thresholds recomputed on the harness (plateau.py formula)
    xb = lambda dl, s: PL.cross_build(cat, tl, dl, s)
    dpl = {}
    for sg in X.SIGMAS:
        for ref, sign in ((3, 1), (-3, -1)):
            th = PL.side_thresholds(xb, ref, sign, sg)
            dpl[(sg, sign)] = max((v["d"] for v in th.values() if v["d"] is not None), key=lambda x: x * sign)
    dplus = max(dpl[(sg, 1)] for sg in X.SIGMAS)
    dminus = min(dpl[(sg, -1)] for sg in X.SIGMAS)
    p(f"   plateau thresholds recomputed (plateau.py formula, harness): d_+ per sigma "
      f"{[dpl[(sg, 1)] for sg in X.SIGMAS]}, d_- per sigma {[dpl[(sg, -1)] for sg in X.SIGMAS]} -> d_+ {dplus:+d}, d_- {dminus:+d}")
    assert dplus == 69 and dminus == -48, (dplus, dminus)
    deltas = list(range(dminus, -36 + 1, 3)) + list(range(48, dplus + 1, 3))
    if quick:
        deltas = [57]
    p(f"   offsets checked: {deltas} (certified before: -36 .. +48; gap: +51 .. +66 and -39 .. -45)")
    rows, allok, ctx_res = [], True, {}
    for sg in X.SIGMAS:
        var = var_of(sg)
        for d_ in deltas:
            ext = {"S": d_ // 3} if d_ > 0 else {"W": -d_ // 3}
            o = X.try_ctx(cat, tl, RK, f"GAP offset | sigma W {sg[0]} S {sg[1]}", sig=sg, ext=ext, file=False)
            assert o is not None
            (res, L0), c, P = o
            assert X.port_delta(c, P) == d_
            blk = {k: v for k, v in res.items() if v["typ"] == BN}
            assert len(blk) == 105, len(blk)
            worst, fails, l1 = check_res(blk, var)
            clean = not L0.incons and not X.CTXS[-1]["outside"] and l1 == 0 and not fails
            allok &= clean
            rows.append((sg, d_, var, worst, fails, clean))
            ctx_res[(sg, d_)] = blk
            p(f"   sigma W {sg[0]} S {sg[1]} ({var}) delta {d_:+d}: 105 islands, (S) {'ok' if not L0.incons else 'FAILS'}, "
              f"L1 fails {l1}, patch outside {X.CTXS[-1]['outside'] or 'none'}, smallest slack "
              f"{float(worst[0] / SC):+.7f} at {worst[1]}, failing {fails or 'none'}")
    # anchor: at the certified end points (-36, +48) every slack is >= the certified slack (they are in the intersection)
    anchors = []
    for sg in X.SIGMAS:
        for d_ in (-36, 48):
            if (sg, d_) in ctx_res:
                for v in ctx_res[(sg, d_)].values():
                    h = HCX[var_of(sg)][v["loc"]]
                    tol = Fr(X2._TOL[var_of(sg)][v["loc"]]) * SC
                    anchors.append(slack_of(v, var_of(sg)) >= tol - FAR[v["loc"]] - SC // 10 ** 6)
    if anchors:
        p(f"   anchor: at -36 and +48 (inside the certified intersection) every slack >= Phi_tol - Phi_far "
          f"(Phi_tol printed rounded): {sum(anchors)}/{len(anchors)}")
        allok &= all(anchors)
    p("")
    p("   per offset, smallest slack over all 105 islands and the variant's contexts (sigma pairs):")
    for d_ in deltas:
        rs = [r for r in rows if r[1] == d_]
        w = min(rs, key=lambda r: r[3][0])
        p(f"   delta {d_:+4d}: smallest slack {float(w[3][0] / SC):+.7f} ({w[3][1]}, sigma W {w[0][0]} S {w[0][1]}); "
          f"per sigma " + ", ".join(f"{r[0][0]}{r[0][1]} {float(r[3][0] / SC):+.7f} {r[3][1]}" for r in rs)
          + f"; {'all hold' if all(r[5] for r in rs) else 'FAILS'}")
    p("")
    # controls
    p("   controls (must fail):")
    ctrl = []
    nw = 0
    for (sg, d_), blk in ctx_res.items():
        wrong = "S1" if var_of(sg) == "S0" else "S0"
        w, f, _ = check_res(blk, wrong)
        nw += bool(f)
    ctrl.append(nw > 0)
    p(f"   C1 wrong variant's thresholds in the gap contexts: fail in {nw}/{len(ctx_res)} contexts "
      f"-> {'FAILS (as required)' if nw else 'passes: control broken'}")
    d_c = 57
    for sg in ((0, 0), (0, 1)):
        tlm = X.block(move=("v2", 0.2), name=BN)
        o = X.try_ctx(cat, tlm, RK, f"CONTROL moved Xv2 | sigma W {sg[0]} S {sg[1]}", sig=sg, ext={"S": d_c // 3}, file=False)
        blk = {k: v for k, v in o[0][0].items() if v["typ"] == BN}
        w, f, _ = check_res(blk, var_of(sg))
        ctrl.append(bool(f))
        p(f"   C2 Xv2 moved by 0.2 at delta {d_c:+d}, sigma {sg}: {len(f)} islands fail {f[:4]} "
          f"-> {'FAILS (as required)' if f else 'passes: control broken'}")
    # C3 Phi_far too large by the slack: the thinnest island must then fail (the check is tight, not vacuous)
    w = min(rows, key=lambda r: r[3][0])
    sg, d_ = w[0], w[1]
    far2 = dict(FAR)
    far2[w[3][1]] = FAR[w[3][1]] + w[3][0] + 1
    f3 = [v["loc"] for v in ctx_res[(sg, d_)].values() if slack_of(v, var_of(sg), far=far2) <= 0]
    ctrl.append(bool(f3))
    p(f"   C3 Phi_far of {w[3][1]} raised by its own slack + 1e-30 at delta {d_:+d}, sigma {sg}: fails at {f3} "
      f"-> {'FAILS (as required)' if f3 else 'passes: control broken'}")
    p("")
    return allok, all(ctrl), rows


# ---------------------------------------------------------------- TASK 2

JUNCTIONS = [("open output E", {"E": None}, X.SIGMAS), ("open output N", {"N": None}, X.SIGMAS),
             ("turn S->E at N", {"N": "turn S->E"}, X.SIGMAS), ("parity S->N at N", {"N": "parity S->N"}, X.SIGMAS),
             ("NAND at N", {"N": "NAND"}, [(0, 1), (1, 1)])]


def jx_build_f(cat, tl, down):
    def build(delta, sg):
        ext = {"S": delta // 3} if delta > 0 else ({"W": -delta // 3} if delta < 0 else {})
        c, cm, sp, P = X.build_x(cat, tl, sig=sg, ext=ext, down=down)
        assert X.port_delta(c, P) == delta
        ks = [(k, float(X.RADIUS[nm[len(PRE):]])) for k, nm in enumerate(c.nm) if nm.startswith(PRE) and not c.is_input(k)]
        return c, ks
    return build


def lc_check(build, delta, sg, only):
    """exact LC for the islands `only`, plus the fixed-threshold slack check (needs certify_x's result dicts)"""
    c, ks = build(delta, sg)
    from certify_exact import ExactCert
    from certify_gates import ANG
    from certify_local2 import LocalCert2
    Xe = ExactCert(c, ANG, "dyadic")
    L0 = LocalCert2(c, Xe, 0)
    L3 = LocalCert2(c, Xe, 3, base=L0)
    Lb = PL.Labels(c)
    out = {}
    for k, r in ks:
        nm = PL.name_of(c, k)
        if nm not in only:
            continue
        v = L3.certify_island(k, r)
        near = [j for j in L3.patch(k, r) if j != k]
        perm = sorted(range(len(near)), key=lambda i: PL.rel(Lb, k, near[i]))
        conf = frozenset((t, kind, sk, tuple(codes[i] for i in perm)) for t, kind, sk, codes in v["configs"])
        v.update(typ=BN, loc=nm)
        out[nm] = (conf, v["l1_bad"], slack_of(v, var_of(sg)), v)
    return out, L0.incons


def task2(cat, tl, RK, quick):
    p("== TASK 2 (H5-J): plateau lemma in the junction contexts (Phi check + exact LC at the plateau threshold)")
    c0, _ = PL.cross_build(cat, tl, 0, (0, 0))
    L00 = PL.Labels(c0)
    from certify_exact import ExactCert
    from certify_gates import ANG
    from certify_local2 import LocalCert2
    Lc = LocalCert2(c0, ExactCert(c0, ANG, "dyadic"), 0)
    TC2 = X.two_cone(c0, Lc, RK)
    R3 = sorted(k for k in TC2 if RK[k] == 3)
    p(f"   r = 3 two-cone islands: {R3}")
    assert R3 == ['au0', 'au1', 'av0', 'av1', 'av2', 'mw2'], R3
    hb = lambda dl, s: PL.cross_build(cat, tl, dl, s)
    jl = JUNCTIONS[2:3] if quick else JUNCTIONS
    ok, ctrl_hits, summary = True, 0, []
    for jn, down, sigs in jl:
        build = jx_build_f(cat, tl, down)
        for sg in (sigs[:1] if quick else sigs):
            for ref, sign in ((3, 1), (-3, -1)):
                t0 = time.time()
                th = PL.side_thresholds(build, ref, sign, sg)
                d = max((v["d"] for v in th.values() if v["d"] is not None), key=lambda x: x * sign)
                ext = [204, 273, 291]
                sweep = [d + sign * 3 * i for i in range(5)] + [sign * x for x in ext]
                base, inc = PL.phi_all(build, d, sg)
                assert not inc
                nphi = 0
                for dl in sweep[1:]:
                    cur, inc = PL.phi_all(build, dl, sg)
                    assert not inc
                    for nm, (ph, sg_, rl) in cur.items():
                        assert ph == base[nm][0] and sg_ == base[nm][1] and rl == base[nm][2], (jn, sg, dl, nm)
                        nphi += 1
                harn, _ = PL.phi_all(hb, d, sg)
                jdiff = sorted(nm for nm in base if base[nm][0] != harn[nm][0] or base[nm][1] != harn[nm][1]
                               or base[nm][2] != harn[nm][2])
                only = set(R3) | set(jdiff)
                lcd = [d, d + 3 * sign, 291 * sign]
                ref_lc, inc = lc_check(build, d, sg, only)
                assert not inc
                nlc, smin = 0, None
                for dl in lcd:
                    cur = ref_lc if dl == d else lc_check(build, dl, sg, only)[0]
                    for nm in only:
                        a, b = cur[nm], ref_lc[nm]
                        assert a[0] == b[0] and a[1] == b[1] == 0, (jn, sg, dl, nm, "LC differs")
                        if smin is None or a[2] < smin[0]:
                            smin = (a[2], nm, dl)
                        nlc += 1
                good = smin[0] > 0
                ok &= good
                # control: a too-small d (harness controls: +36 / -24) must change some LC set
                # the r = 3 two-cone islands are already on their plateau at +36 / -24, so the control
                # also covers the islands whose harness LC set changes there (Xu0, Xuin1 / Xv0, Xvin1)
                cd = 36 if sign > 0 else -24
                cset = only | ({"Xu0", "Xuin1"} if sign > 0 else {"Xv0", "Xvin1"})
                ref_c = lc_check(build, d, sg, cset)[0]
                cur = lc_check(build, cd, sg, cset)[0]
                diff = sorted(nm for nm in cset if cur[nm][0] != ref_c[nm][0])
                ctrl_hits += bool(diff)
                wrong = "S1" if var_of(sg) == "S0" else "S0"
                wf = sorted(nm for nm in only if slack_of(ref_lc[nm][3], wrong) <= 0)
                summary.append((jn, sg, sign, d, smin, diff, wf))
                p(f"   {jn} | sigma W {sg[0]} S {sg[1]} | side {'+' if sign > 0 else '-'}: d {d:+d}; Phi equal to Phi(d) on "
                  f"{nphi} (island, offset) pairs ({sweep[1]:+d} .. {sweep[-1]:+d}); Phi differs from the harness at "
                  f"{len(jdiff)} islands {jdiff[:8]}; exact LC on {len(only)} islands at {lcd}: {nlc} sets equal, L1 0; "
                  f"smallest fixed-threshold slack {float(smin[0] / SC):+.7f} ({smin[1]} at {smin[2]:+d}) "
                  f"{'holds' if good else 'FAILS'}; CONTROL d {cd:+d}: LC differs at {len(diff)} {diff[:4]}; "
                  f"wrong-variant thresholds fail at {len(wf)} {wf[:4]}  [{time.time() - t0:.0f} s]")
    # control: a non-uniform label shift changes Phi in a junction context
    g, nbd, hit = PL.nonuniform_control(jx_build_f(cat, tl, {"N": "turn S->E"}), 69, (0, 0))
    p(f"   CONTROL non-uniform shift (turn S->E at N, delta +69): at {g}, moving one of {nbd} boundary labels alone "
      f"by +3 changes Phi in {hit} cases")
    ctrl_ok = ctrl_hits > 0 and hit > 0
    p(f"   too-small-d controls with a differing LC set: {ctrl_hits}/{len(summary)} junction sides")
    p("")
    return ok, ctrl_ok, summary


def main():
    quick = "quick" in sys.argv
    T0 = time.time()
    X.p = p
    C3.p = p
    p("gapclose.py -- H5-gap and H5-J of PROOF3.md by computation")
    p(f"mode: {'quick (one offset, one junction, no file)' if quick else 'full'}")
    p("")
    cat = C3.build_catalogue()
    tl = X.block()
    RK = dict(X.RADIUS)
    ok1, c1, rows = task1(cat, tl, RK, quick)
    ok2, c2, summ = task2(cat, tl, RK, quick)
    p("== NAND (catalogue): certified -6 .. +24 (certify_local3 section 4), plateau d_+ = +18 (plateau.py); +18 <= +24, "
      "and delta >= -6 is a layout invariant (Lemma L6), so the NAND has no gap")
    p("")
    p("== verdict")
    p(f"   H5-gap: every gap offset, every sigma pair, every island holds: {ok1}; controls fail: {c1}")
    p(f"   H5-J: every junction side, Phi constant from d and LC equal with positive slack: {ok2}; controls fail: {c2}")
    p(f"VERDICT H5-gap: {'CLOSED (COMPUTED)' if ok1 and c1 else 'NOT CLOSED'}")
    p(f"VERDICT H5-J: {'COMPUTED' if ok2 and c2 else 'NOT CLOSED'}")
    h1 = snapshot()
    assert h1 == H0, sorted(k for k in set(h1) | set(H0) if h1.get(k) != H0.get(k))
    p(f"   no file of theory/ changed (sha256 of {len(H0)} files before = after)")
    p(f"[total {time.time() - T0:.0f} s]")
    if not quick:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
