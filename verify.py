import argparse
from itertools import product
from pathlib import Path

import numpy as np

from experiment import CASES, METHODS, generate
from report import BONES, read, transform


def verify(folder):
    from geometry import mesh

    rows = read(folder / "trials.csv")
    lookup = {(r["bone"], r["case"], int(r["seed"]), r["method"]): r for r in rows}
    seeds = sorted({key[2] for key in lookup})
    assert rows and len(lookup) == len(rows)
    assert set(lookup) == set(product(BONES, CASES, seeds, METHODS))
    summary = read(folder / "summary.csv")
    assert len(summary) == len(METHODS) * len(CASES) * len(BONES)
    for bone in BONES:
        surface = mesh(bone)
        for case, config in CASES.items():
            for seed in seeds:
                x, y, p, q, t = generate(surface, seed, config)
                assert len(y) == (
                    1600
                    if case == "mixed"
                    else 1440
                    if case in ("partial", "ghost")
                    else 1800
                )
                assert len(x) == {
                    "out10": 1333,
                    "out20": 1500,
                    "out30": 1714,
                    "mixed": 1714,
                    "ghost": 1714,
                }.get(case, 1200)
                truth = np.eye(4)
                truth[:3, :3] = q
                truth[:3, 3] = t
                points = np.vstack([p.T, np.ones(len(p))])
                for method in METHODS:
                    row = lookup[bone, case, seed, method]
                    predicted = np.vstack([transform(row), [0, 0, 0, 1]])
                    net = predicted @ truth
                    rot = net[:3, :3]
                    np.testing.assert_allclose(rot.T @ rot, np.eye(3), atol=1e-10)
                    assert abs(np.linalg.det(rot) - 1) < 1e-10
                    delta = (net @ points - points)[:3]
                    rmse = np.linalg.norm(delta, ord="fro") / np.sqrt(len(p))
                    angle = np.degrees(
                        np.arccos(np.clip((np.trace(rot) - 1) / 2, -1, 1))
                    )
                    for key, v in {
                        "rmse": rmse,
                        "p95": np.quantile(np.linalg.norm(delta, axis=0), 0.95),
                        "rotation": angle,
                        "translation": np.linalg.norm(
                            (predicted - np.linalg.inv(truth))[:3, 3]
                        ),
                    }.items():
                        if not np.isclose(v, float(row[key]), rtol=1e-7, atol=1e-6):
                            raise ValueError((bone, case, seed, method, key))
    for row in summary:
        values = [
            float(lookup[row["bone"], row["case"], s, row["method"]]["rmse"])
            for s in seeds
        ]
        assert int(row["n"]) == len(seeds)
        assert np.isclose(np.median(values), float(row["median_mm"]))
        assert int(row["over10"]) == sum(v > 10 for v in values)
    print(f"Verified {len(rows)} fits and {len(summary)} groups")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("results"))
    verify(parser.parse_args().out)
