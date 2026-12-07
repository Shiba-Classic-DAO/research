"""Rigorous re-check of the float certificate of asi_clock.Clocked.certify().

What is certified, exactly
--------------------------
The design is the finished Clocked object, read as an exact object:

* positions, two readings, each certified separately:
  "ideal"  -- the intended lattice: every coordinate snapped to the unique a + b sqrt(3) with
              a, b in Z/2 within 1e-12 of the float (unit hops at multiples of 30 degrees);
  "dyadic" -- the binary64 coordinates c.pos as exact dyadic rationals (what was simulated);
* axes: the EXACT unit vectors of the class angles (multiples of 30 degrees only), with
  components in Q(sqrt 3), e.g. 60 deg -> (1/2, sqrt(3)/2); not the float c.AX;
* alpha, E, R, frozen, the field values of the schedule: the decimal literals, read as
  rationals (1.4 -> 7/5, 0.03 -> 3/100);
* thresholds hc: rationals on a 10^-3 grid (10^-6 if the window is too narrow), chosen in this
  file from the exact bounds, inside (off_hi, on_lo) and as close as possible to the midpoint.

Arithmetic: J_ij = alpha [3 (u_i.r)(u_j.r) - (u_i.u_j) r^2] / r^5 with r = p_i - p_j. r^2 and
the numerator are exact elements A + B sqrt(3) of Q(sqrt 3) (B = 0 for dyadic positions);
sqrt(3) and sqrt of the r^2 endpoints are enclosed by integer square roots at 2^-200; the quotient is enclosed by interval
division and then rounded OUTWARD (floor / ceil) to integers in units of 10^-30. Every later
operation is integer addition, so nothing else rounds. h.u_k is exact (h times 1, 1/2 or -1/2).

The conditions are those of Clocked.certify(), unchanged; the combinatorial parts (ideal
traces, initial state, the up/down sets, the schedule) are taken from the Clocked object itself.
Every bound is an outward enclosure: a lower bound on the field over every state the island can
see during the step, for any flip order, is never larger than the true minimum, and vice versa.

Noise budget eta: every coupling J_kj may be J_kj (1 + d_kj) and the external field vector h
may be any vector within eta |h| of the nominal one (amplitude AND direction), |d_kj| <= eta,
independently for every pair and every step. The field on island k then moves by at most
eta (|h| + sum_j |J_kj|). Thresholds are not perturbed. With hc fixed, every slack is linear in
eta; the largest eta is computed in closed form, rounded DOWN to three significant digits and
then re-verified with exact rational arithmetic. Independent per-pair noise makes J
asymmetric; that is fine: termination of a step follows from the box invariant itself (each
driven island flips at most once, the others never), not from an energy function.

Not covered: islands outside the layout (far field) and any other physics than the point-dipole
parallel-threshold model.
"""
import itertools
import sys
from fractions import Fraction as Fr
from math import isqrt

import numpy as np

SC = 10 ** 30                     # integer unit: 10^-30
SQ_BITS = 200                     # precision of the sqrt enclosures


# ---------- exact helpers ----------

