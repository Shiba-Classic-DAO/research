"""The crossing block of certify_cross.py as two certified tiles under a spacer contract on its S input.

certify_cross.py found the block NOT CERTIFIED: island Xu3 has Phi_tol 0.004430 when its threshold is the
intersection over all 130 contexts (all four input spacer pairs), against Phi_far 0.005613. Split by the
spacer of the S input, the intersection is much wider. This script makes that split a contract:

  CROSS_S0   the block with sigma(S) = 0 at its S input port, sigma(W) free
  CROSS_S1   the block with sigma(S) = 1 at its S input port, sigma(W) free

Same islands, same geometry, same port contract otherwise (certify_cross.CONTRACT_CROSS). For each variant:

  (1) contexts    every context of certify_cross whose S spacer is the variant's (harness, the whole offset
                  sweep, junctions, open outputs), plus the downstream turn S->E and parity S->N at N with
                  sigma(W) = 1, which certify_cross only ran with sigma(W) = 0. Thresholds = midpoint of the
                  intersection over the variant's contexts only (certify_cross.fixed_x on the filtered file).
  (2) far field   certify_cross.far_x with rules A0 to A5 and KEEP_CLEAR: both variants have the SAME islands,
                  so the worst case per cell over both variants and the catalogue is the one far sum; only the
                  tolerances differ. Every catalogue tile and every block island, per variant.
  (3) controls    moved islands fail against each variant's thresholds; the all-contexts thresholds still fail
                  exactly as in certify_cross; each variant's thresholds fail in the other variant's contexts
                  (the contract is load-bearing).
  (4) NAND reader the thinnest catalogue slack, split per neighbour cell, with and without the block, and
                  under the optional empty-ring rule of layout3.py (ring on).

Exports (importable without running anything; filled from certify-cross2-2026-12-09.txt, read only):

  RADIUS               {local island name: r_k}, the per-island patch radius (same object as certify_cross.RADIUS)
  HX_S0, HX_S1         {local island name: hc}, the fixed threshold of every block island in field units, as a
                       Python float (the same format certify_local3 writes for its fixed hc: float(Fraction(hc,
                       10**30))). Empty dicts if the output file does not exist yet.
  CONTRACT_CROSS_S0,   {"cross_s0": dict(...)} / {"cross_s1": dict(...)}: the fields of
  CONTRACT_CROSS_S1    certify_cross.CONTRACT_CROSS["cross"] plus
                         sigma_S      0 or 1, the contract on the S input spacer (sigma at the S port)
                         sigma_W      "free"
                         sigma_N      sigma(N) = sigma_S XOR 1 (fixed by the contract)
                         hc           the same dict as HX_S0 / HX_S1 (float, field units)
                         hc_exact     {local: int}, hc in units of 1e-30 (exact; hc = hc_exact / 10**30)
                         tol          {local: float}, Phi_tol of the island under this contract
                         radius       RADIUS
                         n_contexts   number of contexts the thresholds are intersected over
                         downstream_N which tiles were certified at the N output for this variant
                         certified    True / False from the verdict line of the output file (None if absent)
                       KEEP_CLEAR, A5 and the facing rules are certify_cross's (KEEP_CLEAR_CROSS, A5, RULES_CROSS).

Run from theory/:
  python certify_cross2.py           every context recomputed (about 45 min), writes certify-cross2-2026-12-09.txt
  python certify_cross2.py quick     offsets -3 and +3 only, no file (harness for the code path)
  CX_CACHE=<pickle> python certify_cross2.py
                                     reuses the context results of a certify_cross.py run (the pickle that
                                     certify_cross.py writes itself when CX_CACHE is set); re-runs the four
                                     harness contexts and asserts they equal the cached ones, and asserts that
                                     the cached thresholds reproduce every hc of certify-cross-2026-12-09.txt.
                                     Never point it at a file from elsewhere: unpickling runs code.
Nothing here writes into certify-cross-2026-12-09.txt, tiles-cross2-2026-12-09.txt or
certify-local3-2026-12-09.txt (their sha256 is checked before and after the run).
"""
import hashlib
import math
import os
import pickle
import re
import sys
import time
from fractions import Fraction as Fr

