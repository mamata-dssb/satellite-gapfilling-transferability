"""Check that our DINEOF implementation actually works.

Builds a field with a known number of patterns, hides cloud shaped blocks of
it, reconstructs, and checks that the method finds the right patterns and beats
a simple baseline. Run this before trusting any result on real data.

    python scripts/test_dineof.py
"""

import numpy as np

from dineof import dineof, make_cloud_mask

TRUE_MODES = 5
NOISE = 0.5
STRENGTHS = np.array([5.0, 3.0, 2.0, 1.2, 0.8])


def build_truth(rng, n_space=600, n_time=200):
    spatial = rng.normal(size=(n_space, TRUE_MODES))
    temporal = rng.normal(size=(TRUE_MODES, n_time))
    field = (spatial * STRENGTHS) @ temporal
    return field + rng.normal(scale=NOISE, size=field.shape)


def run_case(gap_fraction, seed=1):
    rng = np.random.default_rng(seed)
    truth = build_truth(rng)

    gapped = truth.copy()
    gapped[make_cloud_mask(gapped, gap_fraction, rng, 4, 10)] = np.nan

    cv_mask = make_cloud_mask(gapped, 0.05, rng)
    result = dineof(gapped, cv_mask=cv_mask, max_modes=15)

    dineof_rmse = np.sqrt(np.mean((result["filled"][cv_mask] - truth[cv_mask]) ** 2))

    seen = np.where(cv_mask, np.nan, gapped)
    row_mean = np.broadcast_to(np.nanmean(seen, axis=1, keepdims=True), gapped.shape)
    baseline_rmse = np.sqrt(np.mean((row_mean[cv_mask] - truth[cv_mask]) ** 2))

    return {
        "missing": float(np.isnan(gapped).mean()),
        "modes": result["n_modes"],
        "dineof_rmse": float(dineof_rmse),
        "baseline_rmse": float(baseline_rmse),
    }


def main():
    print(f"planted patterns: {TRUE_MODES}, noise level: {NOISE}\n")
    print(f"{'missing':>8} {'modes':>6} {'dineof':>8} {'baseline':>9} {'ratio':>7}")

    failures = []
    for gap_fraction in (0.25, 0.45, 0.65, 0.80):
        r = run_case(gap_fraction)
        ratio = r["baseline_rmse"] / r["dineof_rmse"]
        print(f"{r['missing']:7.1%} {r['modes']:6d} {r['dineof_rmse']:8.3f}"
              f" {r['baseline_rmse']:9.3f} {ratio:6.1f}x")

        if r["modes"] != TRUE_MODES:
            failures.append(f"{r['missing']:.0%} missing: found {r['modes']} modes, expected {TRUE_MODES}")
        if r["dineof_rmse"] > 2 * NOISE:
            failures.append(f"{r['missing']:.0%} missing: rmse {r['dineof_rmse']:.3f} above twice the noise floor")
        if ratio < 2:
            failures.append(f"{r['missing']:.0%} missing: only {ratio:.1f}x better than the baseline")

    print()
    if failures:
        for f in failures:
            print("FAIL:", f)
        raise SystemExit(1)
    print("PASS: correct pattern count at every gap level, error near the noise floor")


if __name__ == "__main__":
    main()