def sqrt_encl(q):
    """rational enclosure [lo, hi] of sqrt(q) for a rational q >= 0"""
    q = Fr(q)
    assert q >= 0
    s4 = 4 ** SQ_BITS
    m_lo = (q.numerator * s4) // q.denominator
    m_hi = -((-q.numerator * s4) // q.denominator)
    lo = isqrt(m_lo)
    hi = isqrt(m_hi)
    if hi * hi < m_hi:
        hi += 1
    d = 2 ** SQ_BITS
    lo, hi = Fr(lo, d), Fr(hi, d)
    assert lo * lo <= q <= hi * hi and lo >= 0
    return lo, hi


SQ3 = sqrt_encl(3)

# component c of an exact unit vector as (a, b) meaning a + b sqrt(3)


def _cos30(deg):
    """cos(deg) for deg a multiple of 30, as (a, b) = a + b sqrt 3"""
    deg %= 360
    sign = 1
    if deg > 180:
        deg = 360 - deg
    if deg > 90:
        deg = 180 - deg
        sign = -1
    if deg == 30:
        return (Fr(0), Fr(sign, 2))
    if deg == 60:
        return (Fr(sign, 2), Fr(0))
    return {0: (Fr(sign), Fr(0)), 90: (Fr(0), Fr(0))}[deg]


def exact_axis(deg):
    assert float(deg).is_integer() and int(deg) % 30 == 0, f"angle {deg} is not a multiple of 30"
    deg = int(deg)
    return (_cos30(deg), _cos30(deg - 90))      # (cos, sin)


def qmul(x, y):
    """(a1 + b1 s)(a2 + b2 s), s = sqrt 3"""
    return (x[0] * y[0] + 3 * x[1] * y[1], x[0] * y[1] + x[1] * y[0])


def qadd(x, y):
    return (x[0] + y[0], x[1] + y[1])


def qscale(x, r):
    return (x[0] * r, x[1] * r)


def qdot(u, v):
    return qadd(qmul(u[0], v[0]), qmul(u[1], v[1]))


def q_encl(x):
    """rational enclosure of a + b sqrt 3"""
    a, b = x
    ends = (a + b * SQ3[0], a + b * SQ3[1])
    return min(ends), max(ends)


def exact_rational(x):
    """a decimal parameter as the rational it is written as (1.4 -> 7/5)"""
    return Fr(repr(float(x)))


def snap(x, tol=1e-12, bmax=200):
    """the unique a + b sqrt 3 with a, b in Z/2 within tol of the float x (asserted unique)"""
    hits = []
    for b2 in range(-bmax, bmax + 1):
        b = Fr(b2, 2)
        a = Fr(round(2 * (x - float(b) * 3 ** 0.5)), 2)
        lo, hi = q_encl((a, b))
        if abs(float(lo) - x) < tol and abs(float(hi) - x) < tol:
            hits.append((a, b))
    assert len(hits) == 1, f"coordinate {x!r}: {len(hits)} candidates on the Z/2 + Z/2 sqrt 3 grid"
    return hits[0]


def floor_int(q):
    return q.numerator // q.denominator


def ceil_int(q):
    return -((-q.numerator) // q.denominator)


# ---------- the exact certificate ----------

class ExactCert:
    def __init__(self, c, angles, geometry="ideal"):
        self.c = c
        n = len(c.nm)
        self.n = n
        self.alpha = exact_rational(c.alpha)
        self.E = exact_rational(c.E)
        self.frozen = exact_rational(c.frozen)
        self.ax = {k: exact_axis(a) for k, a in angles.items()}
        for k, u in self.ax.items():
            assert qdot(u, u) == (1, 0), f"axis {k} is not a unit vector"
        self.geometry = geometry
        if geometry == "ideal":
            # every coordinate snapped to a + b sqrt 3 with a, b in Z/2 (unit hops at multiples of 30 deg)
            self.pos = [(snap(float(p[0])), snap(float(p[1]))) for p in c.pos]
        else:
            # the binary64 coordinates as exact dyadic rationals
            self.pos = [((Fr(float(p[0])), Fr(0)), (Fr(float(p[1])), Fr(0))) for p in c.pos]
        self.steps = [(lat, exact_rational(h)) for lat, h in c.steps]
        # J as integer intervals in units of 10^-30
        self.Jl = [[0] * n for _ in range(n)]
        self.Jh = [[0] * n for _ in range(n)]
        for i in range(n):
            ui = self.ax[c.lat[i]]
            for j in range(n):
                if i == j:
                    continue
                uj = self.ax[c.lat[j]]
                rv = (qadd(self.pos[i][0], qscale(self.pos[j][0], -1)),
                      qadd(self.pos[i][1], qscale(self.pos[j][1], -1)))
                r2 = qdot(rv, rv)                                           # exact in Q(sqrt 3)
                r2_lo, r2_hi = q_encl(r2)
                assert r2_lo > 0
                uir, ujr = qdot(ui, rv), qdot(uj, rv)
                uu = qdot(ui, uj)
                num = qadd(qscale(qmul(uir, ujr), 3), qscale(qmul(uu, r2), -1))   # A + B sqrt 3, exact
                n_lo, n_hi = q_encl(num)
                d_lo = r2_lo * r2_lo * sqrt_encl(r2_lo)[0]                  # r^5 enclosure, > 0
                d_hi = r2_hi * r2_hi * sqrt_encl(r2_hi)[1]
                cand = [n_lo / d_lo, n_lo / d_hi, n_hi / d_lo, n_hi / d_hi]
                lo, hi = self.alpha * min(cand), self.alpha * max(cand)
                self.Jl[i][j] = floor_int(lo * SC)
                self.Jh[i][j] = ceil_int(hi * SC)
        self.hdot = {(a, b): qdot(self.ax[a], self.ax[b]) for a in self.ax for b in self.ax}
        for v in self.hdot.values():
            assert v[1] == 0, "h.u must be rational for multiples of 60 degrees"

    def J_check(self):
        """largest |exact midpoint - float c.J| and the largest enclosure width (both as floats)"""
        dev = wid = 0.0
        for i in range(self.n):
            for j in range(self.n):
                if i != j:
                    mid = (self.Jl[i][j] + self.Jh[i][j]) / 2 / SC
                    dev = max(dev, abs(mid - self.c.J[i, j]))
                    wid = max(wid, (self.Jh[i][j] - self.Jl[i][j]) / SC)
        return dev, wid

    def bounds(self, k, hpar_int, hmag_int, before, after, lat, fixed):
        """same box as Clocked._bounds, outward: returns (lo, hi, M), all ints (10^-30 units).
        M = |h| + sum_j max|J_kj| is the noise sensitivity."""
        c = self.c
        lo = hi = hpar_int
        M = hmag_int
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
                if sb != sa:          # hull of both spin values
                    lo += min(a, -b); hi += max(b, -a)
                    continue
                s = sb
            if s == 1:
                lo += a; hi += b
            else:
                lo -= b; hi -= a
        return lo, hi, M

    def collect(self):
        """walk the same loops as Clocked.certify(); store every condition independent of hc"""
        c, n = self.c, self.n
        traces = [c.ideal_trace(dict(zip(c.inputs, bits)))
                  for bits in itertools.product((0, 1), repeat=len(c.inputs))]
        down = {k: c._down(k) for k in range(n)}
        up = {k: c._up(k) for k in range(n)}
        self.same_class_copies = sum(1 for k in range(n) if up[k] or down[k])
        self.on = {k: [] for k in range(n)}      # (lo, M)
        self.off = {k: [] for k in range(n)}     # (hi, M)
        self.cond = []                           # (kind, k, value, M)
        self.memoryless_violations = 0
        for tr in traces:
            for t, (lat, h) in enumerate(self.steps):
                before = tr[t - 1] if t else c.initial(tr)
                after = tr[t]
                hmag = abs(h) * SC
                assert hmag.denominator == 1
                hmag = int(hmag)
                for k in range(n):
                    hp = h * self.hdot[(c.lat[k], lat)][0] * SC
                    assert hp.denominator == 1
                    hp = int(hp)
                    s = 2 * int(before[k]) - 1
                    if c.is_input(k):
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, {})
                        self.cond.append(("frozen", k, -lo if s == 1 else hi, M))   # worst excess + hc
                        continue
                    if c.lat[k] != lat:
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, {})
                        self.cond.append(("idle", k, -lo if s == 1 else hi, M))
                        continue
                    if h < 0:
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, {})
                        self.cond.append(("reset", k, hi, M))
                        continue
                    # evaluate: certify() assumes the island starts at -1; check it
                    if before[k] != 0:
                        self.memoryless_violations += 1
                    fx_down = {j: -1 for j in down[k]}
                    if after[k]:
                        fx = dict(fx_down); fx.update({j: 2 * int(after[j]) - 1 for j in up[k]})
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, fx)
                        self.on[k].append((lo, M))
                    else:
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, fx_down)
                        self.off[k].append((hi, M))
                    if up[k]:
                        fx = dict(fx_down); fx.update({j: -1 for j in up[k]})
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, fx)
                        self.off[k].append((hi, M))
                    if after[k]:
                        lo, hi, M = self.bounds(k, hp, hmag, before, after, lat, {})
                        self.cond.append(("hold", k, lo, M))

    def synth_hc(self, grid_exp=3):
        """rational hc per gate island, strictly inside (off_hi, on_lo), closest to the midpoint"""
        c = self.c
        self.hc = {}
        self.constant = []
        self.window = {}
        for k in range(self.n):
            if c.is_input(k):
                self.hc[k] = self.frozen
                continue
            on = min((v for v, _ in self.on[k]), default=None)
            off = max((v for v, _ in self.off[k]), default=None)
            if on is None or off is None:
                # certify() puts 0.9 E here and never checks it; we keep the value and DO check
                self.constant.append(c.nm[k])
                self.hc[k] = Fr(9, 10) * self.E
                continue
            self.window[k] = Fr(on - off, SC)
            mid = Fr(on + off, 2 * SC)
            for e in (grid_exp, 6, 9):
                g = Fr(1, 10 ** e)
                base = round(mid / g)
                cand = sorted((base + d for d in range(-2, 3)), key=lambda m: abs(m * g - mid))
                ok = [m * g for m in cand if Fr(off, SC) < m * g < Fr(on, SC)]
                if ok:
                    self.hc[k] = ok[0]
                    break
            else:
                self.hc[k] = mid          # window too narrow or negative: the check will fail

    def slacks(self, hc, eta=Fr(0)):
        """every condition as an exact rational slack (> 0 required) at noise level eta"""
        out = []
        for kind, k, v, M in self.cond:
            v, M = Fr(v, SC), Fr(M, SC)
            hk = hc[k]
            if kind in ("frozen", "idle"):
                s = hk - v
            elif kind == "reset":
                s = -v - hk
            else:  # hold
                s = v + hk
            out.append((kind, k, s - eta * M, M, s))
        for k in range(self.n):
            for lo, M in self.on[k]:
                s = Fr(lo, SC) - hc[k]
                out.append(("on", k, s - eta * Fr(M, SC), Fr(M, SC), s))
            for hi, M in self.off[k]:
                s = hc[k] - Fr(hi, SC)
                out.append(("off", k, s - eta * Fr(M, SC), Fr(M, SC), s))
        out.append(("hc>0", -1, min(hc.values()), Fr(0), min(hc.values())))
        return out

    def max_eta(self, hc):
        sl = self.slacks(hc)
        if any(s <= 0 for _, _, s, _, _ in sl):
            return None
        e = min(s / M for _, _, s, M, _ in sl if M > 0)
        # round down to three significant digits
        mag = 0
        while e * 10 ** mag < 100:
            mag += 1
        return Fr(floor_int(e * 10 ** mag), 10 ** mag)

    def holds(self, hc, eta=Fr(0)):
        return all(s > 0 for _, _, s, _, _ in self.slacks(hc, eta))


