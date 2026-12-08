"""Strict interval certificate: Clocked.certify() / ExactCert with its three logic gaps closed.

The certificate claims: for every input assignment, under the 0 K parallel-threshold dynamics with
ANY sequential flip order, the state after every field step equals the ideal trace. The proof is an
induction over the field steps; every step needs conditions that prove its own end state from the
(already proven) start state. Round 2 found three places where certify() did not supply them:

Gap 1, constant islands. An island whose ideal value after evaluation is the same for every input
  has no on bound or no off bound. certify() puts hc = 0.9 E there and never compares that island's
  evaluate field with hc (ExactCert compares it against 0.9 E, but never chooses a better hc).
  Strict: every on / off / causality bound of every island is a condition against its own hc. A
  one-sided island gets hc in the middle of the interval allowed by ALL its conditions (off,
  idle, hold below; on, reset, fall above); if that interval is empty the certificate fails.

Gap 2, evaluate start. The on / off bounds assume the island is at -1 when its class evaluates
  (the island's own spin is not part of its field, so a +1 start is invisible to them). The ideal
  trace may say +1 there (no reset of that class since the initial state). Strict: the start value
  is the ideal trace's value before the step, which is proven by the previous step's conditions
  (reset slack, idle slack, the induction). An island that starts at +1 and should stay +1 needs
  the hold condition only; one that starts at +1 and should end at -1 must FALL under the
  evaluating field: hi < -hc with its same-class sources at their final values ("fall"). It is
  also non-monotone in that step (see gap 3).

Gap 3, same-class copies (two-class mode). certify() fixes every same-class island downstream of k
  at -1 while k is -1, and for causality fixes every upstream one at -1. That is only valid along
  ID copies: a NOT copy m of k rises while k is -1, and may have to fall again when k rises, so it
  can flip twice in one step and is neither at -1 nor between its before and after values.
  Measured: for a non-constant NOT copy this stays masked, because its on box (source at its
  final value -1) equals its causality box (source at -1), so its window is <= 0 and certify()
  fails anyway. The exploitable part is the causality condition: it fixes ALL transitive
  same-class sources at -1, which does not prove the lemma the down-fixing needs ("a copy is -1
  while its DIRECT source is -1"); craft_gap3() is a pure-ID counter-example.
  Strict: an island is NON-MONOTONE in an evaluate step if it is a same-class copy that is not an
  ID copy, if its same-class source is non-monotone, or if it falls from +1 (gap 2). A
  non-monotone island is seen by every other island over the full hull [-1, +1]; only monotone
  ID-copy descendants of k (start -1) are fixed at -1 while k is -1 (proof: the first one to rise
  would violate its own causality condition, which fixes only its direct source at -1); its own
  conditions are the final-state conditions: with every same-class source at its final value,
  on (lo > hc) if it must end at +1, fall (hi < -hc) if it must end at -1. Fall is conservative
  (it ignores the alternative "never rises"). A non-monotone island can flip twice, which breaks
  the "each driven island flips at most once" termination argument of the eta noise model, so
  max eta is NOT reported for a design with non-monotone islands (at eta = 0 termination follows
  from the energy, J is symmetric).

Each fix can be switched off (fix=(g1, g2, g3)); with all three off the conditions are exactly
those of Clocked.certify() (asserted on every design below).

Backends: StrictFloat (float couplings c.J, as certify()) and StrictExact (subclass of
certify_exact.ExactCert: couplings enclosed in integers of 10^-30, rational hc on the same grid
as ExactCert.synth_hc, exact max eta).

Run from theory/:  python certify_strict.py          (tests + all designs, writes the output file)
                   python certify_strict.py test     (tests only)
"""
import itertools
import sys
from fractions import Fraction as Fr

import numpy as np

from asi_clock import Clocked
from certify_exact import ExactCert, SC, floor_int
import certify_gates as cg
from compose_buffer import ClockedInit

OUT = "certify-strict-2026-12-08.txt"


# ---------------------------------------------------------------- shared condition collector

