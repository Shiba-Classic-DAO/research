"""Bounds on the false-reject rate (FRR) and false-accept rate (FAR) of the authentication
protocol of result 16 / REPORT section 4.4, as a function of the number of challenges k.

Recomputes every number in theory/frr_far.md from the repository's data files and ends with
checks that can fail (exit code 1). Read theory/frr_far.md for the theorem and the proof.

Usage (from the repository root):
    python theory/frr_far.py > theory/frr-far-2026-12-07.txt

Data (same parsing as scripts/auth_estimate.py and scripts/auth_imp.py):
    results/mumax-modal-stats-diagonal-80-90mT.jsonl   (30 challenges)
    results/mumax-modal-stats-random-80-90mT.jsonl     (12 challenges)
    results/mumax-modal-impostors-80-90mT.jsonl        (samples 7-14 on 10 challenges)
    review/recompute-2026-12-07.json                   (only to compare reproduced rates)

Notation per challenge c (enrolled sample = reference "ref", mask from ref == jit0):
    K_c  kept islands (1..40), G_c mismatches of the genuine attempt (jit1) on the kept islands,
    I_cj mismatches of impostor sample j on the kept islands.
Decision of the scripts: accept iff sum(G) / sum(K) <= tau, reject iff it is > tau.
Linearisation (exact): sum(G) > tau sum(K)  <=>  mean_c Y_c > tau,
    Y_c = (G_c - tau K_c) / L + tau,  L = 40,  Y_c in [0, 1].
"""
import json
import math
import os
import sys
from fractions import Fraction

import numpy as np
from scipy import stats as sps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = 40
EPS = (1e-3, 1e-6, 1e-9)
DELTA_EST = 0.05          # total failure probability spent on estimating the means
FAILED = []


def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    if not ok:
        FAILED.append(name)


def pct(x, d=1):
    return round(100 * float(x), d)


# ----------------------------------------------------------------------------------------
# data
# ----------------------------------------------------------------------------------------
def load_stats():
    rows = []
    for f in ("mumax-modal-stats-diagonal-80-90mT.jsonl", "mumax-modal-stats-random-80-90mT.jsonl"):
        with open(os.path.join(ROOT, "results", f)) as fh:
            rows += [json.loads(line) for line in fh if line.strip()]
    return rows


def masked_counts(a, impostor_answers):
    m = [i for i in range(L) if a["ref"][i] == a["jit0"][i]]
    g = sum(a["ref"][i] != a["jit1"][i] for i in m)
    imp = [sum(a["ref"][i] != y[i] for i in m) for y in impostor_answers]
    return len(m), g, imp


def scenario_a(rows):
    """34 informative challenges (reference flips 10-90 %), impostors = samples 2-6."""
    S = ["oth%d" % s for s in range(2, 7)]
    inf = [r for r in rows if 0.1 <= r["answer"]["ref"].count("-") / L <= 0.9]
    K, G, I = [], [], []
    for r in inf:
        k, g, imp = masked_counts(r["answer"], [r["answer"][s] for s in S])
        K.append(k); G.append(g); I.append(imp)
    return {"name": "A: 34 challenges, 5 impostors (samples 2-6)", "seeds": [r["seed"] for r in inf],
            "K": np.array(K), "G": np.array(G), "I": np.array(I), "devices": S}


def scenario_b(rows):
    """10 challenges of the impostor run, impostors = samples 2-6 and 7-14."""
    base = {r["seed"]: r["answer"] for r in rows}
    imp = {}
    with open(os.path.join(ROOT, "results", "mumax-modal-impostors-80-90mT.jsonl")) as fh:
        for line in fh:
            if not line.strip():
                continue
            r = json.loads(line)
            if "error" in r:
                continue
            imp.setdefault(r["seed"], {})[r["sample"]] = r["answer"]
    seeds = sorted(s for s in imp if len(imp[s]) == 8)
    devs = ["oth%d" % s for s in range(2, 7)] + list(range(7, 15))
    K, G, I = [], [], []
    for sd in seeds:
        a = base[sd]
        ans = [a[s] if isinstance(s, str) else imp[sd][s] for s in devs]
        k, g, i = masked_counts(a, ans)
        K.append(k); G.append(g); I.append(i)
    return {"name": "B: 10 selected challenges, 13 impostors (samples 2-14)", "seeds": seeds,
            "K": np.array(K), "G": np.array(G), "I": np.array(I), "devices": [str(d) for d in devs]}


# ----------------------------------------------------------------------------------------
# bounds
# ----------------------------------------------------------------------------------------
def kl(a, q):
    """Bernoulli relative entropy KL(a || q) in nats, 0 <= a, q <= 1."""
    a = min(max(a, 0.0), 1.0)
    if q <= 0.0 or q >= 1.0:
        return 0.0 if a == q else math.inf
    t1 = 0.0 if a == 0 else a * math.log(a / q)
    t2 = 0.0 if a == 1 else (1 - a) * math.log((1 - a) / (1 - q))
    return t1 + t2


