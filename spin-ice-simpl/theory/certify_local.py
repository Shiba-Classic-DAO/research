"""Local (memoryless) certificate for the three-class clock: one patch per island, no global trace.

See certify_local.md for the lemma and its proof sketch. In short:

  patch N(k, r)   every island within distance r of k (k included);
  boundary B(k)   every island outside the patch that is a logical input of a patch island, plus
                  every frozen source inside the patch (keyed by its source name);
  hypothesis H1   (L1 of compose_sched.md, in global evaluation indices) a computed island b shows
                  its start value before its first evaluation, its spacer sigma_b at every
                  evaluation index tau < P(b), and one final bit f_b from tau >= P(b) on; a frozen
                  source always shows its bit. sigma and P are structural labels.
  enumeration     for each of the 2^|B| bit vectors: the ideal semantics INSIDE the patch, from
                  the start values restricted to the patch, boundary sequences given by H1, for
                  all cycles. Interior islands are computed, never enumerated (the cut).
  conditions      for k, at every field step, exactly the conditions of ExactCert.collect (on,
                  off, hold, reset, idle, frozen), with the patch values in place of the global
                  trace; islands outside the patch enter as a far term: the class that sits at -1
                  (reset, or the A/B start) exactly, every other island by its hull +-|J|.
  local L1        k's own local history must be sigma_k before P(k) and one constant after it,
                  for every boundary vector (this is the induction step of L1, checked locally).

The global evaluation index tau counts evaluation steps: A of cycle m is 3m-2, B 3m-1, C 3m, the
C start values are index 0. A frozen source of class C/A/B has P = 0/1/2, a wire island P(pred)+1,
a gate max P(inputs)+1 (compose_sched.phase_pos); island i is final from index P(i) on.

Arithmetic: couplings are the outward integer enclosures of certify_exact.ExactCert (dyadic
coordinates, units of 10^-30); every bound is an integer sum, so nothing rounds. At r = infinity
the boundary is the set of frozen sources and the patch is the whole design, so the local
enumeration is the trace enumeration: the window must equal the ExactCert window as an exact
integer (checked, the regression of this file).

Run from theory/:   python certify_local.py            (all designs, writes the output file)
                    python certify_local.py quick      (NOT chain, NAND, failing example; writes no file)
"""
import copy
import itertools
import math
import sys
import time
from fractions import Fraction as Fr

import numpy as np

from certify_exact import ExactCert, SC
from certify_gates import ANG, chain, d, NAND, NOT, ID
import compose_buffer
from compose_buffer import traces
import compose_sched as cs

TAU0 = {"A": 1, "B": 2, "C": 3}
PREV = {"A": "C", "B": "A", "C": "B"}
INF = float("inf")


# ---------------------------------------------------------------- step bookkeeping

def step_states(c):
    """per field step: (acting class, kind, before, after) with before/after a dict class -> state;
    a state is an evaluation index (int) or 'R' (all -1: after a reset, or the A/B start)."""
    st = {"A": "R", "B": "R", "C": 0}
    tau = 0
    out = []
    for lat, h in c.steps:
        before = dict(st)
        if h < 0:
            st[lat] = "R"
            kind = "reset"
        else:
            tau += 1
            assert TAU0[lat] % 3 == tau % 3, "schedule is not A, B, C evaluation order"
            st[lat] = tau
            kind = "eval"
        out.append((lat, kind, before, dict(st)))
    return out


# ---------------------------------------------------------------- labels measured on the global traces

def measure_labels(c, trs=None):
    """sigma (pre-arrival value) and the L1 status of every computed island, measured on the global
    ideal traces. Returns (sigma, P, l1_fail) with sigma[j] = None if j has no pre-arrival index."""
    trs = trs or traces(c)
    P = cs.phase_pos(c)
    SS = step_states(c)
    sigma, l1_fail = {}, []
    for k in range(len(c.nm)):
        if c.is_input(k):
            continue
        nm = c.nm[k]
        pre, ok = set(), True
        for tr in trs:
            init = c.initial(tr)
            hist = []                                     # (index, value)
            if c.lat[k] == "C":
                hist.append((0, int(init[k])))
            for t, (lat, kind, b, a) in enumerate(SS):
                if lat == c.lat[k] and kind == "eval":
                    hist.append((a[lat], int(tr[t][k])))
            for tau, v in hist:
                if tau < P[nm]:
                    pre.add(v)
            post = {v for tau, v in hist if tau >= P[nm]}
            if len(post) > 1:
                ok = False
        if len(pre) > 1:
            ok = False
        sigma[nm] = pre.pop() if len(pre) == 1 else None
        if not ok:
            l1_fail.append(nm)
    return sigma, P, l1_fail