# ---------- designs (build lines copied from certify_gates.py / compose_nand.py) ----------

def designs():
    from certify_gates import new, chain, d, NAND, NOR, NOT, ANG
    import compose_nand
    out = []
    c = new(); c.add("x", "A", (0, 0)); chain(c, "x", 12, 0, "g"); c.finish(cycles=12 // 3 + 2)
    out.append(("NOT chain 12", c))
    for fn, nm in ((NAND, "NAND"), (NOR, "NOR")):
        c = new()
        c.add("a", "A", d(120)); c.add("b", "A", d(300))
        c.add("g", "B", (0, 0), fn=fn, ins=["a", "b"])
        c.add("o1", "C", d(0), fn=NOT, ins=["g"]); c.add("o2", "C", d(180), fn=NOT, ins=["g"])
        chain(c, "o1", 4, 0, "p"); chain(c, "o2", 3, 1, "q", flip=True)
        c.finish(cycles=4)
        out.append((f"{nm} + fan-out 2 + chains", c))
    c = compose_nand.build(3, 3, 1.7); c.finish(cycles=8)
    out.append(("NAND computed inputs 3/3/1.7", c))
    return out, ANG


def f(x, d=4):
    return f"{float(x):+.{d}f}"


def main():
    lines = []

    def p(s=""):
        print(s); lines.append(s)

    p("certify_exact.py -- exact rational / outward-rounded re-check of Clocked.certify()")
    p("couplings enclosed to 10^-30, sqrt(3) and sqrt(r^2) to 2^-200, thresholds on a 10^-3 grid")
    p("noise model: each J_kj by relative eta, field vector within eta|h| (any direction)")
    p("")
    des, ANG = designs()
    summary = []
    for name, c in des:
        r_float = c.run_certified()
        row = [name, r_float["window"]]
        for geom in ("ideal", "dyadic"):
            X = ExactCert(c, ANG, geom)
            dev, wid = X.J_check()
            X.collect()
            X.synth_hc()
            sl = X.slacks(X.hc)
            ok0 = all(s > 0 for _, _, s, _, _ in sl)
            win = min(X.window.values())
            tight = min(X.window, key=X.window.get)
            eta = X.max_eta(X.hc) if ok0 else None
            ok_eta = X.holds(X.hc, eta) if eta is not None else False
            # just above eta (by one unit in the third digit) the certificate must fail
            fail_above = None
            if eta is not None:
                step = Fr(1, eta.denominator)
                fail_above = not X.holds(X.hc, eta + step * 2)
            # mutation: move the tightest island's hc onto its on bound and onto its off bound
            on_t = Fr(min(v for v, _ in X.on[tight]), SC); off_t = Fr(max(v for v, _ in X.off[tight]), SC)
            mut1 = dict(X.hc); mut1[tight] = on_t + Fr(1, 10 ** 6)
            mut2 = dict(X.hc); mut2[tight] = off_t - Fr(1, 10 ** 6)
            mut_ok = (not X.holds(mut1)) and (not X.holds(mut2))
            # per-kind minimum slack at eta = 0
            kinds = {}
            for kind, k, s, M, _ in sl:
                if kind not in kinds or s < kinds[kind][0]:
                    kinds[kind] = (s, c.nm[k] if k >= 0 else "-")
            # float vs exact per island
            pi_dev = max(abs(float(X.window[k]) - c.per_island[c.nm[k]]) for k in X.window)
            hc_dev = max(abs(float(X.hc[k]) - c.hc[k]) for k in X.window)
            p(f"== {name} [{geom} coordinates]: {X.n} islands, {len(c.inputs)} inputs, {len(c.steps)} field steps, "
              f"{len(sl)} conditions")
            p(f"   J: max |exact mid - float| = {dev:.2e}, max enclosure width = {wid:.2e}")
            p(f"   same-class copy islands (up/down non-empty): {X.same_class_copies}; "
              f"evaluate steps with before != 0: {X.memoryless_violations}; "
              f"constant islands (excluded from float window): {X.constant or 'none'}")
            p(f"   window  float {f(r_float['window'])}   exact (lower bound) {f(win, 6)}   "
              f"tightest {c.nm[tight]}; max |per-island float - exact| = {pi_dev:.1e}")
            p(f"   float slacks: " + ", ".join(f"{k} {f(v, 3)}" for k, v in r_float.items() if k != "window"))
            p(f"   exact slacks at eta=0 with rational hc: " +
              ", ".join(f"{k} {f(v[0], 4)} ({v[1]})" for k, v in sorted(kinds.items())))
            p(f"   all conditions > 0 at eta = 0: {ok0}; max |hc exact - hc float| = {hc_dev:.1e}")
            p(f"   max eta (3 sig. digits, rounded down) = {float(eta) if eta is not None else None}; "
              f"re-verified exactly at that eta: {ok_eta}; fails at eta + 2 units: {fail_above}")
            p(f"   mutation (tightest hc moved onto its on / off bound) detected: {mut_ok}")
            p("   hc (exact rationals): " + ", ".join(f"{c.nm[k]}={X.hc[k]}" for k in sorted(X.window)))
            p("")
            row += [win, eta, ok0 and ok_eta]

        summary.append(row)
    p("summary (ideal = coordinates in Z/2 + Z/2 sqrt 3, the intended lattice; dyadic = the binary64 coordinates)")
    p(f"{'design':32s} {'float window':>13s} {'ideal window':>13s} {'ideal eta':>10s} {'ok':>5s} {'dyadic window':>14s} {'dyadic eta':>11s} {'ok':>5s}")
    for name, fw, ew, eta, ok, dw, deta, dok in summary:
        p(f"{name:32s} {f(fw):>13s} {f(ew, 6):>13s} {(f'{float(eta):.4g}' if eta else '-'):>10s} {str(ok):>5s} "
          f"{f(dw, 6):>14s} {(f'{float(deta):.4g}' if deta else '-'):>11s} {str(dok):>5s}")
    with open("certify-exact-2026-12-07.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