class _Strict:
    """needs: self.c, self.n, self.steps [(lat, h)], self.hpar(k, lat, h), self.hmag(h),
    self.bounds(k, hp, hm, before, after, lat, fixed, wide) -> (lo, hi, M), self.num(v)"""

    def _structure(self):
        c, n = self.c, self.n
        self.src, self.kind = {}, {}
        for k in range(n):
            same = [c.idx[x] for x in c.ins[k] if c.lat[c.idx[x]] == c.lat[k]]
            self.src[k] = same[0] if same else None
            if same:
                v = (int(c.fn[k](0)), int(c.fn[k](1)))
                self.kind[k] = {(0, 1): "ID", (1, 0): "NOT"}.get(v, "OTHER")
        self.children = {k: [j for j in range(n) if self.src.get(j) == k] for k in range(n)}
        self.up_all = {k: c._up(k) for k in range(n)}
        self.down_all = {k: c._down(k) for k in range(n)}

    def _nonmono(self, lat, before, after):
        c, (f1, f2, f3) = self.c, self.fix
        drv = sorted((k for k in range(self.n) if c.lat[k] == lat and not c.is_input(k)),
                     key=lambda k: c.depth[k])
        nm = set()
        for k in drv:
            s = self.src[k]
            if f3 and s is not None and (self.kind[k] != "ID" or s in nm):
                nm.add(k)
            if f2 and before[k] == 1 and after[k] == 0:
                nm.add(k)
        return nm

    def _id_down(self, k, nm, before):
        out, todo = set(), [k]
        while todo:
            p = todo.pop()
            for j in self.children[p]:
                if self.kind[j] == "ID" and j not in nm and (before[j] == 0 or not self.fix[1]):
                    out.add(j); todo.append(j)
        return out

    def collect(self, fix=(True, True, True)):
        c, n = self.c, self.n
        self.fix = fix
        f1, f2, f3 = fix
        self._structure()
        traces = [c.ideal_trace(dict(zip(c.inputs, b)))
                  for b in itertools.product((0, 1), repeat=len(c.inputs))]
        self.on = {k: [] for k in range(n)}
        self.off = {k: [] for k in range(n)}
        self.cond = []
        self.stats = dict(same_class_copies=sum(1 for k in range(n) if self.src[k] is not None),
                          eval_start_plus=0, eval_fall=0, nonmono_steps=0, nonmono=set())
        for tr in traces:
            for t, (lat, h) in enumerate(self.steps):
                before = tr[t - 1] if t else c.initial(tr)
                after = tr[t]
                hm = self.hmag(h)
                nm = self._nonmono(lat, before, after) if h > 0 else set()
                wide = nm
                self.stats["nonmono_steps"] += len(nm)
                self.stats["nonmono"] |= {c.nm[k] for k in nm}
                for k in range(n):
                    hp = self.hpar(k, lat, h)
                    if c.is_input(k) or c.lat[k] != lat:
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, {}, wide)
                        s = 2 * int(before[k]) - 1
                        self.cond.append(("frozen" if c.is_input(k) else "idle", k, -lo if s == 1 else hi, M))
                        continue
                    if h < 0:
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, {}, wide)
                        self.cond.append(("reset", k, hi, M))
                        continue
                    # ---- evaluate
                    if before[k] == 1:
                        self.stats["eval_start_plus"] += 1
                        if not after[k]:
                            self.stats["eval_fall"] += 1
                    if k in nm:
                        fx = {j: 2 * int(after[j]) - 1 for j in self.up_all[k]}
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, fx, wide)
                        if after[k]:
                            self.on[k].append((lo, M))
                        else:
                            self.cond.append(("fall", k, hi, M))
                        continue
                    if f2 and before[k] == 1:          # starts at +1 and stays: hold only
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, {}, wide)
                        self.cond.append(("hold", k, lo, M))
                        continue
                    dn = self._id_down(k, nm, before) if f3 else self.down_all[k]
                    fx_down = {j: -1 for j in dn}
                    if after[k]:
                        fx = dict(fx_down); fx.update({j: 2 * int(after[j]) - 1 for j in self.up_all[k]})
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, fx, wide)
                        self.on[k].append((lo, M))
                    else:
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, fx_down, wide)
                        self.off[k].append((hi, M))
                    if self.up_all[k]:                 # causality
                        fx = dict(fx_down)
                        fx.update({self.src[k]: -1} if f3 else {j: -1 for j in self.up_all[k]})
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, fx, wide)
                        self.off[k].append((hi, M))
                    if after[k]:
                        lo, hi, M = self.bounds(k, hp, hm, before, after, lat, {}, wide)
                        self.cond.append(("hold", k, lo, M))
        return self

    # ---- thresholds
    def synth(self, hc_override=None):
        c = self.c
        self.hc, self.window, self.constant, self.const_room = {}, {}, [], {}
        below = {k: [] for k in range(self.n)}       # hc must be > these
        above = {k: [] for k in range(self.n)}       # hc must be < these
        for kind, k, v, M in self.cond:
            v = self.num(v)
            if kind in ("frozen", "idle"):
                below[k].append(v)
            elif kind == "hold":
                below[k].append(-v)
            else:                                    # reset, fall
                above[k].append(-v)
        for k in range(self.n):
            if c.is_input(k):
                self.hc[k] = self.num_frozen()
                continue
            on = [self.num(v) for v, _ in self.on[k]]
            off = [self.num(v) for v, _ in self.off[k]]
            if on and off:
                self.window[k] = min(on) - max(off)
                self.hc[k] = self.pick(max(off), min(on))
                continue
            self.constant.append(c.nm[k])
            if not self.fix[0]:
                self.hc[k] = self.E * Fr(9, 10) if isinstance(self.E, Fr) else 0.9 * self.E
                continue
            L, U = max(below[k] + off), min(above[k] + on)
            self.const_room[k] = U - L
            self.hc[k] = self.pick(L, U)
        if hc_override:
            for nm, v in hc_override.items():
                self.hc[c.idx[nm]] = Fr(repr(float(v))) if isinstance(self.E, Fr) else float(v)
        return self

    def slacks(self, hc, eta=0):
        out = []
        skip = set() if self.fix[0] else {self.c.idx[x] for x in self.constant}
        for kind, k, v, M in self.cond:
            v, M = self.num(v), self.num(M)
            if kind in ("frozen", "idle"):
                s = hc[k] - v
            elif kind in ("reset", "fall"):
                s = -v - hc[k]
            else:
                s = v + hc[k]
            out.append((kind, k, s - eta * M, M, s))
        for k in range(self.n):
            if k in skip:
                continue
            tag = "const-" if self.c.nm[k] in self.constant else ""
            for lo, M in self.on[k]:
                s = self.num(lo) - hc[k]
                out.append((tag + "on", k, s - eta * self.num(M), self.num(M), s))
            for hi, M in self.off[k]:
                s = hc[k] - self.num(hi)
                out.append((tag + "off", k, s - eta * self.num(M), self.num(M), s))
        out.append(("hc>0", -1, min(hc.values()), 0 * min(hc.values()), min(hc.values())))
        return out

    def result(self):
        sl = self.slacks(self.hc)
        kinds = {}
        for kind, k, s, M, _ in sl:
            if kind not in kinds or s < kinds[kind][0]:
                kinds[kind] = (s, self.c.nm[k] if k >= 0 else "-")
        ok = all(s > 0 for _, _, s, _, _ in sl)
        win = min(self.window.values()) if self.window else None
        return dict(ok=ok, window=win, kinds=kinds, min_slack=min(s for _, _, s, _, _ in sl),
                    constant=list(self.constant), stats=self.stats)


