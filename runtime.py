from pathlib import Path
from time import perf_counter

import numpy as np

from experiment import CASES, METHODS, generate
from geometry import mesh
from report import BONES, write


def main():
    timings = []
    rng = np.random.default_rng(42)
    for b in BONES:
        surface = mesh(b)
        for case in ["noise", "mixed"]:
            for seed in range(200, 205):
                x, y, *_ = generate(surface, seed, CASES[case])
                for name in rng.permutation(list(METHODS)):
                    start = perf_counter()
                    METHODS[name](x, y)
                    timings.append(
                        {
                            "bone": b,
                            "case": case,
                            "seed": seed,
                            "method": name,
                            "milliseconds": (perf_counter() - start) * 1000,
                        }
                    )
    Path("results").mkdir(exist_ok=True)
    write(Path("results/timing.csv"), timings)


if __name__ == "__main__":
    main()
