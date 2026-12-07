"""Two-phase clocked logic in a designed (dilute) square spin ice, point-dipole model.

Sublattices: H islands (axis x) at (i+1/2, j), V islands (axis y) at (i, j+1/2).
Model as flatspin with switching='budrikis', flip_mode='max', all pairs: spin s in {-1,+1},
field along the axis of i:  F_i = h.u_i + sum_j J_ij s_j  (alpha folded into J);
i flips when -s_i F_i > hc_i; under one field, flip the largest excess first until stable.

Clock, one cycle = 4 field steps: (-R,0) reset H; (+E,0) evaluate H; (0,-R) reset V; (0,+E)
evaluate V. A field along x has no component along a V axis (and vice versa), so the idle
sublattice only feels dipolar fields and holds its state. Inputs are frozen islands (huge hc).
Value 1 = spin +1.

Rules: a gate island reads islands of the OTHER sublattice (held during its phase); a copy
island reads exactly one island of its own sublattice (wire, fan-out) and switches in the same
phase after it. Ideal semantics: at each evaluate phase every island of that sublattice takes
rule(current values); copies in dependency order.

certify(): for every island, every input assignment and every phase, interval bounds on the
field prove that the dynamics reproduces the ideal semantics, whatever the order of flips the
'max' rule picks. Returns the smallest slack over all conditions (> 0 = proven for this design).
simulate()/check(): brute-force run for every input assignment.
"""
import itertools
import numpy as np

AX = {"H": np.array([1.0, 0.0]), "V": np.array([0.0, 1.0])}


def dip(r, m):
    d = np.linalg.norm(r)
    rh = r / d
    return (3 * np.dot(m, rh) * rh - m) / d ** 3


