"""Aggregate both legs before taking medians across the 20 seeds."""

import csv
import math
import statistics
import sys
from collections import defaultdict
from itertools import product


def validate(rows):
    expected = set(
        product(("offset30", "bend30"), ("study", "2000_each"), range(40, 60), "RL")
    )
    groups = defaultdict(list)
    for row in rows:
        key = row["condition"], row["sampling"], int(row["seed"]), row["side"]
        if key not in expected:
            raise ValueError(f"Duplicate or unexpected leg: {key}")
        expected.remove(key)
        distances = [float(row[k]) for k in ("tibia_median", "fibula_median")]
        mse = [float(row[k]) for k in ("axis_mse", "refit_mse", "always_mse")]
        if not all(math.isfinite(x) and x >= 0 for x in distances + mse):
            raise ValueError(f"Invalid distance or squared error: {key}")
        triggered = max(distances) > 4.0
        if row["triggered"] != str(int(triggered)):
            raise ValueError(f"Inconsistent 4 mm decision: {key}")
        if not math.isclose(mse[1], mse[2] if triggered else mse[0]):
            raise ValueError(f"Inconsistent Refit error: {key}")
        groups[key[:2]].append(row)
    if expected:
        raise ValueError(f"Missing {len(expected)} leg records")
    return groups


def main():
    with open(sys.argv[1], newline="") as f:
        groups = validate(csv.DictReader(f))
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
        medians = []
        for col in ["axis_mse", "refit_mse", "always_mse"]:
            trials = []
            for seed in range(40, 60):
                pair = [r for r in rows if int(r["seed"]) == seed]
                trials.append(math.sqrt(statistics.mean(float(r[col]) for r in pair)))
            medians.append(statistics.median(trials))
        out.writerow(
            [*key, len(rows), sum(int(r["triggered"]) for r in rows), *medians]
        )


if __name__ == "__main__":
    main()
