"""Recompute the numbers behind review/consistency-2026-12-07.md and the numbers in REPORT.md
that no stored analysis file carries. CPU only: reads results/ and scripts/, runs no simulator.

    python review/recompute.py

writes review/recompute-2026-12-07.json and exits 1 if a number quoted in the review or the
report no longer matches the data. Needs numpy and scipy (both come with
`pip install flatspin==2.6 scikit-learn`). The flatspin astroid table is read from the installed
flatspin package if there is one; that section is skipped otherwise.
"""
import importlib.util
import itertools
import json
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from scipy import stats as sps
from scipy.optimize import brentq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
SCR = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCR)
from mm_asi import challenge, islands  # noqa: E402  (geometry and challenge generator of the study)

ISL = islands(4)
AX = [ax for _, _, ax in ISL]
S6 = ["ref"] + [f"oth{s}" for s in range(2, 7)]
OTH = S6[1:]
OUT, CHECKS = {}, []


def load(name):
    rows = [json.loads(l) for l in open(os.path.join(RES, name)) if l.strip()]
    assert rows, f"{name}: no rows"
    return rows


def stored(name):
    return json.load(open(os.path.join(RES, name)))


def fhd(a, b):
    return sum(x != y for x, y in zip(a, b)) / len(a)


def flips(s):
    return s.count("-") / len(s)


def h2(p):
    return 0.0 if p <= 0 or p >= 1 else -p * math.log2(p) - (1 - p) * math.log2(1 - p)


def pct(x, nd=1):
    return round(100 * float(x), nd)


def saturated(ans):
    """Every island of each direction points the same way (as in scripts/cloud/final_analyse.py)."""
    return all(len({a for a, ax in zip(ans, AX) if ax == k}) == 1 for k in (0, 1))


def informative(r):
    return 0.1 <= flips(r["answer"]["ref"]) <= 0.9


def boot(per_unit, n=20000, seed=1):
    """95 % percentile bootstrap of the mean, resampling the units given (challenges)."""
    x = np.asarray(per_unit, float)
    idx = np.random.default_rng(seed).integers(0, len(x), (n, len(x)))
    m = x[idx].mean(axis=1)
    return [pct(np.percentile(m, 2.5)), pct(np.percentile(m, 97.5))]


def expect(name, got, want, tol=0.0):
    ok = (got == want) if isinstance(want, (str, bool, list)) else abs(float(got) - float(want)) <= tol + 1e-9
    CHECKS.append({"name": name, "got": got, "want": want, "ok": bool(ok)})


def best_threshold(g, im):
    """Threshold that minimises (FRR + FAR) / 2 on the given draws, as in scripts/auth_estimate.py."""
    return min(((float(np.mean(g > t)) + float(np.mean(im <= t))) / 2, t) for t in np.arange(0, 0.3, 0.005))[1]


def subsets(rng, draws, n, k, replace):
    if replace:
        return rng.integers(0, n, (draws, k))
    return np.argsort(rng.random((draws, n)), axis=1)[:, :k]


def gsw(theta_deg, hc, b, c, beta, gamma):
    """Switching field (T) of flatspin's generalised Stoner-Wohlfarth astroid at an angle to the
    long axis (same form as scripts/astroid_fit.py)."""
    t = math.radians(theta_deg)
    P, Q = b * hc, c * hc
    f = lambda x: (x * abs(math.cos(t)) / P) ** (2 / gamma) + (x * abs(math.sin(t)) / Q) ** (2 / beta) - 1
    return brentq(f, 1e-6, 10.0)