class StrictFloat(_Strict):
    def __init__(self, c):
        self.c, self.n = c, len(c.nm)
        self.steps = list(c.steps)
        self.E = c.E

    def hpar(self, k, lat, h):
        return h * float(self.c.AX[self.c.lat[k]] @ self.c.AX[lat])

    def hmag(self, h):
        return abs(h)

    def num(self, v):
        return v

    def num_frozen(self):
        return self.c.frozen

    def pick(self, lo, hi):
        return (lo + hi) / 2

    def bounds(self, k, hp, hm, before, after, lat, fixed, wide):
        c = self.c
        lo = hi = hp
        M = hm
        for j in range(self.n):
            if j == k:
                continue
            Jkj = c.J[k, j]
            M += abs(Jkj)
            if j in fixed:
                lo += Jkj * fixed[j]; hi += Jkj * fixed[j]
            elif c.is_input(j) or c.lat[j] != lat:
                v = Jkj * (2 * before[j] - 1); lo += v; hi += v
            elif j in wide:
                lo -= abs(Jkj); hi += abs(Jkj)
            else:
                a, b = Jkj * (2 * before[j] - 1), Jkj * (2 * after[j] - 1)
                lo += min(a, b); hi += max(a, b)
        return lo, hi, M


class StrictExact(_Strict, ExactCert):
    def __init__(self, c, angles, geometry="dyadic"):
        ExactCert.__init__(self, c, angles, geometry)

    def hpar(self, k, lat, h):
        v = h * self.hdot[(self.c.lat[k], lat)][0] * SC
        assert v.denominator == 1
        return int(v)

    def hmag(self, h):
        v = abs(h) * SC
        assert v.denominator == 1
        return int(v)

    def num(self, v):
        return Fr(v, SC) if isinstance(v, int) else v

    def num_frozen(self):
        return self.frozen

    def pick(self, lo, hi):
        """rational strictly inside (lo, hi), closest to the midpoint, grids 1e-3/1e-6/1e-9 (= synth_hc)"""
        mid = (lo + hi) / 2
        for e in (3, 6, 9):
            g = Fr(1, 10 ** e)
            base = round(mid / g)
            cand = sorted((base + d for d in range(-2, 3)), key=lambda m: abs(m * g - mid))
            ok = [m * g for m in cand if lo < m * g < hi]
            if ok:
                return ok[0]
        return mid

    def bounds(self, k, hp, hm, before, after, lat, fixed, wide):
        c = self.c
        lo = hi = hp
        M = hm
        Jl, Jh = self.Jl[k], self.Jh[k]
        for j in range(self.n):
            if j == k:
                continue
            a, b = Jl[j], Jh[j]
            M += max(abs(a), abs(b))
            if j in fixed:
                s = fixed[j]
            elif c.is_input(j) or c.lat[j] != lat:
                s = 2 * int(before[j]) - 1
            else:
                sb, sa = 2 * int(before[j]) - 1, 2 * int(after[j]) - 1
                if sb != sa or j in wide:
                    lo += min(a, -b); hi += max(b, -a)
                    continue
                s = sb
            if s == 1:
                lo += a; hi += b
            else:
                lo -= b; hi -= a
        return lo, hi, M

    def max_eta_strict(self):
        if self.stats["nonmono"]:
            return None, "not certified (non-monotone islands)"
        sl = self.slacks(self.hc)
        if any(s <= 0 for _, _, s, _, _ in sl):
            return None, "slack <= 0"
        e = min(s / M for _, _, s, M, _ in sl if M > 0)
        mag = 0
        while e * 10 ** mag < 100:
            mag += 1
        e = Fr(floor_int(e * 10 ** mag), 10 ** mag)
        assert all(s > 0 for _, _, s, _, _ in self.slacks(self.hc, e)), "eta re-verification failed"
        return e, "ok"


