import argparse
from pathlib import Path

import numpy as np

from experiment import METHODS


def load_xyz(file):
    points = np.loadtxt(file, delimiter=",", ndmin=2)
    if points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError(f"{file} needs three finite columns without a header")
    return points


def export(fit, moving, directory, probes=None):
    directory.mkdir(exist_ok=True, parents=True)
    t = np.eye(4)
    t[:3, :3] = fit.rotation
    t[:3, 3] = fit.translation
    outputs = {
        "transform": t,
        "aligned": fit.apply(moving),
        "residual": np.array(fit.history),
    }
    if probes is not None:
        outputs["transferred"] = fit.apply(probes)
    for name, value in outputs.items():
        np.savetxt(directory / f"{name}.csv", value, delimiter=",", fmt="%.15g")


def main():
    parser = argparse.ArgumentParser(
        description="Rigidly map source XYZ points to the target frame."
    )
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--probes", type=Path)
    parser.add_argument("--method", choices=METHODS, default="Shortlist")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists() and (not args.out.is_dir() or any(args.out.iterdir())):
        parser.error("Choose a new or empty output directory")
    x, y = load_xyz(args.source), load_xyz(args.target)
    probes = load_xyz(args.probes) if args.probes else None
    fit = METHODS[args.method](x, y)
    export(fit, x, args.out, probes)
    print("Final refinement updates", len(fit.history) - 1)
    print("Residual tolerance reached", fit.stopped)
    print("Inspect the alignment. A small residual cannot establish accuracy.")


if __name__ == "__main__":
    main()
