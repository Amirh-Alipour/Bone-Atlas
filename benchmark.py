import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from experiment import CASES, METHODS, generate, measure
from geometry import DIGEST, mesh


def run(task):
    bone, case, seed = task
    x, y, *truth = generate(mesh(bone), seed, CASES[case])
    rows = []
    for name, method in METHODS.items():
        fit = method(x, y)
        metrics = measure(fit, *truth)
        tf = np.column_stack([fit.rotation, fit.translation])
        rows.append(
            dict(
                bone=bone,
                case=case,
                seed=seed,
                method=name,
                **metrics,
                **{f"t{i}{j}": tf[i, j] for i, j in np.ndindex(3, 4)},
            )
        )
    return rows


def save(path, rows):
    temp = path.with_suffix(".tmp")
    with temp.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--start", type=int, default=200)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if min(args.jobs, args.seeds) < 1 or args.start < 0:
        parser.error("Use positive jobs and seeds, and nonnegative start")
    for bone in DIGEST:
        mesh(bone)
    args.out.mkdir(exist_ok=True, parents=True)
    tasks = list(
        product(
            ["femur", "tibia", "fibula"],
            CASES,
            range(args.start, args.start + args.seeds),
        )
    )
    rows = []
    with ProcessPoolExecutor(args.jobs) as pool:
        for i, batch in enumerate(pool.map(run, tasks), 1):
            rows.extend(batch)
            if i % args.seeds == 0:
                print(i, len(tasks), batch[0]["bone"], batch[0]["case"], flush=True)
                save(args.out / "trials.csv", rows)
    from report import build

    build(args.out)


if __name__ == "__main__":
    main()
