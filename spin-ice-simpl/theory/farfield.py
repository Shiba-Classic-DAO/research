"""Numeric sanity check for the far-field bound in farfield.md.

Bounds (proved in farfield.md), for R >= D:
    packing : T(R) = 2*alpha*(1/rho^2)      * (2/R + 5*rho/R^2),  rho = d_min/2, D = rho
    grid    : T(R) = 2*alpha*(pi*k/s^2)     * (2/R + 5*D/R^2),    D = s*sqrt(2)
T(R) bounds sum_{|r_ij| > R} |J_ij| for every island i.

The checks compare the bound with the actual sum over (a) a hexagonal packing at d_min (the
densest packing, so the sharpest test) and (b) our real layouts repeated periodically. A finite
sum underestimates the infinite one, so every check also prints truncated + T(Rmax) (an upper
estimate of the true sum); the assertion is on the truncated sum (one-sided), the second column
shows the truncation is harmless. A mutation (constant halved) must make the check fail.

Run from theory/:  python farfield.py
"""
import math
import numpy as np

ALPHA, WINDOW = 0.03, 0.02
BUDGET = WINDOW / 4


# ---------------------------------------------------------------- bounds
def T_pack(R, d, alpha=ALPHA, scale=1.0):
    rho = d / 2
    assert R >= rho
    return scale * 2 * alpha / rho ** 2 * (2 / R + 5 * rho / R ** 2)


def T_grid(R, k, s, alpha=ALPHA, scale=1.0):
    D = s * math.sqrt(2)
    assert R >= D
    return scale * 2 * alpha * math.pi * k / s ** 2 * (2 / R + 5 * D / R ** 2)


def R_needed(T, lo, budget=BUDGET):
    """smallest R >= lo with T(R) <= budget (T decreasing), by bisection to 1e-6"""
    hi = max(lo, 1.0)
    while T(hi) > budget:
        hi *= 2
    if T(lo) <= budget:
        return lo
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (lo, mid) if T(mid) <= budget else (mid, hi)
    return hi


# ---------------------------------------------------------------- dipole coupling
def J_row(pi, ui, P, U, alpha=ALPHA):
    """J_ij for fixed i against arrays P (n,2), U (n,2); r = p_i - p_j"""
    r = pi[None, :] - P
    d = np.linalg.norm(r, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):   # the self term (d = 0) is masked by callers
        rh = r / d[:, None]
        return alpha * (3 * (rh @ ui) * np.einsum("nk,nk->n", rh, U) - U @ ui) / d ** 3, d


def kernel_max_check():
    """|3(u.rh)(v.rh) - u.v| <= 2 on a fine grid of angles (the bracket is 1/2 cos(a-b) + 3/2 cos(a+b-2t))"""
    a = np.linspace(0, 2 * np.pi, 181)
    A, B, Tt = np.meshgrid(a, a, a, indexing="ij")
    g = 3 * np.cos(A - Tt) * np.cos(B - Tt) - np.cos(A - B)
    # angular mean over t (drop the duplicated endpoint t = 2 pi) vs 1/2 cos(a-b)
    mean_err = float(np.abs(g[:, :, :-1].mean(2) - 0.5 * np.cos(A[:, :, 0] - B[:, :, 0])).max())
    return float(np.abs(g).max()), mean_err


# ---------------------------------------------------------------- hex packing
def hex_sums(d, Rs, Rmax):
    """sum over a triangular lattice of spacing d, origin excluded, of 2/r^3 for r in (R, Rmax]"""
    h = d * math.sqrt(3) / 2
    out = np.zeros(len(Rs))
    J = int(Rmax / h) + 1
    for j in range(-J, J + 1):
        y = j * h
        if abs(y) > Rmax:
            continue
        off = (j % 2) * d / 2
        I = int(Rmax / d) + 2
        x = off + d * np.arange(-I, I + 1)
        r = np.hypot(x, y)
        r = r[(r > 0) & (r <= Rmax)]
        f = 2 / r ** 3
        for m, R in enumerate(Rs):
            out[m] += f[r > R].sum()
    return out