def strict_float(c, fix=(True, True, True), hc_override=None):
    return StrictFloat(c).collect(fix).synth(hc_override)


def strict_exact(c, angles, geometry="dyadic", fix=(True, True, True), hc_override=None):
    return StrictExact(c, angles, geometry).collect(fix).synth(hc_override)


def old_float(c):
    r = c.run_certified()
    return r, all(float(v) > 0 for v in r.values())


# ---------------------------------------------------------------- simulator over EVERY flip order

def all_orders(c, hc, assign, cap=500000):
    """every sequence of single flips with positive excess, per field step; returns
    (index of the first step with a wrong terminal state or None, largest terminal-state count)"""
    n = len(c.nm)
    U = np.array([c.AX[l] for l in c.lat])
    hc = np.asarray(hc, float)
    tr = c.ideal_trace(assign)
    cur = {tuple(int(x) for x in 2 * c.initial(tr) - 1)}
    width = 1
    for t, (lat, h) in enumerate(c.steps):
        base = U @ (h * c.AX[lat])
        term, seen, stack = set(), set(cur), list(cur)
        while stack:
            s = stack.pop()
            sv = np.array(s, float)
            ex = -sv * (base + c.J @ sv) - hc
            pos = np.nonzero(ex > 0)[0]
            if len(pos) == 0:
                term.add(s); continue
            for i in pos:
                s2 = list(s); s2[i] = -s2[i]; s2 = tuple(s2)
                if s2 not in seen:
                    seen.add(s2); stack.append(s2)
            assert len(seen) < cap
        ideal = tuple(int(x) for x in 2 * tr[t] - 1)
        width = max(width, len(term))
        if any(x != ideal for x in term):
            return t, width
        cur = term
    return None, width


