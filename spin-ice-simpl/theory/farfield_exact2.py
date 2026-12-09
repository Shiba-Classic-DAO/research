"""farfield_exact2.py -- the per-island far-field slacks from exact tolerances (referee item M4).

farfield_exact.py imports the tolerances Phi_tol by parsing printed values: a printed float repr minus
2 ulp (rigorous only if the printed float is float(exact rational)), or a 6-decimal value minus 5e-7.
This script recomputes every tolerance as an exact rational and the slack

    slack(k) = Phi_tol(k) - Phi_far(k)          (Phi_far: farfield_exact.Far, an exact rational upper bound)

with no printed value in the chain:

  catalogue  certify_local3.main() is re-run (its output file redirected to a temporary file outside
             theory/, deleted afterwards); Phi_tol = min(hc - lo, up - hc, hc) in integers (units 1e-30)
             from certify_local3.RESULT["HC"].
  in-block   the 21 catalogue islands whose r = 3 patch contains block islands: certify_cross2's context
             runs (run_contexts + run_extra, every context recomputed, no cache) give the certified
             intervals in integers; Phi_tol = min over those contexts of min(hc - lo, up - hc, hc) with the
             EXACT catalogue hc, combined with the catalogue value by min. Two versions: the contexts of
             certify_cross (what farfield_exact used) and all contexts including certify_cross2's extras.
  block      the same context runs; certify_cross2.fixed_of per variant sigma(S) gives hc and Phi_tol in
             integers.

Checks against the old table (farfield-exact-2026-12-09.txt, per-island rows):
  * every exact hc reproduces the printed hc (catalogue: certify-local3 file; block: the hc_exact integers
    of certify-cross2's file, equal as integers);
  * float-repr path: |exact Phi_tol - printed float| <= 1/2 ulp (the printed value IS float(exact)), hence
    the old lower bound (printed - 2 ulp) is below the exact value by at most 2.5 ulp;
  * 6-decimal path: old lower bound <= exact <= old lower bound + 1e-6;
  * Phi_far equals the printed one within 1e-12; the exact slack has the sign of the old slack, and the
    smallest slack is NAND r, about +0.000278.

Controls (must fail): C1 the old float path rounded UP (printed + 2 ulp) is not a lower bound of the exact
tolerance; C2 NAND r with the cell pitch 4.5 L has a negative slack.

Every pre-existing file in theory/ (except PROOF4.md) is hashed before and after; the output file is
written only on success.

Run from theory/:  python farfield_exact2.py     writes farfield-exact2-2026-12-09.txt (about an hour:
                   certify_local3 about 7 min, the block contexts about 40 min, the far sums about 10 min)
"""
import sys

sys.dont_write_bytecode = True

import hashlib
import math
import os
import re
import tempfile
import time
from fractions import Fraction as Fr

import numpy as np

import certify_local3 as C3
import certify_cross as X
import certify_cross2 as C2
import farfield_exact as FE
from certify_exact import SC
from certify_local import INF

OUTFILE = "farfield-exact2-2026-12-09.txt"
SKIP_HASH = {"PROOF4.md", "coverage2.py", "coverage2.md", "coverage2-2026-12-09.txt", "polarity.py", "polarity.md", "polarity-2026-12-09.txt", "farfield_exact2.py", "farfield_exact2.md", "farfield-exact2-2026-12-09.txt"}
LINES = []


def out(s=""):
    print(s, flush=True)
    LINES.append(s)


def quiet(s=""):
    print("      | " + s if s else "", flush=True)


def hashes():
    res = {}
    for fn in sorted(os.listdir(".")):
        if fn in SKIP_HASH or not os.path.isfile(fn):
            continue
        with open(fn, "rb") as fh:
            res[fn] = hashlib.sha256(fh.read()).hexdigest()
    return res


def ulp(x):
    return Fr(float(np.nextafter(abs(x), np.inf)) - abs(x))


def down(q, digits=12):
    """a decimal string <= q (rounded down to `digits` decimals)"""
    n = math.floor(q * 10 ** digits)
    s = "-" if n < 0 else "+"
    n = abs(n)
    return f"{s}{n // 10 ** digits}.{n % 10 ** digits:0{digits}d}"


