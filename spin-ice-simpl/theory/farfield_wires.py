"""Wire-pitch far-field lemma (farfield_wires.md): exact bound, required pitch per design,
brute-force checks on concrete layouts, and mutations that must make the checks fail.

Bound (proved in farfield_wires.md), for an island i of a certified window:

    T(i) <= T_rel + T_far
    T_rel = q * (2 alpha / kappa^3) * Z(n0),     Z(n0) = sum_{n >= n0} n^-3 <= 1 / (2 (n0 - 1/2)^2)
    T_far = 32 alpha m / P^3,                    m <= b * ceil(P / kappa)

q = number of related wire ends leaving the certified window, n0 = depth of i (in hops) inside
the window along each of them, kappa = chord-arc constant of the wires, P = pitch, b = number of
wires an open disk of radius P/2 can meet (b = 1 for pure wires at pitch P).

All bounds and the pitch table are computed in exact rational arithmetic (fractions.Fraction).
The brute-force sums are floating point (they are measurements, not proofs).

Run from theory/:  python farfield_wires.py
Writes farfield-wires-2026-12-08.txt next to this file.
"""
import inspect
import math
import os
import re
from fractions import Fraction as Fr

import numpy as np
from scipy.spatial import cKDTree

ALPHA = Fr(3, 100)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "farfield-wires-2026-12-08.txt")
LINES = []


def p(s=""):
    print(s)
    LINES.append(s)