def wrong_any_order(c, hc):
    bad = 0
    for b in itertools.product((0, 1), repeat=len(c.inputs)):
        t, _ = all_orders(c, hc, dict(zip(c.inputs, b)))
        bad += t is not None
    return bad, 2 ** len(c.inputs)


def hc_array(S):
    return [float(S.hc[k]) for k in range(S.n)]


# ---------------------------------------------------------------- crafted counter-examples

class ClockedStart(ClockedInit):
    """initial state with chosen islands of ANY class at +1 (a design choice of the input)"""

    def _start(self, src_vals):
        v = np.zeros(len(self.nm), int)
        for k in range(len(self.nm)):
            if self.is_input(k):
                v[k] = src_vals[k]
            elif self.nm[k] in self.init_one:
                v[k] = 1
        return v


def craft_gap1():
    """B island k claims 'always 0' but reads a frozen A input at 0.75 in the copy direction;
    alpha 0.06 so that off (E + J) lies above the reset bound (R - J): no hc exists. A separate
    NOT chain keeps the float window finite."""
    c = cg.new(alpha=0.06)
    c.add("x", "A", (0.0, 0.0))
    c.add("k", "B", cg.d(30, 0.75), fn=lambda a: 0, ins=["x"])
    c.add("z", "A", (6.0, 0.0))
    cg.chain(c, "z", 3, 0, "g")
    c.finish(cycles=3)
    return c


def craft_gap2():
    """A island k = NOT(frozen C input x) starts at +1; A is evaluated (step 2) before its first
    reset (step 5), so k must fall under +E when x = 1."""
    sched = [("B", -1.4), ("A", 1.0), ("C", -1.4), ("B", 1.0), ("A", -1.4), ("C", 1.0)]
    c = ClockedStart(alpha=0.03, E=1.0, R=1.4, angles=cg.ANG, schedule=sched)
    c.add("x", "C", (0.0, 0.0))
    c.add("k", "A", cg.d(cg.DIRS[("C", "A")][0]), fn=cg.NOT, ins=["x"])
    cg.chain(c, "k", 3, 0, "g")
    c.init_one = {"k"}
    c.finish(cycles=3)
    return c


def craft_gap3():
    """two-class square-ice clock (asi_clock defaults: alpha 0.05, R 3). Frozen V input y, H gate
    g = ID(y), H island m = ID copy of g, H island m2 = ID copy of m (same class, same phase).
    m2 sits head to tail with g (J +0.100) and side by side with m (J -0.029). When g rises
    first, m2 rises while m is still -1 (certify() only checks m2 with m AND g at -1), and the
    risen m2 pulls m below its threshold: m stays 0 although g = 1. Derived by hand from the
    three couplings; a random search finds about 1 % of layouts of this shape."""
    c = Clocked()
    c.add("y", "V", (-0.5, -0.5))
    c.add("g", "H", (0.0, 0.0), fn=cg.ID, ins=["y"])
    c.add("m", "H", (1.0, 1.2), fn=cg.ID, ins=["g"])
    c.add("m2", "H", (1.0, 0.0), fn=cg.ID, ins=["m"])
    c.finish(cycles=2)
    return c


def craft_not_copy(y, m):
    """two-class: frozen V input y, H gate g = NOT(y), H island m = NOT copy of g"""
    c = Clocked()
    c.add("y", "V", y)
    c.add("g", "H", (0.0, 0.0), fn=cg.NOT, ins=["y"])
    c.add("m", "H", m, fn=cg.NOT, ins=["g"])
    c.finish(cycles=2)
    return c


def not_copy_old(trials=3000, seed=1):
    """how often certify() passes a non-constant same-class NOT copy (random positions), and the
    largest window it gives m: the on box (source at its final value -1) equals the causality
    box (source at -1), so the window of m is <= 0 and the wrong -1 fixing stays masked"""
    rng = np.random.default_rng(seed)
    passes, built, wmax = 0, 0, -np.inf
    for _ in range(trials):
        y = tuple(np.round(rng.uniform(-1.5, 1.5, 2), 3))
        m = tuple(np.round(rng.uniform(-1.5, 1.5, 2), 3))
        try:
            c = craft_not_copy(y, m)
        except AssertionError:
            continue
        built += 1
        r, ok = old_float(c)
        passes += ok
        wmax = max(wmax, c.per_island["m"])
    return passes, built, wmax