def old_table():
    cat, blk = {}, {}
    mode = None
    with open("farfield-exact-2026-12-09.txt", encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if line.startswith("== per island (catalogue)"):
                mode = "c"
                continue
            if line.startswith("== per island (block)"):
                mode = "b"
                continue
            parts = [x.strip() for x in line.split("|")]
            if mode == "c" and len(parts) == 5:
                cat[(parts[0], parts[1])] = (Fr(parts[2]), Fr(parts[3]), Fr(parts[4]))
            elif mode == "b" and len(parts) == 6:
                blk[(parts[0], parts[1])] = (Fr(parts[3]), Fr(parts[4]), Fr(parts[5]))
    assert len(cat) > 300 and len(blk) == 210, (len(cat), len(blk))
    return cat, blk


def main():
    T0 = time.time()
    H0 = hashes()
    assert len(H0) > 100, len(H0)
    out(f"farfield_exact2.py: per-island far-field slacks from exact tolerances; {time.strftime('%Y-%m-%d %H:%M')}")
    out(f"   pre-existing files hashed (sha256): {len(H0)}")
    out("")
    OLD_C, OLD_B = old_table()

    # ---------------- (1) catalogue: certify_local3 re-run
    out("== (1) catalogue tolerances: certify_local3.main() re-run, exact integers (units 1e-30)")
    t0 = time.time()
    fd, tmp = tempfile.mkstemp(suffix=".txt", prefix="c3-rerun-")
    os.close(fd)
    C3.OUT = tmp
    C3.p = quiet
    argv = sys.argv
    sys.argv = [argv[0]]
    try:
        C3.main()
    finally:
        sys.argv = argv
        os.remove(tmp)
    HC = C3.RESULT["HC"]
    HC3 = X.parse_c3()
    cat = C3.build_catalogue()
    keys = [(tn, nm) for tn, t in cat.items() for nm in t.order if (tn, nm) in HC3 and HC3[(tn, nm)]["tol"] is not None]
    bad_hc = [k for k in keys if float(Fr(HC[k]["hc"], SC)) != HC3[k]["hc"]]
    bad_tol = [k for k in keys if float(Fr(HC[k]["tol"], SC)) != HC3[k]["tol"]]
    assert set(keys) <= set(k for k, h in HC.items() if h["tol"] is not None)
    out(f"   {len(keys)} islands with a tolerance; printed hc reproduced: {len(keys) - len(bad_hc)}/{len(keys)}; printed "
        f"Phi_tol == float(exact Phi_tol): {len(keys) - len(bad_tol)}/{len(keys)}  ({time.time() - t0:.0f} s)")
    assert not bad_hc and not bad_tol, (bad_hc[:3], bad_tol[:3])
    out("")

    # ---------------- (2) block contexts: certify_cross2's context runs
    out("== (2) block contexts: certify_cross2.run_contexts + run_extra (every context recomputed, no cache)")
    t0 = time.time()
    tl = X.block()
    RK = dict(X.RADIUS)
    X.p = quiet
    C2.p = quiet
    plateau = C2.run_contexts(cat, tl, RK, False)
    C2.run_extra(cat, tl, RK)
    out(f"   contexts {len(X.CTXS)}; block islands filed {len(X.XFILE)}; catalogue entries in block patches "
        f"{len(X.CATNEW)}; offsets plateau {plateau}  ({time.time() - t0:.0f} s)")
    assert all(plateau.values()) and len(X.XFILE) == 105
    HXs = {}
    for v, s in C2.VAR.items():
        HXs[v] = C2.fixed_of(lambda c, s=s: C2.sig_of(c)[1] == s)
    bad = []
    for v in ("S0", "S1"):
        for loc, h in HXs[v].items():
            if h["hc"] != C2._EXACT[v][loc] or float(Fr(h["tol"], SC)) != C2._TOL[v][loc]:
                bad.append((v, loc))
    out(f"   block thresholds per variant: hc equal to certify-cross2's hc_exact integers and printed Phi_tol == "
        f"float(exact): {210 - len(bad)}/210")
    assert not bad, bad[:3]
    # catalogue islands in block patches, exact hc
    new_old, new_all = {}, {}
    for w in X.CATNEW:
        assert not w["l1_bad"]
        key = (w["typ"], w["loc"])
        hc = HC[key]["hc"]
        s = min(hc - w["lower"], (w["upper"] - hc) if w["upper"] != INF else hc, hc)
        new_all[key] = min(new_all.get(key, s), s)
        if not C2.is_extra(w["ctx"]):
            new_old[key] = min(new_old.get(key, s), s)
    assert len(new_old) == 21, len(new_old)
    out(f"   catalogue islands in block patches: {len(new_old)} (certify_cross contexts), {len(new_all)} (with the "
        f"extras); extras tighten {sum(new_all[k] < new_old[k] for k in new_old)} of them")
    out("")

    # ---------------- (3) exact tolerances and the comparison with the old lower bounds
    out("== (3) exact Phi_tol against farfield_exact's lower bounds")
    old_tol, blk_old, _ = FE.load_tolerances()
    tol_x, tol_all, path = {}, {}, {}
    for k in keys:
        t = HC[k]["tol"]
        tol_x[k] = Fr(min(t, new_old[k]) if k in new_old else t, SC)
        tol_all[k] = Fr(min(t, new_all[k]) if k in new_all else t, SC)
        path[k] = "float" if old_tol[k] == FE.tol_down_repr(HC3[k]["tol"]) else "6dec"
    viol = []
    worst = {"float": Fr(0), "6dec": Fr(0)}
    for k in keys:
        d = tol_x[k] - old_tol[k]
        worst[path[k]] = max(worst[path[k]], d / (ulp(HC3[k]["tol"]) if path[k] == "float" else 1))
        if path[k] == "float":
            if not (abs(Fr(HC[k]["tol"], SC) - Fr(HC3[k]["tol"])) <= ulp(HC3[k]["tol"]) / 2 and 0 <= d <= 5 * ulp(HC3[k]["tol"]) / 2):
                viol.append(k)
        elif not (0 <= d <= Fr(1, 10 ** 6)):
            viol.append(k)
    bviol = []
    bworst = Fr(0)
    for v in ("S0", "S1"):
        for loc in RK:
            e = Fr(HXs[v][loc]["tol"], SC)
            pr = C2._TOL[v][loc]
            d = e - blk_old[v][loc]
            bworst = max(bworst, d / ulp(pr))
            if not (abs(e - Fr(pr)) <= ulp(pr) / 2 and 0 <= d <= 5 * ulp(pr) / 2):
                bviol.append((v, loc))
    nf = sum(path[k] == "float" for k in keys)
    out(f"   catalogue: {nf} islands on the float path, largest (exact - old LB) = {float(worst['float']):.2f} ulp; "
        f"{len(keys) - nf} on the 6-decimal path, largest (exact - old LB) = {float(worst['6dec']):.2e}; "
        f"outside the bounds: {len(viol)} {viol[:3]}")
    out(f"   block: 210 (variant, island); largest (exact - old LB) = {float(bworst):.2f} ulp; outside: {len(bviol)}")
    # C1: the float path rounded UP is not a lower bound
    up_bad = sum(1 for k in keys if path[k] == "float" and
                 Fr(float(np.nextafter(np.nextafter(HC3[k]["tol"], np.inf), np.inf))) > tol_x[k])
    c1 = up_bad > 0
    out(f"   control C1: printed + 2 ulp as 'lower bound': above the exact value at {up_bad}/{nf} islands -> "
        f"{'FAILS (as required)' if c1 else 'PASSES: control broken'}")
    out("")

    # ---------------- (4) Phi_far exact and the slacks
    out("== (4) Phi_far (farfield_exact.Far, exact rational upper bound) and the exact slacks")
    t0 = time.time()
    rules = X.Rules(X.A5)
    FB, info = FE.masks_for(cat, tl, rules, "a5")
    F = FE.Far(cat, tl, info["allowed"], info["onames"])
    rows, brows = [], []
    for k in keys:
        r = F.tile_island(*k)
        rows.append((k, r["total"], tol_x[k], tol_all[k]))
    for nm in tl.order:
        r = F.block_island(nm, RK[nm], rules)
        for v in ("S0", "S1"):
            brows.append(((v, nm), r["total"], Fr(HXs[v][nm]["tol"], SC)))
    out(f"   {len(rows)} catalogue islands, {len(brows)} (variant, block island)  ({time.time() - t0:.0f} s)")
    cmp_bad = []
    for k, far, t, ta in rows:
        of, ot, os_ = OLD_C[k]
        s = t - far
        if abs(Fr(float(far)) - of) > Fr(11, 10 ** 13) or (s > 0) != (os_ > 0) or abs(s - os_) > Fr(2, 10 ** 6):
            cmp_bad.append(k)
    for k, far, t in brows:
        of, ot, os_ = OLD_B[k]
        s = t - far
        if abs(Fr(float(far)) - of) > Fr(11, 10 ** 13) or (s > 0) != (os_ > 0) or abs(s - os_) > Fr(1, 10 ** 7):
            cmp_bad.append(k)
    out(f"   rows differing from the old table (Phi_far by more than 1.1e-12, sign, or slack beyond the rounding): "
        f"{len(cmp_bad)} {cmp_bad[:3]}")
    allc = [(t - far, k) for k, far, t, ta in rows]
    alla = [(ta - far, k) for k, far, t, ta in rows]
    allb = [(t - far, k) for k, far, t in brows]
    thin = min(allc)
    thin_a = min(alla)
    thin_b = min(allb)
    nand_ok = thin[1] == ("NAND", "r") and abs(float(thin[0]) - 0.000278) < 5e-7
    out(f"   smallest catalogue slack: {thin[1][0]} {thin[1][1]} {down(thin[0], 15)} (exact rational, rounded down; "
        f"denominator {len(str(thin[0].denominator))} digits)")
    out(f"   smallest catalogue slack with the extras' contexts: {thin_a[1][0]} {thin_a[1][1]} {down(thin_a[0], 15)}")
    out(f"   smallest block slack: {thin_b[1][0]} {thin_b[1][1]} {down(thin_b[0], 15)}")
    neg = [k for s, k in allc + alla + allb if s <= 0]
    out(f"   islands with slack <= 0: {len(neg)}")
    # C2: tighter packing
    F4 = FE.Far(cat, tl, info["allowed"], info["onames"], pitch=4.5 * C3.L)
    s4 = tol_x[("NAND", "r")] - F4.tile_island("NAND", "r")["total"]
    c2 = s4 <= 0
    out(f"   control C2: NAND r with cell pitch 4.5 L: slack {down(s4, 7)} -> {'FAILS (as required)' if c2 else 'PASSES: control broken'}")
    out("")

    out("== per island (catalogue): type | local | Phi_far exact UB (rounded up, 1e-15) | Phi_tol exact (rounded down) | "
        "slack exact (rounded down, 1e-15) | slack with extras' contexts")
    for k, far, t, ta in sorted(rows):
        out(f"{k[0]} | {k[1]} | {-Fr(math.floor(-far * 10 ** 15), 10 ** 15)} | {down(t, 15)} | {down(t - far, 15)} | "
            f"{down(ta - far, 15)}")
    out("== per island (block): variant | local | r_k | Phi_far exact UB (rounded up) | Phi_tol exact (rounded down) | "
        "slack exact (rounded down)")
    for k, far, t in sorted(brows):
        out(f"{k[0]} | {k[1]} | {RK[k[1]]} | {-Fr(math.floor(-far * 10 ** 15), 10 ** 15)} | {down(t, 15)} | "
            f"{down(t - far, 15)}")
    out("")
    H1 = hashes()
    changed = [fn for fn in H0 if H1.get(fn) != H0[fn]]
    out(f"== pre-existing files changed: {len(changed)} {changed[:5]}")
    ok = (not viol and not bviol and not cmp_bad and not neg and nand_ok and c1 and c2 and not changed
          and len(rows) == len(OLD_C) and len(brows) == 210)
    out(f"VERDICT: {len(rows)} catalogue + {len(brows)} block slacks from exact tolerances; all positive: {not neg}; "
        f"old lower bounds below the exact values within 2.5 ulp (float path) / 1e-6 (6-decimal path): "
        f"{not viol and not bviol}; table agrees: {not cmp_bad}; thinnest NAND r {down(thin[0], 9)}; controls "
        f"{int(c1) + int(c2)}/2 fail as required -> {'CONFIRMED' if ok else 'NOT CONFIRMED'}")
    out(f"total time {time.time() - T0:.0f} s")
    if ok:
        with open(OUTFILE, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n".join(LINES) + "\n")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
