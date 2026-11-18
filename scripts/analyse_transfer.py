"""Test whether the two regions really differ, rather than looking at them.

Two separate comparisons, because the data supports two different designs and
they answer different questions.

1. Across seeds, from results/seeds.csv. One variable, many cross-validation
   masks per region. The draws in one region are independent of the draws in
   the other, so these are two independent samples and the test is unpaired.

2. Across variables, from results/transfer.csv. Chlorophyll in both regions,
   diatoms in both regions, and so on. Each variable gives one matched pair,
   so this one is genuinely paired. This is the test named in the proposal.

    python scripts/analyse_transfer.py
"""

import argparse
import csv
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

try:
    from scipy import stats
except ImportError:
    raise SystemExit("scipy is needed for this script. Install it with:\n"
                     "    pip install scipy")


def read(path):
    with open(path) as handle:
        return list(csv.DictReader(handle))


def cliffs_delta(a, b):
    """Non-parametric effect size. +1 means every a exceeds every b."""
    a, b = np.asarray(a), np.asarray(b)
    greater = (a[:, None] > b[None, :]).sum()
    less = (a[:, None] < b[None, :]).sum()
    return (greater - less) / (len(a) * len(b))


def ceiling_warning(rows):
    """Older result files have no max_modes column, so check before using it."""
    if not rows or "max_modes" not in rows[0]:
        print("  note: this file predates the max_modes column, "
              "so the mode ceiling cannot be checked")
        return
    if any(r["modes"] == r["max_modes"] for r in rows):
        print("  WARNING: at least one run hit the mode ceiling. "
              "Those rows are not optima.")


def describe(name, values):
    v = np.asarray(values, dtype=float)
    return (f"  {name:18s} n={len(v):2d}  median {np.median(v):8.4f}  "
            f"mean {v.mean():8.4f}  sd {v.std(ddof=1):7.4f}  "
            f"range {v.min():.4f} to {v.max():.4f}")


def region_pairs(rows):
    """Every pair of regions present, German Bight first where it appears."""
    names = sorted({r["region"] for r in rows},
                   key=lambda r: (r != "german_bight", r))
    if len(names) < 2:
        print(f"  only one region present ({names}), nothing to compare")
        return []
    return list(combinations(names, 2))


def unpaired(rows, field, label):
    print(f"\n{label}")
    for first, second in region_pairs(rows):
        unpaired_pair([r for r in rows if r["region"] in (first, second)],
                      field, first, second)


def unpaired_pair(rows, field, first, second):
    by_region = defaultdict(list)
    for r in rows:
        by_region[r["region"]].append(float(r[field]))

    names = [first, second]
    a, b = by_region[names[0]], by_region[names[1]]
    print(f"\n  {names[0]} against {names[1]}")
    print(describe(names[0], a))
    print(describe(names[1], b))

    if len(set(a)) == 1 and len(set(b)) == 1 and a[0] == b[0]:
        print("  every value is identical in both regions, no test is meaningful")
        return

    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    t = stats.ttest_ind(a, b, equal_var=False)
    delta = cliffs_delta(a, b)

    print(f"  Mann-Whitney U   U={u.statistic:.1f}  p={u.pvalue:.4g}")
    print(f"  Welch t-test     t={t.statistic:.3f}  p={t.pvalue:.4g}")
    print(f"  Cliff's delta    {delta:+.3f}")
    print(f"  difference of medians  "
          f"{np.median(a) - np.median(b):+.4f}  ({names[0]} minus {names[1]})")


def paired(rows, field, label):
    print(f"\n{label}")
    for first, second in region_pairs(rows):
        paired_pair([r for r in rows if r["region"] in (first, second)],
                    field, first, second)


