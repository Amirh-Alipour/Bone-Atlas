import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from articulated import CASES, METHODS


def main():
    out = Path(__file__).parent / "results"
    with (out / "joint_summary.csv").open() as f:
        rows = list(csv.DictReader(f))
    colors = ["#992f45", "#c66721", "#386ca6", "#7356a9", "#007661"]
    fig, ax = plt.subplots(figsize=(11, 4.9))
    for j, (m, color) in enumerate(zip(METHODS, colors)):
        vals = np.array(
            [
                [float(r[k]) for k in ("q25_mm", "median_mm", "q75_mm")]
                for r in rows
                if r["method"] == m
            ]
        )
        lo, v, hi = vals.T
        ax.errorbar(
            np.arange(len(CASES)) + (j - 2) * 0.155,
            v,
            [v - lo, hi - v],
            fmt="o",
            ms=6,
            capsize=3,
            color=color,
            label=m,
        )
    ax.set_xticks(
        np.arange(len(CASES)),
        ["Neutral", "12°", "30°", "55°", "30° + crop", "30° + noise", "30° + offset"],
    )
    ax.set_yscale("log")
    ax.set_ylim(0.18, 110)
    ax.set_ylabel("80-point RMSE in mm · log scale")
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    fig.text(
        0.07,
        0.91,
        "When should the shank move as one unit?",
        weight="bold",
        size=18,
        color="#173547",
    )
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=5, frameon=False)
    fig.subplots_adjust(left=0.1, bottom=0.18, right=0.98, top=0.75)
    fig.text(
        0.07,
        0.04,
        "Median and middle 50% across 20 simulated poses per condition. Offset adds 4° to the fibula alone.",
        color="#364e60",
    )
    fig.savefig(out / "joint.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