def mu_y(tau, g_over_l, k_over_l):
    """Mean of Y_c = G_c/L + tau (1 - K_c/L), from E[G]/L and E[K]/L."""
    return g_over_l + tau * (1.0 - k_over_l)


def exp_upper(tau, mu, kind, var=None):
    """Exponent E with P(mean Y >= tau) <= exp(-k E) for i.i.d. Y in [0,1] with mean mu < tau."""
    if mu >= tau:
        return 0.0
    if kind == "KL":
        return kl(tau, mu)
    if kind == "Hoeffding":
        return 2 * (tau - mu) ** 2
    if kind == "Bernstein":       # plug-in variance; deviation Y - mu <= 1 - mu
        t = tau - mu
        return t * t / (2 * var + 2 * (1 - mu) * t / 3)
    raise ValueError(kind)


def exp_lower(tau, mu, kind, var=None):
    """Exponent E with P(mean Y <= tau) <= exp(-k E) for i.i.d. Y in [0,1] with mean mu > tau."""
    if mu <= tau:
        return 0.0
    if kind == "KL":
        return kl(tau, mu)
    if kind == "Hoeffding":
        return 2 * (mu - tau) ** 2
    if kind == "Bernstein":       # deviation mu - Y <= mu
        t = mu - tau
        return t * t / (2 * var + 2 * mu * t / 3)
    raise ValueError(kind)


def y_values(Gcol, K, tau):
    return (Gcol - tau * K) / L + tau


class Params:
    """Plug-in or confidence-adjusted means for one scenario."""

    def __init__(self, gl, kl_g, il, kl_i, label):
        self.gl = gl          # E[G]/L used for the genuine side (upper value)
        self.kl_g = kl_g      # E[K]/L used for the genuine side (lower value)
        self.il = il          # E[I_j]/L used for the impostor side (lower value)
        self.kl_i = kl_i      # E[K]/L used for the impostor side (upper value)
        self.label = label

    def mus(self, tau):
        return mu_y(tau, self.gl, self.kl_g), mu_y(tau, self.il, self.kl_i)


TAUS = np.round(np.arange(0.0005, 0.4, 0.0005), 6)


def best_tau(par, kind, sc=None, j=None):
    """tau maximising min(E_FRR, E_FAR); returns (E*, tau*, E_FRR, E_FAR)."""
    best = (0.0, None, 0.0, 0.0)
    for tau in TAUS:
        mg, mi = par.mus(tau)
        vg = vi = None
        if kind == "Bernstein":
            vg = float(np.var(y_values(sc["G"], sc["K"], tau), ddof=1))
            vi = float(np.var(y_values(sc["I"][:, j], sc["K"], tau), ddof=1))
        eg, ei = exp_upper(tau, mg, kind, vg), exp_lower(tau, mi, kind, vi)
        if min(eg, ei) > best[0]:
            best = (min(eg, ei), float(tau), eg, ei)
    return best


def k_needed(e_star, eps):
    return math.inf if e_star <= 0 else math.ceil(math.log(1 / eps) / e_star)


def normal_k(sc, j, eps, par):
    """Normal approximation (not a bound): smallest k with both one-sided z-scores >= z_eps."""
    z = -sps.norm.ppf(eps)
    best = math.inf
    for tau in TAUS:
        mg, mi = par.mus(tau)
        if not (mg < tau < mi):
            continue
        sg = float(np.std(y_values(sc["G"], sc["K"], tau), ddof=1))
        si = float(np.std(y_values(sc["I"][:, j], sc["K"], tau), ddof=1))
        k = max((z * sg / (tau - mg)) ** 2, (z * si / (mi - tau)) ** 2)
        best = min(best, math.ceil(k))
    return best


# ----------------------------------------------------------------------------------------
# confidence bounds on means of [0,1] variables (one-sided, level 1 - d)
# ----------------------------------------------------------------------------------------
def ucb_hoeffding(x, d):
    return float(np.mean(x)) + math.sqrt(math.log(1 / d) / (2 * len(x)))


def ucb_maurer_pontil(x, d):
    """Empirical Bernstein, Maurer & Pontil 2009, Theorem 4 (one-sided form)."""
    n = len(x)
    v = float(np.var(x, ddof=1))
    return float(np.mean(x)) + math.sqrt(2 * v * math.log(2 / d) / n) + 7 * math.log(2 / d) / (3 * (n - 1))


