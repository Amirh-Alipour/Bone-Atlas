import json
from pathlib import Path

import numpy as np

from experiment import CASES, METHODS, generate
from geometry import mesh
from report import BONES, NAMES, read, transform


def build():
    root = Path(__file__).resolve().parent
    rows = read(root / "results/trials.csv")
    seeds = sorted({int(r["seed"]) for r in rows})
    data = {
        "cases": dict(zip(CASES, NAMES)),
        "methods": list(METHODS),
        "bones": BONES,
        "seeds": seeds,
        "probes": {},
        "runs": {},
    }
    for bone in BONES:
        surface = mesh(bone)
        for seed in seeds:
            p = generate(surface, seed, CASES["clean"])[2]
            data["probes"][f"{bone}/{seed}"] = p.round(4).tolist()
    for r in rows:
        key = "/".join(r[k] for k in ("bone", "case", "seed"))
        runs = data["runs"].setdefault(key, {})
        if "input" not in runs:
            _, _, _, q, t = generate(mesh(r["bone"]), int(r["seed"]), CASES[r["case"]])
            runs["input"] = np.column_stack([q, t]).round(9).ravel().tolist()
        runs[r["method"]] = [
            round(float(r[k]), 5) for k in ["rmse", "p95", "rotation"]
        ] + transform(r).round(9).ravel().tolist()
    html = (root / "docs/template.html").read_text(encoding="utf-8")
    (root / "docs/explorer.html").write_text(
        html.replace("__RESULTS__", json.dumps(data, separators=(",", ":"))),
        encoding="utf-8",
    )


if __name__ == "__main__":
    build()