# --------------------------------------------------------------------------------------------
def sec_reproduce():
    """Run the repository's analysis scripts again and compare with the stored JSON files."""
    py, res = sys.executable, {}
    jobs = [
        ("mumax-modal-stats-diagonal-analysis.json", ["stats_analyse.py", "mumax-modal-stats-diagonal-80-90mT.jsonl"]),
        ("mumax-modal-stats-random-analysis.json", ["stats_analyse.py", "mumax-modal-stats-random-80-90mT.jsonl"]),
        ("mumax-modal-stats-diagonal-masking.json", ["mask_analyse.py", "mumax-modal-stats-diagonal-80-90mT.jsonl"]),
        ("mumax-modal-stats-random-masking.json", ["mask_analyse.py", "mumax-modal-stats-random-80-90mT.jsonl"]),
        ("authentication-rates-pooled.json", ["auth_estimate.py", "mumax-modal-stats-diagonal-80-90mT.jsonl",
                                              "mumax-modal-stats-random-80-90mT.jsonl"]),
        ("authentication-rates-13-impostors.json", ["auth_imp.py", "mumax-modal-stats-diagonal-80-90mT.jsonl",
                                                    "mumax-modal-stats-random-80-90mT.jsonl",
                                                    "mumax-modal-impostors-80-90mT.jsonl"]),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        for target, (script, *inputs) in jobs:
            out = os.path.join(tmp, target)
            p = subprocess.run([py, os.path.join(SCR, script)] + [os.path.join(RES, i) for i in inputs] + [out],
                               capture_output=True, text=True)
            assert p.returncode == 0, f"{script}: {p.stderr[-400:]}"
            new, old = json.load(open(out)), stored(target)
            old.pop("note", None)
            res[target] = new == old
            expect(f"reproduce.{target}", new == old, True)
    OUT["reproduce_stored_analysis_files"] = res


# --------------------------------------------------------------------------------------------
def sec_flatspin_round():
    sweep = load("gpu-sweep.jsonl")
    bench = load("gpu-bench.jsonl")
    order = load("order-840.jsonl")
    rnd = [x for r in order for x in r["random_order_vs_max"]]
    s1, s2 = stored("surrogate-840.json"), stored("surrogate-840-8000.json")
    OUT["flatspin_round"] = {
        "source": ["gpu-sweep.jsonl", "gpu-bench.jsonl", "order-840.jsonl", "surrogate-840.json", "surrogate-840-8000.json"],
        "result1_model_error_over_thermal": [{"magnets": 2 * r["size"] * (r["size"] + 1), "band_mT": [1e3 * a for a in r["amp"]],
                                              "thermal_pct": pct(r["intra"]), "model_error_pct": pct(r["sens"]),
                                              "other_sample_pct": pct(r["inter"]), "ratio": round(r["sens"] / r["intra"], 2)}
                                             for r in sweep],
        "result2_time_exponent": {
            "local": [{"from": a["spins"], "to": b["spins"],
                       "exponent": round(math.log(b["sec"] / a["sec"]) / math.log(b["spins"] / a["spins"]), 2)}
                      for a, b in zip(bench, bench[1:])],
            "overall_220_to_20200": round(math.log(bench[-1]["sec"] / bench[0]["sec"]) / math.log(bench[-1]["spins"] / bench[0]["spins"]), 2),
            "steps_per_magnet": [round(b["steps"] / b["spins"], 2) for b in bench]},
        "result4_update_rule": {"random_order_mean_pct": pct(np.mean(rnd)), "min_pct": pct(min(rnd)), "max_pct": pct(max(rnd)),
                                "all_at_once_mean_pct": pct(np.mean([r["all_at_once_vs_max"] for r in order])),
                                "steps_one_at_a_time_mean": round(float(np.mean([r["steps_max"] for r in order])), 1),
                                "steps_all_at_once_mean": round(float(np.mean([r["steps_all"] for r in order])), 1)},
        "result3_first_network": {"majority_pct": pct(s1["majority_vs_W"], 2), "network_1600_pct": pct(s1["curve"][-1]["mlp_vs_W"], 2),
                                  "ms_per_response": s1["curve"][-1]["ms_per_answer"]},
        "result6_second_network": {"majority_pct": pct(s2["majority_vs_W"]), "exact_0K_simulation_pct": pct(s2["sim_vs_W"]),
                                   "curve": [{"trained_on": c["train_on"], "pairs": c["train"], "error_pct": pct(c["vs_W"])} for c in s2["curve"]]},
    }
    ratios = [x["ratio"] for x in OUT["flatspin_round"]["result1_model_error_over_thermal"] if x["band_mT"] == [75.0, 80.0]]
    expect("result1.ratio_min_75_80", min(ratios), 3.7, 0.05)
    expect("result1.ratio_max_75_80", max(ratios), 4.54, 0.05)
    expect("result2.exponent_overall", OUT["flatspin_round"]["result2_time_exponent"]["overall_220_to_20200"], 1.24, 0.01)


# --------------------------------------------------------------------------------------------
def sec_pulsed():
    nui = load("mumax-nuisance-4x4-70-80mT.jsonl")
    use = [r for r in nui if r["flipped"] >= 0.1]
    groups = {"model_error_1pct": ["err0", "err1", "err2"], "other_sample": ["oth2", "oth3", "oth4"],
              "damping_0.01": ["alpha01"], "cells_4nm": ["cell4"], "pulses_1ns": ["pulse1ns"]}
    rows = load("mumax-modal-scan-regime-5ns.jsonl")
    assert not any("error" in r for r in rows)
    reg = [r for r in rows if r["test"] == "regime"]
    scan = [r for r in rows if r["test"] == "scan"]
    useful = [r for r in reg if 0.1 <= r["flipped"] <= 0.9 and not saturated(r["answer"]["ref"])]
    qs_flips = [round(40 * flips(r["answer"]["qs"])) for r in reg]
    # check of the challenge generator: a saturating challenge ends along its last field
    hit, miss = [], []
    for r in scan:
        if r["band_mT"][0] < 110:
            continue
        for shift, acc in ((0, hit), (1, miss)):
            amp, ang = challenge(r["seed"] + shift, r["band_mT"][0] / 1e3, r["band_mT"][1] / 1e3)[-1]
            pred = "".join("+" if (math.cos(ang) if ax == 0 else math.sin(ang)) > 0 else "-" for ax in AX)
            acc.append(1 - fhd(pred, r["answer"]["ref"]))
    OUT["pulsed_rounds"] = {
        "result8": {"source": "mumax-nuisance-4x4-70-80mT.jsonl", "challenges": len(nui), "useful": len(use),
                    "mean_pct": {k: pct(np.mean([r[x] for r in use for x in v])) for k, v in groups.items()},
                    "hours": round(sum(r["wall_s"] for r in nui) / 3600, 2)},
        "result10": {"source": "mumax-modal-scan-regime-5ns.jsonl", "challenges": len(reg), "useful": len(useful),
                     "mean_pct_useful": {k: pct(np.mean([r["dist"][k] for r in useful])) for k in ("alpha016", "err0", "err1", "oth2", "oth3", "qs")},
                     "quasi_static_response_flips_no_island": {"of_all": [sum(q == 0 for q in qs_flips), len(reg)],
                                                               "of_useful": [sum(flips(r["answer"]["qs"]) == 0 for r in useful), len(useful)]},
                     "quasi_static_flipped_islands_per_challenge": sorted(qs_flips),
                     "mean_share_flipped_by_5ns_pulses_useful_pct": pct(np.mean([r["flipped"] for r in useful])),
                     "scan": [{"band_mT": [lo, lo + 10],
                               "flipped_pct": sorted(pct(r["flipped"]) for r in scan if r["band_mT"][0] == lo),
                               "plain_saturation": sum(saturated(r["answer"]["ref"]) for r in scan if r["band_mT"][0] == lo),
                               "n": sum(r["band_mT"][0] == lo for r in scan)} for lo in range(80, 160, 10)],
                     "scan_samples_per_challenge": sorted({len(r["answer"]) for r in scan})},
        "challenge_generator_check": {
            "what": "responses of the scan at 110 mT and above against saturation along the last field of the regenerated challenge",
            "agreement_right_seed_pct": pct(np.mean(hit)), "agreement_seed_plus_one_pct": pct(np.mean(miss)), "n": len(hit)},
    }
    expect("result8.useful", len(use), 10)
    expect("result10.useful", len(useful), 17)
    expect("result10.qs_flips_nothing_of_all", sum(q == 0 for q in qs_flips), 18)
    expect("result10.qs_flips_nothing_of_useful", sum(flips(r["answer"]["qs"]) == 0 for r in useful), 15)


# --------------------------------------------------------------------------------------------
def sec_result11_12():
    rows = load("mumax-modal-qs-75-100mT.jsonl")
    assert len(rows) == 60 and not any("error" in r for r in rows)
    A = lambda r, k: r["answer"][k]
    use = [r for r in rows if 0.1 <= r["flipped"] <= 0.9 and not saturated(A(r, "ref"))]
    intra = np.array([np.mean([fhd(A(r, "ref"), A(r, j)) for j in ("jit0", "jit1")]) for r in use])
    err = np.array([np.mean([fhd(A(r, "ref"), A(r, j)) for j in ("err0", "err1", "err2")]) for r in use])
    inter = np.array([np.mean([fhd(A(r, "ref"), A(r, j)) for j in ("oth2", "oth3")]) for r in use])
    oo = np.array([fhd(A(r, "oth2"), A(r, "oth3")) for r in use])
    c42 = np.array([fhd(A(r, "cell4"), A(r, "cell2.5")) for r in use])
    flip = np.array([r["flipped"] for r in use])
    M = np.array([[A(r, "ref")[i] != A(r, j)[i] for i in range(40)] for r in use for j in ("jit0", "jit1")]).mean(axis=0)
    inf25 = [r for r in rows if 0.1 <= flips(A(r, "cell2.5")) <= 0.9]
    OUT["result11"] = {
        "source": "mumax-modal-qs-75-100mT.jsonl", "challenges": len(rows), "informative_5nm_reference": len(use),
        "not_informative_share_pct": pct(1 - len(use) / len(rows)),
        "informative_by_2.5nm_response_10_90": len(inf25),
        "of_which_plain_saturation_at_2.5nm": sum(saturated(A(r, "cell2.5")) for r in inf25),
        "symmetric_mean_pct": {"intra": pct(intra.mean()), "model_error": pct(err.mean()), "inter": pct(inter.mean()),
                               "cells_4nm_vs_2.5nm": pct(c42.mean())},
        "bootstrap_by_challenge_95": {"intra": boot(intra), "model_error": boot(err), "inter": boot(inter),
                                      "model_error_minus_intra": [pct((err - intra).mean())] + boot(err - intra),
                                      "sample2_vs_sample3": [pct(oo.mean())] + boot(oo)},
        "share_inter_above_intra": round(float(np.mean(inter > intra)), 2),
        "share_model_error_above_intra": round(float(np.mean(err > intra)), 2),
        "corr_inter_flipped_share": round(float(np.corrcoef(inter, flip)[0, 1]), 2),
        "distinct_reference_responses": [len({A(r, "ref") for r in use}), len(use)],
        "per_island_share_of_repeats_that_differ_pct": [pct(M.min()), pct(M.max())],
        "seconds_per_response_median": {k: float(np.median([r["sec"][k] for r in rows])) for k in ("ref", "cell4", "cell2.5")},
    }
    expect("result11.informative", len(use), 36)

    mesh = {r["seed"]: r for r in load("mumax-modal-mesh-80-90mT.jsonl")}
    qs = {r["seed"]: r for r in rows}
    seeds = sorted(mesh)
    assert seeds == sorted(r["seed"] for r in use if r["band_mT"] == [80.0, 90.0])
    ref25 = {s: qs[s]["answer"]["cell2.5"] for s in seeds}
    d = {name: [fhd(get(s), ref25[s]) for s in seeds] for name, get in (
        ("5nm", lambda s: qs[s]["answer"]["ref"]), ("4nm", lambda s: qs[s]["answer"]["cell4"]),
        ("3nm", lambda s: mesh[s]["answer"]["ref3"]), ("2nm", lambda s: mesh[s]["answer"]["ref2"]),
        ("jitter", lambda s: mesh[s]["answer"]["jit0_2.5"]), ("model_error", lambda s: mesh[s]["answer"]["err0_2.5"]),
        ("other_sample", lambda s: mesh[s]["answer"]["oth2_2.5"]))}
    inf = [i for i, s in enumerate(seeds) if 0.1 <= flips(ref25[s]) <= 0.9]
    OUT["result12"] = {
        "source": ["mumax-modal-mesh-80-90mT.jsonl", "mumax-modal-qs-75-100mT.jsonl"], "seeds": seeds,
        "mean_distance_to_2.5nm_pct": {k: pct(np.mean(v), 2) for k, v in d.items()},
        "2nm_vs_2.5nm_per_seed_pct": {str(s): pct(x) for s, x in zip(seeds, d["2nm"])},
        "2nm_identical_to_2.5nm": [sum(x == 0 for x in d["2nm"]), len(seeds)],
        "jitter_per_seed_pct": {str(s): pct(x) for s, x in zip(seeds, d["jitter"])},
        "jitter_repeat_identical": [sum(x == 0 for x in d["jitter"]), len(seeds)],
        "flipped_share_at_2.5nm_pct": {str(s): pct(flips(ref25[s])) for s in seeds},
        "challenges_informative_at_2.5nm": len(inf),
        "on_those_mean_pct": {k: pct(np.mean([d[k][i] for i in inf])) for k in ("jitter", "model_error", "other_sample", "2nm")},
        "seconds_per_response_median": {"3nm": float(np.median([mesh[s]["sec"]["ref3"] for s in seeds])),
                                        "2nm": float(np.median([mesh[s]["sec"]["ref2"] for s in seeds])),
                                        "2.5nm": float(np.median([mesh[s]["sec"][k] for s in seeds for k in ("jit0_2.5", "err0_2.5", "oth2_2.5")]))},
    }
    expect("result12.2nm_identical", sum(x == 0 for x in d["2nm"]), 6)
    expect("result12.4nm_vs_2.5nm_same_10", pct(np.mean(d["4nm"])), 3.0, 0.05)
    expect("result12.3nm_vs_2.5nm", pct(np.mean(d["3nm"])), 11.5, 0.05)

    # cheap-model test set (results 13 and 15): calibration = even seeds, test = odd seeds
    test = [r for r in rows if r["seed"] % 2 == 1]
    t_inf = [r for r in test if 0.1 <= flips(A(r, "cell2.5")) <= 0.9]
    def like(grp):
        return {"n": len(grp),
                "nothing_flips_pct": pct(np.mean([flips(A(r, "cell2.5")) for r in grp])),
                "other_sample_5nm_vs_reference_5nm_pct": pct(np.mean([r["dist"][k] for r in grp for k in ("oth2", "oth3")])),
                "other_sample_5nm_vs_reference_2.5nm_pct": pct(np.mean([fhd(A(r, k), A(r, "cell2.5")) for r in grp for k in ("oth2", "oth3")])),
                "jittered_repeat_5nm_vs_reference_5nm_pct": pct(np.mean([r["dist"][k] for r in grp for k in ("jit0", "jit1")])),
                "reference_5nm_vs_reference_2.5nm_pct": pct(np.mean([r["dist"]["cell2.5"] for r in grp]))}
    att13, att15 = stored("flatspin-vs-mumax-literature-astroid.json"), stored("flatspin-vs-mumax-fitted-astroid.json")
    def grid_summary(att):  # each grid row: [calibration error, threshold h_k (T), coupling (T), astroid shape]
        g = att["grid"]
        hks = sorted({x[1] for x in g})
        return {"thresholds_mT": [round(1e3 * hks[0]), round(1e3 * hks[-1])], "couplings_T": sorted({x[2] for x in g}),
                "astroid_shapes_b_beta_gamma": sorted({tuple(x[3]) for x in g}),
                "calibration_error_range_pct": [pct(min(x[0] for x in g)), pct(max(x[0] for x in g))],
                "lowest_calibration_error_per_threshold_pct": {f"{round(1e3 * hk)} mT": pct(min(x[0] for x in g if x[1] == hk))
                                                               for hk in hks}}
    OUT["cheap_model_test_set"] = {
        "source": ["mumax-modal-qs-75-100mT.jsonl", "flatspin-vs-mumax-literature-astroid.json", "flatspin-vs-mumax-fitted-astroid.json"],
        "calibration_challenges_even_seeds": len(rows) - len(test), "test_challenges_odd_seeds": len(test),
        "all_test": like(test), "informative_test": like(t_inf),
        "informative_test_bands_mT": {f"{int(lo)}-{int(hi)}": sum(r["band_mT"] == [lo, hi] for r in t_inf)
                                      for lo, hi in sorted({tuple(r["band_mT"]) for r in t_inf})},
        "informative_test_plain_saturation": sum(saturated(A(r, "cell2.5")) for r in t_inf),
        "attack_result13": {"best_grid_point": att13["fit"], "grid_points": len(att13["grid"]), "grid": grid_summary(att13)},
        "attack_result15": {"best_grid_point": att15["fit"], "grid_points": len(att15["grid"]), "grid": grid_summary(att15),
                            "wrong_sample_thresholds_pct": att15["other_thresholds"]["test_dist_pct"]},
        "point_dipole_coupling_estimate_T": round(1e-7 * 860e3 * (math.pi / 4 * 220e-9 * 80e-9 * 25e-9) / (300e-9) ** 3, 5),
    }
    expect("cheap_model.calibration", len(rows) - len(test), 32)
    expect("cheap_model.test", len(test), 28)
    expect("cheap_model.informative", len(t_inf), 15)
    expect("cheap_model.result13_grid_best", OUT["cheap_model_test_set"]["attack_result13"]["grid"]["calibration_error_range_pct"][0], 48.4, 0.05)
    expect("cheap_model.result13_grid_worst", OUT["cheap_model_test_set"]["attack_result13"]["grid"]["calibration_error_range_pct"][1], 52.0, 0.05)


# --------------------------------------------------------------------------------------------
def sec_astroid():
    ast = load("mumax-single-island-astroid-2.5nm.jsonl")
    mm = {r["angle_deg"]: r["switch_mT"] for r in ast if r["switch_mT"] is not None}
    fit = stored("mumax-single-island-astroid-fit.json")["fit"]
    sets = {"README 'published astroid' (h_k 0.186 T with b 0.41, beta 1.5, gamma 3.9)": (0.186, 0.41, 1.0, 1.5, 3.9),
            "flatspin 2.6 software defaults (hc 0.2, b 0.41, beta 1.5, gamma 3.9)": (0.2, 0.41, 1.0, 1.5, 3.9),
            "flatspin paper, square ice (h_k 0.186, b 0.4, beta 3, gamma 3)": (0.186, 0.4, 1.0, 3.0, 3.0),
            "flatspin paper, MuMax3-matched shape (b 0.38, beta 1.5, gamma 3.2) at h_k 0.186": (0.186, 0.38, 1.0, 1.5, 3.2),
            "clocking paper (h_k 0.2, b 0.38, beta 1.3, gamma 3.6)": (0.2, 0.38, 1.0, 1.3, 3.6)}
    grid = [2.5 * i for i in range(1, 36)]
    def curve(p):
        v = {a: 1e3 * gsw(a, *p) for a in grid}
        return {"at_2.5deg_mT": round(v[2.5], 1), "at_45deg_mT": round(v[45.0], 1), "minimum_mT": round(min(v.values()), 1),
                "minimum_at_deg": min(v, key=v.get)}
    res = {"source": ["mumax-single-island-astroid-2.5nm.jsonl", "mumax-single-island-astroid-fit.json"],
           "mumax_ellipse_220x80x25_mT": {str(k): v for k, v in mm.items()},
           "mumax_minimum_mT": min(mm.values()), "fit_b_parallel_over_perpendicular": round(fit["P_par_T"] / fit["Q_perp_T"], 3),
           "fit_threshold_perpendicular_T": round(fit["Q_perp_T"], 3),
           "attack_threshold_over_single_island_fit": round(stored("flatspin-vs-mumax-fitted-astroid.json")["fit"]["hk_T"] / fit["Q_perp_T"], 3),
           "parameter_sets": {k: curve(v) for k, v in sets.items()}}
    spec = importlib.util.find_spec("flatspin")
    table = os.path.join(os.path.dirname(spec.origin), "astroids.csv") if spec and spec.origin else None
    if table and os.path.exists(table):
        rowsx = []
        for line in open(table):
            f = line.split()
            if line.startswith("#") or len(f) != 10 or (f[1], f[2]) != ("220", "80"):
                continue
            p = tuple(float(x) for x in f[5:10])
            rowsx.append({"shape": f[0], "thickness_nm": float(f[3]), "hc_T": p[0], "b": p[1], "c": p[2], "beta": p[3], "gamma": p[4], **curve(p)})
        res["flatspin_package_table_220x80nm"] = rowsx
        st = next(r for r in rowsx if r["shape"] == "stadium" and r["thickness_nm"] == 25)
        expect("astroid.package_stadium_25nm_b", st["b"], 0.367, 0.001)
    else:
        res["flatspin_package_table_220x80nm"] = "flatspin is not installed; section skipped"
    try:  # the software defaults, read from the installed package
        import inspect
        from flatspin.model import SpinIce
        par = inspect.signature(SpinIce.__init__).parameters
        res["flatspin_package_defaults"] = {k: par[k].default for k in ("hc", "alpha", "sw_b", "sw_c", "sw_beta", "sw_gamma", "flip_mode") if k in par}
    except Exception:
        res["flatspin_package_defaults"] = "flatspin is not installed; section skipped"
    OUT["astroid"] = res
    expect("astroid.fit_b", res["fit_b_parallel_over_perpendicular"], 0.856, 0.001)
    expect("astroid.mumax_minimum_mT", res["mumax_minimum_mT"], 101.0)


# --------------------------------------------------------------------------------------------
def stats_runs():
    d = sorted(load("mumax-modal-stats-diagonal-80-90mT.jsonl"), key=lambda r: r["seed"])
    r = sorted(load("mumax-modal-stats-random-80-90mT.jsonl"), key=lambda r: r["seed"])
    assert len(d) == 30 and len(r) == 12 and not any("error" in x for x in d + r)
    return d, r


def sec_stats():
    diag, rnd = stats_runs()
    def block(grp):
        a = [r["answer"] for r in grp]
        intra = np.array([[fhd(x["ref"], x["jit0"]), fhd(x["ref"], x["jit1"])] for x in a])
        inter15 = np.array([np.mean([fhd(x[p], x[q]) for p, q in itertools.combinations(S6, 2)]) for x in a])
        inter_ref = np.array([np.mean([fhd(x["ref"], x[s]) for s in OTH]) for x in a])
        inter_oth = np.array([np.mean([fhd(x[p], x[q]) for p, q in itertools.combinations(OTH, 2)]) for x in a])
        flat = intra.ravel()
        idx = np.random.default_rng(1).integers(0, len(flat), (20000, len(flat)))
        fl = flat[idx].mean(axis=1)
        min15 = [min(fhd(x[p], x[q]) for p, q in itertools.combinations(S6, 2)) for x in a]
        min5 = [min(fhd(x["ref"], x[s]) for s in OTH) for x in a]
        return {"n": len(grp), "intra_mean_pct": pct(intra.mean()), "intra_first_jitter_vector_pct": pct(intra[:, 0].mean()),
                "intra_second_jitter_vector_pct": pct(intra[:, 1].mean()), "intra_max_pct": pct(intra.max()),
                "intra_ci95_resampling_single_repeats_as_in_stats_analyse": [pct(np.percentile(fl, 2.5)), pct(np.percentile(fl, 97.5))],
                "intra_ci95_resampling_challenges": boot(intra.mean(axis=1)),
                "inter_15_pairs_pct": pct(inter15.mean()), "inter_15_pairs_ci95": boot(inter15),
                "inter_reference_vs_5_others_pct": pct(inter_ref.mean()), "inter_reference_vs_5_others_ci95": boot(inter_ref),
                "inter_among_the_5_others_pct": pct(inter_oth.mean()),
                "share_both_repeats_below_closest_of_15_pairs": round(float(np.mean([max(i) < m for i, m in zip(intra, min15)])), 2),
                "share_both_repeats_below_closest_other_sample": round(float(np.mean([max(i) < m for i, m in zip(intra, min5)])), 2),
                "share_mean_intra_below_mean_inter_to_reference": round(float(np.mean(intra.mean(axis=1) < inter_ref)), 2),
                "challenges_with_an_identical_repeat": int((intra.min(axis=1) == 0).sum()),
                "challenges_with_both_repeats_identical": int((intra.max(axis=1) == 0).sum()),
                "repeats_identical": [int((intra == 0).sum()), int(intra.size)],
                "repeats_at_or_above_20pct": int((intra >= 0.2).sum()),
                "repeats_between": int(((intra > 0) & (intra < 0.2)).sum()),
                "repeat_distance_histogram": {"0": int((intra == 0).sum()),
                                              "2.5 to 5 %": int(((intra > 0) & (intra <= 0.05)).sum()),
                                              "7.5 to 10 %": int(((intra > 0.05) & (intra <= 0.10)).sum()),
                                              "12.5 to 17.5 %": int(((intra > 0.10) & (intra < 0.2)).sum()),
                                              "20 to 27.5 %": int(((intra >= 0.2) & (intra < 0.3)).sum()),
                                              "30 % and more": int((intra >= 0.3).sum())}}
    inf_d, inf_r = [r for r in diag if informative(r)], [r for r in rnd if informative(r)]
    pooled = inf_d + inf_r
    allrows = diag + rnd
    excluded = [{"seed": r["seed"], "reference_flips_pct": pct(flips(r["answer"]["ref"])),
                 "repeats_flip_pct": [pct(flips(r["answer"][j])) for j in ("jit0", "jit1")],
                 "other_samples_flip_pct": [pct(flips(r["answer"][s])) for s in OTH]} for r in allrows if not informative(r)]
    di = [np.mean([fhd(r["answer"]["ref"], r["answer"][j]) for j in ("jit0", "jit1")]) for r in inf_d]
    ra = [np.mean([fhd(r["answer"]["ref"], r["answer"][j]) for j in ("jit0", "jit1")]) for r in inf_r]
    # the two jitter vectors: the same pair for every challenge (scripts/cloud/modal_next.py, jitter())
    jit = {}
    for j in (0, 1):
        g = np.random.default_rng(20_000 + j)
        v = [(g.normal(0, 1e-3), g.normal(0, np.radians(0.5))) for _ in range(8)]
        jit[f"jit{j}"] = {"amplitude_mT": [round(1e3 * a, 2) for a, _ in v], "angle_deg": [round(float(np.degrees(p)), 2) for _, p in v],
                          "rms_amplitude_mT": round(1e3 * float(np.sqrt(np.mean([a * a for a, _ in v]))), 2),
                          "rms_angle_deg": round(float(np.degrees(np.sqrt(np.mean([p * p for _, p in v])))), 2)}
    # results 11/12 (one repeat, first jitter vector) against the first jitter vector of the statistics runs
    qs = {r["seed"]: r for r in load("mumax-modal-qs-75-100mT.jsonl")}
    mesh = {r["seed"]: r for r in load("mumax-modal-mesh-80-90mT.jsonl")}
    d12 = np.array([fhd(mesh[s]["answer"]["jit0_2.5"], qs[s]["answer"]["cell2.5"]) for s in sorted(mesh)])
    d0_all = np.array([fhd(r["answer"]["ref"], r["answer"]["jit0"]) for r in allrows])
    d0_rnd = np.array([fhd(r["answer"]["ref"], r["answer"]["jit0"]) for r in rnd])
    g = np.random.default_rng(5)
    sub = d0_all[np.argsort(g.random((100000, len(d0_all))), axis=1)[:, :10]].mean(axis=1)
    OUT["statistics_runs"] = {
        "source": ["mumax-modal-stats-diagonal-80-90mT.jsonl", "mumax-modal-stats-random-80-90mT.jsonl"],
        "near_diagonal": {"all": block(diag), "informative": block(inf_d)},
        "random_angle": {"all": block(rnd), "informative": block(inf_r)},
        "pooled": {"all_42": block(allrows), "informative_34": block(pooled)},
        "excluded_as_not_informative": excluded,
        "informative_that_are_plain_saturation": sum(saturated(r["answer"]["ref"]) for r in pooled),
        "class_difference_intra_mann_whitney_p": round(float(sps.mannwhitneyu(di, ra).pvalue), 2),
        "jitter_vectors": jit,
        "results_11_12_low_intra": {
            "result12_intra_pct": pct(d12.mean(), 2), "result12_identical_repeats": [int((d12 == 0).sum()), len(d12)],
            "statistics_runs_first_vector_all_42_pct": pct(d0_all.mean(), 2),
            "statistics_runs_first_vector_identical": [int((d0_all == 0).sum()), len(d0_all)],
            "statistics_runs_first_vector_random_class_12_pct": pct(d0_rnd.mean(), 2),
            "p_mean_of_10_of_the_42_at_or_below_result12": round(float(np.mean(sub <= d12.mean() + 1e-12)), 3),
            "fisher_p_identical_repeats": round(float(sps.fisher_exact([[int((d12 == 0).sum()), int((d12 > 0).sum())],
                                                                       [int((d0_all == 0).sum()), int((d0_all > 0).sum())]])[1]), 3)},
    }
    expect("stats.informative", len(pooled), 34)
    expect("stats.pooled_intra_first_vector", OUT["statistics_runs"]["pooled"]["informative_34"]["intra_first_jitter_vector_pct"], 9.6, 0.05)
    expect("stats.pooled_intra_second_vector", OUT["statistics_runs"]["pooled"]["informative_34"]["intra_second_jitter_vector_pct"], 12.6, 0.05)
    expect("stats.diag_share_below_closest_other", OUT["statistics_runs"]["near_diagonal"]["informative"]["share_both_repeats_below_closest_other_sample"], 0.19, 0.005)
    return pooled, inf_d, inf_r


# --------------------------------------------------------------------------------------------
def sec_masking(pooled, inf_d, inf_r):
    ROT = (("ref", "jit0", "jit1"), ("ref", "jit1", "jit0"), ("jit0", "jit1", "ref"))
    def block(grp):
        err, inter, closest, kept, unmasked, seeds, rot = [], [], [], [], [], [], []
        for r in grp:
            a = r["answer"]
            for k, (e1, e2, held) in enumerate(ROT):
                m = [i for i in range(40) if a[e1][i] == a[e2][i]]
                its = [sum(a[e1][i] != a[s][i] for i in m) / len(m) for s in OTH]
                err.append(sum(a[e1][i] != a[held][i] for i in m) / len(m)); inter.append(np.mean(its)); closest.append(min(its))
                kept.append(len(m)); unmasked.append(fhd(a[e1], a[held])); seeds.append(r["seed"]); rot.append(k)
        err, inter, closest, kept, unmasked, rot = map(np.array, (err, inter, closest, kept, unmasked, rot))
        return {"cases": len(err), "kept_mean": round(float(kept.mean()), 1), "kept_min": int(kept.min()),
                "heldout_error_mean_pct": pct(err.mean()), "heldout_error_median_pct": pct(np.median(err)),
                "same_comparisons_without_mask_pct": pct(unmasked.mean()),
                "share_error_zero": round(float(np.mean(err == 0)), 2),
                "inter_on_kept_pct": pct(inter.mean()),
                "share_error_below_mean_of_5_others": round(float(np.mean(err < inter)), 2),
                "share_error_below_closest_other": round(float(np.mean(err < closest)), 2),
                "share_error_at_or_below_closest_other": round(float(np.mean(err <= closest)), 2),
                "error_percentile_90_95_max_pct": [pct(np.percentile(err, q)) for q in (90, 95, 100)],
                "cases_error_at_or_above_20pct": int((err >= 0.2).sum()),
                "challenges_with_such_a_case": len({s for s, e in zip(seeds, err) if e >= 0.2}),
                "per_rotation_error_pct": {"enrol ref+jit0, test jit1": pct(err[rot == 0].mean()),
                                           "enrol ref+jit1, test jit0": pct(err[rot == 1].mean()),
                                           "enrol jit0+jit1, test ref": pct(err[rot == 2].mean())},
                "per_rotation_kept": [round(float(kept[rot == k].mean()), 1) for k in range(3)]}
    # island level: does a disagreement in the second enrolment measurement predict one later?
    n11 = n10 = n01 = n00 = 0
    ov, exp = [], []
    for r in pooled:
        a = r["answer"]
        d0 = [a["ref"][i] != a["jit0"][i] for i in range(40)]; d1 = [a["ref"][i] != a["jit1"][i] for i in range(40)]
        n11 += sum(x and y for x, y in zip(d0, d1)); n10 += sum(x and not y for x, y in zip(d0, d1))
        n01 += sum(y and not x for x, y in zip(d0, d1)); n00 += sum(not x and not y for x, y in zip(d0, d1))
        if any(d0) and any(d1):
            ov.append(sum(x and y for x, y in zip(d0, d1)) / min(sum(d0), sum(d1))); exp.append(max(sum(d0), sum(d1)) / 40)
    # challenge level: does agreement of the two enrolment measurements predict the held-out one?
    e0 = np.array([fhd(r["answer"]["ref"], r["answer"]["jit0"]) for r in pooled])
    e1 = np.array([fhd(r["answer"]["ref"], r["answer"]["jit1"]) for r in pooled])
    G, I, K = auth_arrays([r["answer"] for r in pooled], OTH)
    screen = []
    for cut in (40, 38, 36, 0):
        keep = K >= cut
        screen.append({"challenges_kept_if_at_least_this_many_islands_agree": cut, "challenges": int(keep.sum()),
                       "heldout_error_pct": pct(G[keep].sum() / K[keep].sum()),
                       "heldout_error_on_rejected_pct": pct(G[~keep].sum() / K[~keep].sum()) if (~keep).any() else None,
                       "impostor_pct": pct(I[keep].sum() / (5 * K[keep].sum()))})
    # entropy of kept and dropped islands (enrolment ref + jit0), plug-in estimate over the six samples
    def ent(grp):
        kept, drop, allv, nonconst = [], [], [], 0
        for r in grp:
            a = r["answer"]
            p = np.array([[c == "-" for c in a[s]] for s in S6], float).mean(axis=0)
            for i in range(40):
                (kept if a["ref"][i] == a["jit0"][i] else drop).append(h2(p[i])); allv.append(h2(p[i])); nonconst += 0 < p[i] < 1
        mm = float(np.mean(allv)) + nonconst / len(allv) / (12 * math.log(2))
        return {"all_islands_bits": round(float(np.mean(allv)), 3), "kept_islands_bits": round(float(np.mean(kept)), 3),
                "dropped_islands_bits": round(float(np.mean(drop)), 3), "miller_madow_all_islands_bits": round(mm, 3),
                "share_islands_same_in_all_6_samples": round(1 - nonconst / len(allv), 3)}
    blocks = {"near_diagonal": block(inf_d), "random_angle": block(inf_r), "pooled_34": block(pooled)}
    entropy = {"near_diagonal": ent(inf_d), "random_angle": ent(inf_r), "pooled_34": ent(pooled),
               "expected_plugin_estimate_for_a_fair_bit_from_6_samples": round(sum(math.comb(6, k) / 64 * h2(k / 6) for k in range(7)), 3)}
    sketch = {}
    for name in ("near_diagonal", "random_angle"):
        b, e = blocks[name], entropy[name]
        sketch[name] = {
            "as_in_README_0.5_bit": round(b["kept_mean"] * (0.5 - h2(b["heldout_error_mean_pct"] / 100)), 1),
            "with_measured_entropy_of_kept_islands": round(b["kept_mean"] * (e["kept_islands_bits"] - h2(b["heldout_error_mean_pct"] / 100)), 1),
            "per_rotation_with_measured_entropy": [round(k * (e["kept_islands_bits"] - h2(x / 100)), 1)
                                                   for k, x in zip(b["per_rotation_kept"], b["per_rotation_error_pct"].values())]}
        sketch[name]["challenges_for_128_bits"] = [math.ceil(128 / sketch[name]["as_in_README_0.5_bit"]),
                                                   math.ceil(128 / sketch[name]["with_measured_entropy_of_kept_islands"])]
    OUT["masking"] = {
        "source": ["mumax-modal-stats-diagonal-80-90mT.jsonl", "mumax-modal-stats-random-80-90mT.jsonl"], **blocks,
        "island_level": {"p_differs_in_test_given_differed_in_enrolment": [round(n11 / (n11 + n10), 2), n11, n11 + n10],
                         "p_differs_in_test_given_agreed_in_enrolment": [round(n01 / (n01 + n00), 2), n01, n01 + n00],
                         "share_of_test_errors_on_kept_islands": round(n01 / (n01 + n11), 2),
                         "overlap_of_differing_islands_when_both_repeats_differ": round(float(np.mean(ov)), 2),
                         "overlap_expected_if_independent": round(float(np.mean(exp)), 2), "challenges_with_both_differing": len(ov)},
        "challenge_level": {"p_test_identical_given_enrolment_identical": [round(float(np.mean(e1[e0 == 0] == 0)), 2), int((e0 == 0).sum())],
                            "p_test_identical_given_enrolment_differs": [round(float(np.mean(e1[e0 > 0] == 0)), 2), int((e0 > 0).sum())],
                            "spearman_first_vs_second_repeat": [round(float(sps.spearmanr(e0, e1)[0]), 2), round(float(sps.spearmanr(e0, e1)[1]), 2)],
                            "screening": screen},
        "entropy": entropy, "code_offset_sketch_bits_per_challenge": sketch,
    }
    expect("masking.diag_same_comparisons_without_mask", blocks["near_diagonal"]["same_comparisons_without_mask_pct"], 9.9, 0.05)
    expect("masking.diag_share_below_closest", blocks["near_diagonal"]["share_error_below_closest_other"], 0.54, 0.005)
    expect("masking.island_missed", OUT["masking"]["island_level"]["share_of_test_errors_on_kept_islands"], 0.59, 0.005)


# --------------------------------------------------------------------------------------------
def auth_arrays(answers, impostors, extra=None):
    """Mismatch counts on the islands kept at enrolment (ref == jit0): genuine (jit1), impostors, kept."""
    G, I, K = [], [], []
    for n, a in enumerate(answers):
        m = [i for i in range(40) if a["ref"][i] == a["jit0"][i]]
        K.append(len(m)); G.append(sum(a["ref"][i] != a["jit1"][i] for i in m))
        I.append([sum(a["ref"][i] != (a[s] if isinstance(s, str) else extra[n][s])[i] for i in m) for s in impostors])
    return np.array(G), np.array(I), np.array(K)


def mc_rates(G, I, K, k, replace, seed, draws=200000, thr=None):
    rng = np.random.default_rng(seed)
    c = subsets(rng, draws, len(K), k, replace)
    s = rng.integers(0, I.shape[1], draws)
    kk = K[c].sum(axis=1)
    g, im = G[c].sum(axis=1) / kk, I[c, s[:, None]].sum(axis=1) / kk
    t = best_threshold(g, im) if thr is None else thr
    per = [float(np.mean(im[s == j] <= t)) for j in range(I.shape[1])]
    return {"threshold_pct": pct(t), "FRR": round(float(np.mean(g > t)), 4), "FAR": round(float(np.mean(im <= t)), 4),
            "FAR_per_impostor": [round(x, 4) for x in per]}


def variance_components(D):
    n, ns = D.shape
    gm = D.mean(); a = D.mean(axis=1) - gm; b = D.mean(axis=0) - gm
    res = D - gm - a[:, None] - b[None, :]
    ms_c = ns * (a ** 2).sum() / (n - 1); ms_s = n * (b ** 2).sum() / (ns - 1); ms_e = (res ** 2).sum() / ((n - 1) * (ns - 1))
    return {"challenges": n, "impostors": ns, "mean_pct": pct(gm),
            "sd_between_challenges_pct": pct(math.sqrt(max(0.0, (ms_c - ms_e) / ns))),
            "sd_between_impostors_pct": pct(math.sqrt(max(0.0, (ms_s - ms_e) / n))),
            "sd_residual_pct": pct(math.sqrt(ms_e)),
            "F_test_between_impostors_p": round(float(sps.f.sf(ms_s / ms_e, ns - 1, (n - 1) * (ns - 1))), 4)}


def sec_auth(pooled):
    G, I, K = auth_arrays([r["answer"] for r in pooled], OTH)
    n = len(K)
    gk, ik = G / K, I / K[:, None]
    t1 = 0.055
    res = {"source": ["mumax-modal-stats-diagonal-80-90mT.jsonl", "mumax-modal-stats-random-80-90mT.jsonl", "authentication-rates-pooled.json"],
           "challenges": n, "kept_mean": round(float(K.mean()), 1),
           "genuine_pooled_pct": pct(G.sum() / K.sum()), "impostor_pooled_pct": pct(I.sum() / (5 * K.sum())),
           "impostor_pooled_per_sample_pct": {s: pct(I[:, j].sum() / K.sum()) for j, s in enumerate(OTH)},
           "genuine_per_challenge_pct_sorted": sorted(pct(x) for x in gk),
           "genuine_zero_challenges": int((G == 0).sum()), "genuine_at_or_above_15pct_challenges": int((gk >= 0.15).sum()),
           "k1_exact": {"threshold_pct": pct(t1), "FRR": round(float(np.mean(gk > t1)), 4), "FAR": round(float(np.mean(ik <= t1)), 4),
                        "FAR_per_impostor": [round(float(np.mean(ik[:, j] <= t1)), 3) for j in range(5)]},
           "draws_of_k_challenges": {}}
    for k in (1, 2, 4, 8, 16):
        res["draws_of_k_challenges"][str(k)] = {"without_replacement": mc_rates(G, I, K, k, False, 7),
                                                "with_replacement": mc_rates(G, I, K, k, True, 7)}
    res["draws_of_k_challenges"]["32"] = {"with_replacement": mc_rates(G, I, K, 32, True, 7)}
    res["all_34_challenges_together"] = {"genuine_pct": pct(G.sum() / K.sum(), 2),
                                         "closest_impostor_pct": pct((I.sum(axis=0) / K.sum()).min(), 2),
                                         "upper_95_bound_on_FAR_from_0_of_5": round(1 - 0.05 ** (1 / 5), 3)}
    # threshold chosen on one half of the challenges, rates on the other half
    rng = np.random.default_rng(3)
    oos = {4: [], 8: []}
    for _ in range(200):
        perm = rng.permutation(n)
        A, B = perm[:n // 2], perm[n // 2:]
        for k in (4, 8):
            def sample(idx):
                c = idx[subsets(rng, 4000, len(idx), k, False)]
                s = rng.integers(0, 5, 4000)
                kk = K[c].sum(axis=1)
                return G[c].sum(axis=1) / kk, I[c, s[:, None]].sum(axis=1) / kk
            gA, iA = sample(A); t = best_threshold(gA, iA); gB, iB = sample(B)
            oos[k].append((np.mean(gA > t), np.mean(iA <= t), np.mean(gB > t), np.mean(iB <= t)))
    res["threshold_from_one_half_rates_on_the_other"] = {}
    for k in (4, 8):
        a = np.array(oos[k], float)
        res["threshold_from_one_half_rates_on_the_other"][str(k)] = {
            "in_sample_FRR_FAR": [round(float(a[:, 0].mean()), 3), round(float(a[:, 1].mean()), 3)],
            "out_of_sample_FRR_FAR": [round(float(a[:, 2].mean()), 3), round(float(a[:, 3].mean()), 3)],
            "out_of_sample_FRR_5_to_95_percentile": [round(float(np.percentile(a[:, 2], q)), 3) for q in (5, 95)],
            "out_of_sample_FAR_5_to_95_percentile": [round(float(np.percentile(a[:, 3], q)), 3) for q in (5, 95)]}
    # normal approximation with independent challenges
    sg = gk.std(ddof=1); within = float(np.mean([ik[:, j].std(ddof=1) for j in range(5)]))
    z1 = (ik.mean() - gk.mean()) / (sg + within)
    Phi = lambda x: 0.5 * math.erfc(-x / math.sqrt(2))
    res["normal_approximation_independent_challenges"] = {
        "genuine_mean_sd_pct": [pct(gk.mean()), pct(sg)], "impostor_mean_sd_within_sample_pct": [pct(ik.mean()), pct(within)],
        "equal_error_rate": {str(k): float("%.2e" % Phi(-z1 * math.sqrt(k))) for k in (1, 4, 8, 16, 32, 64)},
        "challenges_for_1e-3": math.ceil((3.09 / z1) ** 2), "challenges_for_1e-6": math.ceil((4.75 / z1) ** 2)}
    res["impostor_distance_variance_components"] = variance_components(ik)
    # correlations between islands: effective number of independent bits of the inter-distance
    mus, var, distinct, ident = [], [], [], 0
    for r in pooled:
        a = r["answer"]
        d = [fhd(a[p], a[q]) for p, q in itertools.combinations(S6, 2)]
        mus.append(np.mean(d)); var.append(np.var(d, ddof=1)); distinct.append(len({a[s] for s in S6})); ident += sum(x == 0 for x in d)
    mus, var = np.array(mus), np.array(var)
    res["inter_distance_degrees_of_freedom"] = {
        "pooled": round(float(np.mean(mus * (1 - mus)) / var.mean()), 1),
        "per_challenge_median_and_quartiles": [round(float(np.percentile(mus * (1 - mus) / var, q)), 1) for q in (50, 25, 75)],
        "challenges_with_6_distinct_responses": [int(sum(x == 6 for x in distinct)), n],
        "identical_sample_pairs": [int(ident), 15 * n]}
    # flip share of the reference and separation
    F = np.array([flips(r["answer"]["ref"]) for r in pooled])
    lo = F < 0.25
    res["by_flipped_share_of_the_reference"] = {
        "below_25pct": {"n": int(lo.sum()), "genuine_pct": pct(gk[lo].mean()), "impostor_pct": pct(ik[lo].mean())},
        "at_or_above_25pct": {"n": int((~lo).sum()), "genuine_pct": pct(gk[~lo].mean()), "impostor_pct": pct(ik[~lo].mean())}}
    # per island
    unst = np.array([[r["answer"]["ref"][i] != r["answer"][j][i] for i in range(40)] for r in pooled for j in ("jit0", "jit1")]).mean(axis=0)
    uniq = np.array([[np.mean([r["answer"]["ref"][i] != r["answer"][s][i] for s in OTH]) for i in range(40)] for r in pooled]).mean(axis=0)
    flip = np.array([[c == "-" for c in r["answer"]["ref"]] for r in pooled]).mean(axis=0)
    edge = np.array([(ax == 0 and abs(abs(y) - 600e-9) < 1e-9) or (ax == 1 and abs(abs(x) - 600e-9) < 1e-9) for x, y, ax in ISL])
    res["per_island"] = {"edge_islands": int(edge.sum()), "interior_islands": int((~edge).sum()),
                         "flipped_in_reference_pct": {"edge": pct(flip[edge].mean()), "interior": pct(flip[~edge].mean())},
                         "differs_in_a_repeat_pct": {"edge": pct(unst[edge].mean()), "interior": pct(unst[~edge].mean()),
                                                     "min": pct(unst.min()), "max": pct(unst.max())},
                         "differs_from_other_samples_pct": {"edge": pct(uniq[edge].mean()), "interior": pct(uniq[~edge].mean())},
                         "islands_never_differing_in_68_repeats": int((unst == 0).sum()),
                         "corr_instability_uniqueness": round(float(np.corrcoef(unst, uniq)[0, 1]), 2)}
    OUT["authentication_5_impostors"] = res
    st = stored("authentication-rates-pooled.json")["rates"]
    expect("auth5.k16_with_replacement_FAR", res["draws_of_k_challenges"]["16"]["with_replacement"]["FAR"], 0.026, 0.004)
    expect("auth5.k16_stored_FAR", st[-1]["FAR"], 0.0053, 0.0001)
    expect("auth5.k1_exact_FRR", res["k1_exact"]["FRR"], 0.3824, 0.0001)


def sec_auth13(pooled):
    imp = {}
    rows = load("mumax-modal-impostors-80-90mT.jsonl")
    assert len(rows) == 80 and not any("error" in r for r in rows)
    for r in rows:
        imp.setdefault(r["seed"], {})[r["sample"]] = r["answer"]
    seeds = sorted(imp)
    by_seed = {r["seed"]: r for r in pooled}
    assert all(s in by_seed for s in seeds), "an impostor challenge is not one of the 34 informative ones"
    names = OTH + list(range(7, 15))
    G, I, K = auth_arrays([by_seed[s]["answer"] for s in seeds], names, [imp[s] for s in seeds])
    n, ns = I.shape
    gk, ik = G / K, I / K[:, None]
    pooled_imp = I.sum(axis=0) / K.sum()
    exact = []
    old, new = list(range(5)), list(range(5, 13))
    for k in range(1, n + 1):
        sub = [list(c) for c in itertools.combinations(range(n), k)]
        g = np.array([G[c].sum() / K[c].sum() for c in sub])
        im = np.array([I[c].sum(axis=0) / K[c].sum() for c in sub])
        t = best_threshold(g, im.ravel())
        t5 = best_threshold(g, im[:, old].ravel())
        far = (im <= t).mean(axis=0)
        exact.append({"k": k, "subsets": len(sub), "threshold_pct": pct(t), "FRR": round(float(np.mean(g > t)), 4),
                      "FAR": round(float(np.mean(im <= t)), 4), "FAR_closest_impostor": round(float(far.max()), 3),
                      "closest_impostor": str(names[int(far.argmax())]), "impostors_accepted_in_some_subset": int((far > 0).sum()),
                      "largest_genuine_pct": pct(g.max()), "smallest_impostor_pct": pct(im.min()),
                      "threshold_from_samples_2_to_6_pct": pct(t5), "FRR_at_it": round(float(np.mean(g > t5)), 4),
                      "FAR_of_samples_7_to_14_at_it": round(float(np.mean(im[:, new] <= t5)), 4)})
    Gp, Ip, Kp = auth_arrays([r["answer"] for r in pooled], OTH)
    sel = np.array([r["seed"] in seeds for r in pooled])
    rng = np.random.default_rng(4)
    pick = np.argsort(rng.random((100000, len(Kp))), axis=1)[:, :n]
    OUT["authentication_13_impostors"] = {
        "source": ["mumax-modal-impostors-80-90mT.jsonl", "mumax-modal-stats-diagonal-80-90mT.jsonl",
                   "mumax-modal-stats-random-80-90mT.jsonl", "authentication-rates-13-impostors.json"],
        "challenges": seeds, "kept_islands": K.tolist(), "genuine_per_challenge_pct": [pct(x) for x in gk],
        "genuine_pooled_pct": pct(G.sum() / K.sum(), 2),
        "impostor_pooled_per_sample_pct": {str(s): pct(x) for s, x in zip(names, pooled_imp)},
        "impostor_pooled_mean_sd_pct": [pct(pooled_imp.mean(), 2), pct(pooled_imp.std(ddof=1), 2)],
        "pairs_challenge_impostor": n * ns, "pairs_with_impostor_identical_on_kept_islands": int((I == 0).sum()),
        "pairs_with_impostor_at_or_below_the_genuine_error": int((ik <= gk[:, None]).sum()),
        "all_10_challenges_together": {"genuine_pct": pct(G.sum() / K.sum(), 2), "closest_impostor_pct": pct(pooled_imp.min(), 2),
                                       "impostors_rejected_at_any_threshold_between": [ns, ns],
                                       "upper_95_bound_on_FAR_from_0_of_13": round(1 - 0.05 ** (1 / ns), 3)},
        "exact_over_all_subsets": exact,
        "challenges_drawn_with_replacement": {str(k): mc_rates(G, I, K, k, True, 2) for k in (4, 8, 10, 16, 32)},
        "impostor_distance_variance_components": variance_components(ik),
        "selection_of_the_10_challenges": {
            "kept_islands_selected": sorted(Kp[sel].tolist()), "kept_islands_of_the_other_24": sorted(Kp[~sel].tolist()),
            "p_random_10_of_34_all_keep_at_least_36": round(float(np.mean(Kp[pick].min(axis=1) >= 36)), 4),
            "genuine_error_selected_pct": pct((Gp[sel] / Kp[sel]).mean()), "genuine_error_other_24_pct": pct((Gp[~sel] / Kp[~sel]).mean()),
            "p_random_10_of_34_at_or_below_that": round(float(np.mean((Gp / Kp)[pick].mean(axis=1) <= (Gp[sel] / Kp[sel]).mean() + 1e-12)), 2),
            "impostor_2_to_6_selected_pct": pct((Ip[sel] / Kp[sel][:, None]).mean()),
            "impostor_2_to_6_other_24_pct": pct((Ip[~sel] / Kp[~sel][:, None]).mean())},
        "seconds_per_response_median": float(np.median([r["sec"] for r in rows])),
        "gpu_hours_recorded": round(sum(r["sec"] for r in rows) / 3600, 2),
    }
    expect("auth13.closest_impostor_pooled", pct(pooled_imp.min()), 15.9, 0.05)
    expect("auth13.exact_k1_FRR", exact[0]["FRR"], 0.3, 0.0001)
    expect("auth13.exact_k7_FAR", exact[6]["FAR"], 0.0, 0.0)
    return seeds, imp, by_seed


# --------------------------------------------------------------------------------------------
def sec_disorder(seeds, imp, by_seed, pooled):
    """Does the locally regenerated Msat pattern of a sample explain which islands it flips?
    If yes, numpy's normal stream here equals the one used in the cloud runs (numpy 1.26.4)."""
    z = {s: np.random.default_rng(s).normal(size=40) for s in range(1, 15)}
    def resp(sd, s):
        a = by_seed[sd]["answer"]
        return a["ref"] if s == 1 else (a[f"oth{s}"] if s <= 6 else imp[sd][s])
    F = np.array([[np.mean([resp(sd, s)[i] == "-" for sd in seeds]) for i in range(40)] for s in range(1, 15)])
    R = F - F.mean(axis=0)
    Z = np.array([z[s] for s in range(1, 15)])
    matched = float(np.corrcoef(R.ravel(), Z.ravel())[0, 1])
    rng = np.random.default_rng(6)
    null = np.array([np.corrcoef(R.ravel(), Z[rng.permutation(14)].ravel())[0, 1] for _ in range(5000)])
    # six samples on all 34 informative challenges
    F6 = np.array([[np.mean([(r["answer"]["ref"] if s == 1 else r["answer"][f"oth{s}"])[i] == "-" for r in pooled]) for i in range(40)]
                   for s in range(1, 7)])
    R6 = F6 - F6.mean(axis=0); Z6 = Z[:6]
    m6 = float(np.corrcoef(R6.ravel(), Z6.ravel())[0, 1])
    perms = [p for p in itertools.permutations(range(6)) if all(p[i] != i for i in range(6))]
    null6 = np.array([np.corrcoef(R6.ravel(), Z6[list(p)].ravel())[0, 1] for p in perms])
    mean_dev = np.array([z[s].mean() for s in range(2, 15)])
    share = F[1:].mean(axis=1)
    names = OTH + list(range(7, 15))
    G, I, K = auth_arrays([by_seed[s]["answer"] for s in seeds], names, [imp[s] for s in seeds])
    dist = I.sum(axis=0) / K.sum()
    OUT["disorder_and_response"] = {
        "what": "per island and sample: share of challenges in which the island flips, minus the island's mean over samples, "
                "against the island's Msat deviation regenerated with default_rng(sample).normal",
        "14_samples_10_challenges": {"correlation": round(matched, 3), "permutation_null_95_range": [round(float(np.percentile(null, q)), 3) for q in (2.5, 97.5)],
                                     "p_one_sided": round(float(np.mean(null <= matched)), 4)},
        "6_samples_34_challenges": {"correlation": round(m6, 3), "most_negative_of_the_265_derangements": round(float(null6.min()), 3),
                                    "derangements_at_or_below": int((null6 <= m6).sum())},
        "sample_mean_msat_deviation_sd_expected_pct": round(5 / math.sqrt(40), 2),
        "corr_sample_mean_deviation_vs_flipped_share": [round(float(sps.pearsonr(mean_dev, share)[0]), 2), round(float(sps.pearsonr(mean_dev, share)[1]), 3)],
        "corr_flipped_share_vs_distance_to_sample_1": [round(float(sps.pearsonr(share, dist)[0]), 2), round(float(sps.pearsonr(share, dist)[1]), 3)],
        "flipped_share_per_sample_pct": {str(s): pct(F[s - 1].mean()) for s in range(1, 15)},
    }


# --------------------------------------------------------------------------------------------
def sec_time():
    def total(name):
        t = 0.0; n = 0
        for r in load(name):
            v = r.get("sec")
            if isinstance(v, dict):
                t += sum(v.values()); n += len(v)
            elif v is not None:
                t += v; n += 1
        return {"responses": n, "gpu_hours_recorded": round(t / 3600, 2)}
    d, r = stats_runs()
    files = ["mumax-modal-scan-regime-5ns.jsonl", "mumax-modal-qs-55-65mT-empty.jsonl", "mumax-modal-qs-75-100mT.jsonl",
             "mumax-modal-mesh-80-90mT.jsonl", "mumax-modal-stats-diagonal-80-90mT.jsonl", "mumax-modal-stats-random-80-90mT.jsonl",
             "mumax-modal-impostors-80-90mT.jsonl"]
    cost = {"mumax-modal-stats-diagonal-80-90mT.jsonl": 10.75, "mumax-modal-stats-random-80-90mT.jsonl": 3.33,
            "mumax-modal-impostors-80-90mT.jsonl": 3.24}
    res = {f: total(f) for f in files}
    for f, c in cost.items():
        res[f]["cost_usd_as_stated_in_the_log"] = c
        res[f]["usd_per_response"] = round(c / res[f]["responses"], 4)
        res[f]["usd_per_recorded_gpu_hour"] = round(c / res[f]["gpu_hours_recorded"], 2)
    res["seconds_per_2.5nm_response_median"] = {"near_diagonal_run": float(np.median([v for x in d for v in x["sec"].values()])),
                                                 "random_angle_run": float(np.median([v for x in r for v in x["sec"].values()]))}
    hours = sum(res[f]["gpu_hours_recorded"] for f in files)
    rate = sum(cost.values()) / sum(res[f]["gpu_hours_recorded"] for f in cost)
    res["all_modal_files"] = {"gpu_hours_recorded": round(hours, 2), "usd_per_hour_of_the_three_costed_runs": round(rate, 3),
                              "recorded_hours_times_that_rate_usd": round(hours * rate, 2), "total_stated_by_the_maintainer_usd": 26.73}
    res["note"] = "costs are not in any data file; they are the figures stated in README.md and by the maintainer"
    OUT["time_and_cost"] = res


def sec_rows():
    """No error rows and no duplicate (test, challenge, sample) in the cloud files."""
    files = ["mumax-modal-scan-regime-5ns.jsonl", "mumax-modal-qs-55-65mT-empty.jsonl", "mumax-modal-qs-75-100mT.jsonl",
             "mumax-modal-mesh-80-90mT.jsonl", "mumax-modal-stats-diagonal-80-90mT.jsonl", "mumax-modal-stats-random-80-90mT.jsonl",
             "mumax-modal-impostors-80-90mT.jsonl"]
    res = {}
    for f in files:
        rows = load(f)
        keys = [(r.get("test"), r.get("seed"), r.get("sample")) for r in rows if "error" not in r]
        res[f] = {"rows": len(rows), "error_rows": sum("error" in r for r in rows), "duplicates": len(keys) - len(set(keys))}
    OUT["row_checks"] = res
    expect("rows.no_errors", sum(v["error_rows"] for v in res.values()), 0)
    expect("rows.no_duplicates", sum(v["duplicates"] for v in res.values()), 0)


def clean(v):
    if isinstance(v, dict):
        return {str(k): clean(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [clean(x) for x in v]
    if isinstance(v, (np.bool_, bool)):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    return v


def main():
    sec_reproduce()
    sec_flatspin_round()
    sec_pulsed()
    sec_result11_12()
    sec_astroid()
    pooled, inf_d, inf_r = sec_stats()
    sec_masking(pooled, inf_d, inf_r)
    sec_auth(pooled)
    seeds, imp, by_seed = sec_auth13(pooled)
    sec_disorder(seeds, imp, by_seed, pooled)
    sec_time()
    sec_rows()
    bad = [c for c in CHECKS if not c["ok"]]
    assert len(CHECKS) >= 30, "too few checks ran"
    OUT["checks"] = {"run": len(CHECKS), "failed": len(bad), "list": CHECKS}
    OUT["versions"] = {"numpy": np.__version__, "python": sys.version.split()[0]}
    dst = os.path.join(ROOT, "review", "recompute-2026-12-07.json")
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        json.dump(clean(OUT), f, indent=1, ensure_ascii=False)
        f.write("\n")
    print(f"{len(CHECKS)} checks, {len(bad)} failed; wrote review/recompute-2026-12-07.json")
    for c in bad:
        print("FAILED", c)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