# ---------------------------------------------------------------- layouts
ANG = {"A": 0.0, "B": 60.0, "C": 120.0}


def axis(cls):
    a = math.radians(ANG[cls])
    return np.array([math.cos(a), math.sin(a)])


def nand_base():
    import compose_nand
    c = compose_nand.build(3, 3, 1.7)
    c.finish(cycles=8)
    return np.array(c.pos), [c.lat[k] for k in range(len(c.nm))], c.dmin


def chain_base():
    from certify_gates import new, chain
    c = new(); c.add("x", "A", (0, 0)); chain(c, "x", 24, 0, "g"); c.finish(cycles=10)
    P = np.array(c.pos)
    return P[:3], [c.lat[k] for k in range(3)], P[3] - P[0], c.dmin


def periodic(base, cls, v, w, Rmax):
    """all translates base + a v + b w within Rmax (+ base extent) of the origin"""
    ext = np.linalg.norm(base - base.mean(0), axis=1).max()
    M = np.array([v, w]).T
    # bound on |a|, |b| so that |a v + b w| <= Rmax + 2 ext
    sv = np.linalg.svd(M, compute_uv=False).min()
    N = int((Rmax + 2 * ext) / sv) + 2
    a, b = np.meshgrid(np.arange(-N, N + 1), np.arange(-N, N + 1), indexing="ij")
    T = a.reshape(-1, 1) * v + b.reshape(-1, 1) * w
    T = T[np.linalg.norm(T, axis=1) <= Rmax + 2 * ext + 1e-9]
    P = (T[:, None, :] + base[None, :, :]).reshape(-1, 2)
    C = np.tile(np.arange(len(base)), len(T))
    U = np.array([axis(cls[m]) for m in C])
    return P, U, C


def dmin_of(P):
    from scipy.spatial import cKDTree
    t = cKDTree(P)
    dd, _ = t.query(P, k=2)
    return float(dd[:, 1].min())


def max_in_square(P, s, refs):
    """exact max number of points of P in a closed axis-parallel s x s square, assuming an
    optimal square can be shifted so that its left edge passes through a point of `refs`
    (true for periodic P when refs is one period, and for finite P when refs = P)."""
    best, eps = 0, 1e-9
    for xi, yi in refs:
        sel = (P[:, 0] >= xi - eps) & (P[:, 0] <= xi + s + eps)
        Q = P[sel]
        cand = Q[(Q[:, 1] <= yi + eps) & (Q[:, 1] >= yi - s - eps), 1]
        for yb in cand:
            n = int(((Q[:, 1] >= yb - eps) & (Q[:, 1] <= yb + s + eps)).sum())
            best = max(best, n)
    return best


def layout_sums(P, U, refs_idx, Rs, Rmax, spins=None):
    """for each reference island: sum_{R<r<=Rmax} |J|, sum 2 alpha/r^3, and signed field along its
    axis for the given spin array (default all -1)"""
    res = []
    for i in refs_idx:
        Jr, d = J_row(P[i], U[i], P, U)
        mask0 = (d > 0) & (d <= Rmax)
        s = -np.ones(len(P)) if spins is None else spins
        row = []
        for R in Rs:
            m = mask0 & (d > R)
            row.append((np.abs(Jr[m]).sum(), (2 * ALPHA / d[m] ** 3).sum(), (Jr[m] * s[m]).sum()))
        res.append(row)
    return np.array(res)  # (refs, Rs, 3)