def paired_pair(rows, field, first, second):
    by_variable = defaultdict(dict)
    for r in rows:
        by_variable[r["variable"]][r["region"]] = float(r[field])

    names = [first, second]
    variables, a, b = [], [], []
    for variable in sorted(by_variable):
        pair = by_variable[variable]
        if len(pair) == 2:
            variables.append(variable)
            a.append(pair[names[0]])
            b.append(pair[names[1]])

    if len(variables) < 3:
        print(f"\n  {names[0]} against {names[1]}")
        print(f"  only {len(variables)} complete pairs, too few to test")
        return

    a, b = np.array(a), np.array(b)
    differences = a - b

    print(f"\n  {names[0]} against {names[1]}")
    print(f"  {'variable':10s} {names[0]:>20s} {names[1]:>20s} {'difference':>12s}")
    for variable, x, y in zip(variables, a, b):
        print(f"  {variable:10s} {x:20.4f} {y:20.4f} {x - y:+12.4f}")

    reference = np.median(b)
    relative = (np.median(differences) / reference * 100) if reference else float("nan")
    print(f"  median difference {np.median(differences):+.4f}, "
          f"mean {differences.mean():+.4f}, "
          f"{relative:+.1f}% relative to {names[1]}")
    positive = int((differences > 0).sum())
    negative = int((differences < 0).sum())
    agree = max(positive, negative)
    direction = names[0] if positive >= negative else names[1]
    print(f"  {agree} of {len(differences)} pairs point the same way, "
          f"{direction} higher")

    if np.all(differences == 0):
        print("  every pair is identical, no test is meaningful")
        return

    w = stats.wilcoxon(a, b)
    t = stats.ttest_rel(a, b)
    print(f"  Wilcoxon signed-rank  W={w.statistic:.1f}  p={w.pvalue:.4g}")
    print(f"  paired t-test         t={t.statistic:.3f}  p={t.pvalue:.4g}")

    n = len(differences)
    floor = 2 / (2 ** n)
    if abs(w.pvalue - floor) < 1e-12:
        print(f"  note: p is at the floor for {n} pairs. Wilcoxon returns this "
              f"whenever every pair agrees in direction, whatever the size of "
              f"the difference. Read the percentage above, not this p.")
    else:
        print(f"  note: with {n} pairs the smallest two-sided Wilcoxon p "
              f"obtainable is {floor:.4g}")
    if n < 10:
        print("  note: with fewer than 10 pairs neither test has much power. "
              "A non-significant result here is not evidence of no difference.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=Path, default=Path("results/seeds.csv"))
    parser.add_argument("--transfer", type=Path, default=Path("results/transfer.csv"))
    parser.add_argument("--days", type=int, default=None,
                        help="restrict the paired test to one record length")
    args = parser.parse_args()

    print("=" * 72)
    print("1. ACROSS SEEDS, unpaired")
    print("=" * 72)
    if args.seeds.exists():
        rows = read(args.seeds)
        print(f"{len(rows)} runs from {args.seeds}")
        ceiling_warning(rows)
        unpaired(rows, "cv_rmsle", "Reconstruction error, RMSLE")
        unpaired(rows, "modes", "Number of patterns selected")
    else:
        print(f"{args.seeds} not found. Run scripts/experiment_seeds.py first.")

    print()
    print("=" * 72)
    print("2. ACROSS VARIABLES, paired. This is the proposal's test.")
    print("=" * 72)
    if args.transfer.exists():
        rows = [r for r in read(args.transfer) if r["mode"] == "single"]
        if args.days is not None:
            rows = [r for r in rows if int(r["days"]) == args.days]
        lengths = {r["days"] for r in rows}
        if len(lengths) > 1:
            print(f"  WARNING: mixed record lengths {sorted(lengths)}. "
                  f"Use --days to pick one.")
        print(f"{len(rows)} runs from {args.transfer}")
        ceiling_warning(rows)
        paired(rows, "cv_rmsle", "Reconstruction error, RMSLE")
        paired(rows, "modes", "Number of patterns selected")
    else:
        print(f"{args.transfer} not found. Run scripts/experiment_transfer.py first.")


if __name__ == "__main__":
    main()