import numpy as np

import certify_cross as X
import certify_local3 as C3
from certify_exact import SC
from certify_local import INF

OUT = "certify-cross2-2026-12-09.txt"
PROTECT = ("certify-cross-2026-12-09.txt", "tiles-cross2-2026-12-09.txt", "certify-local3-2026-12-09.txt")
BNAME = X.BNAME
RADIUS = X.RADIUS
VAR = {"S0": 0, "S1": 1}
KEY = {"S0": "cross_s0", "S1": "cross_s1"}
SIG_RX = re.compile(r"\| sigma W (\d) S (\d) \|")
LINES = []


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


def sig_of(ctx):
    m = SIG_RX.search(ctx)
    assert m, ctx
    return int(m.group(1)), int(m.group(2))


def sha(fn):
    if not os.path.exists(fn):
        return None
    with open(fn, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ---------------------------------------------------------------- exports (parsed from the output file)

HX_S0, HX_S1 = {}, {}
_EXACT = {"S0": {}, "S1": {}}
_TOL = {"S0": {}, "S1": {}}
_NCTX = {"S0": None, "S1": None}
_CERT = {"S0": None, "S1": None}
DOWNSTREAM_N = {
    "S0": "open output, straight reader wire S->N, turn S->E, parity S->N (sigma(W) 0 and 1). NOT a NAND S slot: "
          "with sigma(S) = 0 the NAND at N is contract-illegal (seed conflict), so CROSS_S0 must not feed a NAND at N",
    "S1": "open output, straight reader wire S->N, NAND (S slot), turn S->E, parity S->N (sigma(W) 0 and 1)",
}
_ROW = re.compile(r"^(S[01]) \| (\S+) \| r (\d+) \| hc (\S+) \| hc_exact (\d+) \| interval \[(\S+), (\S+)\] \| "
                  r"Phi_tol (\S+) \| Phi_far (\S+) \| contexts (\d+)$")


def _load_exports(fn=OUT):
    if not os.path.exists(fn):
        return
    hx = {"S0": HX_S0, "S1": HX_S1}
    with open(fn, encoding="utf-8") as fh:
        for line in fh:
            line = line.rstrip("\n")
            m = _ROW.match(line)
            if m:
                v, loc, r, hc, ex, lo, up, tol, far, n = m.groups()
                hx[v][loc] = float(hc)
                _EXACT[v][loc] = int(ex)
                _TOL[v][loc] = float(tol)
                assert float(Fr(int(ex), SC)) == float(hc), (v, loc)
                assert int(r) == RADIUS[loc], (v, loc)
                continue
            m = re.match(r"^VERDICT (S[01]): (CERTIFIED|NOT CERTIFIED); contexts (\d+)$", line.strip())
            if m:
                _CERT[m.group(1)] = m.group(2) == "CERTIFIED"
                _NCTX[m.group(1)] = int(m.group(3))
    for v in ("S0", "S1"):
        assert not hx[v] or set(hx[v]) == set(RADIUS), v


_load_exports()


def _contract(v):
    base = dict(X.CONTRACT_CROSS[BNAME])
    s = VAR[v]
    base.update(
        sigma_rule=f"sigma(S) = {s} by contract, sigma(W) free; sigma(E) = sigma(W) XOR 1, sigma(N) = {s ^ 1}",
        sigma_S=s, sigma_W="free", sigma_N=s ^ 1,
        hc=HX_S0 if v == "S0" else HX_S1, hc_exact=_EXACT[v], tol=_TOL[v], radius=RADIUS,
        n_contexts=_NCTX[v], downstream_N=DOWNSTREAM_N[v], certified=_CERT[v],
        rules="certify_cross.KEEP_CLEAR_CROSS, certify_cross.A5, certify_cross.RULES_CROSS")
    return {KEY[v]: base}


CONTRACT_CROSS_S0 = _contract("S0")
CONTRACT_CROSS_S1 = _contract("S1")


# ---------------------------------------------------------------- contexts

EXTRA = ("downstream turn S->E at N | sigma W 1", "downstream parity S->N at N | sigma W 1")


def run_contexts(cat, tl, RK, quick):
    """certify_cross.main sections (1) to (3), verbatim in what they certify, plus the EXTRA contexts.
    Files into certify_cross.XFILE / CATNEW / CTXS. Returns plateau_ok per sigma pair."""
    p("== (1) contexts of certify_cross (harness, offsets, junctions), recomputed")
    base = {}
    for sg in X.SIGMAS:
        base[sg] = X.try_ctx(cat, tl, RK, f"harness | sigma W {sg[0]} S {sg[1]}", sig=sg, keep_configs=True)
    c0, L00 = base[(0, 0)][1], base[(0, 0)][0][1]
    TC2 = X.two_cone(c0, L00, RK)
    dplus = max(v[0] for v in TC2.values())
    dminus = max(v[1] for v in TC2.values())
    hi = 3 * math.ceil(dplus / 3) + 3
    lo_ = 3 * math.ceil(dminus / 3) + 3
    p(f"   two-cone islands {len(TC2)}; delta*_+ = {dplus}, delta*_- = {dminus}")
    OFFS = {sg: {0: {k: v.get("configs") for k, v in base[sg][0][0].items() if v["typ"] == BNAME and k[4:] in TC2}}
            for sg in X.SIGMAS}
    for sg in X.SIGMAS:
        for v in base[sg][0][0].values():
            v.pop("configs", None)
    deltas = [d_ for d_ in range(-lo_, hi + 1, 3) if d_ != 0]
    if quick:
        deltas = [-3, 3]
    for sg in X.SIGMAS:
        for d_ in deltas:
            ext = {"S": d_ // 3} if d_ > 0 else {"W": -d_ // 3}
            o = X.try_ctx(cat, tl, RK, f"offset | sigma W {sg[0]} S {sg[1]}", sig=sg, ext=ext, which=set(TC2),
                          keep_configs=True)
            assert X.port_delta(o[1], o[2]) == d_
            OFFS[sg][d_] = {k: v.pop("configs") for k, v in o[0][0].items() if v["typ"] == BNAME}
    plateau = {}
    for sg in X.SIGMAS:
        ds = sorted(OFFS[sg])
        up_stab = next(d_ for d_ in ds if all(OFFS[sg][d_] == OFFS[sg][e] for e in ds if e >= d_))
        dn_stab = next(d_ for d_ in reversed(ds) if all(OFFS[sg][d_] == OFFS[sg][e] for e in ds if e <= d_))
        plateau[sg] = quick or (up_stab <= hi - 3 and dn_stab >= -lo_ + 3)
        p(f"   sigma {sg}: configuration sets equal for every delta >= {up_stab:+d} and every delta <= {dn_stab:+d} "
          f"(measured {ds[0]:+d} .. {ds[-1]:+d}) -> {'plateau on both sides' if plateau[sg] else 'NOT REACHED'}")
    for sg in X.SIGMAS:
        X.try_ctx(cat, tl, RK, f"downstream NAND at N (S slot, collar of NAND) | sigma W {sg[0]} S {sg[1]}", sig=sg,
                  down={"N": "NAND"})
    for sg in X.SIGMAS:
        X.try_ctx(cat, tl, RK, f"open output E | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"E": None})
        X.try_ctx(cat, tl, RK, f"open output N | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"N": None})
    for nm in ("turn S->E", "parity S->N"):
        for sg in ((0, 0), (0, 1)):
            X.try_ctx(cat, tl, RK, f"downstream {nm} at N | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"N": nm})
    p("")
    return plateau


def run_extra(cat, tl, RK):
    p("== (1b) contexts certify_cross did not run: downstream turn S->E / parity S->N at N with sigma(W) = 1")
    for nm in ("turn S->E", "parity S->N"):
        for sg in ((1, 0), (1, 1)):
            X.try_ctx(cat, tl, RK, f"downstream {nm} at N | sigma W {sg[0]} S {sg[1]}", sig=sg, down={"N": nm})
    p("")


def load_cache(fn):
    with open(fn, "rb") as fh:
        st = pickle.load(fh)
    X.XFILE.update({k: list(v) for k, v in st["XFILE"].items()})
    X.CATNEW.extend(st["CATNEW"])
    X.CTXS.extend(st["CTXS"])
    pl = st["plateau_ok"]
    return {sg: pl for sg in X.SIGMAS}, st


def anchor_cache(cat, tl, RK, st):
    """re-run the four harness contexts and compare every block island's integers with the cache"""
    p("== (1a) anchor: the four harness contexts recomputed and compared with the cached results")
    cached = {}
    for loc, lst in st["XFILE"].items():
        for v in lst:
            if v["ctx"].startswith("harness |"):
                cached[(v["ctx"], loc)] = v
    ok = True
    for sg in X.SIGMAS:
        o = X.try_ctx(cat, tl, RK, f"ANCHOR harness | sigma W {sg[0]} S {sg[1]}", sig=sg, file=False)
        res, n, bad = o[0][0], 0, []
        ctx = f"harness | sigma W {sg[0]} S {sg[1]} | delta +0"
        for nm, v in res.items():
            if v["typ"] != BNAME:
                continue
            w = cached[(ctx, v["loc"])]
            n += 1
            if (v["lower"], v["upper"], v["l1_bad"], v["on"], v["off"]) != (w["lower"], w["upper"], w["l1_bad"], w["on"], w["off"]):
                bad.append(v["loc"])
        ok &= not bad and n == 105
        p(f"   sigma {sg}: {n} block islands compared, differing {bad or 'none'}")
    p(f"   anchor {'HOLDS' if ok else 'FAILS'}")
    p("")
    return ok


def parse_cross_txt(fn="certify-cross-2026-12-09.txt"):
    rx = re.compile(r"^cross \| (\S+) \| r (\d+) \| hc (\S+) \| interval \[(\S+), (\S+)\] \| Phi_tol (\S+) \|")
    out = {}
    with open(fn, encoding="utf-8") as fh:
        for line in fh:
            m = rx.match(line.strip())
            if m:
                out[m.group(1)] = dict(hc=float(m.group(3)), tol=float(m.group(6)), r=int(m.group(2)))
    assert len(out) == 105, len(out)
    return out


# ---------------------------------------------------------------- thresholds per variant

def fixed_of(pred):
    """certify_cross.fixed_x over the filed entries whose context satisfies pred(ctx)"""
    saved = dict(X.XFILE)
    try:
        X.XFILE.clear()
        for loc, lst in saved.items():
            sub = [v for v in lst if pred(v["ctx"])]
            assert sub, (loc, "no context")
            X.XFILE[loc] = sub
        return X.fixed_x()
    finally:
        X.XFILE.clear()
        X.XFILE.update(saved)


def is_extra(ctx):
    return ctx.startswith(EXTRA)


def tol_f(h):
    return float(Fr(int(h["tol"]), SC))


# ---------------------------------------------------------------- far field

def far_tables(FB, HC3, newtol, HXs):
    """catalogue slack per tile type and block slack per island and variant"""
    cat_rows = {}
    for (typ, loc), h in HC3.items():
        if h["tol"] is None:
            continue
        tol = min(h["tol"], newtol.get((typ, loc), h["tol"]))
        s = tol - FB[(typ, loc)]
        if typ not in cat_rows or s < cat_rows[typ][0]:
            cat_rows[typ] = (s, loc, FB[(typ, loc)], tol, h["far"])
    blk = {}
    for v, HX in HXs.items():
        rows = []
        for loc, h in HX.items():
            tol = tol_f(h)
            fb = FB[(BNAME, loc)]
            rows.append((tol - fb, loc, h["r"], tol, fb, FB[(BNAME, loc, "parts")]))
        rows.sort()
        blk[v] = rows
    return cat_rows, blk


def print_far(cat_rows, blk, tag, n_show=6):
    ok = True
    p(f"   [{tag}] catalogue tiles (worst island per type):")
    for typ in sorted(cat_rows):
        s, loc, fb, tol, old = cat_rows[typ]
        ok &= s > 0
        p(f"   {typ:20s} tightest {loc:6s}: Phi_far {fb:.6f} (certify_local3 without the block {old:.6f}) vs Phi_tol "
          f"{tol:.6f} -> slack {s:+.6f} {'holds' if s > 0 else 'FAILS'}")
    res = {}
    for v, rows in blk.items():
        nfail = sum(r[0] <= 0 for r in rows)
        res[v] = nfail == 0
        p(f"   [{tag}] block {v}: islands failing {nfail}/{len(rows)}; tightest:")
        for s, loc, r, tol, fb, parts in rows[:n_show]:
            p(f"      {loc:7s} (r {r}): Phi_far {fb:.6f} (own block {parts[0]:.6f}, neighbour cells {parts[1]:.6f}, "
              f"sources {parts[2]:.6f}) vs Phi_tol {tol:.6f} -> slack {s:+.6f} {'holds' if s > 0 else 'FAILS'}")
    return ok, res


def cell_split(cat, tl, rules, tname, isl, RK, M=8):
    """far sum of catalogue island (tname, isl) per neighbour cell: the worst allowed option, with and
    without block quarters. Recomputes far_x's catalogue-target sum and asserts it equals far_x's value."""
    FB, info = X.far_x(cat, tl, rules, RK)
    opts = X.options(cat, tl)
    onames = info["onames"]
    mask = info["allowed"][tname]
    offs_l = [(a, b) for a in range(-M, M + 1) for b in range(-M, M + 1) if (a, b) != (0, 0)]
    offs = np.array([(a * X.S, b * X.S) for a, b in offs_l])
    t = cat[tname]
    ck, pk = t.isl[isl][0], t.isl[isl][1]
    Po = np.array([t.isl[q][1] for q in t.order if q != isl])
    Co = np.array([C3.AXV[t.isl[q][0]] for q in t.order if q != isl])
    j, r = C3.J_abs_vec(pk, ck, Po, Co)
    own = float(np.sum(j[r > X.R]))
    per = np.zeros((len(offs_l), len(onames)))
    for oi, o in enumerate(onames):
        P2, C2 = opts[o]
        if not len(P2):
            continue
        Q = P2[None, :, :] + offs[:, None, :]
        jj, rr = C3.J_abs_vec(pk, ck, Q, np.broadcast_to(C2, Q.shape))
        per[:, oi] = np.where(rr > X.R, jj, 0).sum(axis=1)
    catm = np.array([isinstance(o, str) for o in onames])
    pa = np.where(mask, per, 0)
    pc = np.where(mask & catm[None, :], per, 0)
    best_a, arg_a = pa.max(axis=1), pa.argmax(axis=1)
    best_c, arg_c = pc.max(axis=1), pc.argmax(axis=1)
    srcp = np.concatenate([np.array([(a * X.S, b * X.S) for a in range(-M, M + 1) for b in range(-M, M + 1)]) + X.PORT[e]
                           for e in "WS"])
    rs = np.linalg.norm(srcp - pk, axis=1)
    src = float(np.sum(np.where(rs > X.R, 2 * X.ALPHA / np.maximum(rs, X.R) ** 3, 0)))
    tot = (own + float(best_a.sum()) + src) * (1 + 1e-6) + info["tail_tile"]
    assert abs(tot - FB[(tname, isl)]) < 1e-12, (tot, FB[(tname, isl)])
    cells = []
    for i, ab in enumerate(offs_l):
        cells.append(dict(cell=ab, all=best_a[i], opt=onames[arg_a[i]], cat=best_c[i], copt=onames[arg_c[i]]))
    return dict(total=FB[(tname, isl)], own=own, src=src, cat_only=(own + float(best_c.sum()) + src) * (1 + 1e-6)
                + info["tail_tile"], cells=cells, FB=FB)


def ring_rules():
    """layout3.py ring on: the four port neighbours are straight wires in the port direction (layout3's
    straight(): a CONST tile counts as the straight S->N wire), the other eight ring cells are empty"""
    sn = ("wire S->N", "const one", "const zero")
    ring = {(-1, 0): ("wire W->E",), (2, 0): ("wire W->E",), (0, -1): sn, (0, 2): sn}
    for c_, s_, b_ in X.EDGE_CELLS:
        ring.setdefault(c_, ())
    for c_ in X.DIAG_CELLS:
        ring[c_] = ()
    return ring


# ---------------------------------------------------------------- main

def main():
    quick = "quick" in sys.argv
    cache = os.environ.get("CX_CACHE")
    T0 = time.time()
    X.p = p
    C3.p = p
    h0 = {fn: sha(fn) for fn in PROTECT}
    p("certify_cross2.py -- the crossing block of certify_cross.py as two tiles with a contract on sigma(S)")
    p(f"mode: {'quick (offsets -3, +3; no file)' if quick else ('cached contexts of certify_cross + anchors' if cache else 'every context recomputed')}")
    p("CROSS_S0: sigma(S) = 0, sigma(W) free;  CROSS_S1: sigma(S) = 1, sigma(W) free. Same islands, same RADIUS.")
    p("")
    cat = C3.build_catalogue()
    tl = X.block()
    RK = dict(RADIUS)
    HC3 = X.parse_c3()
    anchor_ok = True
    if cache:
        plateau, st = load_cache(cache)
        p(f"== (1) contexts: {len(X.CTXS)} cached contexts of certify_cross loaded")
        p("")
        anchor_ok = anchor_cache(cat, tl, RK, st)
    else:
        plateau = run_contexts(cat, tl, RK, quick)
    run_extra(cat, tl, RK)
    ctxs = [x for x in X.CTXS if not x["ctx"].startswith(("ANCHOR", "CONTROL"))]
    for x in ctxs:
        sig_of(x["ctx"])
    for loc, lst in X.XFILE.items():
        for v in lst:
            sig_of(v["ctx"])

    # anchor 2: the thresholds of certify_cross reproduced from the same contexts (extras excluded)
    TXT = parse_cross_txt()
    HXall = fixed_of(lambda c: not is_extra(c))
    if not quick:
        diff = [loc for loc, h in HXall.items() if float(Fr(h["hc"], SC)) != TXT[loc]["hc"]]
        anchor_ok &= not diff
        p(f"== (1c) anchor: thresholds over certify_cross's {sum(1 for x in ctxs if not is_extra(x['ctx']))} contexts "
          f"reproduce every hc of certify-cross-2026-12-09.txt: {'yes (105/105)' if not diff else 'NO ' + str(diff[:5])}")
        p("")

    # ---------------- per variant
    HXs, nctx, bad = {}, {}, {}
    p("== (2) thresholds per variant (midpoint of the intersection over the variant's contexts only)")
    for v, s in VAR.items():
        HXs[v] = fixed_of(lambda c, s=s: sig_of(c)[1] == s)
        cv = [x for x in ctxs if sig_of(x["ctx"])[1] == s]
        nctx[v] = len(cv)
        bad[v] = [x["ctx"] for x in cv if x["incons"] or x["l1"] or x["outside"]]
        kinds = {}
        for x in cv:
            k = x["ctx"].split(" | ")[0]
            kinds[k] = kinds.get(k, 0) + 1
        empty = [k for k, h in HXs[v].items() if h["tol"] is None or h["tol"] <= 0]
        bad[v] += [f"empty intersection {k}" for k in empty]
        tols = sorted((h["tol"], k) for k, h in HXs[v].items() if h["tol"] is not None)
        p(f"   {v}: {nctx[v]} contexts {kinds}")
        p(f"       contexts per island {min(h['n'] for h in HXs[v].values())}..{max(h['n'] for h in HXs[v].values())}, "
          f"empty intersections {empty or 'none'}, unclean contexts {bad[v] or 'none'}")
        p("       smallest Phi_tol: " + ", ".join(f"{k} {float(Fr(t, SC)):.6f} (all contexts {tol_f(HXall[k]):.6f})"
                                                 for t, k in tols[:6]))
        if not quick:
            want = {"S0": 66, "S1": 68}[v]
            assert nctx[v] == want, (v, nctx[v], want)
    p("")

    # catalogue islands in new patches: all contexts (both variants can sit next to the same tile)
    newtol = {}
    for w in X.CATNEW:
        key = (w["typ"], w["loc"])
        h = HC3[key]
        lo, up = w["lower"] / SC, w["upper"] / SC if w["upper"] != INF else float("inf")
        assert not w["l1_bad"]
        newtol[key] = min(newtol.get(key, h["tol"]), min(h["hc"] - lo, up - h["hc"], h["hc"]))
    p(f"== (3) catalogue islands in patches with block islands: {len(newtol)} islands, checked against their EXISTING hc "
      f"over the contexts of BOTH variants; smallest slack {min(newtol.values()):.6f}")
    p("")

    # ---------------- far field
    p("== (4) far field, rules A0 to A5 and KEEP_CLEAR (certify_cross.Rules(A5)); one far sum for both variants")
    t0 = time.time()
    FB, info = X.far_x(cat, tl, X.Rules(X.A5), RK)
    cat_rows, blk = far_tables(FB, HC3, newtol, dict(HXs, ALL=HXall))
    cat_ok, blk_ok = print_far(cat_rows, {k: blk[k] for k in ("S0", "S1")}, "A0 to A5")
    p(f"   tails {info['tail_tile']:.6f} / {info['tail_block']:.6f}, N_max {info['nmax']}  ({time.time() - t0:.0f} s)")
    p("")

    # ---------------- controls
    p("== (5) controls (must fail)")
    ctrl = []
    s, loc, r, tol, fb, parts = blk["ALL"][0]
    nall = sum(x[0] <= 0 for x in blk["ALL"])
    c_all = nall > 0 and loc == "Xu3"
    ctrl.append(c_all)
    p(f"   all-contexts thresholds (certify_cross): {nall} island(s) fail, tightest {loc} Phi_tol {tol:.6f} vs Phi_far "
      f"{fb:.6f} -> slack {s:+.6f} ({'FAILS as before' if c_all else 'DOES NOT FAIL: control broken'})")
    for v, sv in VAR.items():
        o_ = 1 - sv
        H = HXs[v]
        fails = []
        for loc2, lst in X.XFILE.items():
            hc = float(Fr(H[loc2]["hc"], SC))
            for w in lst:
                if sig_of(w["ctx"])[1] != o_:
                    continue
                lo, up = w["lower"] / SC, w["upper"] / SC if w["upper"] != INF else float("inf")
                f = FB[(BNAME, loc2)]
                sl = min(hc - lo - f, up - f - hc, hc)
                if sl <= 0:
                    fails.append((sl, loc2, w["ctx"]))
        fails.sort()
        nisl = sorted({f[1] for f in fails})
        ok_ = bool(fails)
        ctrl.append(ok_)
        p(f"   thresholds of {v} in the contexts of the other variant (sigma(S) = {o_}): fail at {len(nisl)} islands "
          f"{nisl[:6]} in {len({f[2] for f in fails})} contexts; worst {fails[0][1] if fails else '-'} "
          f"{fails[0][0] if fails else 0:+.6f} ({'FAILS: the contract is load-bearing' if ok_ else 'passes: control broken'})")
    for v, sv in VAR.items():
        for mv in (("v2", 0.2), ("u2", 0.2)):
            tlm = X.block(move=mv, name=BNAME)
            o = X.try_ctx(cat, tlm, RK, f"CONTROL {v}: block with X{mv[0]} moved {mv[1]}", sig=(0, sv), file=False)
            res = {k: w for k, w in o[0][0].items() if w["typ"] == BNAME}
            own = X.own_lc(res)
            chk = X.check_x(res, HXs[v], HC3, lambda w: w["far_abs"] / SC)
            failed = (not own[0]) or bool(chk["fails"])
            ctrl.append(failed)
            p(f"   {v}, X{mv[0]} moved {mv[1]}: own LC {'passes' if own[0] else 'FAILS'} (window {own[1]:+.6f} at {own[2]}); "
              f"{v} thresholds fail at {len(chk['fails'])} islands {[f[0] for f in chk['fails'][:4]]} -> "
              f"{'FAILS (as required)' if failed else 'PASSES (control broken)'}")
    p("")

    # ---------------- NAND reader and the optional ring
    p("== (6) the NAND reader (the thinnest catalogue slack), per neighbour cell")
    nr = cat_rows["NAND"]
    isl = nr[1]
    sp = cell_split(cat, tl, X.Rules(X.A5), "NAND", isl, RK)
    tolN = nr[3]
    p(f"   NAND {isl}: Phi_far {sp['total']:.6f} (own tile {sp['own']:.6f}, sources {sp['src']:.6f}); catalogue only "
      f"(no block anywhere) {sp['cat_only']:.6f}; Phi_tol {tolN:.6f}")
    rows = sorted(sp["cells"], key=lambda c: -(c["all"] - c["cat"]))
    gain = [c for c in rows if c["all"] - c["cat"] > 1e-9]
    p(f"   cells where a block quarter is the worst option: {len(gain)}; their extra over the worst catalogue tile:")
    for c in gain[:8]:
        p(f"      cell {c['cell']}: {c['all']:.6f} ({c['opt']}) vs catalogue {c['cat']:.6f} ({c['copt']}) -> +{c['all'] - c['cat']:.6f}")
    top = sorted(sp["cells"], key=lambda c: -c["all"])[:6]
    p("   largest cells overall: " + "; ".join(f"{c['cell']} {c['all']:.6f} ({c['opt']})" for c in top))
    ring = ring_rules()
    spr = cell_split(cat, tl, X.Rules(ring), "NAND", isl, RK)
    FBr = spr["FB"]
    p(f"   with the empty ring of layout3.py (optional rule, NOT part of the verdict): NAND {isl} Phi_far "
      f"{spr['total']:.6f} -> slack {tolN - spr['total']:+.6f} (A0 to A5: {tolN - sp['total']:+.6f}, catalogue only "
      f"{tolN - sp['cat_only']:+.6f})")
    gr = sorted([c for c in spr["cells"] if c["all"] - c["cat"] > 1e-9], key=lambda c: -(c["all"] - c["cat"]))
    p(f"      cells where a block quarter is still the worst option: {len(gr)}; "
      + "; ".join(f"{c['cell']} +{c['all'] - c['cat']:.6f} ({c['opt']})" for c in gr[:4]))
    cat_r, blk_r = far_tables(FBr, HC3, newtol, HXs)
    p("   whole table with the ring:")
    ring_cat_ok, ring_blk = print_far(cat_r, blk_r, "A0 to A5 + ring", n_show=3)
    p("")

    # ---------------- verdict
    p("== verdict")
    cert = {}
    for v in VAR:
        pl = all(plateau[sg] for sg in X.SIGMAS if sg[1] == VAR[v])
        cert[v] = (not bad[v]) and pl and cat_ok and blk_ok[v] and all(ctrl) and anchor_ok
        p(f"   {v}: contexts clean {not bad[v]}, offsets plateau {pl}, (H_far) catalogue {cat_ok}, (H_far) block "
          f"{blk_ok[v]} (tightest {blk[v][0][1]} slack {blk[v][0][0]:+.6f}), controls fail {all(ctrl)}, anchors {anchor_ok}")
    for v in VAR:
        p(f"VERDICT {v}: {'CERTIFIED' if cert[v] else 'NOT CERTIFIED'}; contexts {nctx[v]}")
    p("")
    h1 = {fn: sha(fn) for fn in PROTECT}
    assert h0 == h1, "a protected output file changed"
    p(f"   protected files unchanged (sha256 before = after): {', '.join(PROTECT)}")
    p(f"[total {time.time() - T0:.0f} s]")
    if quick:
        return
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES) + "\n")
        fh.write("\n== fixed thresholds per variant (field units): variant | local | r_k | hc | hc_exact (1e-30) | "
                 "interval | Phi_tol | Phi_far (A0 to A5) | contexts\n")
        for v in VAR:
            for loc in tl.order:
                h = HXs[v][loc]
                fh.write(f"{v} | {loc} | r {h['r']} | hc {float(Fr(h['hc'], SC))!r} | hc_exact {h['hc']} | interval "
                         f"[{float(Fr(h['lo'], SC)):.6f}, {float(Fr(h['up'], SC)):.6f}] | Phi_tol {tol_f(h)!r} | Phi_far "
                         f"{round(FB[(BNAME, loc)], 6)} | contexts {h['n']}\n")
    assert {fn: sha(fn) for fn in PROTECT} == h0


if __name__ == "__main__":
    main()