# ---------------------------------------------------------------- checks
def check_hex(scale, verbose):
    viol = []
    d = 0.7
    Rs = [0.5, 1, 2, 5, 10, 20, 50, 100, 197]
    Rmax = 2000.0
    sums = ALPHA * hex_sums(d, Rs, Rmax)
    if verbose:
        print(f"hex packing d={d}, alpha={ALPHA}: sum_(R<r<=Rmax) 2a/r^3 vs bound (Rmax={Rmax:g})")
        print(f"  {'R':>6} {'truncated':>11} {'+T(Rmax)':>11} {'bound T(R)':>11} {'ratio':>6}")
    for R, sm in zip(Rs, sums):
        b = T_pack(R, d, scale=scale)
        up = sm + T_pack(Rmax, d)
        if verbose:
            print(f"  {R:6g} {sm:11.6f} {up:11.6f} {b:11.6f} {b / sm:6.3f}")
        if sm > b:
            viol.append(("hex", R, sm, b))
    return viol


def check_layout(name, P, U, nbase, Rs, Rmax, scale, verbose, k_s=None):
    viol = []
    dm = dmin_of(P)
    S = layout_sums(P, U, range(nbase), Rs, Rmax)
    if verbose:
        print(f"{name}: {nbase} islands per period, d_min {dm:.3f}; max over reference islands")
        print(f"  {'R':>5} {'sum|J|':>9} {'sum2a/r3':>9} {'+T(Rmax)':>9} {'T_pack':>9}" + (f" {'T_grid':>9}" if k_s else ""))
    for m, R in enumerate(Rs):
        aJ, a2, _ = S[:, m, :].max(0)
        bp = T_pack(R, dm, scale=scale)
        line = f"  {R:5g} {aJ:9.5f} {a2:9.5f} {a2 + T_pack(Rmax, dm):9.5f} {bp:9.5f}"
        if a2 > bp:
            viol.append((name, "pack", R, a2, bp))
        if k_s:
            k, s = k_s
            if R >= s * math.sqrt(2):
                bg = T_grid(R, k, s, scale=scale)
                line += f" {bg:9.5f}"
                if a2 > bg:
                    viol.append((name, "grid", R, a2, bg))
            else:
                line += f" {'(R<D)':>9}"
        if verbose:
            print(line)
    return viol, S