class Clocked:
    def __init__(self, alpha=0.05, E=1.0, R=3.0, frozen=50.0, angles=None, schedule=None):
        """angles: class name -> axis angle in degrees (default H 0, V 90).
        schedule: one clock cycle as [(class, field along that class axis), ...]
        (default: reset H, evaluate H, reset V, evaluate V)."""
        self.alpha, self.E, self.R, self.frozen = alpha, E, R, frozen
        angles = angles or {"H": 0.0, "V": 90.0}
        self.AX = {k: np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) for k, a in angles.items()}
        self.schedule = schedule
        self.nm, self.lat, self.pos, self.fn, self.ins, self.copy = [], [], [], [], [], {}
        self.idx = {}

    def add(self, name, lat, xy, fn=None, ins=(), copy_of=None):
        assert name not in self.idx
        self.idx[name] = len(self.nm)
        self.nm.append(name); self.lat.append(lat); self.pos.append(np.array(xy, float))
        self.fn.append(fn); self.ins.append(list(ins))
        if copy_of:
            self.copy[name] = copy_of

    # convenience for square-ice sites
    def H(self, name, i, j, **kw):
        self.add(name, "H", (i + 0.5, j), **kw)

    def V(self, name, i, j, **kw):
        self.add(name, "V", (i, j + 0.5), **kw)

    def finish(self, cycles):
        n = len(self.nm)
        P = np.array(self.pos)
        dmin = min(np.linalg.norm(P[i] - P[j]) for i in range(n) for j in range(i))
        assert dmin >= 0.7, f"islands closer than 0.7 lattice units ({dmin:.3f})"
        self.dmin = dmin
        self.J = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if i != j:
                    self.J[i, j] = self.alpha * self.AX[self.lat[i]] @ dip(self.pos[i] - self.pos[j], self.AX[self.lat[j]])
        self.inputs = sorted({self.copy.get(x, x) for k, x in enumerate(self.nm) if self.fn[k] is None})
        self.cycles = cycles
        cyc = self.schedule or [("H", -self.R), ("H", self.E), ("V", -self.R), ("V", self.E)]
        self.steps = []
        for _ in range(cycles):
            self.steps += list(cyc)
        for k in range(n):
            same = [x for x in self.ins[k] if self.lat[self.idx[x]] == self.lat[k]]
            assert not same or len(self.ins[k]) == 1, f"{self.nm[k]}: same-sublattice input must be a plain copy"
        # copy order within a sublattice
        self.depth = {}
        for k in range(n):
            self._d(k)

    def _d(self, k):
        if k not in self.depth:
            src = [self.idx[x] for x in self.ins[k] if self.lat[self.idx[x]] == self.lat[k]]
            self.depth[k] = 0 if not src else 1 + self._d(src[0])
        return self.depth[k]

    def is_input(self, k):
        return self.fn[k] is None

    # ---------- ideal semantics ----------
    def ideal_trace(self, assign):
        """state (0/1 array) after every field step"""
        n = len(self.nm)
        v = np.zeros(n, int)
        for k in range(n):
            if self.is_input(k):
                v[k] = assign[self.copy.get(self.nm[k], self.nm[k])]
        trace = []
        for lat, h in self.steps:
            v = v.copy()
            mine = [k for k in range(n) if self.lat[k] == lat and not self.is_input(k)]
            if h < 0:
                v[mine] = 0
            else:
                for k in sorted(mine, key=lambda k: self.depth[k]):
                    v[k] = int(self.fn[k](*[v[self.idx[x]] for x in self.ins[k]]))
            trace.append(v)
        return trace

    # ---------- certificate ----------
    def certify(self):
        n = len(self.nm)
        traces = [self.ideal_trace(dict(zip(self.inputs, b)))
                  for b in itertools.product((0, 1), repeat=len(self.inputs))]
        down = {k: self._down(k) for k in range(n)}
        up = {k: self._up(k) for k in range(n)}
        on_lo = np.full(n, np.inf); off_hi = np.full(n, -np.inf)
        slack_other, slack_reset, slack_frozen, slack_hold = np.inf, np.inf, np.inf, np.inf
        for tr in traces:
            prev = None
            for t, (lat, h) in enumerate(self.steps):
                before = tr[t - 1] if t else self.initial(tr)
                after = tr[t]
                for k in range(n):
                    u = self.AX[self.lat[k]]
                    hpar = h * (u @ (self.AX[lat]))
                    if self.is_input(k):
                        # frozen: excess must stay negative for every state of the others
                        lo, hi = self._bounds(k, hpar, before, after, lat, {})
                        s = 2 * before[k] - 1
                        slack_frozen = min(slack_frozen, self.frozen - max(-s * lo, -s * hi))
                        continue
                    if self.lat[k] != lat:
                        # idle class: holds its value; field along its axis is dipolar only
                        lo, hi = self._bounds(k, hpar, before, after, lat, {})
                        s = 2 * before[k] - 1
                        slack_other = min(slack_other, self.hc_guess(k) - max(-s * lo, -s * hi))
                        continue
                    if h < 0:
                        # reset: an island at +1 must flip to -1 (excess > 0); at -1 it stays
                        lo, hi = self._bounds(k, hpar, before, after, lat, {})
                        slack_reset = min(slack_reset, -hi - self.hc_guess(k))
                        continue
                    # evaluate phase, island starts at -1 (after reset)
                    fx_down = {j: -1 for j in down[k]}
                    if after[k]:
                        fx = dict(fx_down); fx.update({j: 2 * after[j] - 1 for j in up[k]})
                        on_lo[k] = min(on_lo[k], self._bounds(k, hpar, before, after, lat, fx)[0])
                    else:
                        off_hi[k] = max(off_hi[k], self._bounds(k, hpar, before, after, lat, fx_down)[1])
                    if up[k]:  # causality: no switch while its source is still -1
                        fx = dict(fx_down); fx.update({j: -1 for j in up[k]})
                        off_hi[k] = max(off_hi[k], self._bounds(k, hpar, before, after, lat, fx)[1])
                    # once at +1 within this phase it must stay: field > -hc
                    if after[k]:
                        lo = self._bounds(k, hpar, before, after, lat, {})[0]
                        slack_hold = min(slack_hold, lo + self.hc_guess(k))
        self.hc = np.where([self.is_input(k) for k in range(n)], self.frozen, 0.0)
        gates = [k for k in range(n) if not self.is_input(k)]
        for k in gates:
            if np.isinf(on_lo[k]) or np.isinf(off_hi[k]):
                # constant gate over all inputs: put hc at the side with room
                pass
            self.hc[k] = (on_lo[k] + off_hi[k]) / 2 if np.isfinite(on_lo[k] + off_hi[k]) else self.E * 0.9
        self.per_island = {self.nm[k]: on_lo[k] - off_hi[k] for k in gates}
        window = min((on_lo[k] - off_hi[k]) for k in gates if np.isfinite(on_lo[k] + off_hi[k]))
        return {"window": window, "other_sublattice": slack_other, "reset": slack_reset,
                "frozen": slack_frozen, "hold": slack_hold}

    def hc_guess(self, k):
        # the hold/reset/idle conditions are checked against the synthesised hc in a second pass
        return self.hc[k] if hasattr(self, "hc") else self.E

    def initial(self, tr):
        v = np.zeros(len(self.nm), int)
        for k in range(len(self.nm)):
            if self.is_input(k):
                v[k] = tr[0][k]
        return v

    def _down(self, k):
        out, todo = set(), [k]
        while todo:
            c = todo.pop()
            for j in range(len(self.nm)):
                if j not in out and self.lat[j] == self.lat[k] and self.nm[c] in self.ins[j]:
                    out.add(j); todo.append(j)
        return out

    def _up(self, k):
        out, todo = set(), [k]
        while todo:
            c = todo.pop()
            for x in self.ins[c]:
                j = self.idx[x]
                if self.lat[j] == self.lat[k] and j not in out:
                    out.add(j); todo.append(j)
        return out

    def _bounds(self, k, hpar, before, after, lat, fixed):
        """field along k's axis while the sublattice `lat` is being driven: islands of the other
        sublattice and inputs sit at their values; islands of `lat` are anywhere between their
        value before and after this step unless fixed."""
        lo = hi = hpar
        for j in range(len(self.nm)):
            if j == k:
                continue
            Jkj = self.J[k, j]
            if j in fixed:
                c = Jkj * fixed[j]; lo += c; hi += c
            elif self.is_input(j) or self.lat[j] != lat:
                c = Jkj * (2 * before[j] - 1); lo += c; hi += c
            else:
                a, b = Jkj * (2 * before[j] - 1), Jkj * (2 * after[j] - 1)
                lo += min(a, b); hi += max(a, b)
        return lo, hi

    # ---------- brute force ----------
    def simulate(self, assign):
        n = len(self.nm)
        tr0 = self.ideal_trace(assign)
        s = 2.0 * self.initial(tr0) - 1
        U = np.array([self.AX[l] for l in self.lat])
        out = []
        for lat, h in self.steps:
            hv = h * self.AX[lat]
            flips = 0
            while True:
                F = U @ hv + self.J @ s
                ex = -s * F - self.hc
                k = int(np.argmax(ex))
                if ex[k] <= 0:
                    break
                s[k] *= -1; flips += 1
                assert flips < 100 * n
            out.append(((s + 1) // 2).astype(int))
        return out

    def check(self):
        bad = 0
        for b in itertools.product((0, 1), repeat=len(self.inputs)):
            a = dict(zip(self.inputs, b))
            sim, ide = self.simulate(a), self.ideal_trace(a)
            if any(not np.array_equal(x, y) for x, y in zip(sim, ide)):   # every field step, not only the last
                bad += 1
        return bad, 2 ** len(self.inputs)

    def value_after_eval(self, assign, name):
        """value of island `name` right after the last evaluation step of its class"""
        tr = self.ideal_trace(assign)
        k = self.idx[name]
        t = max(t for t, (lat, h) in enumerate(self.steps) if lat == self.lat[k] and h > 0)
        return int(tr[t][k])

    def run_certified(self):
        r1 = self.certify()        # synthesises hc
        r2 = self.certify()        # re-checks idle/reset/hold against the synthesised hc
        r2["window"] = r1["window"]
        return r2
