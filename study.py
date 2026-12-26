import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from articulated import CASES, COUNTS, METHODS, evaluate, markers
from benchmark import save


def summarize(rows):
    groups = {}
    for r in rows:
        key = r["case"], r["method"], int(r["seed"])
        groups.setdefault(key, []).append(r)
    trials = []
    for (case, method, seed), batch in groups.items():
        assert len({(r["bone"], r["side"]) for r in batch}) == len(batch) == 8
        values = []
        for r in batch:
            p = markers(r["side"], r["bone"])
            m = np.array([float(r[f"m{i}"]) for i in range(12)]).reshape(3, 4)
            assert np.allclose(m[:, :3].T @ m[:, :3], np.eye(3), atol=1e-8)
            assert np.isclose(np.linalg.det(m[:, :3]), 1)
            e = np.linalg.norm(m @ np.vstack([p.T, np.ones(len(p))]) - p.T, axis=0)
            assert np.isclose(float(r["rmse"]), np.sqrt(e @ e / len(e)))
            values.extend(e)
        assert len(values) == sum(COUNTS) * 2
        trials.append(
            {
                "case": case,
                "method": method,
                "seed": seed,
                "rmse": np.linalg.norm(values) / np.sqrt(len(values)),
                "point_p95": np.percentile(values, 95),
                "max_mm": max(values),
            }
        )
    stats = []
    for case, method in product(CASES, METHODS):
        vals = [
            r["rmse"] for r in trials if r["case"] == case and r["method"] == method
        ]
        stats.append(
            {
                "case": case,
                "method": method,
                "n": len(vals),
                "median_mm": np.median(vals),
                "q25_mm": np.percentile(vals, 25),
                "q75_mm": np.percentile(vals, 75),
                "max_mm": max(vals),
            }
        )
    return trials, stats


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--out", type=Path, default=Path("results"))
    args = parser.parse_args()
    if min(args.jobs, args.seeds) < 1:
        parser.error("Positive counts required")
    rows = []
    tasks = list(product(CASES, range(40, 40 + args.seeds), "RL"))
    with ProcessPoolExecutor(args.jobs) as pool:
        for i, batch in enumerate(
            pool.map(evaluate, [(b, c, s) for c, s, b in tasks]), 1
        ):
            rows.extend(batch)
            if i % (2 * args.seeds) == 0:
                print(batch[0]["case"], flush=True)
    trials, stats = summarize(rows)
    args.out.mkdir(exist_ok=True, parents=True)
    for name, data in zip(["poses", "trials", "summary"], [rows, trials, stats]):
        save(args.out / f"joint_{name}.csv", data)


if __name__ == "__main__":
    main()