# ---------------------------------------------------------------- the local certificate

class NoSpacer(Exception):
    pass


class LocalCert:
    def __init__(self, c, X=None, farmode="hull"):
        self.c = c
        self.farmode = farmode
        self.n = len(c.nm)
        self.X = X or ExactCert(c, ANG, "dyadic")
        self.SS = step_states(c)
        rep = {}
        # steps with the same acting class, kind and set of all -1 classes give the same field
        # term and far term: configurations are deduplicated over them
        self.rep = [rep.setdefault((lat, kind, tuple(b[cl] == "R" and a[cl] == "R" for cl in "ABC")), t)
                    for t, (lat, kind, b, a) in enumerate(self.SS)]
        self.trs = traces(c)
        self.sigma, self.P, self.l1_fail = measure_labels(c, self.trs)
        self.pos = np.array(c.pos)
        self.src = {k: c.copy.get(c.nm[k], c.nm[k]) for k in range(self.n) if c.is_input(k)}
        self.start = {k: (1 if c.nm[k] in getattr(c, "init_one", set()) else 0)
                      for k in range(self.n) if not c.is_input(k)}
        for k in range(self.n):
            if c.is_input(k):
                continue
            for x in c.ins[k]:
                j = c.idx[x]
                assert c.is_input(j) or c.lat[j] == PREV[c.lat[k]], f"{c.nm[k]}: input {x} not in the predecessor class"
        self.Jabs = [[max(abs(self.X.Jl[i][j]), abs(self.X.Jh[i][j])) for j in range(self.n)] for i in range(self.n)]
        self.hp = {}
        for lat, kind, b, a in self.SS:
            h = [hh for ll, hh in self.X.steps if ll == lat and ((hh < 0) == (kind == "reset"))][0]
            for cl in "ABC":
                v = h * self.X.hdot[(cl, lat)][0] * SC
                assert v.denominator == 1
                self.hp[(lat, kind, cl)] = int(v)

    # ---- H1 value of a boundary island at an index
    def h1(self, j, tau, bits):
        c = self.c
        if c.is_input(j):
            return bits[("src", self.src[j])]
        nm = c.nm[j]
        if tau == "R":
            return 0
        if tau < TAU0[c.lat[j]] and not (c.lat[j] == "C" and tau == 0):
            return 0                                   # A/B start: all -1
        if c.lat[j] == "C" and tau == 0 and self.P[nm] > 0:
            return self.start[j]
        if tau < self.P[nm]:
            if self.sigma[nm] is None:
                raise NoSpacer(nm)                    # H1 is undefined for b: a check-1 failure
            return self.sigma[nm]
        return bits[("isl", j)]

    def patch(self, k, r):
        D = np.linalg.norm(self.pos - self.pos[k], axis=1)
        return [j for j in range(self.n) if D[j] <= r + 1e-9]

    def certify_island(self, k, r, mode="H1"):
        """returns dict with on_lo, off_hi, lower, upper (ints, near part + far term), far_abs,
        |B|, raw and unique state counts, local L1 failures"""
        c = self.c
        N = self.patch(k, r)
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
        bnd = sorted(bnd, key=str)
        far = [j for j in range(self.n) if j not in Nset]
        far_abs = sum(self.Jabs[k][j] for j in far)
        # far term per class-state pattern
        far_cache = {}

        def far_term(before, after):
            key = tuple((before[cl] == "R" and after[cl] == "R") for cl in "ABC")
            if key not in far_cache:
                lo = hi = 0
                for j in far:
                    if self.farmode == "exactR" and not c.is_input(j) and key["ABC".index(c.lat[j])]:
                        lo -= self.X.Jh[k][j]; hi -= self.X.Jl[k][j]      # exactly -1
                    else:
                        a = self.Jabs[k][j]; lo -= a; hi += a
                far_cache[key] = (lo, hi)
            return far_cache[key]

        evals = sorted({a[lat] for lat, kind, b, a in self.SS if kind == "eval"})
        order = sorted(comp, key=lambda j: self.P[c.nm[j]])
        nearJ = [(j, self.X.Jl[k][j], self.X.Jh[k][j]) for j in N if j != k]
        configs = set()
        raw = 0
        kin = set(c.idx[x] for x in c.ins[k]) if not c.is_input(k) else set()
        l1_bad = []
        if mode == "H1":
            vectors = itertools.product((0, 1), repeat=len(bnd))
        else:
            vectors = [None]
        for vec in vectors:
            if mode == "H1":
                bits = dict(zip(bnd, vec))
                # local trace: hist[j][tau]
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
                    l1_bad.append(vec)
                    continue
                # local L1 of k itself
                if not c.is_input(k):
                    nm = c.nm[k]
                    seq = [(0, self.start[k])] if c.lat[k] == "C" else []
                    seq += sorted(hist[k].items())
                    pre = {v for tau, v in seq if tau < self.P[nm]}
                    post = {v for tau, v in seq if tau >= self.P[nm]}
                    if (pre and (len(pre) > 1 or self.sigma[nm] is None or pre != {self.sigma[nm]})) or len(post) > 1:
                        l1_bad.append(vec)
            for t, (lat, kind, before, after) in enumerate(self.SS):
                raw += 1
                codes = []
                for j, _, _ in nearJ:
                    cl = c.lat[j]
                    if mode == "H0":
                        if j in kin:
                            codes.append(2)
                        elif not c.is_input(j) and before[cl] == "R" and after[cl] == "R":
                            codes.append(-1)
                        else:
                            codes.append(0)
                        continue
                    if c.is_input(j):
                        codes.append(1 if val(j, 0) else -1)
                        continue
                    vb, va = val(j, before[cl]), val(j, after[cl])
                    codes.append((1 if vb else -1) if vb == va else 0)
                if mode == "H0":
                    cl = c.lat[k]
                    ins = [i for i, s_ in enumerate(codes) if s_ == 2]
                    for iv in itertools.product((-1, 1), repeat=len(ins)):
                        cc = [0 if s_ == 2 else s_ for s_ in codes]
                        if c.is_input(k):
                            for sk in (-1, 1):
                                configs.add((self.rep[t], "frozen", sk, tuple(cc)))
                            continue
                        if lat != cl:
                            for sk in ((-1,) if before[cl] == "R" else (-1, 1)):
                                configs.add((self.rep[t], "idle", sk, tuple(cc)))
                        elif kind == "reset":
                            configs.add((self.rep[t], "reset", 0, tuple(cc)))
                        else:
                            for i, s_ in zip(ins, iv):
                                cc[i] = s_
                            tg = int(c.fn[k](*[int(s_ > 0) for s_ in iv]))
                            configs.add((self.rep[t], "on" if tg else "off", 0, tuple(cc)))
                    continue
                if c.is_input(k):
                    configs.add((self.rep[t], "frozen", 1 if val(k, 0) else -1, tuple(codes)))
                    continue
                cl = c.lat[k]
                if lat != cl:
                    sk = 1 if val(k, before[cl]) else -1
                    configs.add((self.rep[t], "idle", sk, tuple(codes)))
                elif kind == "reset":
                    configs.add((self.rep[t], "reset", 0, tuple(codes)))
                else:
                    assert val(k, before[cl]) == 0, "evaluate step starting at +1"
                    tg = val(k, after[cl])
                    configs.add((self.rep[t], "on" if tg else "off", 0, tuple(codes)))
        on_lo = off_hi = None
        lower, upper = -INF, INF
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
            flo, fhi = far_term(before, after)
            lo += flo; hi += fhi
            if kind == "on":
                on_lo = lo if on_lo is None else min(on_lo, lo)
                upper = min(upper, lo)
                lower = max(lower, -lo)                      # hold
            elif kind == "off":
                off_hi = hi if off_hi is None else max(off_hi, hi)
                lower = max(lower, hi)
            elif kind == "reset":
                upper = min(upper, -hi)
            else:                                            # idle / frozen
                lower = max(lower, -lo if sk == 1 else hi)
        return dict(on=on_lo, off=off_hi, lower=lower, upper=upper, far_abs=far_abs, B=len(bnd),
                    N=len(N), raw=raw,
                    unique=len(configs), l1_bad=len(l1_bad))

    def run(self, r, mode="H1"):
        c = self.c
        res = {}
        for k in range(self.n):
            res[k] = self.certify_island(k, r, mode)
        wins = {k: v["on"] - v["off"] for k, v in res.items() if v["on"] is not None and v["off"] is not None}
        frozen = self.X.frozen * SC
        margins = {}
        for k, v in res.items():
            if c.is_input(k):
                margins[k] = frozen - v["lower"]
            else:
                margins[k] = min(v["upper"], INF) - max(v["lower"], 0)    # hc > 0 as well
        kw = min(wins, key=wins.get)
        km = min(margins, key=margins.get)
        return dict(window=Fr(wins[kw], SC), tight=c.nm[kw], margin=Fr(margins[km], SC) if margins[km] != INF else None,
                    tight_m=c.nm[km], far=max(v["far_abs"] for v in res.values()) / SC,
                    B=max(v["B"] for v in res.values()), N=max(v["N"] for v in res.values()),
                    raw=sum(v["raw"] for v in res.values()), unique=sum(v["unique"] for v in res.values()),
                    l1_bad=sum(v["l1_bad"] for v in res.values()),
                    l1_bad_isl=[c.nm[k] for k, v in res.items() if v["l1_bad"]],
                    per=res, wins=wins, constant=[c.nm[k] for k in range(self.n)
                                                   if not c.is_input(k) and k not in wins],
                    passed=all(m > 0 for m in margins.values()) and all(w > 0 for w in wins.values())
                    and not any(v["l1_bad"] for v in res.values()))


