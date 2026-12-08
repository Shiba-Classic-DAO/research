"""Tile-relative local certificate LC(k, r): structural labels, shift and placement invariance,
and the designs that certify_local.py did not cover (inverter, full NAND, 4-NAND XOR, fan-out +
crossing, the wire tiles of tiles.py in their harness, and the 3 x 3 tile composition).

See certify_local2.md for the definitions, the two inductions and the composition theorem.
Differences to certify_local.py (which is imported, not changed):

  labels      sigma is recomputed inside the certificate by the structural rule (three-valued:
              an input that arrives earlier than P(k) - 1 is unknown, a late input shows its
              spacer, a C island shows its start value) and asserted equal to the spacer measured
              on the global traces wherever the latter is defined. Only label DIFFERENCES enter a
              source-free patch: P(j) - P(k) and sigma.
  shift       LocalCert2(c, X, shift=D) adds D (a multiple of 3) to the arrival of every computed
              island and runs D/3 more cycles. For a patch with no frozen island and no frozen
              input (a "source-free" patch) this is the same patch one cycle later in a larger
              circuit. Asserted per island: configs(D=0) is a subset of configs(D=3), and
              configs(D=3) == configs(D=6) (exact sets of (step pattern, condition, values)).
              A patch that touches a frozen source (circuit input or constant) keeps its absolute
              labels: such tiles sit at the start of every circuit.
  constants   frozen constant sources (compose_inv.ClockedConst.CONST) are fixed bits, not
              enumerated.
  far budget  every bound is computed for the near part only; the far part enters as +-Phi.
              Reported: the window with Phi = the design's own far sum, and Phi* = the largest
              uniform far budget the island tolerates (half its near margin).
  placement   a harness is translated by whole cells and re-certified (exact couplings
              recomputed); and every island of the 3 x 3 composition whose patch signature
              (relative geometry, classes, functions, relative labels) equals that of the same
              tile island in its harness must give the same near bounds.

Run from theory/:  python certify_local2.py            (everything, writes certify-local2-2026-12-08.txt)
                   python certify_local2.py quick      (inverter + one tile, no file)
Optional:          CL2_CACHE=<dir> caches the built designs (pickle) between runs.
"""
import copy
import itertools
import os
import pickle
import sys
import time
from fractions import Fraction as Fr

import numpy as np

from certify_exact import ExactCert, SC
from certify_gates import ANG
from certify_local import (LocalCert, measure_labels, spacer_start, trace_window_exact, correlated_example, TAU0,
                           INF, NoSpacer)
from compose_buffer import traces
import compose_sched as cs

OUT = "certify-local2-2026-12-08.txt"
LINES = []


def p(s=""):
    print(s, flush=True)
    LINES.append(s)


# ---------------------------------------------------------------- three-valued structural spacer

def f3(fn, args):
    """value of fn over all completions of the unknown (None) arguments; None if not constant"""
    idx = [i for i, a in enumerate(args) if a is None]
    vals = set()
    for comp in itertools.product((0, 1), repeat=len(idx)):
        a = list(args)
        for i, v in zip(idx, comp):
            a[i] = v
        vals.add(int(fn(*a)))
    return vals.pop() if len(vals) == 1 else None


def structural_sigma(c, P, start, const):
    """sigma from structure alone. For island j with arrival P(j): at a pre-arrival index tau < P(j)
    an input i was evaluated at tau - 1; if P(i) = P(j) - 1 it has not arrived and shows sigma_i,
    otherwise (earlier input, or frozen) it is unknown. A C island shows its start value, and if it
    also has a pre-arrival evaluation, the structural value must equal the start (else: inconsistent).
    An A/B island without a pre-arrival evaluation has no spacer (None, never shown)."""
    sig, incons = {}, []
    comp = sorted((k for k in range(len(c.nm)) if not c.is_input(k)), key=lambda k: P[c.nm[k]])
    for j in comp:
        nm = c.nm[j]
        args = []
        for x in c.ins[j]:
            i = c.idx[x]
            if c.is_input(i):
                args.append(const.get(c.copy.get(x, x)))
            elif P[x] == P[nm] - 1:
                args.append(sig[x])
            else:
                args.append(None)
        v = f3(c.fn[j], args)
        pre_eval = TAU0[c.lat[j]] < P[nm]
        if c.lat[j] == "C":
            if pre_eval and v != start[j]:
                incons.append(nm)
            sig[nm] = start[j]
        else:
            sig[nm] = v if pre_eval else None
    return sig, incons