def main():
    km, me = kernel_max_check()
    print(f"kernel: max |3(u.r)(v.r) - u.v| over angle grid = {km:.6f} (claim: <= 2);"
          f" angular mean - cos(a-b)/2: max error {me:.1e} (claim: 0)\n")

    # ---- worst case (packing)
    for d in (0.7, 1.0):
        R = R_needed(lambda R: T_pack(R, d), d / 2)
        rho = d / 2
        nmax = ((R + rho) ** 2 - rho ** 2) / rho ** 2
        print(f"packing bound d_min={d}: T(R) = {16 * ALPHA / d ** 2:.4f}/R + {20 * ALPHA / d:.4f}/R^2;"
              f" T(R) <= {BUDGET} needs R >= {R:.1f}; islands within R <= {nmax:.0f}")
    print()

    viol = check_hex(1.0, True)
    print()

    # ---- real layouts
    Pn, cn, dn = nand_base()
    w_, h_ = Pn.max(0) - Pn.min(0)
    print(f"compose_nand.build(3,3,1.7): {len(Pn)} islands, d_min {dn:.3f}, bounding box {w_:.2f} x {h_:.2f}")
    for s in (2.0, 3.0, 4.0):
        k = max_in_square(Pn, s, Pn)
        print(f"  single NAND: max islands in an {s:g}x{s:g} square = {k} (k/s^2 = {k / s ** 2:.3f})")
    Pc, cc, vc, dc = chain_base()
    print(f"NOT chain: 3 islands per period v=({vc[0]:.3f},{vc[1]:.3f}), |v|={np.linalg.norm(vc):.3f},"
          f" {3 / np.linalg.norm(vc):.3f} islands per unit length, d_min {dc:.3f}")
    print()

    Rs = [2, 3, 5, 10, 20, 40]
    Rmax = 400.0
    layouts = []
    gap = 1.7  # assumption: NAND tiles repeated with this empty gap between bounding boxes
    layouts.append((f"NAND tiled, gap {gap}", Pn - Pn.min(0), cn, np.array([w_ + gap, 0]), np.array([0, h_ + gap])))
    nv = np.array([-vc[1], vc[0]]) / np.linalg.norm(vc)
    for pitch in (1.7, 3.0, 6.0):
        layouts.append((f"NOT chains, pitch {pitch}", Pc, cc, vc, pitch * nv))

    summary = []
    for name, base, cls, v, w in layouts:
        P, U, C = periodic(base, cls, v, w, Rmax)
        # reference islands = the base copy (translate 0)
        idx0 = [int(np.argmin(np.linalg.norm(P - p, axis=1))) for p in base]
        order = idx0 + [i for i in range(len(P)) if i not in set(idx0)]
        P, U = P[order], U[order]
        dm = dmin_of(P)
        assert dm >= 0.7 - 1e-9, f"{name}: d_min {dm}"
        area = abs(v[0] * w[1] - v[1] * w[0])
        sigma = len(base) / area
        # grid density: best k/s^2 over a few cell sides (exact max over offsets)
        grid = []
        for s in (1.0, 2.0, 3.0, 4.0, 6.0):
            k = max_in_square(P[np.linalg.norm(P, axis=1) < 4 * s + 20], s, base)
            Rg = R_needed(lambda R: T_grid(R, k, s), s * math.sqrt(2))
            grid.append((Rg, k, s))
        Rg, k, s = min(grid)
        v2, S = check_layout(name, P, U, len(base), Rs, Rmax, 1.0, True, (k, s))
        viol += v2
        Rp = R_needed(lambda R: T_pack(R, dm), dm / 2)
        summary.append((name, sigma, dm, Rp, k, s, Rg, sigma * math.pi * Rg ** 2))
        # signed field, all spins -1 (coherent, as for the reset classes), at the largest R
        sgn = S[:, :, 2]
        print(f"  signed field (all spins -1), R={Rs[-2]}: {np.round(sgn[:, -2], 5).tolist()}"
              f"  vs sum|J| max {S[:, -2, 0].max():.5f}")
        print()

    print("required R for T(R) <= window/4 = 0.005:")
    print(f"  {'layout':24s} {'sigma':>6} {'d_min':>6} {'R_pack':>7} {'k':>3} {'s':>4} {'R_grid':>7} {'~sigma*pi*R^2':>13}")
    for name, sigma, dm, Rp, k, s, Rg, nin in summary:
        print(f"  {name:24s} {sigma:6.3f} {dm:6.3f} {Rp:7.1f} {k:3d} {s:4g} {Rg:7.1f} {nin:13.0f}")
    print()

    # ---- what density would a gadget-sized certificate radius allow?
    print("largest grid density k/s^2 with T_grid(R) <= 0.005 when R is a gadget radius:")
    for Rg in (3, 4, 5, 6, 8, 10, 15, 20):
        best = None
        for s in np.arange(0.5, Rg / math.sqrt(2) + 1e-9, 0.25):
            kmax = math.floor(BUDGET / T_grid(Rg, 1, s))
            if kmax >= 1 and (best is None or kmax / s ** 2 > best[0]):
                best = (kmax / s ** 2, kmax, s)
        lead = BUDGET * Rg / (4 * math.pi * ALPHA)
        txt = f"k={best[1]} per {best[2]:g}x{best[2]:g}, k/s^2={best[0]:.3f}" if best else "none (even k=1 fails)"
        print(f"  R={Rg:3d}: {txt};  leading-order sigma*R/(4 pi a) limit {lead:.3f} (not a bound)")
    print()

    assert not viol, f"bound violated: {viol}"
    print("check: bound >= actual sum in every case: OK")

    # ---- mutation: half the constant must fail
    mv = check_hex(0.5, False)
    assert mv, "mutation (bound halved) was not detected: the check cannot fail"
    print(f"mutation (bound x 0.5): {len(mv)} violations detected, e.g. {mv[0][:2]}: the check can fail")


if __name__ == "__main__":
    main()
