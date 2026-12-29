"""Inspect the two median surface distances used by the Axis-to-Refit step."""
import argparse
import csv
import sys

from articulated import CASES, SHANK, apply, refit_decision, simulate, solve


def inspect(case, seed, side):
    source, target, _ = simulate(side, case, seed)
    axis = solve(source, target, "Axis")
    aligned = {b: apply(source[b], axis[b]) for b in SHANK}
    distances, decision = refit_decision(aligned, target)
    return [case, seed, side, distances["tibia"], distances["fibula"], decision]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("seeds", type=int, nargs="+")
    args = parser.parse_args()
    if min(args.seeds) < 0:
        parser.error("Seeds must be nonnegative")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "seed", "side", "tibia_mm", "fibula_mm", "refit"])
    for seed in args.seeds:
        for side in ("R", "L"):
            writer.writerow(inspect(args.case, seed, side))


if __name__ == "__main__":
    main()