def trace_window_exact(c, X):
    X.collect()
    win = min(v - w for k in range(len(c.nm)) if not c.is_input(k) and X.on[k] and X.off[k]
              for v in [min(a for a, _ in X.on[k])] for w in [max(a for a, _ in X.off[k])])
    return Fr(win, SC), X.memoryless_violations


# ---------------------------------------------------------------- designs

def spacer_start(c, rounds=20):
    """the spacer start for a design without one: C islands start at their measured pre-arrival
    value, iterated to a fixpoint (upstream first). Returns the number of rounds."""
    c.init_one = set()
    for it in range(rounds):
        sig, P, bad = measure_labels(c)
        # pre-arrival value at the first evaluation that is still pre-arrival
        trs = traces(c)
        SS = step_states(c)
        new = set()
        for k in range(len(c.nm)):
            if c.is_input(k) or c.lat[k] != "C":
                continue
            nm = c.nm[k]
            vals = set()
            for tr in trs:
                for t, (lat, kind, b, a) in enumerate(SS):
                    if lat == "C" and kind == "eval" and a["C"] < P[nm]:
                        vals.add(int(tr[t][k]))
                        break
            if vals == {1}:
                new.add(nm)
        if new == c.init_one:
            return it
        c.init_one = new
    raise SystemExit("spacer start: no fixpoint")


