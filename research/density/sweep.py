"""Sweep two sampling protocols on the public atlas. Run as a module from the repo root."""

from unittest.mock import patch
import csv
import sys
import numpy as np
import articulated as a


def main():
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        [
            "condition",
            "sampling",
            "seed",
            "side",
            "tibia_median",
            "fibula_median",
            "triggered",
            "axis_mse",
            "refit_mse",
            "always_mse",
            "fibula_axis_rmse",
            "fibula_refit_rmse",
        ]
    )
    for case in ["offset30", "bend30"]:
        for label, sizes in [("study", a.SIZES), ("2000_each", (2000,) * 4)]:
            with patch.object(a, "SIZES", sizes):
                for seed in range(40, 60):
                    for side in "RL":
                        x, y, truth = a.simulate(side, case, seed)
                        axis = a.solve(x, y, "Axis")
                        residual, gate = a.refit_decision(
                            {b: a.apply(x[b], axis[b]) for b in a.SHANK}, y
                        )
                        maybe = a.refit(x, y, axis)
                        with patch.object(a, "REFIT_CUTOFF_MM", -1):
                            always = a.refit(x, y, axis)

                        def sqerr(fit, bones=a.BONES):
                            errors = []
                            for b in bones:
                                p = a.markers(side, b)
                                q = a.apply(p, a.compose(fit[b], truth[b]))
                                errors.extend(np.sum((p - q) ** 2, axis=1))
                            return np.mean(errors)

                        out.writerow(
                            [
                                case,
                                label,
                                seed,
                                side,
                                *residual.values(),
                                int(gate),
                                sqerr(axis),
                                sqerr(maybe),
                                sqerr(always),
                                np.sqrt(sqerr(axis, ["fibula"])),
                                np.sqrt(sqerr(maybe, ["fibula"])),
                            ]
                        )


if __name__ == "__main__":
    main()
