import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np

from articulated import BONES, CASES, COUNTS, METHODS, evaluate, markers
from benchmark import save


def summarize(rows, *, seeds=range(40, 60)):
    groups = {}
    for r in rows:
        key = r["case"], r["method"], int(r["seed"])
        groups.setdefault(key, []).append(r)
    if set(groups) != set(product(CASES, METHODS, seeds)):
        raise ValueError("Expected every case and method for the same study seeds")
    expected_parts = set(product(BONES, "RL"))
    trials = []
    for (case, method, seed), batch in groups.items():
        parts = {(r["bone"], r["side"]) for r in batch}
        if len(batch) != len(expected_parts) or parts != expected_parts:
            raise ValueError(f"Missing or duplicate bone in {case}/{method}/{seed}")
        values = []
        for r in batch:
            p = markers(r["side"], r["bone"])
            m = np.array([float(r[f"m{i}"]) for i in range(12)]).reshape(3, 4)
            rotation = m[:, :3]
            if (
                not np.isfinite(m).all()
                or not np.allclose(rotation.T @ rotation, np.eye(3), atol=1e-8, rtol=0)
                or not np.isclose(np.linalg.det(rotation), 1, atol=1e-8, rtol=0)
            ):
                raise ValueError(f"Invalid rigid pose in {case}/{method}/{seed}")
            e = np.linalg.norm(m @ np.vstack([p.T, np.ones(len(p))]) - p.T, axis=0)
            if not np.isclose(float(r["rmse"]), np.sqrt(e @ e / len(e))):
                raise ValueError(f"Inconsistent RMSE in {case}/{method}/{seed}")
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
    seeds = range(40, 40 + args.seeds)
    tasks = list(product(CASES, seeds, "RL"))
    with ProcessPoolExecutor(args.jobs) as pool:
        for i, batch in enumerate(
            pool.map(evaluate, [(b, c, s) for c, s, b in tasks]), 1
        ):
            rows.extend(batch)
            if i % (2 * args.seeds) == 0:
                print(batch[0]["case"], flush=True)
    trials, stats = summarize(rows, seeds=seeds)
    args.out.mkdir(exist_ok=True, parents=True)
    for name, data in zip(["poses", "trials", "summary"], [rows, trials, stats]):
        save(args.out / f"joint_{name}.csv", data)


if __name__ == "__main__":
    main()