# ---------------------------------------------------------------- the tile-relative certificate

class LocalCert2(LocalCert):
    def __init__(self, c, X, shift=0, base=None):
        assert shift % 3 == 0
        self.shift = shift
        self.base = base
        cc = c
        if shift:
            cc = copy.deepcopy(c)
            cc.finish(cycles=c.cycles + shift // 3)       # init_one survives finish
        super().__init__(cc, X)
        self.const = dict(getattr(c, "CONST", {}))
        P0 = cs.phase_pos(cc)
        self.sig_meas = self.sigma
        self.sigma, self.incons = structural_sigma(cc, P0, self.start, self.const)
        self.sig_disagree = [nm for nm, v in self.sig_meas.items() if v is not None and self.sigma.get(nm) != v]
        self.P = {nm: (v + shift if not cc.is_input(cc.idx[nm]) else v) for nm, v in P0.items()}

    def src_free(self, N):
        """no frozen island in the patch, no frozen input of a patch island, and every patch and
        boundary island carries a spacer (an island without one arrives at its first evaluation,
        i.e. it sits next to a frozen source and cannot be delayed)"""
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

    def certify_island(self, k, r, mode="H1"):
        c = self.c
        N = self.patch(k, r)
        free = self.src_free(N)
        if self.shift and not free:
            res = self.base.certify_island(k, r)
            res["absolute"] = True
            return res
        Nset = set(N)
        comp = [j for j in N if not c.is_input(j)]
        bnd = set()
        for j in comp:
            for x in c.ins[j]:
                i = c.idx[x]
                if c.is_input(i):
                    bnd.add(("src", self.src[i]))
                elif i not in Nset:
                    bnd.add(("isl", i))
        for j in N:
            if c.is_input(j):
                bnd.add(("src", self.src[j]))
        fixed = {b: self.const[b[1]] for b in bnd if b[0] == "src" and b[1] in self.const}
        bnd = sorted((b for b in bnd if b not in fixed), key=str)
        far = [j for j in range(self.n) if j not in Nset]
        far_abs = sum(self.Jabs[k][j] for j in far)
        evals = sorted({a[lat] for lat, kind, b, a in self.SS if kind == "eval"})
        nearJ = [(j, self.X.Jl[k][j], self.X.Jh[k][j]) for j in N if j != k]
        configs = set()
        l1_bad = 0
        for vec in itertools.product((0, 1), repeat=len(bnd)):
            bits = dict(zip(bnd, vec))
            bits.update(fixed)
            hist = {j: {} for j in comp}

            def val(j, tau):
                if c.is_input(j):
                    return bits[("src", self.src[j])]
                if j not in Nset:
                    return self.h1(j, tau, bits)
                if tau == "R":
                    return 0
                if tau in hist[j]:
                    return hist[j][tau]
                if c.lat[j] == "C" and tau == 0:
                    return self.start[j]
                assert tau < TAU0[c.lat[j]], (c.nm[j], tau)
                return 0

            try:
                for tau in evals:
                    cl = "CAB"[tau % 3]
                    for j in comp:
                        if c.lat[j] != cl:
                            continue
                        args = [val(c.idx[x], tau - 1 if not c.is_input(c.idx[x]) else 0) for x in c.ins[j]]
                        hist[j][tau] = int(c.fn[j](*args))
            except NoSpacer:
                l1_bad += 1
                continue
            if not c.is_input(k):
                nm = c.nm[k]
                seq = [(0, self.start[k])] if c.lat[k] == "C" else []
                seq += sorted(hist[k].items())
                pre = {v for tau, v in seq if tau < self.P[nm]}
                post = {v for tau, v in seq if tau >= self.P[nm]}
                if (pre and (len(pre) > 1 or self.sigma[nm] is None or pre != {self.sigma[nm]})) or len(post) > 1:
                    l1_bad += 1
            for t, (lat, kind, before, after) in enumerate(self.SS):
                codes = []
                for j, _, _ in nearJ:
                    cl = c.lat[j]
                    if c.is_input(j):
                        codes.append(1 if val(j, 0) else -1)
                        continue
                    vb, va = val(j, before[cl]), val(j, after[cl])
                    codes.append((1 if vb else -1) if vb == va else 0)
                if c.is_input(k):
                    configs.add((self.rep[t], "frozen", 1 if val(k, 0) else -1, tuple(codes)))
                    continue
                cl = c.lat[k]
                if lat != cl:
                    configs.add((self.rep[t], "idle", 1 if val(k, before[cl]) else -1, tuple(codes)))
                elif kind == "reset":
                    configs.add((self.rep[t], "reset", 0, tuple(codes)))
                else:
                    assert val(k, before[cl]) == 0, "evaluate step starting at +1"
                    configs.add((self.rep[t], "on" if val(k, after[cl]) else "off", 0, tuple(codes)))
        on_lo = off_hi = None
        lower, upper, lower_f = -INF, INF, -INF
        for t, kind, sk, codes in configs:
            lat, sk_kind, before, after = self.SS[t]
            lo = hi = self.hp[(lat, sk_kind, c.lat[k])]
            for (j, a, b), s in zip(nearJ, codes):
                if s == 1:
                    lo += a; hi += b
                elif s == -1:
                    lo -= b; hi -= a
                else:
                    lo += min(a, -b); hi += max(b, -a)
            if kind == "on":
                on_lo = lo if on_lo is None else min(on_lo, lo)
                upper = min(upper, lo)
                lower = max(lower, -lo)
            elif kind == "off":
                off_hi = hi if off_hi is None else max(off_hi, hi)
                lower = max(lower, hi)
            elif kind == "reset":
                upper = min(upper, -hi)
            else:
                lower = max(lower, -lo if sk == 1 else hi)
        return dict(on=on_lo, off=off_hi, lower=lower, upper=upper, far_abs=far_abs, B=len(bnd), N=len(N),
                    configs=configs, l1_bad=l1_bad, absolute=not free, frozen_k=c.is_input(k))

    def run(self, r, keep_configs=False):
        res = {k: self.certify_island(k, r) for k in range(self.n)}
        if not keep_configs:
            for v in res.values():
                v["unique"] = len(v.pop("configs"))
        return res


def near_window(v):
    return None if v["on"] is None or v["off"] is None else v["on"] - v["off"]


def summarize(c, X, res, phi=None):
    """phi None: each island's own far sum; else a uniform budget (integer units). Returns window,
    margin (both Fractions), tightest names, Phi* (largest uniform budget), pass flag."""
    frozen = X.frozen * SC
    wins, margins, phis = {}, {}, {}
    for k, v in res.items():
        f = v["far_abs"] if phi is None else phi
        nw = near_window(v)
        if nw is not None:
            wins[k] = nw - 2 * f
        if v["frozen_k"]:
            m_near = frozen - v["lower"]
            margins[k] = m_near - f
            phis[k] = m_near
        else:
            up = v["upper"]
            lo = v["lower"]
            m_near = up - max(lo, 0) if up != INF else INF
            # with far budget f: (up - f) - max(lo + f, 0)
            margins[k] = (up - f) - max(lo + f, 0) if up != INF else INF
            cand = [(up - lo) // 2 if lo != -INF else INF, up if up != INF else INF]
            if nw is not None:
                cand.append(nw // 2)
            phis[k] = min(cand)
    kw = min(wins, key=wins.get)
    km = min(margins, key=margins.get)
    kp = min(phis, key=phis.get)
    l1 = sum(v["l1_bad"] for v in res.values())
    return dict(window=Fr(wins[kw], SC), tight=c.nm[kw], margin=Fr(margins[km], SC), tight_m=c.nm[km],
                phi_star=Fr(phis[kp], SC), tight_p=c.nm[kp], l1=l1,
                l1_isl=[c.nm[k] for k, v in res.items() if v["l1_bad"]],
                far=max(v["far_abs"] for v in res.values()) / SC, B=max(v["B"] for v in res.values()),
                absolute=sum(1 for v in res.values() if v["absolute"]),
                passed=all(w > 0 for w in wins.values()) and all(m > 0 for m in margins.values()) and l1 == 0)


# ---------------------------------------------------------------- designs

# the cache holds only designs this script built itself in a private directory (CL2_CACHE); never
# point it at files from elsewhere: unpickling runs code
def cache(name, build):
    d = os.environ.get("CL2_CACHE")
    if d:
        fn = os.path.join(d, name.replace(" ", "_").replace("/", "_") + ".pkl")
        if os.path.exists(fn):
            with open(fn, "rb") as fh:
                return _fnmap(pickle.load(fh), False)
    obj = build()
    if d:
        with open(fn, "wb") as fh:
            pickle.dump(_fnmap(copy.deepcopy(obj), True), fh)
    return obj


def _fnmap(obj, pack):
    """replace the gate functions (module lambdas of certify_gates) by names and back, for pickle"""
    import certify_gates as cg
    names = {"NAND": cg.NAND, "NOT": cg.NOT, "ID": cg.ID, "NOR": cg.NOR}
    inv = {id(f): n for n, f in names.items()}
    if isinstance(obj, (list, tuple)):
        return type(obj)(_fnmap(x, pack) for x in obj)
    if isinstance(obj, dict):
        return {k: _fnmap(v, pack) for k, v in obj.items()}
    if hasattr(obj, "fn") and hasattr(obj, "nm"):
        obj.fn = [None if f is None else (inv[id(f)] if pack else names[f]) for f in obj.fn]
    return obj


def inv_designs(parts):
    import compose_inv as ci
    out = []
    specs = {"inv": (ci.build_inv, {"gi0": 0, "gi1": 0, "kin": 0}),
             "nand": (ci.build_nand, {"ui0": 0, "ui1": 0, "vi0": 0, "vi1": 0, "kin": 0}),
             "xor": (ci.build_xor, {"ni0": 0, "ni1": 0, "pin": 0, "qin": 0, "kin": 0})}
    for part in parts:
        fn, sl = specs[part]

        def build():
            c, sp, P, info = fn()
            ctr = ci.controls_for(c, sl)
            return c, [(nm, c2) for nm, (c2, sp2, P2) in ctr]
        c, ctr = cache(f"inv_{part}", build)
        label = {"inv": "inverter NAND(g, 1), g = NAND(a, b)", "nand": "full NAND (inverter on the late path)",
                 "xor": "4-NAND XOR with shared n (inverter)"}[part]
        out.append((label, c, "rule"))
        for nm, c2 in ctr:
            out.append((f"  control: {nm}", c2, "control"))
    return out


def fanout2_design():
    import compose_fanout as cf
    import compose_fanout2 as cf2

    def build():
        best = cf2.variant(2)(log=lambda s="": None, mode="readout", strong_lit=False, **cf2.SEARCH)
        assert best is not None, "fan-out fix 2: no layout"
        w, c, info = best
        mid = (c.pos[c.idx["Xu2"]] + c.pos[c.idx["Xu3"]]) / 2
        pv2 = c.pos[c.idx["Xv2"]]
        cc = info["spec"].make(moved={"Xv2": pv2 + 0.2 * (mid - pv2) / np.linalg.norm(mid - pv2)})
        cc.finish(cycles=c.cycles)
        return c, cc
    c, cc = cache("fanout2_fix2", build)
    out = []
    for nm, x, kind in (("fan-out + crossing (fanout2 fix 2, not an (R) layout), spacer-fixpoint start", c, "nonR"),
                        ("  control: crossing island Xv2 moved by 0.2", cc, "control")):
        x = copy.deepcopy(x)
        x.finish(cycles=x.cycles)
        spacer_start(x)
        out.append((nm, x, kind))
    return out


def moved_control(c, isl, towards, dist):
    c2 = copy.deepcopy(c)
    a, b = np.array(c.pos[c.idx[isl]]), np.array(c.pos[c.idx[towards]])
    c2.pos[c.idx[isl]] = a + dist * (b - a) / np.linalg.norm(b - a)
    c2.finish(cycles=c.cycles)
    return c2


def tile_designs():
    import tiles as tl

    def build():
        cat = tl.catalogue()
        hs = []
        for name, t in cat:
            c, grid = tl.harness(t)
            c.finish(cycles=tl.longest(c) // 3 + 3)
            hs.append((name, c))
        grid_names = {(0, 1): "wire W->E", (1, 1): "fan-out W->E,N", (2, 1): "delay W->E +1 macro",
                      (1, 2): "turn S->E", (2, 2): "wire W->E", (0, 0): "wire W->E", (1, 0): "wire W->E",
                      (2, 0): "wire W->E", (0, 2): "wire W->E"}
        catd = dict(cat)
        grid = {ij: catd[nm] for ij, nm in grid_names.items()}
        comp, _ = tl.snap(grid, label_of={(0, 1, "W"): "a", (0, 0, "W"): "b", (0, 2, "W"): "c"})
        comp.finish(cycles=tl.longest(comp) // 3 + 3)
        return hs, comp, grid_names
    hs, comp, grid_names = cache("tiles", build)
    out = []
    for name, c in hs:
        c0 = copy.deepcopy(c)
        spacer_start(c)
        out.append((f"tile {name} (harness), spacer start", c, "rule"))
        if name == "wire S->N":
            c0.init_one = set()
            out.append(("  label control: tile wire S->N (harness), all-zero start (labels unsound, physics fine)",
                        c0, "label"))
        if name == "fan-out W->E,N":
            out.append(("  control: tile fan-out (harness), branch island f0 moved 0.62 towards w8",
                        moved_control(c, "t11_f0", "t11_w8", 0.62), "control"))
    comp = copy.deepcopy(comp)
    spacer_start(comp)
    return out, comp, grid_names, dict(hs)


# ---------------------------------------------------------------- per-design certificate

def certify_design(name, c, kind, radii=(2.0, 3.0, 6.0), shifts_check=(0, 3, 6), r_inf=True, keep=False):
    t0 = time.time()
    X = ExactCert(c, ANG, "dyadic")
    tw, mv = trace_window_exact(c, copy.copy(X))
    L0 = LocalCert2(c, X, 0)
    p(f"== {name}: {len(c.nm)} islands, inputs {c.inputs}, {c.cycles} cycles, dmin {c.dmin:.3f}, "
      f"C islands at start 1: {len(getattr(c, 'init_one', []))}")
    p(f"   exact trace window {float(tw):+.6f}; evaluate steps starting at +1: {mv}; L1 on global traces: "
      f"{L0.l1_fail or 'none'}")
    p(f"   structural sigma: inconsistent C starts {L0.incons or 'none'}; disagreements with the measured spacer "
      f"{L0.sig_disagree or 'none'} ({sum(v is not None for v in L0.sig_meas.values())} measured, "
      f"{sum(v is not None for v in L0.sigma.values())} structural)")
    if kind == "rule":
        assert not L0.sig_disagree, "structural sigma disagrees with the measured spacer"
    Ls = {0: L0}
    for D in sorted(set(shifts_check) | {3}):
        if D:
            Ls[D] = LocalCert2(c, X, D, base=L0)
    row = dict(name=name, kind=kind, n=len(c.nm), tw=tw)
    # shift invariance at r = 3: exact configuration sets
    R = {D: Ls[D].run(3.0, keep_configs=True) for D in Ls}
    nfree = sum(1 for k in range(len(c.nm)) if not R[3][k]["absolute"])
    sub = all(R[0][k]["configs"] <= R[3][k]["configs"] for k in range(len(c.nm)) if not R[3][k]["absolute"])
    eq = all(R[3][k]["configs"] == R[D][k]["configs"] for D in Ls if D > 3 for k in range(len(c.nm))
             if not R[3][k]["absolute"])
    grow = sum(1 for k in range(len(c.nm)) if not R[3][k]["absolute"] and R[0][k]["configs"] != R[3][k]["configs"])
    p(f"   shift invariance (r 3): source-free patches {nfree}/{len(c.nm)}; configs(D=0) subset of configs(D=3): {sub} "
      f"(strictly larger at D=3 for {grow}); configs(D=3) == configs(D=6): {eq}")
    if kind == "rule":
        assert sub and eq, "shift invariance violated"
    row["shift_ok"] = sub and eq
    for r in radii:
        for D in (0, 3):
            res = R[D] if r == 3.0 else Ls[D].run(r, keep_configs=keep and D == 3)
            S_ = summarize(c, X, res)
            if r == 3.0 and D == 3:
                row["res3"] = res
                row["phi_star"] = S_["phi_star"]
                row["far3"] = S_["far"]
            row[(r, D)] = S_
            p(f"   r {r:>4} D {D}: window {float(S_['window']):+.6f} ({S_['tight']}), margin {float(S_['margin']):+.6f} "
              f"({S_['tight_m']}), Phi* {float(S_['phi_star']):.6f} ({S_['tight_p']}), max far {S_['far']:.4f}, "
              f"max|B| {S_['B']}, absolute patches {S_['absolute']}, local L1 fails {S_['l1']} {S_['l1_isl'][:4]}, "
              f"pass {S_['passed']}  [{time.time() - t0:.0f} s]")
            if kind == "rule" and S_["l1"] == 0:
                assert S_["window"] <= tw, "local window above the trace window: bug"
    if r_inf:
        res = L0.run(INF)
        S_ = summarize(c, X, res)
        row["inf"] = S_
        same = S_["window"] == tw
        p(f"   r inf D 0: window {float(S_['window']):+.6f}, equals the exact trace window as integers: {same}; "
          f"pass {S_['passed']}")
        if kind == "rule" and not L0.l1_fail:
            assert same, "regression r = inf failed"
    p("")
    return row


# ---------------------------------------------------------------- placement invariance

def signature(L, k, r):
    c = L.c
    N = L.patch(k, r)
    Nset = set(N)
    pk = np.array(c.pos[k])
    Pk = L.P[c.nm[k]]
    sig = []
    for j in N:
        nm = c.nm[j]
        ins = []
        if not c.is_input(j):
            for x in c.ins[j]:
                i = c.idx[x]
                if i in Nset:
                    ins.append(("in", tuple(np.round(np.array(c.pos[i]) - pk, 7))))
                else:
                    ins.append(("bnd", L.sigma.get(x), L.P[x] - Pk, c.lat[i]))
        sig.append((tuple(np.round(np.array(c.pos[j]) - pk, 7)), c.lat[j],
                    getattr(c.fn[j], "__name__", str(c.fn[j])), tuple(ins),
                    None if c.is_input(j) else (L.sigma.get(nm), L.P[nm] - Pk, L.start.get(j))))
    return tuple(sorted(sig, key=str))


def near_tuple(v):
    return tuple(float(Fr(x, SC)) if x not in (None, INF, -INF) else x for x in (v["on"], v["off"], v["lower"], v["upper"]))


def close(a, b, tol=1e-12):
    return all((x == y) if (x is None or y is None or x in (INF, -INF) or y in (INF, -INF)) else abs(x - y) < tol
               for x, y in zip(a, b))


def placement_checks(rows_tiles, comp_row, comp, grid_names, harness_designs):
    import tiles as tl
    p("== placement invariance")
    # (a) translate one harness by whole cells and re-certify with recomputed exact couplings
    name, c, _ = [x for x in rows_tiles if x[0].startswith("tile fan-out")][0]
    X = ExactCert(c, ANG, "dyadic")
    base = LocalCert2(c, X, 0)
    r0 = LocalCert2(c, X, 3, base=base).run(3.0)
    for off in ((3, -2), (-5, 7)):
        c2 = copy.deepcopy(c)
        c2.pos = [np.array(q) + np.array([off[0] * tl.S, off[1] * tl.S]) for q in c.pos]
        c2.finish(cycles=c.cycles)
        X2 = ExactCert(c2, ANG, "dyadic")
        b2 = LocalCert2(c2, X2, 0)
        r2 = LocalCert2(c2, X2, 3, base=b2).run(3.0)
        dif = max(max(abs(a - b) for a, b in zip(near_tuple(r0[k]), near_tuple(r2[k]))
                      if a not in (None, INF, -INF) and b not in (None, INF, -INF)) for k in r0)
        same_far = max(abs(r0[k]["far_abs"] - r2[k]["far_abs"]) for k in r0) / SC
        p(f"   {name} translated by ({off[0]} S, {off[1]} S): max |near bound difference| {dif:.2e}, max |far sum "
          f"difference| {same_far:.2e} (rounding of the translated binary64 coordinates)")
        assert dif < 1e-12
    # (b) composition islands whose patch signature equals the harness signature of the same tile island
    Xc = ExactCert(comp, ANG, "dyadic")
    Lc0 = LocalCert2(comp, Xc, 0)
    Lc = LocalCert2(comp, Xc, 3, base=Lc0)
    resc = comp_row["res3"]
    hL = {}
    for nm_t, c_h, _ in rows_tiles:
        if not nm_t.startswith("tile ") or "control" in nm_t:
            continue
        tname = nm_t[5:].split(" (harness)")[0]
        Xh = ExactCert(c_h, ANG, "dyadic")
        b = LocalCert2(c_h, Xh, 0)
        hL[tname] = (LocalCert2(c_h, Xh, 3, base=b), [r for r in rows_tiles_res if r["name"] == nm_t][0]["res3"])
    stats = dict(congruent=0, equal=0, unequal=0, other=0, absolute=0)
    worst_other = None
    for k, nm in enumerate(comp.nm):
        if comp.is_input(k):
            continue
        cell = (int(nm[1]), int(nm[2]))
        tname = grid_names[cell]
        Lh, resh = hL[tname]
        hn = "t11_" + nm.split("_", 1)[1]
        if hn not in Lh.c.idx or resc[k]["absolute"]:
            stats["absolute" if resc[k]["absolute"] else "other"] += 1
            continue
        kh = Lh.c.idx[hn]
        if resh[kh]["absolute"]:
            stats["absolute"] += 1
            continue
        if signature(Lc, k, 3.0) == signature(Lh, kh, 3.0):
            stats["congruent"] += 1
            if close(near_tuple(resc[k]), near_tuple(resh[kh])):
                stats["equal"] += 1
            else:
                stats["unequal"] += 1
                p(f"   UNEQUAL near bounds at congruent {nm}: {near_tuple(resc[k])} vs {near_tuple(resh[kh])}")
        else:
            stats["other"] += 1
            nw = near_window(resc[k])
            if nw is not None and (worst_other is None or nw < worst_other[0]):
                worst_other = (nw, nm)
    p(f"   3 x 3 composition vs harnesses (r 3, D 3): {stats}")
    if worst_other:
        p(f"   islands whose patch differs from the harness (junctions, other neighbours) are certified directly; "
          f"smallest near window among them {float(Fr(worst_other[0], SC)):+.6f} ({worst_other[1]})")
    assert stats["unequal"] == 0
    p("")


rows_tiles_res = []


# ---------------------------------------------------------------- main

def main():
    quick = "quick" in sys.argv
    T0 = time.time()
    p("certify_local2.py -- tile-relative local certificate LC(k, r), exact integer bounds (units 1e-30)")
    p("alpha 0.03, E 1, R 1.4; far part: every island outside the patch +-max|J| (hull)")
    p("D = common shift of all arrivals of computed islands (D = 3: one pre-roll cycle; the tile-relative")
    p("certificate). Patches touching a frozen source keep absolute labels ('absolute patches').")
    p("window = min over gates of (on_lo - off_hi) with the island's own far sum; Phi* = largest uniform far")
    p("budget that every condition of every island still tolerates (near margin / 2)")
    p("")
    rows = []
    designs = []
    if quick:
        designs += inv_designs(["inv"])
        td, comp, grid_names, hs = tile_designs()
        designs += td[:1]
    else:
        designs += inv_designs(["inv", "nand", "xor"])
        designs += fanout2_design()
        td, comp, grid_names, hs = tile_designs()
        designs += td
        designs.append(("control: correlated example of certify_local (y = copy-chain of x next to g9)",
                        correlated_example(), "control"))
    for name, c, kind in designs:
        row = certify_design(name, c, kind, r_inf=len(c.nm) <= 100 and len(c.inputs) <= 4)
        rows.append(row)
        if name.startswith("tile "):
            rows_tiles_res.append(row)
    if not quick:
        crow = certify_design("3 x 3 tile composition (snapped), spacer start", comp, "rule", r_inf=False)
        rows.append(crow)
        placement_checks([(r["name"], c, k) for (n_, c, k), r in zip(designs, rows) if n_.startswith("tile ")],
                         crow, comp, grid_names, hs)
    p("summary (exact, shown as floats; local windows with each island's own far sum; D 3 = tile-relative)")
    p("")
    p("| design | islands | trace window | local r=2 | local r=3 | local r=6 | Phi* (r=3) | max far (r=3) | shift inv. | pass (r=3) |")
    p("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")
    for r in rows:
        cols = [f"{float(r[(rr, 3)]['window']):+.6f}" for rr in (2.0, 3.0, 6.0)]
        p(f"| {r['name'].strip()} | {r['n']} | {float(r['tw']):+.6f} | {' | '.join(cols)} | "
          f"{float(r['phi_star']):.6f} | {r['far3']:.4f} | {'yes' if r['shift_ok'] else 'NO'} | "
          f"{'yes' if r[(3.0, 3)]['passed'] else 'no'} ({r[(3.0, 3)]['tight']}) |")
    p("")
    bad = [r["name"] for r in rows if r["kind"] == "control" and r[(3.0, 3)]["passed"]]
    p(f"label controls (unsound labels on a physically working layout; should fail check 1): "
      f"{[(r['name'].strip(), 'pass' if r[(3.0, 3)]['passed'] else 'fail') for r in rows if r['kind'] == 'label']}")
    p(f"layouts not built under (R): {[(r['name'].strip(), 'pass' if r[(3.0, 3)]['passed'] else 'fail') for r in rows if r['kind'] == 'nonR']}")
    good = [r["name"] for r in rows if r["kind"] == "rule" and not r[(3.0, 3)]["passed"]]
    p(f"controls that pass at r 3 (should be none): {bad or 'none'}")
    p(f"rule designs that fail at r 3: {good or 'none'}")
    p(f"[total {time.time() - T0:.0f} s]")
    if not quick:
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(LINES) + "\n")


if __name__ == "__main__":
    main()
