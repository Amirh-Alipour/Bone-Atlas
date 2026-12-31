import csv
import json
from pathlib import Path

import numpy as np

from articulated import BONES, CASES, METHODS, markers, simulate, surface

ROOT = Path(__file__).resolve().parent


def main():
    with (ROOT / "results/joint_poses.csv").open() as f:
        rows = list(csv.DictReader(f))
    data = {
        "seeds": sorted({int(r["seed"]) for r in rows}),
        "cases": list(CASES),
        "methods": METHODS,
        "parts": [],
        "tf": {},
        "src": {},
    }
    for side in "RL":
        for bone in BONES:
            v, t = surface(side, bone)
            data["parts"].append(
                {
                    "name": side + "_" + bone,
                    "v": v.ravel().round(4).tolist(),
                    "t": t.ravel().tolist(),
                    "p": markers(side, bone).round(6).tolist(),
                }
            )
        for case in CASES:
            for seed in data["seeds"]:
                k = f"{case}/{seed}"
                poses = simulate(side, case, seed)[2]
                for b in BONES:
                    data["src"].setdefault(k, []).append(
                        np.column_stack(poses[b]).ravel().round(10).tolist()
                    )
    for r in rows:
        k = "/".join(r[key] for key in ("case", "seed", "method"))
        name = r["side"] + "_" + r["bone"]
        data["tf"].setdefault(k, {})[name] = [
            round(float(r[f"m{i}"]), 10) for i in range(12)
        ]

    def read(name):
        return (ROOT / "web" / name).read_text(encoding="utf-8")

    page = (
        read("index.html")
        .replace("/*STYLE*/", read("style.css"))
        .replace("/*PAIR*/", read("pair.js"))
        .replace("/*CODE*/", read("atlas.js"))
        .replace("__DATA__", json.dumps(data, separators=(",", ":")))
    )
    (ROOT / "docs" / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