def craft_gap3_good():
    """positive control for gap 3: same-class ID copies (head to tail) in the two-class clock"""
    c = Clocked()
    c.add("y", "V", (-0.5, 0.5))
    c.add("g", "H", (0.0, 0.0), fn=cg.NOT, ins=["y"])
    c.add("m", "H", (1.0, 0.0), fn=cg.ID, ins=["g"])
    c.add("m2", "H", (2.0, 0.0), fn=cg.ID, ins=["m"])
    c.finish(cycles=2)
    return c


def check_case(name, c, gap, angles, out, hc_override=None):
    """old passes, some flip order is wrong, strict fails (float and exact), strict without the
    fix of this gap passes; returns True if all four hold"""
    r_old, ok_old = old_float(c)
    hc_old = list(c.hc)
    wrong_old = wrong_any_order(c, hc_old)
    X_old = ExactCert(c, angles, "dyadic"); X_old.collect(); X_old.synth_hc()
    ok_old_exact = X_old.holds(X_old.hc)
    fix = [True, True, True]
    sf = strict_float(c, tuple(fix), hc_override).result()
    se = strict_exact(c, angles, "dyadic", tuple(fix), hc_override).result()
    fix[gap - 1] = False
    sf_off = strict_float(c, tuple(fix), hc_override).result()
    se_off = strict_exact(c, angles, "dyadic", tuple(fix), hc_override).result()
    allok = ok_old and wrong_old[0] > 0 and not sf["ok"] and not se["ok"] and sf_off["ok"] and se_off["ok"]
    worst = min(sf["kinds"].items(), key=lambda kv: kv[1][0])
    out(f"  {name}: old float certify passes: {ok_old} (window {float(r_old['window']):+.4f}, min slack "
        f"{min(float(v) for v in r_old.values()):+.4f}); old ExactCert passes: {ok_old_exact}")
    out(f"    wrong inputs over EVERY flip order with the old hc: {wrong_old[0]}/{wrong_old[1]}")
    out(f"    strict float: ok {sf['ok']}, worst kind {worst[0]} {float(worst[1][0]):+.4f} at {worst[1][1]}; "
        f"strict exact: ok {se['ok']}")
    out(f"    strict with only the gap-{gap} fix switched off: float ok {sf_off['ok']}, exact ok {se_off['ok']}")
    out(f"    => check can fail and is load-bearing: {allok}")
    return allok