def ucb_betting(x, d, grid=4000, c=0.75):
    """One-sided betting confidence bound (Waudby-Smith & Ramdas 2024, predictable plug-in).

    For candidate m the capital prod(1 + lam_t (m - X_t)) is a nonnegative supermartingale
    when E[X] >= m; by Ville's inequality it reaches 1/d with probability <= d. The bound
    returned is the largest grid m that is NOT rejected (conservative). Data order: as given.
    """
    x = np.asarray(x, float)
    n = len(x)
    lam = np.empty(n)
    s_mu, s_var = 0.5, 0.25
    acc_x, acc_v = 0.0, 0.25
    for t in range(n):
        lam[t] = math.sqrt(2 * math.log(1 / d) / (n * s_var))
        acc_x += x[t]
        mu_t = (0.5 + acc_x) / (t + 2)
        acc_v += (x[t] - s_mu) ** 2
        s_mu, s_var = mu_t, acc_v / (t + 2)
    not_rejected = 0.0
    for m in np.linspace(0, 1, grid + 1)[1:]:
        lt = np.minimum(lam, c / (1 - m)) if m < 1 else lam
        cap = np.cumprod(1 + lt * (m - x))
        if cap.max() < 1 / d:
            not_rejected = float(m)
    return not_rejected


def lcb(fn, x, d):
    return 1.0 - fn(1.0 - np.asarray(x, float), d)


def confidence_params(sc, method, j, union=True):
    """Means adjusted by one-sided confidence bounds, union over 3 + J statements."""
    n_dev = sc["I"].shape[1]
    d = DELTA_EST / (3 + n_dev) if union else DELTA_EST
    gl, il, kl_ = sc["G"] / L, sc["I"][:, j] / L, sc["K"] / L
    if method == "bootstrap":
        rng = np.random.default_rng(11)
        idx = rng.integers(0, len(gl), (20000, len(gl)))
        q = 100 * d
        return Params(float(np.percentile(gl[idx].mean(1), 100 - q)), float(np.percentile(kl_[idx].mean(1), q)),
                      float(np.percentile(il[idx].mean(1), q)), float(np.percentile(kl_[idx].mean(1), 100 - q)),
                      "bootstrap")
    fn = {"Hoeffding": ucb_hoeffding, "Maurer-Pontil": ucb_maurer_pontil, "betting": ucb_betting}[method]
    return Params(min(1.0, fn(gl, d)), max(0.0, lcb(fn, kl_, d)), max(0.0, lcb(fn, il, d)), min(1.0, fn(kl_, d)), method)


# ----------------------------------------------------------------------------------------
# Monte Carlo of the scripts' decision rule, challenges drawn with replacement
# ----------------------------------------------------------------------------------------
def mc_rates(sc, k, tau, n_draws, seed, replace=True):
    rng = np.random.default_rng(seed)
    n = len(sc["K"])
    if replace:
        c = rng.integers(0, n, (n_draws, k))
    else:
        c = np.argsort(rng.random((n_draws, n)), axis=1)[:, :k]
    kk = sc["K"][c].sum(1)
    g = sc["G"][c].sum(1)
    frr = float(np.mean(g / kk > tau))
    far = [float(np.mean(sc["I"][c, j].sum(1) / kk <= tau)) for j in range(sc["I"].shape[1])]
    return frr, far, c


def tol(p, n):
    return 4 * math.sqrt(max(p, 1.0 / n) * (1 - p) / n) + 2.0 / n


