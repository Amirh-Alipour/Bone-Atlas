from pathlib import Path

import numpy as np

from experiment import CASES, METHODS
from report import read, write


def main():
    rows = read(Path("results/trials.csv"))
    values = []
    for case in CASES:
        for method in METHODS:
            errors = [
                float(r["rmse"])
                for r in rows
                if r["case"] == case and r["method"] == method
            ]
            values.append(
                {
                    "case": case,
                    "method": method,
                    "n": len(errors),
                    "median_mm": np.median(errors),
                    "p95_mm": np.percentile(errors, 95),
                    "over10": sum(x > 10 for x in errors),
                }
            )
    write(Path("results/pooled.csv"), values)


if __name__ == "__main__":
    main()