def ceil_fr(x):
    x = Fr(x)
    return -((-x.numerator) // x.denominator)


# ------------------------------------------------------------------ bounds (exact)
def Z_up(n0, extra=64):
    """rational upper bound on sum_{n >= n0} n^-3: exact partial sum to N-1, then the
    midpoint-convexity tail 1/(2 (N - 1/2)^2)"""
    N = n0 + extra
    return sum(Fr(1, n ** 3) for n in range(n0, N)) + Fr(1, 2) / Fr(2 * N - 1, 2) ** 2


def T_rel(q, n0, kappa, alpha=ALPHA, scale=1):
    if q == 0 or n0 is None:
        return Fr(0)
    return Fr(scale) * q * 2 * alpha / Fr(kappa) ** 3 * Z_up(n0)


def m_wire(P, kappa, b=1):
    """islands in an open disk of radius P/2: at most b wires, each at most ceil(P/kappa)"""
    return b * ceil_fr(Fr(P) / Fr(kappa))


def m_env(P, kappa, b=1):
    """monotone envelope of m_wire (used for the pitch search, so that bisection is valid)"""
    return b * (Fr(P) / Fr(kappa) + 1)


def T_far_rho(P, m, rho, alpha=ALPHA, scale=1):
    """general form: 2 alpha * 2 m / (rho^2 (P - rho)), 0 < rho <= P/2, m = max per open rho-disk"""
    P, rho = Fr(P), Fr(rho)
    assert 0 < rho <= P / 2
    return Fr(scale) * 2 * alpha * 2 * Fr(m) / (rho ** 2 * (P - rho))


def T_far(P, m, alpha=ALPHA, scale=1):
    return T_far_rho(P, m, Fr(P) / 2, alpha, scale)


def P_min(eta, q, n0, kappa, b, step=Fr(1, 10)):
    """smallest P on the grid step*N with T_rel + T_far(envelope) <= eta; None if T_rel >= eta"""
    rel = T_rel(q, n0, kappa)
    if rel >= eta:
        return None, rel
    tot = lambda P: rel + T_far(P, m_env(P, kappa, b))
    P = step
    while tot(P) > eta:
        P += step
    assert tot(P) <= eta and (P == step or tot(P - step) > eta)
    # the real m (ceil) is never above the envelope
    assert rel + T_far(P, m_wire(P, kappa, b)) <= tot(P)
    return P, rel


# ------------------------------------------------------------------ exact kappa of the NOT chain
def q3_mul(x, y):
    return (x[0] * y[0] + 3 * x[1] * y[1], x[0] * y[1] + x[1] * y[0])


def q3_sign(x):
    """sign of a + b sqrt(3), exact"""
    a, b = x
    if a >= 0 and b >= 0:
        return 0 if a == 0 and b == 0 else 1
    if a <= 0 and b <= 0:
        return -1
    if a > 0:
        return 1 if a * a > 3 * b * b else (0 if a * a == 3 * b * b else -1)
    return 1 if 3 * b * b > a * a else (0 if a * a == 3 * b * b else -1)


def chain_kappa_exact(nmax=120):
    """NOT chain of certify_gates.chain(..., dir 0): hops repeat at -60, 0, -30 degrees (measured
    from the built chain below). Returns (min over n of |sum of n hops|^2 / n^2 as float,
    exact check that |.|^2 >= (3/4) n^2 for every start phase and n <= nmax, equality cases)."""
    h = Fr(1, 2)
    hops = [((h, 0), (0, -h)),       # -60 deg: (1/2, -sqrt3/2)
            ((Fr(1), 0), (Fr(0), 0)),  # 0 deg
            ((0, h), (-h, 0))]        # -30 deg: (sqrt3/2, -1/2)
    ok, eq, worst = True, [], 10.0
    for ph in range(3):
        x, y = (Fr(0), Fr(0)), (Fr(0), Fr(0))
        for n in range(1, nmax + 1):
            hx, hy = hops[(ph + n - 1) % 3]
            x = (x[0] + hx[0], x[1] + hx[1])
            y = (y[0] + hy[0], y[1] + hy[1])
            d2 = tuple(a + b for a, b in zip(q3_mul(x, x), q3_mul(y, y)))
            diff = (d2[0] - Fr(3, 4) * n * n, d2[1])
            s = q3_sign(diff)
            if s < 0:
                ok = False
            if s == 0:
                eq.append((ph, n))
            worst = min(worst, (float(d2[0]) + float(d2[1]) * math.sqrt(3)) / n ** 2)
    return math.sqrt(worst), ok, eq


def chain_hops_measured():
    from certify_gates import new, chain
    c = new(); c.add("x", "A", (0, 0)); chain(c, "x", 12, 0, "g"); c.finish(cycles=6)
    P = np.array(c.pos)
    ang = np.degrees(np.arctan2(*(np.diff(P, axis=0)[:, ::-1].T)))
    return P, [c.lat[k] for k in range(len(P))], np.round(ang, 9)


# ------------------------------------------------------------------ designs and budgets
def read_designs():
    out = []
    txt = open(os.path.join(HERE, "certify-exact-2026-12-07.txt"), encoding="utf-8").read()
    summ = txt.split("summary (")[1].splitlines()[2:]
    for ln in summ:
        m = re.match(r"(.+?)\s+[+-]\d\.\d+\s+[+-]\d\.\d+\s+([\d.]+)\s+True\s+[+-]\d\.\d+\s+([\d.]+)\s+True", ln)
        if m:
            e1, e2 = Fr(m.group(2)), Fr(m.group(3))
            out.append(("certify-exact", m.group(1).strip(), min(e1, e2)))
    assert len(out) == 4, out
    cur = None
    for ln in open(os.path.join(HERE, "compose-buffer-2026-12-07.txt"), encoding="utf-8"):
        if ln.startswith("== "):
            cur = ln
        m = re.search(r"max eta ([\d.]+), re-verified exactly: True", ln)
        if m:
            kind = "XOR3" if "XOR from three NANDs" in cur else ("NAND tree" if "two-level NAND tree" in cur else None)
            assert kind, cur
            x = re.search(r"x in ([ABC])", cur).group(1)
            out.append(("compose-buffer", f"{kind} + readout, x in {x}", Fr(m.group(1))))
    assert len(out) == 8, out
    return out


def noise_multiplier_check():
    """eta is RELATIVE: slack s >= eta * M with M = |h| + sum |J_kj| per condition. An additive far
    field F is covered by the certificate if F <= eta * min M. Measure min M and the absolute
    min slack at eta = 0 for the certify-exact designs; for the compose-buffer designs check the
    field magnitudes (|h| >= min(E, R)) from the builder defaults."""
    from certify_exact import designs, ExactCert
    des, ANG = designs()
    res = {}
    for name, c in des:
        c.run_certified()
        X = ExactCert(c, ANG, "ideal"); X.collect(); X.synth_hc()
        sl = X.slacks(X.hc)
        Ms = [M for kind, _, s, M, _ in sl if M > 0]
        smin = min(s for kind, _, s, M, _ in sl if kind != "hc>0")
        res[name] = (min(Ms), smin, X.max_eta(X.hc))
    import compose_buffer
    sig = inspect.signature(compose_buffer.new).parameters
    sig_t = inspect.signature(compose_buffer.build_tree).parameters
    E, R, Rt = sig["E"].default, sig["R"].default, sig_t["R"].default
    return res, (E, R, Rt)


# ------------------------------------------------------------------ layouts (float)
def straight(n, start, direc, axis=None):
    d = np.asarray(direc, float); d /= np.linalg.norm(d)
    pos = np.asarray(start, float) + np.arange(n)[:, None] * d
    ax = np.tile(d if axis is None else np.asarray(axis, float), (n, 1))
    return dict(pos=pos, ax=ax, closed=False)


def lay_parallel(P, half_len, nw, axis=None):
    W = [straight(2 * half_len + 1, (-half_len, k * P), (1, 0), axis) for k in range(-nw, nw + 1)]
    return W, (nw, half_len)


def lay_chains(P, nhops, nw):
    """parallel NOT chains with the measured hop pattern and class axes; offset chosen so that
    the minimum distance between chains is exactly P (searched, then asserted)"""
    from farfield import axis as cls_axis
    P0, cls, _ = chain_hops_measured()
    hop = np.diff(P0[:4], axis=0)
    pos = [np.zeros(2)]
    for k in range(nhops):
        pos.append(pos[-1] + hop[k % 3])
    pos = np.array(pos); pos -= pos[len(pos) // 2]
    ax = np.array([cls_axis("ABC"[k % 3]) for k in range(len(pos))])
    v = pos[-1] - pos[0]; v /= np.linalg.norm(v)
    nrm = np.array([-v[1], v[0]])
    # smallest perpendicular offset s with min distance >= P (distance grows with s)
    tree = cKDTree(pos)
    lo, hi = 0.0, 2 * P
    for _ in range(60):
        mid = (lo + hi) / 2
        dmin = tree.query(pos[len(pos) // 4: 3 * len(pos) // 4] + mid * nrm)[0].min()
        lo, hi = (mid, hi) if dmin < P else (lo, mid)
    s = hi
    W = [dict(pos=pos + k * s * nrm, ax=ax.copy(), closed=False) for k in range(-nw, nw + 1)]
    return W, (nw, len(pos) // 2), s


def lay_serpentine(P, arm, narms, round_turn):
    """one wire: arms along x of `arm` hops at y = 0, P, 2P, ...; turns either square
    (P vertical hops) or a semicircle of diameter P (hops of chord length ~1)"""
    pts, x, y, dirn = [], 0.0, 0.0, 1
    for a in range(narms):
        for k in range(arm):
            pts.append((x, y)); x += dirn
        if a == narms - 1:
            pts.append((x, y)); break
        if round_turn:
            nst = max(2, int(round(math.pi * P / 2)))
            cx, cy = x, y + P / 2
            for k in range(nst):
                th = -math.pi / 2 + math.pi * k / nst
                pts.append((cx + dirn * (P / 2) * math.cos(th), cy + (P / 2) * math.sin(th)))
            x, y = cx, y + P
        else:
            for k in range(int(P)):
                pts.append((x, y)); y += 1
        dirn = -dirn
    pos = np.array(pts)
    tang = np.gradient(pos, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
    return [dict(pos=pos, ax=tang, closed=False)]


def lay_basket(P, ntile):
    """grid of wires: tiles of side T = 2P; tile (a, b) carries a straight wire of 2P hops through
    its centre, horizontal if a + b is even, vertical otherwise. Every pair of different wires is
    at distance >= P."""
    T, W = 2 * P, []
    for a in range(-ntile, ntile + 1):
        for b in range(-ntile, ntile + 1):
            c = np.array([a * T, b * T], float)
            if (a + b) % 2 == 0:
                W.append(straight(2 * P + 1, c + (-P, 0), (1, 0)))
            else:
                W.append(straight(2 * P + 1, c + (0, -P), (0, 1)))
    return W


def lay_rings(P, nr):
    """concentric square rings (closed wires) of half-side k P around the origin, unit hops"""
    W = []
    for k in range(1, nr + 1):
        h = k * P
        side = [(-h + t, -h) for t in range(2 * h)] + [(h, -h + t) for t in range(2 * h)] + \
               [(h - t, h) for t in range(2 * h)] + [(-h, h - t) for t in range(2 * h)]
        pos = np.array(side, float)
        tang = np.roll(pos, -1, axis=0) - np.roll(pos, 1, axis=0); tang /= np.linalg.norm(tang, axis=1)[:, None]
        W.append(dict(pos=pos, ax=tang, closed=True))
    return W


def lay_stars(P, arm, ntile):
    """junction test for b = 4: tiles of 4-arm straight stars (each arm its own wire, the centre
    island on the first arm), bounding boxes P apart. An open P/2-disk meets one star only, and
    at most its 4 arms, so (A3) holds with b = 4."""
    T, W = 2 * arm + P, []
    for a in range(-ntile, ntile + 1):
        for b in range(-ntile, ntile + 1):
            c = np.array([a * T, b * T], float)
            W.append(straight(arm + 1, c, (1, 0)))
            W.append(straight(arm, c + (-1, 0), (-1, 0)))
            W.append(straight(arm, c + (0, 1), (0, 1)))
            W.append(straight(arm, c + (0, -1), (0, -1)))
    return W


def lay_nand_tiles(P, ntile):
    from farfield import nand_base, axis as cls_axis
    base, cls, _ = nand_base()
    base = base - base.min(0)
    w, h = base.max(0)
    W = []
    for a in range(-ntile, ntile + 1):
        for b in range(-ntile, ntile + 1):
            W.append(dict(pos=base + (a * (w + P), b * (h + P)), ax=np.array([cls_axis(c) for c in cls]),
                          closed=False, tile=(a, b)))
    return W, len(base)


# ------------------------------------------------------------------ measurements
def flat(W):
    pos = np.concatenate([w["pos"] for w in W]); ax = np.concatenate([w["ax"] for w in W])
    wid = np.concatenate([np.full(len(w["pos"]), i) for i, w in enumerate(W)])
    idx = np.concatenate([np.arange(len(w["pos"])) for w in W])
    return pos, ax, wid, idx


def hopdist(W, wid, a, b):
    n = len(W[wid]["pos"])
    d = np.abs(a - b)
    return np.minimum(d, n - d) if W[wid]["closed"] else d


def kappa_meas(W, P):
    """min over pairs of islands of one wire with distance < P of distance / hop distance"""
    best = math.inf
    for i, w in enumerate(W):
        t = cKDTree(w["pos"])
        pr = t.query_pairs(P - 1e-9, output_type="ndarray")
        if len(pr) == 0:
            continue
        d = np.linalg.norm(w["pos"][pr[:, 0]] - w["pos"][pr[:, 1]], axis=1)
        hd = hopdist(W, i, pr[:, 0], pr[:, 1])
        best = min(best, float((d / hd).min()))
    return best


def pitch_meas(W, P):
    pos, _, wid, _ = flat(W)
    pr = cKDTree(pos).query_pairs(P - 1e-9, output_type="ndarray")
    bad = pr[wid[pr[:, 0]] != wid[pr[:, 1]]] if len(pr) else pr
    return len(bad)


def m_meas(W, P, near=None, R0=None):
    """max islands in an open disk of radius P/2, centres = islands and hop midpoints
    (optionally only centres within R0 of `near`)"""
    pos, _, wid, idx = flat(W)
    mids = np.concatenate([(w["pos"][1:] + w["pos"][:-1]) / 2 for w in W])
    C = np.concatenate([pos, mids])
    if near is not None:
        C = C[np.linalg.norm(C - near, axis=1) < R0]
    return int(cKDTree(pos).query_ball_point(C, P / 2 - 1e-9, return_length=True).max())


def sums(W, P, n0, ref=None, ref_point=None, ref_axis=None, alpha=ALPHA, cert_all_wire=False, cert_wires=None):
    """returns (rel |J|, rel 2a/r^3, far |J|, far 2a/r^3, number of related islands at r < P)"""
    from farfield import J_row
    pos, ax, wid, idx = flat(W)
    if ref is not None:
        rw, rk = ref
        pi, ui = W[rw]["pos"][rk], W[rw]["ax"][rk]
        own = wid == rw
        hop = np.where(own, hopdist(W, rw, idx, rk), 10 ** 9)
        cert = own & (hop < n0) if not cert_all_wire else own
        if cert_wires is not None:
            own = np.isin(wid, cert_wires); cert = own.copy()
    else:
        pi, ui = np.asarray(ref_point, float), np.asarray(ref_axis, float)
        own = np.zeros(len(pos), bool); cert = own.copy()
    J, d = J_row(pi, ui, pos, ax, alpha=float(alpha))
    near = (~cert) & (d < P)
    assert np.all(own[near]), "an unrelated island lies closer than P to the reference"
    far = (~cert) & (d >= P)
    with np.errstate(divide="ignore"):
        r3 = 2 * float(alpha) / d ** 3
    # chord-arc constant FROM the reference along its own wire (islands at r < P, hop >= 1)
    k0 = 1.0
    if ref is not None:
        sel = (wid == rw) & (d < P) & (hop >= 1)
        if sel.any():
            k0 = min(1.0, float((d[sel] / hop[sel]).min()))
    return (np.abs(J[near]).sum(), r3[near].sum(), np.abs(J[far]).sum(), r3[far].sum(), int(near.sum()), k0)


def kappa_lo(k):
    """rational lower bound of a measured float kappa (6 digits, rounded down, minus 1e-6);
    a measured 1 (straight unit-hop wire, exact on the integer grid) is kept as 1"""
    if k >= 1 - 1e-12:
        return Fr(1)
    return Fr(math.floor(k * 10 ** 6) - 1, 10 ** 6)


# ------------------------------------------------------------------ main
def main(mutate=None):
    p("farfield_wires.py -- wire-pitch far-field lemma (farfield_wires.md)")
    p(f"alpha = {ALPHA}; all bounds and the pitch table in exact rational arithmetic")
    p("")

    # ---- kernel and the chain kappa
    from farfield import kernel_max_check
    km, _ = kernel_max_check()
    kb = 2 if mutate != "kernel" else Fr(19, 10)
    viol = []
    if km > kb + 1e-12:
        viol.append(("kernel", km, float(kb)))
    p(f"kernel: max |bracket| on an angle grid = {km:.6f}, bound used = {float(kb)}")
    P0, cls0, ang0 = chain_hops_measured()
    p(f"NOT chain (certify_gates.chain, dir 0): hop angles {sorted(set(ang0.tolist()))} deg, period "
      f"{ang0[:3].tolist()}, classes {''.join(cls0[:6])}...")
    assert np.allclose(ang0, np.tile(ang0[:3], len(ang0) // 3 + 1)[:len(ang0)]) and \
        np.allclose(ang0[:3], [-60, 0, -30]), "chain hop pattern changed"
    kch, kok, keq = chain_kappa_exact()
    KCH = Fr(433, 500)
    assert KCH ** 2 < Fr(3, 4)
    p(f"NOT chain chord-arc: |p_a - p_b| >= (sqrt3/2)|a-b| for every start phase and |a-b| <= 120: {kok} "
      f"(exact in Q(sqrt3)); equality at (phase, n) = {keq}; kappa used = {KCH} < sqrt(3)/2")
    if not kok:
        viol.append(("chain kappa", kch))
    p("")

    # ---- eta is relative: is it an absolute far-field budget?
    res, (E, R, Rt) = noise_multiplier_check()
    p("noise multiplier: certify_exact scales eta by M = |h| + sum|J_kj| per condition, so a far field")
    p("F is covered by the certificate if F <= eta * min M (and, with no noise at all, if F < min slack):")
    for name, (Mmin, smin, eta) in res.items():
        p(f"  {name:32s} min M = {float(Mmin):.4f}   min slack at eta=0 = {float(smin):.5f}   max eta = {float(eta)}")
        assert Mmin >= 1
    p(f"  compose_buffer.new(E={E}, R={R}), build_tree(R={Rt}): every field step has |h| >= {min(E, R, Rt)}, so M >= 1")
    assert min(E, R, Rt) >= 1
    p("  -> max eta is a valid absolute budget for the far field (it then uses the whole noise budget).")
    p("")

    # ---- pitch table
    des = read_designs()
    absb = {k: v[1] for k, v in res.items()}
    scen = [("n0=inf b=1", 0, None, KCH, 1), ("n0=inf b=4", 0, None, KCH, 4),
            ("q=4 n0=12 b=1", 4, 12, KCH, 1), ("q=4 n0=12 b=4", 4, 12, KCH, 4),
            ("q=4 n0=8 b=1", 4, 8, KCH, 1), ("q=4 n0=6 b=1", 4, 6, KCH, 1)]
    p(f"required pitch P (grid 0.1, rounded up; T_rel + T_far <= budget; kappa = {KCH}):")
    p(f"  T_rel(q=4, n0) = {', '.join(f'n0={n}: {float(T_rel(4, n, KCH)):.5f}' for n in (6, 8, 12, 16))}")
    hdr = f"  {'design':38s} {'budget':>8s} " + " ".join(f"{s[0]:>14s}" for s in scen)
    p(hdr)
    table = []
    for src, name, eta in des:
        row = []
        for _, q, n0, kap, b in scen:
            Pm, rel = P_min(eta, q, n0, kap, b)
            row.append(Pm)
        table.append((name, eta, row))
        p(f"  {name:38s} {float(eta):8.5f} " + " ".join(f"{(f'{float(x):.1f}' if x else 'none'):>14s}" for x in row))
        if name in absb:
            eta2 = absb[name]
            row2 = [P_min(eta2, q, n0, kap, b)[0] for _, q, n0, kap, b in scen]
            p(f"  {'  (no noise: min slack)':38s} {float(eta2):8.5f} " +
              " ".join(f"{(f'{float(x):.1f}' if x else 'none'):>14s}" for x in row2))
    p("")
    tight = min(des, key=lambda x: x[2])
    p(f"kappa sensitivity, tightest budget {float(tight[2])} ({tight[1]}), n0 = inf, b = 1:")
    for kn, kap in (("1", Fr(1)), ("sqrt3/2", KCH), ("1/sqrt2", Fr(7071, 10000)), ("2/pi", Fr(6366, 10000)), ("1/2", Fr(1, 2))):
        p(f"  kappa = {kn:8s}: P >= {float(P_min(tight[2], 0, None, kap, 1)[0]):.1f}")
    p("")

    # ---- tight ingredient checks
    # (a) T_rel on a straight radial wire with axes along the wire: J = 2 alpha / r^3 exactly
    sc_rel = Fr(95, 100) if mutate == "Trel" else 1
    for n0 in (3, 6, 12):
        w = straight(20001, (-10000, 0), (1, 0))
        W = [w]
        a = sums(W, 10 ** 6, n0, ref=(0, 10000))
        b = T_rel(2, n0, 1, scale=sc_rel)
        p(f"T_rel check, straight wire both ends, n0={n0}: sum|J| = {a[0]:.6e}, bound = {float(b):.6e}, ratio {a[0] / float(b):.4f}")
        if a[0] > b:
            viol.append(("T_rel", n0, a[0], float(b)))
    # (b) disk count: straight wires reach m = ceil(P/kappa)
    dm = -1 if mutate == "m" else 0
    for P in (6, 10, 16):
        W, _ = lay_parallel(P, 6 * P, 3)
        mm, mb = m_meas(W, P), m_wire(P, 1) + dm
        p(f"disk count check, parallel straight wires P={P}: max islands in open P/2-disk = {mm}, bound = {mb}")
        if mm > mb:
            viol.append(("m", P, mm, mb))
    p("")

    # ---- brute force on layouts
    sc_far = Fr(4, 10) if mutate == "Tfar" else 1
    p("brute-force sums (finite layouts; a finite layout satisfying the assumptions is itself a valid")
    p("layout, so the comparison is one-sided and needs no tail). rel = related islands at r < P not")
    p("certified, far = every island at r >= P. ratio = bound / measured.")
    p(f"  {'layout':44s} {'P':>3s} {'n0':>3s} {'kappa':>7s} {'kap_i':>6s} {'m':>5s} {'rel|J|':>9s} {'T_rel':>9s} "
      f"{'far|J|':>9s} {'far2a/r3':>9s} {'T_far':>9s} {'tot|J|':>9s} {'bound':>9s} {'ratio|J|':>8s} {'ratio2a':>8s}")
    rows = []

    def run(name, W, P, n0, q, ref=None, ref_point=None, ref_axis=None, b=1, m_override=None, cert_all_wire=False,
            cert_wires=None):
        k = kappa_meas(W, P)
        kl = kappa_lo(min(k, 1.0))
        npitch = pitch_meas(W, P) if b == 1 else 0
        if npitch:
            viol.append((name, "pitch", npitch))
        mb = m_override if m_override is not None else m_wire(P, kl, b)
        centre = W[ref[0]]["pos"][ref[1]] if ref is not None else np.asarray(ref_point, float)
        mm = m_meas(W, P, near=centre, R0=6 * P)
        if mm > mb:
            viol.append((name, "m", mm, mb))
        s = sums(W, P, n0, ref=ref, ref_point=ref_point, ref_axis=ref_axis, cert_all_wire=cert_all_wire,
                 cert_wires=cert_wires)
        k0 = kappa_lo(s[5])
        assert m_override is not None or k0 >= kl
        tr = T_rel(q, n0, k0) if s[4] else Fr(0)
        tf = T_far(P, mb, scale=sc_far)
        if s[0] > tr:
            viol.append((name, "rel", s[0], float(tr)))
        if s[2] > tf or s[3] > tf:
            viol.append((name, "far", s[3], float(tf)))
        tot, totr = s[0] + s[2], s[1] + s[3]
        bd = float(tr + tf)
        rows.append((name, bd / tot, bd / totr))
        p(f"  {name:44s} {P:3d} {str(n0):>3s} {(f'{k:7.4f}' if m_override is None else '      -')} {(f'{float(k0):6.4f}' if m_override is None else '     -')} {mm:2d}/{mb:<2d} {s[0]:9.6f} {float(tr):9.6f} "
          f"{s[2]:9.6f} {s[3]:9.6f} {float(tf):9.6f} {tot:9.6f} {bd:9.6f} {bd / tot:8.2f} {bd / totr:8.2f}")

    for P in (6, 10, 16):
        nw, hl = 20, 20 * P
        W, (rw, rk) = lay_parallel(P, hl, nw)
        run(f"parallel straight, axes along wire", W, P, 4, 2, ref=(rw, rk))
        W, (rw, rk) = lay_parallel(P, hl, nw, axis=(0, 1))
        run(f"parallel straight, axes across wire", W, P, 4, 2, ref=(rw, rk))
        W, (rw, rk), s = lay_chains(P, 3 * 8 * P, 16)
        run(f"parallel NOT chains (offset {s:.2f})", W, P, 6, 2, ref=(rw, rk))
        for rt in (False, True):
            arm = 30 * P
            W = lay_serpentine(P, arm, 40, rt)
            pos = W[0]["pos"]
            mid = np.array([arm / 2, 20 * P])
            kmid = int(np.argmin(np.linalg.norm(pos - mid, axis=1)))
            corner = np.array([arm, 20 * P + (P / 2 if rt else 0)])
            kc = int(np.argmin(np.linalg.norm(pos - corner, axis=1)))
            tag = "round" if rt else "square"
            run(f"serpentine ({tag} turns), ref mid-arm", W, P, 4, 2, ref=(0, kmid))
            run(f"serpentine ({tag} turns), ref at turn", W, P, 4, 2, ref=(0, kc))
        W = lay_basket(P, 10)
        c = len(W) // 2
        run("grid of wires (basket weave), ref mid-wire", W, P, 4, 2, ref=(c, P))
        run("grid of wires (basket weave), ref wire end", W, P, 4, 1, ref=(c, 0))
        W = lay_rings(P, 20)
        run("concentric square rings, ref = centre point", W, P, 0, 0, ref_point=(0, 0), ref_axis=(1, 0))
        run("concentric square rings, ref on ring 3 mid-side", W, P, 4, 2, ref=(2, 3 * P))
        W = lay_stars(P, P, 12)
        c4 = 4 * (len(W) // 8)
        for k in (0, P // 2, P):
            run(f"4-arm stars gap P (b=4), ref arm 1 island {k}", W, P, 0, 0, ref=(c4, k), b=4,
                cert_wires=[c4, c4 + 1, c4 + 2, c4 + 3])
        W, ntile = lay_nand_tiles(P, 12)
        cidx = len(W) // 2
        for k in range(0, ntile, 4):
            run(f"NAND tiles gap P, island {k} (m <= tile size)", W, P, 0, 0, ref=(cidx, k), b=2,
                m_override=ntile, cert_all_wire=True)
    p("")
    lo = min(rows, key=lambda r: r[1])
    p(f"tightness: bound / sum|J| ranges {min(r[1] for r in rows):.2f} .. {max(r[1] for r in rows):.2f} "
      f"(tightest: {lo[0]}); bound / sum 2a/r^3: {min(r[2] for r in rows):.2f} .. {max(r[2] for r in rows):.2f}")
    p("")
    return viol


if __name__ == "__main__":
    viol = main()
    assert not viol, f"bound violated: {viol}"
    p("check: every measured sum is below its bound, every disk count below m, chain kappa exact: OK")
    # mutations: each must produce a violation
    LINES_KEEP = list(LINES)
    import builtins
    res = {}
    for mut in ("kernel", "m", "Trel", "Tfar"):
        saved = list(LINES)
        _print = builtins.print
        builtins.print = lambda *a, **k: None
        try:
            v = main(mutate=mut)
        finally:
            builtins.print = _print
        LINES[:] = saved
        res[mut] = v
    p("mutations (each must be detected):")
    desc = {"kernel": "kernel bound 2 -> 1.9", "m": "disk count bound ceil(P/kappa) -> ceil(P/kappa) - 1",
            "Trel": "T_rel x 0.95", "Tfar": "T_far x 0.4"}
    for mut, v in res.items():
        p(f"  {desc[mut]:55s}: {len(v)} violations, e.g. {v[0][:2] if v else None}")
        assert v, f"mutation {mut} was not detected: the check cannot fail"
    p("all mutations detected: the checks can fail")
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")
    print(f"written {OUT}")
