"""Codex audit. One noiseless simulated case exported to binary STL, then actually run transfer.py."""

import tempfile
from pathlib import Path
import subprocess
import sys
import numpy as np
import articulated as a
import transfer


def export_stl(path, v, t):
    tri = np.zeros(
        len(t),
        dtype=[("normal", "<f4", (3,)), ("points", "<f4", (3, 3)), ("attr", "<u2")],
    )
    tri["points"] = v[t]
    p, q, r = tri["points"].transpose(1, 0, 2)
    normals = np.cross(q - p, r - p)
    tri["normal"] = normals / np.maximum(
        np.linalg.norm(normals, axis=1, keepdims=True), 1e-20
    )
    path.write_bytes(bytes(80) + len(tri).to_bytes(4, "little") + tri.tobytes())


def main():
    with tempfile.TemporaryDirectory() as work:
        for side in "RL":
            src, dst, pts = [
                Path(work) / side / f for f in ("source", "target", "points")
            ]
            for folder in src, dst, pts:
                folder.mkdir(parents=True)
            _, _, truth = a.simulate(side, "offset30", 51)
            for b in a.BONES:
                v, t = a.surface(side, b)
                export_stl(src / (b + ".stl"), a.apply(v, truth[b]), t)
                export_stl(dst / (b + ".stl"), v, t)
                np.savetxt(
                    pts / (b + ".csv"),
                    a.apply(a.markers(side, b), truth[b]),
                    delimiter=",",
                )
            rng = np.random.default_rng(42)
            x, y = [
                {b: transfer.load(folder, b, rng) for b in a.BONES}
                for folder in (src, dst)
            ]
            axis = a.solve(x, y, "Axis")
            print(
                side,
                a.refit_decision({b: a.apply(x[b], axis[b]) for b in a.SHANK}, y),
                flush=True,
            )
            for m in ["Axis", "Refit"]:
                dest = Path(work) / side / m
                subprocess.run(
                    [sys.executable, "transfer.py", src, dst, pts, dest, "--method", m],
                    check=True,
                    capture_output=True,
                )
                errors = {}
                for b in a.BONES:
                    moved = np.loadtxt(dest / (b + "_transferred.csv"), delimiter=",")
                    errors[b] = np.linalg.norm(moved - a.markers(side, b), axis=1)
                print(
                    side,
                    m,
                    "RMSE over 40 points",
                    np.sqrt(np.mean(np.hstack(list(errors.values())) ** 2)),
                    "fibula point 06",
                    errors["fibula"][5],
                )


if __name__ == "__main__":
    main()
