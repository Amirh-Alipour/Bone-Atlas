import argparse
import csv
from pathlib import Path

import numpy as np

import paired
from align import load_xyz
from articulated import BONES, METHODS, apply, solve
from geometry import sample
from registration import cloud


def stl(file):
    raw = Path(file).read_bytes()
    dtype = [("normal", "<f4", (3,)), ("v", "<f4", (3, 3)), ("attribute", "<u2")]
    if len(raw) >= 84 and len(raw) == 84 + 50 * int.from_bytes(raw[80:84], "little"):
        tris = np.frombuffer(raw, offset=84, dtype=dtype)["v"]
    else:
        text = raw.decode("ascii")
        vertices = [
            line.split()[1:]
            for line in text.splitlines()
            if line.strip().lower().startswith("vertex ")
        ]
        tris = np.asarray(vertices, dtype="<f4").reshape(-1, 3, 3)
    v, t = np.unique(tris.reshape(-1, 3), axis=0, return_inverse=True)
    cloud(v)
    return v, t.reshape(-1, 3).astype(np.int32)


def load(folder, b, rng):
    file = folder / (b + ".stl")
    xyz = folder / (b + ".csv")
    if file.exists() and xyz.exists():
        raise ValueError(f"Choose one format for {b}")
    if file.exists():
        v, t = stl(file)
        return sample((v.astype(float), t), 2000, rng)
    return cloud(load_xyz(xyz))


def main():
    parser = argparse.ArgumentParser(
        description="One leg, four labelled surfaces in mm. Keep private data outside the repository."
    )
    for name in ["source", "target", "points", "output"]:
        parser.add_argument(name, type=Path)
    parser.add_argument("--method", choices=METHODS, default="Refit")
    parser.add_argument(
        "--review-pairs",
        type=Path,
        help="CSV with bone, source row numbers a,b and independently marked target XYZs",
    )
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new output directory")
    rng = np.random.default_rng(42)
    x, y = [
        {b: load(folder, b, rng) for b in BONES}
        for folder in [args.source, args.target]
    ]
    points = {
        b: load_xyz(args.points / (b + ".csv"))
        for b in BONES
        if (args.points / (b + ".csv")).exists()
    }
    if not points:
        parser.error("No point files found")
    fits = solve(x, y, args.method)
    rows = paired.review(args.review_pairs, points, fits) if args.review_pairs else []
    args.output.mkdir(parents=True)
    if rows:
        with (args.output / "pair_review.csv").open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(paired.OUTPUT)
            writer.writerows(rows)
    for b, (r, t) in fits.items():
        a = np.eye(4)
        a[:3, :3] = r
        a[:3, 3] = t
        np.savetxt(args.output / (b + "_transform.csv"), a, delimiter=",")
        if b in points:
            np.savetxt(
                args.output / (b + "_transferred.csv"),
                apply(points[b], (r, t)),
                delimiter=",",
            )
    print(
        "Transfer complete. Inspect orientation, units and point errors against independent reference annotations."
    )


if __name__ == "__main__":
    main()