def not_chain(n=12, start="spacer"):
    c = compose_buffer.new(); c.add("x", "A", (0, 0)); chain(c, "x", n, 0, "g"); c.finish(cycles=n // 3 + 2)
    if start == "spacer":
        spacer_start(c)
    return c


def nand_fanout(start="spacer"):
    c = compose_buffer.new()
    c.add("a", "A", d(120)); c.add("b", "A", d(300))
    c.add("g", "B", (0, 0), fn=NAND, ins=["a", "b"])
    c.add("o1", "C", d(0), fn=NOT, ins=["g"]); c.add("o2", "C", d(180), fn=NOT, ins=["g"])
    chain(c, "o1", 4, 0, "p"); chain(c, "o2", 3, 1, "q", flip=True)
    c.finish(cycles=4)
    if start == "spacer":
        spacer_start(c)
    return c


def sched_designs(which):
    out = []
    lu, lv = [("a", 0), ("b", 0)], [("c", 0), ("d", 0)]
    if "tree" in which:
        for Gg, Gh in (("B", "B"), ("B", "C")):
            c, info, sp, P = cs.select(cs.tree_layouts(Gg, Gh, lu, lv, 0, 1, "u"), cs.TREE_SLOTS_OK, True,
                                       label=f"tree {Gg}{Gh}")
            out.append((f"tree {Gg}{Gh} (x in {Gh})", c, sp))
    for part, classes, lits, sps in (
            ("ripple3", ["B", "C", "B"], [("a", 0), ("b", 0), ("c", 0), ("d", 1)], (1, 0, 1, 1)),
            ("ripple4", ["B", "C", "B", "C"], [("a", 0), ("b", 0), ("c", 0), ("d", 1), ("e", 0)], (0, 1, 1, 1, 1))):
        if part in which:
            c, sp, P = cs.ripple(classes, lits, sps)
            out.append((f"ripple depth {len(classes)}", c, sp))
    return out


# ---------------------------------------------------------------- the failing example

# ---------------------------------------------------------------- the failing example

def correlated_example(src2="x", n=14, rho=0.95, theta=295.0, L2=9):
    """A NOT chain x -> g0 ... g13 from a frozen A source x. Next to k = g9 (class B, input g8 in
    class A) sits an A island y at distance rho, at the angle theta seen from k, so that
    J(k, y) < 0, the sign of k's own NOT input. y is the end of a second chain of L2 hops whose
    frozen source is a copy of x (src2 = 'x') placed far away, with odd parity: globally
    y = NOT x = g8 always, and y reinforces k's true input. With src2 = 'z' the same geometry reads
    an independent source: the context in which the tile would be reused."""
    from compose_buffer import chain_in
    c = compose_buffer.new()
    c.add("x", "A", (0, 0))
    chain(c, "x", n, 0, "g")
    pk = c.pos[c.idx["g9"]]
    chain_in(c, pk + rho * d(theta), "A", L2, "y", src2, pk, 1.7, neg=1)
    c.finish(cycles=n // 3 + 4)
    spacer_start(c)
    return c


def row_line(name, r, tw, R, RX):
    return (f"| {name} | {r} | {float(tw):+.6f} | {float(R['window']):+.6f} ({R['tight']}) | "
            f"{float(RX['window']):+.6f} | {R['far']:.4f} | {R['B']} | {R['unique']} | {R['raw']} | "
            f"{'pass' if R['passed'] else 'FAIL'} |")


def main():
    quick = "quick" in sys.argv
    lines = []

    def p(s=""):
        print(s); sys.stdout.flush(); lines.append(s)

    T0 = time.time()
    p("certify_local.py -- local (memoryless) certificate, one patch per island, exact integer bounds")
    p("couplings: certify_exact.ExactCert, dyadic coordinates, outward integers of 1e-30; alpha 0.03, E 1, R 1.4")
    p("far term 'hull': every island outside the patch contributes +-max|J| (the lemma's form);")
    p("far term 'exactR': the class that sits at -1 during the step contributes exactly (this layout only)")
    p("window = min over gates of (on_lo - off_hi); margin = min over islands of (upper - lower) for hc;")
    p("pass = every margin > 0, every window > 0, local L1 holds for every boundary vector")
    p("")
    designs = [("NOT chain 12", not_chain(), None),
               ("NAND fan-out 2 + chains", nand_fanout(), None)]
    if not quick:
        designs += sched_designs(["tree", "ripple3", "ripple4"])
    designs.append(("failing example: y = copy-chain of x next to g9", correlated_example(), None))
    RADII = [1.05, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, INF]
    table = []
    for name, c, sp in designs:
        t1 = time.time()
        X = ExactCert(c, ANG, "dyadic")
        tw, mv = trace_window_exact(c, copy.copy(X))
        fw = c.run_certified()["window"]
        own = c.check()
        L = LocalCert(c, X)
        LX = LocalCert(c, X, farmode="exactR")
        p(f"== {name}: {len(c.nm)} islands, {len(c.inputs)} inputs {c.inputs}, {c.cycles} cycles, dmin {c.dmin:.3f}, "
          f"C islands at start 1: {sorted(getattr(c, 'init_one', []))}")
        p(f"   trace window: float {fw:+.6f}, exact {float(tw):+.6f}; wrong own (every step) {own[0]}/{own[1]}; "
          f"evaluate steps starting at +1: {mv}")
        p(f"   L1 on the global traces: violations {L.l1_fail or 'none'}")
        if sp is not None:
            dif = [nm for nm, v in L.sigma.items() if v is not None and sp.get(nm) is not None and v != sp[nm]]
            p(f"   measured spacers agree with compose_sched.spacers: {not dif} {dif or ''}")
        for r in RADII:
            R = L.run(r)
            RX = LX.run(r)
            ok_le = R["window"] <= RX["window"] <= tw
            p(f"   r {r:>5}: max|N| {R['N']:3d} max|B| {R['B']:2d} states (vector x step) {R['raw']:8d} unique {R['unique']:7d} | "
              f"window hull {float(R['window']):+.6f} ({R['tight']}) exactR {float(RX['window']):+.6f} | margin hull "
              f"{float(R['margin']):+.6f} ({R['tight_m']}) | max far sum|J| {R['far']:.4f} | local L1 fails {R['l1_bad']} "
              f"{R['l1_bad_isl'][:4]} | hull <= exactR <= trace: {ok_le} | pass {R['passed']}  [{time.time() - t1:.0f} s]")
            assert ok_le, "local window above the trace window: bug"
            if r == INF:
                p(f"   regression r = inf: local window == exact trace window as integers: {R['window'] == tw}")
                assert R["window"] == tw, "regression failed"
            if r in (3.0, 6.0, INF):
                table.append(row_line(name, r, tw, R, RX))
        R0 = L.run(3.0, mode="H0")
        p(f"   contrast H0 (no spacer/arrival labels: k's inputs enumerated, every other non-reset island free) r 3: "
          f"window {float(R0['window']):+.6f} ({R0['tight']}), pass {R0['passed']}")
        p("")
    # the failing example in the context where it would be reused, and the all-zero starts
    p("== failing example, the same geometry with chain y fed by an INDEPENDENT source z")
    c = correlated_example(src2="z")
    X = ExactCert(c, ANG, "dyadic")
    tw, _ = trace_window_exact(c, copy.copy(X))
    fw = c.run_certified()["window"]          # synthesises hc (trace midpoints) for the simulation
    own = c.check()
    p(f"   trace window float {fw:+.6f}, exact {float(tw):+.6f}; wrong own (every step) {own[0]}/{own[1]} over inputs {c.inputs}")
    p("")
    if not quick:
        p("== rule (R) controls: the compose_sched spacer controls (same geometry, chain slot spacers that break (R))")
        p("   check 1 (local L1) catches a late input with spacer 1; a tie of two spacer-1 inputs keeps L1")
        p("   (the gate moves 0 -> final once) and is caught only by check 2 (the field conditions)")
        bad_slots = {"tree": cs.TREE_SLOTS_BAD, "ripple depth 3": {"g1i0": 1, "g1i1": 1, "g2c": 0, "g3c": 1}}
        for name, c, sp in designs:
            key = "tree" if name.startswith("tree") else name
            if key not in bad_slots:
                continue
            c2 = copy.deepcopy(c); c2.finish(cycles=c.cycles)
            sp2 = cs.spacers(c2, bad_slots[key]); cs.set_spacer_state(c2, sp2)
            viol = cs.rule_R(c2, sp2, cs.phase_pos(c2))
            fw = c2.run_certified()["window"]
            own = c2.check()
            L = LocalCert(c2)
            R3, Ri = L.run(3.0), L.run(INF)
            p(f"   {name}: (R) violations {[(g, a[0], a[1:], b[0], b[1:]) for g, a, b in viol]}")
            p(f"      trace window {fw:+.6f}, wrong own {own[0]}/{own[1]}; local r 3 window {float(R3['window']):+.6f} "
              f"({R3['tight']}), local L1 failures at {R3['l1_bad_isl'][:6]}{' ...' if len(R3['l1_bad_isl']) > 6 else ''}; "
              f"r inf window {float(Ri['window']):+.6f}; pass {R3['passed']} / {Ri['passed']}")
        p("")
    p("== L1 / H1 status of start states that are not the spacer state (r = inf, whole design as patch)")
    zs = [("NOT chain 12, all-zero start", not_chain(start="zero")), ("NAND fan-out, all-zero start", nand_fanout(start="zero"))]
    if not quick:
        for name, c, sp in designs:
            if name.startswith("tree"):
                c3 = copy.deepcopy(c); c3.init_one = set()
                zs.append((f"{name}, all-zero start", c3))
    for name, c in zs:
        L = LocalCert(c)
        R = L.run(INF)
        fw = c.run_certified()["window"]
        own = c.check()
        p(f"   {name}: trace window float {fw:+.6f}, wrong own {own[0]}/{own[1]}; islands violating L1 on the global "
          f"traces {len(L.l1_fail)}; local L1 failures (island x boundary vector) {R['l1_bad']}; local pass {R['passed']}")
    p("")
    p("summary (window columns: exact, as floats; 'states' = unique (configuration, step type, condition) per design,")
    p("summed over islands; 'raw' = boundary vectors x field steps, summed over islands)")
    p("")
    p("| design | r | trace window | local window, hull far term | local, exactR far | max far sum|J| | max abs B | states | raw | local |")
    p("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    for ln in table:
        p(ln)
    p("")
    p(f"[total {time.time() - T0:.0f} s]")
    if not quick:
        with open("certify-local-2026-12-08.txt", "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