def tests(out):
    ANG2 = {"H": 0.0, "V": 90.0}
    res = {}
    out("== tests: crafted counter-examples (each: old passes, some flip order is wrong, strict fails,"
        " strict without that one fix passes)")
    c1 = craft_gap1()
    res["gap1"] = check_case("gap 1, constant island (no hc exists)", c1, 1, cg.ANG, out)
    # same island, given the old threshold 0.9 E: strict must reject the pair (layout, hc)
    c1b = cg.new(alpha=0.03)
    c1b.add("x", "A", (0.0, 0.0)); c1b.add("k", "B", cg.d(30), fn=lambda a: 0, ins=["x"])
    c1b.add("z", "A", (6.0, 0.0)); cg.chain(c1b, "z", 3, 0, "g"); c1b.finish(cycles=3)
    res["gap1b"] = check_case("gap 1b, constant island at alpha 0.03, hc fixed at the old 0.9 E",
                              c1b, 1, cg.ANG, out, hc_override={"k": 0.9})
    S = strict_float(c1b)
    w = wrong_any_order(c1b, hc_array(S))
    out(f"    gap 1b with the strict hc of k ({S.hc[c1b.idx['k']]:.4f}): strict ok {S.result()['ok']}, "
        f"wrong over every order {w[0]}/{w[1]} (the claim 'always 0' is then true)")
    res["gap1b_strict_hc"] = S.result()["ok"] and w[0] == 0
    c2 = craft_gap2()
    res["gap2"] = check_case("gap 2, A island starting at +1 before its first reset", c2, 2, cg.ANG, out)
    c3 = craft_gap3()
    res["gap3"] = check_case("gap 3, two-class same-class ID copies (transitive causality)", c3, 3, ANG2, out)
    out(f"    the same with the 'max' order only (asi_clock simulate): wrong {c3.check()[0]}/{c3.check()[1]}"
        f" with the old hc")
    p_, b_, w_ = not_copy_old()
    out(f"  gap 3, same-class NOT copy: certify() passed {p_} of {b_} random layouts; largest window of the"
        f" NOT copy {w_:+.2e} (<= 0: on box = causality box)")
    res["gap3_not_copy_masked"] = p_ == 0 and w_ <= 1e-12
    out("== tests: positive controls (strict passes, float and exact, and every flip order is right)")
    good = [("two-class same-class ID copies (gap 3 control)", craft_gap3_good(), ANG2)]
    cc = cg.new(); cc.add("x", "A", (0, 0)); cg.chain(cc, "x", 6, 0, "g"); cc.finish(cycles=4)
    good.append(("NOT chain 6", cc, cg.ANG))
    for fn, nm in ((cg.NAND, "NAND"), (cg.NOR, "NOR")):
        c = cg.new()
        c.add("a", "A", cg.d(120)); c.add("b", "A", cg.d(300))
        c.add("g", "B", (0, 0), fn=fn, ins=["a", "b"])
        c.add("o1", "C", cg.d(0), fn=cg.NOT, ins=["g"]); c.add("o2", "C", cg.d(180), fn=cg.NOT, ins=["g"])
        cg.chain(c, "o1", 4, 0, "p"); cg.chain(c, "o2", 3, 1, "q", flip=True)
        c.finish(cycles=4)
        good.append((f"{nm} + fan-out 2 + chains", c, cg.ANG))
    for name, c, ang in good:
        S = strict_float(c); r = S.result()
        e = strict_exact(c, ang, "dyadic").result()
        w = wrong_any_order(c, hc_array(S))
        ok = r["ok"] and e["ok"] and w[0] == 0
        res["good: " + name] = ok
        out(f"  {name}: strict float ok {r['ok']} (window {float(r['window']):+.4f}), strict exact ok {e['ok']}, "
            f"wrong over every order {w[0]}/{w[1]}, same-class copies {r['stats']['same_class_copies']} => {ok}")
    out(f"== tests passed: {all(res.values())} ({sum(res.values())}/{len(res)})")
    return all(res.values())


# ---------------------------------------------------------------- the designs reported so far

