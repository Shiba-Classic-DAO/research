"""Analyse a `mm_exp.py calib` run.

Usage: python calib_analyse.py RUN.npz [N_CALIB]

The first N_CALIB useful challenges (default 4) calibrate, the rest test.

Test 1, calibration: the verifier picks the alpha from the grid that best matches the device's
answers to the calibration challenges, then compares the device's test answers with its own
simulation at that alpha. Reported against the nominal guess 0.020 and the 1 % model-error
attacker. Success: calibrated distance clearly below the attacker's.

Test 2, free-damping attacker: on every test challenge the attacker (1 % Msat model error) and
another sample may name any alpha from the grid. Reported is their BEST case, the smallest
distance over the grid per challenge; they cannot actually know which alpha that is, so this
bounds them from below. Success: still far above the honest device.
"""
import json, sys
import numpy as np

z = np.load(sys.argv[1])
NC = int(sys.argv[2]) if len(sys.argv) > 2 else 4
grid = sorted({float(k.split("_")[1]) for k in z.files if k.startswith("ver_")})
dev = z["dev"]
n = len(dev)
if n <= NC:
    sys.exit(f"only {n} useful challenges, need more than {NC}")


def dist(a, b):
    return np.mean(a != b, axis=1)  # per challenge


D = {r: np.array([dist(z[f"{r}_{a}"], z["ver_" + str(a)]) if r != "dev" else
                  dist(dev, z["ver_" + str(a)]) for a in grid]) for r in ("dev", "att", "oth")}
# D[r][i, c]: distance on challenge c between role r at grid[i] and the verifier at grid[i]
cal, test = slice(0, NC), slice(NC, n)
fit_i = int(np.argmin(D["dev"][:, cal].mean(axis=1)))
nom_i = grid.index(0.02)
out = {
    "useful_challenges": n, "calibration": NC, "test": n - NC, "grid": grid,
    "alpha_fit": grid[fit_i],
    "calibration_error_per_alpha": [round(float(x), 3) for x in D["dev"][:, cal].mean(axis=1)],
    "test1": {
        "device_vs_verifier_nominal_0.020": round(float(D["dev"][nom_i, test].mean()), 3),
        "device_vs_verifier_calibrated": round(float(D["dev"][fit_i, test].mean()), 3),
        "attacker_1pct_at_calibrated_alpha": round(float(D["att"][fit_i, test].mean()), 3),
        "other_sample_at_calibrated_alpha": round(float(D["oth"][fit_i, test].mean()), 3),
    },
    "test2": {
        "attacker_best_alpha_per_challenge": round(float(D["att"][:, test].min(axis=0).mean()), 3),
        "other_sample_best_alpha_per_challenge": round(float(D["oth"][:, test].min(axis=0).mean()), 3),
        "attacker_best_single_alpha": round(float(D["att"][:, test].mean(axis=1).min()), 3),
        "honest_device_calibrated": round(float(D["dev"][fit_i, test].mean()), 3),
    },
    "per_challenge_test": [
        {"seed": int(z["seed"][c]), "flipped": round(float(np.mean(dev[c] != 1)), 3),
         "dev_cal": round(float(D["dev"][fit_i, c]), 3),
         "att_best": round(float(D["att"][:, c].min()), 3),
         "oth_best": round(float(D["oth"][:, c].min()), 3)} for c in range(NC, n)],
}
print(json.dumps(out, indent=1))