# ----------------------------------------------------------------------------------------
def main():
    rows = load_stats()
    A, B = scenario_a(rows), scenario_b(rows)
    rc = json.load(open(os.path.join(ROOT, "review", "recompute-2026-12-07.json")))

    print("FRR/FAR bounds for the authentication protocol (theory/frr_far.md)")
    print("=" * 78)
    print("\n[0] Input guards")
    check("42 challenge rows in the two statistics files", len(rows) == 42, str(len(rows)))
    check("34 informative challenges (scenario A)", len(A["K"]) == 34, str(len(A["K"])))
    check("10 complete challenges with 8 new samples (scenario B)", len(B["K"]) == 10, str(len(B["K"])))
    for sc in (A, B):
        sc["p_g"] = sc["G"].sum() / sc["K"].sum()
        sc["p_dev"] = sc["I"].sum(0) / sc["K"].sum()
        sc["m"] = sc["K"].mean() / L
        sc["j_min"] = int(np.argmin(sc["p_dev"]))
    check("A genuine pooled 8.2 %", pct(A["p_g"]) == 8.2, f"{pct(A['p_g'], 2)} %")
    check("A impostor pooled 22.3 %", pct(A["p_dev"].mean()) == 22.3, f"{pct(A['p_dev'].mean(), 2)} %")
    check("A per-sample 21.3/29.8/20.0/22.5/18.0 %",
          [pct(x) for x in A["p_dev"]] == [21.3, 29.8, 20.0, 22.5, 18.0], str([pct(x) for x in A["p_dev"]]))
    check("A mean kept islands 36.2", round(A["K"].mean(), 1) == 36.2, str(round(A["K"].mean(), 2)))
    check("B genuine pooled 6.43 %", pct(B["p_g"], 2) == 6.43, f"{pct(B['p_g'], 2)} %")
    check("B closest sample 15.9 % (sample 4)", pct(B["p_dev"].min()) == 15.9 and B["devices"][B["j_min"]] == "oth4",
          f"{pct(B['p_dev'].min(), 2)} %, {B['devices'][B['j_min']]}")
    check("B kept islands 40,40,40,40,40,38,36,39,39,37",
          [int(x) for x in B["K"]] == [40, 40, 40, 40, 40, 38, 36, 39, 39, 37], str([int(x) for x in B["K"]]))

    # -------------------------------------------------------------------------------- 1
    print("\n[1] Protocol as implemented, and the parameters of the theorem")
    for sc in (A, B):
        gk = sc["G"] / sc["K"]
        print(f"  {sc['name']}")
        print(f"    p_intra (pooled ratio sum G / sum K)          = {pct(sc['p_g'], 2)} %")
        print(f"    mean of per-challenge fractions G/K           = {pct(gk.mean(), 2)} %"
              "   (the statistic is the ratio, not this)")
        print(f"    E[K]/L (mean kept share of the 40 islands)    = {sc['m']:.4f}")
        print("    p_inter per impostor sample (pooled ratio)   = "
              + ", ".join(f"{d}: {pct(p)}" for d, p in zip(sc["devices"], sc["p_dev"])))
        print(f"    closest sample: {sc['devices'][sc['j_min']]} at {pct(sc['p_dev'].min(), 2)} %;"
              f" mean over samples {pct(sc['p_dev'].mean(), 2)} %")
    n_diag = sum(1 for r in rows[:30] if 0.1 <= r["answer"]["ref"].count("-") / L <= 0.9)
    print(f"  scenario A classes: {n_diag} near-diagonal + {len(A['K']) - n_diag} random-angle informative challenges")
    inf_rows = [r["answer"] for r in rows if 0.1 <= r["answer"]["ref"].count("-") / L <= 0.9]
    for jv in ("jit0", "jit1"):
        d = np.mean([sum(x != y for x, y in zip(a["ref"], a[jv])) / L for a in inf_rows])
        print(f"  genuine distance without mask, all 40 islands, repeat {jv}: {pct(d, 2)} %")
    # the k = 1 genuine column of results/authentication-rates-pooled.json, same rng stream
    rng0 = np.random.default_rng(0)
    gk = A["G"] / A["K"]
    g1 = []
    for _ in range(20000):
        c0 = rng0.choice(len(gk), 1, replace=False)
        g1.append(gk[c0].sum())
        rng0.integers(0, 5)
    se = gk.std(ddof=1) / math.sqrt(20000)
    print(f"  stored k = 1 'genuine_mean_pct' 8.3: auth_estimate.py stream gives {pct(np.mean(g1), 3)} %;"
          f" its target (mean of G/K) {pct(gk.mean(), 3)} %, MC standard error {pct(se, 3)} %,"
          f" deviation {(np.mean(g1) - gk.mean()) / se:.2f} SE")
    # exact linearisation and tie handling on all draws used below
    _, _, c = mc_rates(A, 16, 0.135, 50000, 1)
    sg, sk = A["G"][c].sum(1), A["K"][c].sum(1)
    tau_q = Fraction(27, 200)
    exact = np.array([Fraction(int(a), int(b)) > tau_q for a, b in zip(sg, sk)])
    script_float = sg / sk > np.arange(0, 0.3, 0.005)[27]      # the script's own threshold value
    ybar = ((sg - 0.135 * sk) / L + 0.135 * 16) / 16 > 0.135
    ties = int(sum(Fraction(int(a), int(b)) == tau_q for a, b in zip(sg, sk)))
    print(f"  ties sum(G)/sum(K) == tau exactly, k=16, tau=13.5 %, 50 000 draws: {ties}")
    check("linearisation: exact rational decision equals the script's float decision",
          bool(np.all(exact == script_float)), f"{int(np.sum(exact != script_float))} disagreements")
    check("linearisation: mean(Y) > tau agrees with the exact decision off ties",
          int(np.sum(exact != ybar)) <= ties, f"{int(np.sum(exact != ybar))} disagreements, {ties} ties")

    # -------------------------------------------------------------------------------- 2
    print("\n[2] Challenges needed for FRR <= eps and FAR <= eps (plug-in means, i.i.d. challenges)")
    print("    exponent E* = max over tau of min(E_FRR(tau), E_FAR(tau)); k = ceil(ln(1/eps)/E*)")
    print("    rigorous given the means: Hoeffding, KL.  Not bounds: Bernstein with plug-in"
          " variance, normal approximation.")
    hdr = f"    {'scenario / impostor':44s} {'method':10s} {'tau*':>6s} {'E*':>8s}" + "".join(
        f" {'k@%g' % e:>8s}" for e in EPS)
    print(hdr)
    table = {}
    for sc in (A, B):
        targets = [("closest " + sc["devices"][sc["j_min"]], sc["j_min"], sc["p_dev"].min()),
                   ("pooled mean (NOT valid)", None, sc["p_dev"].mean())]
        for tname, j, pi in targets:
            par = Params(sc["G"].mean() / L, sc["m"], (pi * sc["K"].sum() / len(sc["K"])) / L, sc["m"], "plug-in")
            for kind in ("Hoeffding", "KL", "Bernstein", "normal"):
                if kind in ("Bernstein", "normal") and j is None:
                    continue
                if kind == "normal":
                    ks = [normal_k(sc, j, e, par) for e in EPS]
                    line = f"    {sc['name'][:1] + ': ' + tname:44s} {kind:10s} {'':>6s} {'':>8s}"
                else:
                    e_star, tau, _, _ = best_tau(par, kind, sc, j)
                    ks = [k_needed(e_star, e) for e in EPS]
                    line = f"    {sc['name'][:1] + ': ' + tname:44s} {kind:10s} {pct(tau):6.2f} {e_star:8.5f}"
                    table[(sc["name"][:1], tname[:7], kind)] = (tau, e_star, ks)
                print(line + "".join(f" {k:8}" for k in ks))
    # why KL is loose: the variance of Y against the Bernoulli variance mu (1 - mu) it allows
    for sc in (A, B):
        tau, _, _ = table[(sc["name"][:1], "closest", "KL")]
        j = sc["j_min"]
        yg, yi = y_values(sc["G"], sc["K"], tau), y_values(sc["I"][:, j], sc["K"], tau)
        print(f"    {sc['name'][:1]} at tau* = {pct(tau)} %: genuine Y mean {yg.mean():.4f} sd {yg.std(ddof=1):.4f}"
              f" (Bernoulli sd {math.sqrt(yg.mean() * (1 - yg.mean())):.4f}); closest impostor Y mean {yi.mean():.4f}"
              f" sd {yi.std(ddof=1):.4f} (Bernoulli sd {math.sqrt(yi.mean() * (1 - yi.mean())):.4f})")
    na = rc["authentication_5_impostors"]["normal_approximation_independent_challenges"]
    print(f"    review C5 vi normal approximation (one impostor mean {na['impostor_mean_sd_within_sample_pct'][0]} %"
          f" for all samples): k@1e-3 = {na['challenges_for_1e-3']}, k@1e-6 = {na['challenges_for_1e-6']}")
    # the unmasked special case of the task statement, for the record
    print("    unmasked special case (K = 40, Y = G/40): exponent = 2 (tau - p)^2 resp. KL(tau || p).")
    e_h = 0.5 * (A["p_dev"].min() - A["p_g"]) ** 2
    print(f"      with p_intra = {pct(A['p_g'])} %, p_inter = {pct(A['p_dev'].min())} %, tau = midpoint:"
          f" E = {e_h:.5f}, k@1e-3 = {k_needed(e_h, 1e-3)}, k@1e-6 = {k_needed(e_h, 1e-6)}")

    # -------------------------------------------------------------------------------- 3
    print("\n[3] Rates of the scripts' rule (with replacement, 200 000 draws) against the bounds")
    print("    FAR: mixture over impostor samples (as the scripts draw them); its bound is the mean"
          " of the per-sample bounds.")
    print(f"    {'sc':2s} {'k':>3s} {'tau%':>5s} {'FRR':>8s} {'KL bnd':>8s} {'Hoef':>8s} {'FAR':>8s}"
          f" {'KL bnd':>8s} {'Hoef':>8s} {'FARclose':>9s} {'KL bnd':>8s} {'RC FRR,FAR':>14s}")
    N = 200000
    rc_a = rc["authentication_5_impostors"]["draws_of_k_challenges"]
    rc_b = rc["authentication_13_impostors"]["challenges_drawn_with_replacement"]
    comp = []
    for sc, ops, rcd in ((A, [(1, .055), (2, .13), (4, .14), (8, .14), (16, .14), (32, .135)], rc_a),
                         (B, [(4, .125), (8, .125), (10, .12), (16, .12), (32, .115)], rc_b)):
        for k, tau in ops:
            frr, far, _ = mc_rates(sc, k, tau, N, 100 + k)
            mg = mu_y(tau, sc["G"].mean() / L, sc["m"])
            mis = [mu_y(tau, sc["I"][:, j].mean() / L, sc["m"]) for j in range(len(far))]
            b_frr = {kd: math.exp(-k * exp_upper(tau, mg, kd)) for kd in ("KL", "Hoeffding")}
            b_far_dev = {kd: [math.exp(-k * exp_lower(tau, mi, kd)) for mi in mis] for kd in ("KL", "Hoeffding")}
            b_far = {kd: float(np.mean(v)) for kd, v in b_far_dev.items()}
            jm = sc["j_min"]
            r = rcd.get(str(k), {})
            r = r.get("with_replacement", r)
            rcs = f"{r['FRR']:.4f},{r['FAR']:.4f}" if r else ""
            print(f"    {sc['name'][0]:2s} {k:3d} {100 * tau:5.1f} {frr:8.4f} {b_frr['KL']:8.4f} {b_frr['Hoeffding']:8.4f}"
                  f" {np.mean(far):8.4f} {b_far['KL']:8.4f} {b_far['Hoeffding']:8.4f} {far[jm]:9.4f}"
                  f" {b_far_dev['KL'][jm]:8.4f} {rcs:>14s}")
            comp.append((sc["name"][0], k, tau, frr, far, b_frr, b_far_dev, r))
    print("  Checks: every Monte Carlo rate stays below its bound (per sample and for the mixture)")
    worst = 0.0
    ok = True
    for name, k, tau, frr, far, b_frr, b_far_dev, r in comp:
        for kd in ("KL", "Hoeffding"):
            ok &= frr <= b_frr[kd] + tol(b_frr[kd], N)
            for j, f in enumerate(far):
                ok &= f <= b_far_dev[kd][j] + tol(b_far_dev[kd][j], N)
        worst = max(worst, frr / b_frr["KL"], max(f / b for f, b in zip(far, b_far_dev["KL"]) if b > 0))
    check("empirical-distribution MC <= KL and Hoeffding bounds", ok, f"largest rate/KL-bound ratio {worst:.3f}")
    ok = True
    msg = []
    for name, k, tau, frr, far, b_frr, b_far_dev, r in comp:
        if r and r.get("threshold_pct") is not None and abs(r["threshold_pct"] - 100 * tau) < 1e-9:
            ok &= abs(frr - r["FRR"]) <= tol(r["FRR"], N) + tol(r["FRR"], 200000)
            ok &= abs(np.mean(far) - r["FAR"]) <= tol(r["FAR"], N) + tol(r["FAR"], 200000)
            msg.append(f"{name}{k}")
    check("reproduces the review's with-replacement FRR and FAR at its thresholds", ok and len(msg) == 11, ",".join(msg))
    # without replacement (the stored files): Hoeffding 1963, section 6, relative to the list mean
    print("  Without replacement (scenario A, the estimator of the stored file), k = 16, tau = 13.5 %:")
    frr_w, far_w, _ = mc_rates(A, 16, 0.135, 50000, 5, replace=False)
    mg = mu_y(0.135, A["G"].mean() / L, A["m"])
    bw = math.exp(-16 * exp_upper(0.135, mg, "KL"))
    bfw = [math.exp(-16 * exp_lower(0.135, mu_y(0.135, A["I"][:, j].mean() / L, A["m"]), "KL")) for j in range(5)]
    print(f"    FRR {frr_w:.4f} (bound {bw:.4f}); FAR per sample {[round(f, 4) for f in far_w]}"
          f" (bounds {[round(b, 4) for b in bfw]})")
    check("without-replacement MC <= KL bound (Hoeffding 1963, Thm 4 / sec. 6)",
          frr_w <= bw + tol(bw, 50000) and all(f <= b + tol(b, 50000) for f, b in zip(far_w, bfw)))

    # -------------------------------------------------------------------------------- 4
    print("\n[4] The means are estimates: one-sided confidence bounds, union over 3 + J statements,"
          f" total {DELTA_EST}")
    for sc in (A, B):
        j = sc["j_min"]
        print(f"  {sc['name']} (impostor side: closest sample {sc['devices'][j]};"
              f" the union covers all {sc['I'].shape[1]} samples)")
        print(f"    {'plug-in':32s} E[G]/L  = {sc['G'].mean() / L:.4f}, E[I]/L  = {sc['I'][:, j].mean() / L:.4f},"
              f" E[K]/L  = {sc['m']:.4f}")
        for method, union in (("Hoeffding", True), ("Maurer-Pontil", True), ("betting", True),
                              ("bootstrap", True), ("bootstrap", False)):
            par = confidence_params(sc, method, j, union)
            method = method + ("" if union else ", 95 % each") + (" (approx.)" if method == "bootstrap" else "")
            p_g_eff = par.gl / par.kl_g if par.kl_g > 0 else math.inf
            p_i_eff = par.il / par.kl_i if par.kl_i > 0 else 0.0
            e_star, tau, _, _ = best_tau(par, "KL")
            ks = [k_needed(e_star, e) for e in EPS]
            print(f"    {method:32s} E[G]/L <= {par.gl:.4f}, E[I]/L >= {par.il:.4f}, E[K]/L in"
                  f" [{par.kl_g:.4f}, {par.kl_i:.4f}]  ->  gap {'YES' if e_star > 0 else 'none'}"
                  + (f", tau* {pct(tau)} %, k = {ks}" if e_star > 0 else ""))
            table[(sc["name"][:1], "conf", method)] = (tau, e_star, ks, p_g_eff, p_i_eff)
    # how many characterisation challenges a Hoeffding interval would need
    n_dev = A["I"].shape[1]
    d = DELTA_EST / (3 + n_dev)
    gap = A["m"] * (A["p_dev"].min() - A["p_g"])
    n_need = math.ceil(math.log(1 / d) / (2 * (gap / 2) ** 2))
    print(f"  Hoeffding intervals close the gap (half-width < {gap / 2:.4f} in Y units) only from"
          f" n = {n_need} characterisation challenges (scenario A means, {3 + n_dev} statements).")

    # -------------------------------------------------------------------------------- 5
    print("\n[5] Population of impostor samples: the per-sample theorem says nothing about samples"
          " with p_inter <= tau")
    for sc, rc_vc in ((A, rc["authentication_5_impostors"]["impostor_distance_variance_components"]),
                      (B, rc["authentication_13_impostors"]["impostor_distance_variance_components"])):
        D = sc["I"] / sc["K"][:, None]
        n, ns = D.shape
        gm = D.mean(); a = D.mean(1) - gm; b = D.mean(0) - gm
        res = D - gm - a[:, None] - b[None, :]
        ms_s = n * (b ** 2).sum() / (ns - 1); ms_e = (res ** 2).sum() / ((n - 1) * (ns - 1))
        sd_b = math.sqrt(max(0.0, (ms_s - ms_e) / n))
        f_p = float(sps.f.sf(ms_s / ms_e, ns - 1, (n - 1) * (ns - 1)))
        tau = table[(sc["name"][:1], "closest", "KL")][0]
        floor = sps.norm.cdf((tau - gm) / sd_b) if sd_b > 0 else 0.0
        print(f"  {sc['name'][:1]}: mean {pct(gm)} %, sd between samples {pct(sd_b)} %"
              f" (review: {rc_vc['sd_between_impostors_pct']} %), F test p = {f_p:.4f}; share of a normal sample population"
              f" with mean distance <= tau* = {pct(tau)} %: {floor:.2e}")
        check(f"{sc['name'][:1]}: variance component matches the review",
              abs(pct(sd_b) - rc_vc["sd_between_impostors_pct"]) <= 0.05)
        print(f"     a fresh sample is closer than all {ns} measured ones with probability"
              f" 1/{ns + 1} = {1 / (ns + 1):.3f} (exchangeability); 0 of {ns} accepted gives FAR < "
              f"{1 - 0.05 ** (1 / ns):.3f} at 95 %")

    # -------------------------------------------------------------------------------- 6
    print("\n[6] Checks that can fail")
    # (a) extremal two-point distribution: the KL bound is nearly tight, wrong bounds are caught
    print("  (a) Bernoulli (two-point {0,1}) challenges: the extremal case of the convexity step")
    rng = np.random.default_rng(42)
    M = 2_000_000
    caught_15, caught_norm, ok_kl = [], [], True
    for p, tau, side in ((0.1, 0.3, "upper"), (0.3, 0.1, "lower")):
        for k in (10, 20, 40, 80):
            if side == "upper":
                exact = float(sps.binom.sf(math.ceil(tau * k - 1e-9) - 1, k, p))     # P(mean >= tau)
                mc = float(np.mean(rng.binomial(k, p, M) >= math.ceil(tau * k - 1e-9)))
                z = (tau - p) * math.sqrt(k) / math.sqrt(p * (1 - p))
            else:
                exact = float(sps.binom.cdf(math.floor(tau * k + 1e-9), k, p))       # P(mean <= tau)
                mc = float(np.mean(rng.binomial(k, p, M) <= math.floor(tau * k + 1e-9)))
                z = (p - tau) * math.sqrt(k) / math.sqrt(p * (1 - p))
            ex = exp_upper if side == "upper" else exp_lower      # the functions used in [2]-[4]
            e = ex(tau, p, "KL")
            bound = math.exp(-k * e)
            hoef = math.exp(-k * ex(tau, p, "Hoeffding"))
            wrong15 = math.exp(-1.5 * k * e)
            normal = float(sps.norm.sf(z))
            ok_kl &= exact <= bound and bound <= hoef and abs(mc - exact) <= tol(exact, M)
            if mc > wrong15 + tol(wrong15, M):
                caught_15.append((side, k))
            if mc > normal + tol(normal, M):
                caught_norm.append((side, k))
            print(f"      {side:5s} p={p} tau={tau} k={k:3d}: exact {exact:.3e}  MC {mc:.3e}  KL {bound:.3e}"
                  f"  Hoeffding {hoef:.3e}  exp(-1.5 k KL) {wrong15:.3e}  normal {normal:.3e}")
    check("exact tail <= KL bound <= Hoeffding bound, MC agrees with exact", ok_kl)
    check("too-small bound exp(-1.5 k KL) is detected by MC", len(caught_15) >= 2, str(caught_15))
    check("normal approximation is detected as not a bound", len(caught_norm) >= 2, str(caught_norm))
    # (b) the masked statistic with random K, extremal G in {0, K}
    print("  (b) masked statistic, K in {1, 40} (P = 0.7, 0.3), G in {0, K} with P(G = K) = 0.08,"
          " ratio rule, tau = 0.2")
    ok_m = True
    caught_m = []
    p_bad, tau = 0.08, 0.2
    m = (0.7 * 1 + 0.3 * 40) / L
    mu = mu_y(tau, p_bad * m, m)                       # E[Y] = E[G]/L + tau (1 - E[K]/L)
    for k in (20, 40, 80, 160):
        Ks = np.where(rng.random((200000, k)) < 0.7, 1, 40)
        Gs = Ks * (rng.random((200000, k)) < p_bad)
        rate = float(np.mean(Gs.sum(1) / Ks.sum(1) > tau))
        bnd = math.exp(-k * exp_upper(tau, mu, "KL"))
        naive = math.exp(-k * kl(tau, p_bad))          # treats the ratio like a mean of k fractions
        ok_m &= rate <= bnd + tol(bnd, 200000)
        if rate > naive + tol(naive, 200000):
            caught_m.append(k)
        print(f"      k={k:3d}: rate {rate:.3e}  bound KL(tau||mu(tau)) {bnd:.3e}  naive KL(tau||p) {naive:.3e}")
    check("masked-statistic MC <= masked KL bound", ok_m)
    check("naive bound that ignores the mask is detected", len(caught_m) >= 1, str(caught_m))
    # (c) data: a bound that assumes 40 independent islands per challenge is contradicted
    print("  (c) data: a bit-level Hoeffding bound over the kept islands (N = sum K independent bits),"
          " exp(-2 N (tau - p)^2) with N = k * n_bits * m")
    caught_bits = []
    for name, k, tau, frr, far, b_frr, b_far_dev, r in comp:
        if name != "A":
            continue
        sc = A
        gapg = tau - (sc["G"].sum() / sc["K"].sum())
        for nb in (40, 16):
            bb = math.exp(-2 * k * nb * sc["m"] * gapg ** 2) if gapg > 0 else 1.0
            if frr > bb + tol(bb, N):
                caught_bits.append((k, nb, round(frr, 4), float("%.2e" % bb)))
    print(f"      violations (k, bits per challenge, FRR, bit-level bound): {caught_bits}")
    check("bit-level bound with 40 independent islands is contradicted by the data",
          any(nb == 40 for _, nb, _, _ in caught_bits))

    # (d) pooled-mean FAR bound under impostor heterogeneity
    print("  (d) data: FAR bound with the pooled impostor mean, scenario A, tau = 19 % (above sample 6)")
    tau = 0.19
    viol = []
    for k in (64, 256, 1024):
        _, far, _ = mc_rates(A, k, tau, 20000, 900 + k)
        mix = float(np.mean(far))
        mu_pool = mu_y(tau, A["I"].mean() / L, A["m"])
        bp = math.exp(-k * exp_lower(tau, mu_pool, "KL"))
        bd = float(np.mean([math.exp(-k * exp_lower(tau, mu_y(tau, A["I"][:, j].mean() / L, A["m"]), "KL"))
                            for j in range(5)]))
        print(f"      k={k:4d}: mixture FAR {mix:.4f} (sample 6: {far[4]:.4f})  mean of per-sample bounds {bd:.4f}"
              f"  pooled-mean bound {bp:.4f}")
        if mix > bp + tol(bp, 20000):
            viol.append(k)
        check(f"k={k}: mixture FAR <= mean of per-sample bounds", mix <= bd + tol(bd, 20000))
    check("pooled-mean FAR bound is contradicted (impostor heterogeneity)", len(viol) >= 1, str(viol))

    print("\n" + ("ALL CHECKS PASSED" if not FAILED else f"FAILED: {FAILED}"))
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