def all_designs(out):
    from certify_exact import designs
    import crossover
    import compose_buffer as cb
    des, ANG = designs()
    rows = [(nm, c, ("ideal", "dyadic")) for nm, c in des]
    w1, w2 = crossover.core_classes(crossover.BEST["off"])
    c = crossover.build(np.array(crossover.BEST["P1"]), np.array(crossover.BEST["P2"]), w1, w2)
    longest = max(len(crossover.polyline(c, t)) for t in ("u", "v"))
    c.finish(cycles=longest // 3 + 2)
    rows.append(("crossing (crossover BEST)", c, ("dyadic",)))
    for Gh, lab in (("B", "x in B"), ("C", "x in C")):
        out(f"  building XOR {lab} ..."); sys.stdout.flush()
        rows.append((f"XOR, {lab}", cb.build_tree("B", Gh, *cb.XLITS, du=1, kmax=4, rule="strong",
                                                  max_cert=10, verbose=False), ("dyadic",)))
    for Gh, lab in (("B", "x in B"), ("C", "x in C")):
        out(f"  building NAND tree {lab} ..."); sys.stdout.flush()
        rows.append((f"NAND tree, {lab}", cb.build_tree("B", Gh, [("a", 0), ("b", 0)], [("c", 0), ("d", 0)],
                                                        du=1, kmax=4, rule="strong", max_cert=10,
                                                        verbose=False), ("dyadic",)))
    return rows, ANG


def run_designs(out):
    rows, ANG = all_designs(out)
    table = []
    consistent = True
    for name, c, geoms in rows:
        r_old, ok_old = old_float(c)
        Sf = strict_float(c); rf = Sf.result()
        Sf0 = strict_float(c, (False, False, False))
        # all fixes off must reproduce certify() exactly
        same_off = abs(min(Sf0.window.values()) - float(r_old["window"])) < 1e-12
        same_win = abs(rf["window"] - float(r_old["window"])) < 1e-12
        st = rf["stats"]
        out(f"== {name}: {len(c.nm)} islands, {len(c.inputs)} inputs, {len(c.steps)} steps")
        out(f"   counts: constant islands {rf['constant'] or 'none'}; evaluate steps starting at +1 "
            f"{st['eval_start_plus']} (falling {st['eval_fall']}); same-class copies {st['same_class_copies']}; "
            f"non-monotone islands {sorted(st['nonmono']) or 'none'}")
        out(f"   float: old window {float(r_old['window']):+.6f} ok {ok_old}; strict window {rf['window']:+.6f} "
            f"ok {rf['ok']}; strict min slack per kind: "
            + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(rf["kinds"].items())))
        out(f"   strict with all fixes off == certify(): {same_off}; strict window == old window: {same_win}")
        consistent &= same_off and same_win
        row = [name, len(c.nm), float(r_old["window"]), rf["window"], rf["ok"]]
        for geom in ("ideal", "dyadic"):
            if geom not in geoms:
                row += [None] * 5
                continue
            X = ExactCert(c, ANG, geom); X.collect(); X.synth_hc()
            ok0 = X.holds(X.hc)
            win_old = min(X.window.values()); eta_old = X.max_eta(X.hc) if ok0 else None
            Se = strict_exact(c, ANG, geom); re_ = Se.result()
            eta_new, why = Se.max_eta_strict()
            same = (re_["window"] == win_old and eta_new == eta_old
                    and all(Se.hc[k] == X.hc[k] for k in X.window))
            consistent &= same
            out(f"   exact [{geom}]: old window {float(win_old):+.6f} eta {eta_old} ok {ok0}; strict window "
                f"{float(re_['window']):+.6f} eta {eta_new} ({why}) ok {re_['ok']}; identical (window as Fraction, "
                f"eta, every two-sided hc): {same}")
            out(f"     strict exact min slack per kind: "
                + ", ".join(f"{k} {float(v[0]):+.4f} ({v[1]})" for k, v in sorted(re_["kinds"].items())))
            row += [win_old, eta_old, re_["window"], eta_new, re_["ok"]]
        sys.stdout.flush()
        table.append(row)
    out("")
    out("summary (old = Clocked.certify() / ExactCert; strict = this file; exact eta in units of the"
        " relative noise budget)")
    out(f"{'design':30s} {'isl':>4s} {'old float':>10s} {'strict fl':>10s} {'ok':>5s} | "
        f"{'old ideal':>10s} {'eta':>8s} {'strict':>10s} {'eta':>8s} {'ok':>5s} | "
        f"{'old dyadic':>10s} {'eta':>8s} {'strict':>10s} {'eta':>8s} {'ok':>5s}")

    def fw(x):
        return f"{float(x):+.6f}" if x is not None else "-"

    def fe(x):
        return f"{float(x):.4g}" if x is not None else "-"

    for r in table:
        name, n, ow, sw, sok = r[:5]
        s = f"{name:30s} {n:4d} {fw(ow):>10s} {fw(sw):>10s} {str(sok):>5s}"
        for g in range(2):
            wo, eo, wn, en, ok = r[5 + 5 * g: 10 + 5 * g]
            s += f" | {fw(wo):>10s} {fe(eo):>8s} {fw(wn):>10s} {fe(en):>8s} {str(ok) if ok is not None else '-':>5s}"
        out(s)
    out(f"every design unchanged and the all-fixes-off mode reproduces certify(): {consistent}")
    return consistent


def main():
    lines = []

    def out(s=""):
        print(s, flush=True); lines.append(s)

    only_tests = len(sys.argv) > 1 and sys.argv[1] == "test"
    out("certify_strict.py -- Clocked.certify() / ExactCert with the three logic gaps of round 2 closed")
    out("gap 1: constant islands compared with their threshold; gap 2: evaluate start taken from the"
        " trace (+1 start: hold or fall); gap 3: same-class copies (only monotone ID descendants fixed,"
        " non-monotone islands over the full hull)")
    out("")
    ok_t = tests(out)
    ok_d = True
    if not only_tests:
        out("")
        out("== designs reported so far")
        ok_d = run_designs(out)
        with open(OUT, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")
    sys.exit(0 if ok_t and ok_d else 1)


if __name__ == "__main__":
    main()
