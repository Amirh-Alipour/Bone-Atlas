"""Aggregate both legs before taking medians across the 20 seeds."""

import csv, sys, statistics, math
from collections import defaultdict


def main():
    groups = defaultdict(list)
    with open(sys.argv[1], newline="") as f:
        for row in csv.DictReader(f):
            groups[row["condition"], row["sampling"]].append(row)
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "condition",
            "sampling",
            "legs",
            "triggered",
            "axis_median_rmse_mm",
            "refit_median_rmse_mm",
            "always_median_rmse_mm",
        ]
    )
    for key, rows in groups.items():
        assert len(rows) == 40
        medians = []
        for col in ["axis_mse", "refit_mse", "always_mse"]:
            trials = []
            for seed in range(40, 60):
                pair = [r for r in rows if int(r["seed"]) == seed]
                assert len(pair) == 2 and {r["side"] for r in pair} == {"L", "R"}
                trials.append(math.sqrt(statistics.mean(float(r[col]) for r in pair)))
            medians.append(statistics.median(trials))
        out.writerow(
            [*key, len(rows), sum(int(r["triggered"]) for r in rows), *medians]
        )


if __name__ == "__main__":
    main()
