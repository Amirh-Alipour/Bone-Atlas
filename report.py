import argparse
import csv
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from experiment import CASES, METHODS, generate
from geometry import mesh

BONES = ["femur", "tibia", "fibula"]
NAMES = [
    "Clean",
    "Noise",
    "10% clutter",
    "20% clutter",
    "30% clutter",
    "Crop",
    "55°",
    "150°",
    "Mixed",
    "Ghost",
]
INK = "#102e42"
TEAL = "#007d74"
RED = "#bd4436"


def read(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def transform(row):
    return np.array([[float(row[f"t{i}{j}"]) for j in range(4)] for i in range(3)])


def summarize(rows):
    groups = {}
    for r in rows:
        key = r["bone"], r["case"], r["method"]
        d = groups.setdefault(key, {})
        seed = int(r["seed"])
        if seed in d:
            raise ValueError("Duplicate seed")
        d[seed] = float(r["rmse"])
    seeds = sorted(next(iter(groups.values())))
    rng = np.random.default_rng(2026)
    idx = rng.integers(len(seeds), size=(2000, len(seeds)))
    stats = []
    for bone in BONES:
        for case in CASES:

            def data(method, bone=bone, case=case):
                g = groups[bone, case, method]
                if sorted(g) != seeds:
                    raise ValueError("Unpaired cases")
                return np.array([g[s] for s in seeds])

            for method in METHODS:
                errors = data(method)
                lo, med, hi, p95 = np.percentile(errors, [25, 50, 75, 95])
                diff = errors - data("Trim80")
                ci = np.percentile(np.median(diff[idx], axis=1), [2.5, 97.5])
                stats.append(
                    {
                        "bone": bone,
                        "case": case,
                        "method": method,
                        "n": len(errors),
                        "q25_mm": lo,
                        "median_mm": med,
                        "q75_mm": hi,
                        "p95_mm": p95,
                        "over10": int(sum(errors > 10)),
                        "paired_delta_trim80_mm": np.median(diff),
                        "lo95": ci[0],
                        "hi95": ci[1],
                    }
                )
    return stats


def matrix(stats, path):
    fig, axes = plt.subplots(1, 3, figsize=(16, 6.6))
    for ax, bone in zip(axes, BONES):
        z = np.array([r["median_mm"] for r in stats if r["bone"] == bone]).reshape(
            len(CASES), -1
        )
        from matplotlib.colors import LinearSegmentedColormap

        cmap = LinearSegmentedColormap.from_list(
            "scale", ["#d8f6ec", "#f5f7f6", "#ffd5af", "#c25138", "#6e2232"]
        )
        ax.imshow(np.log10(z.clip(0.1)), cmap=cmap, vmin=-1, vmax=2.5, aspect="auto")
        ax.set_xticks(range(len(METHODS)), METHODS, fontsize=9)
        ax.xaxis.tick_top()
        ax.set_yticks(
            range(len(CASES)), NAMES if bone == "femur" else [""] * len(CASES)
        )
        ax.tick_params(length=0, pad=8, colors=INK)
        ax.spines[:].set_visible(False)
        ax.set_title(
            bone.title(), loc="left", pad=17, weight="bold", color=INK, fontsize=15
        )
        for i, j in np.ndindex(z.shape):
            ax.text(
                j,
                i,
                f"{z[i, j]:.2f}",
                ha="center",
                va="center",
                fontsize=10,
                color="white" if z[i, j] > 33 else INK,
                weight="bold" if z[i, j] == min(z[i]) else "normal",
            )
    fig.subplots_adjust(left=0.095, right=0.98, bottom=0.1, top=0.75, wspace=0.07)
    fig.text(
        0.028,
        0.92,
        "How far do unseen points miss their targets?",
        fontsize=22,
        weight="bold",
        color=INK,
    )
    fig.text(
        0.028,
        0.03,
        "Median probe RMSE in mm    /    Bold marks the lowest value in each row    /    Color encodes log error from teal (low) to red (high)",
        color=INK,
        fontsize=11,
    )
    fig.savefig(path, dpi=135)
    plt.close(fig)


def overlay(rows, path):
    seed = min(int(r["seed"]) for r in rows)
    x, y, *_ = generate(mesh("tibia"), seed, CASES["mixed"])
    fig, axes = plt.subplots(1, 4, figsize=(13, 5.4))
    for ax, name in zip(axes, ["Input", "Trim80", "PCA4", "Shortlist"]):
        z = x
        label = "Before registration"
        if name != "Input":
            row = next(
                r
                for r in rows
                if (r["case"], r["bone"], int(r["seed"]), r["method"])
                == ("mixed", "tibia", seed, name)
            )
            tf = transform(row)
            z = x @ tf[:, :3].T + tf[:, 3]
            label = f"{float(row['rmse']):.2f} mm"
        for cloud, color in [(y, TEAL), (z, RED)]:
            ax.scatter(cloud[:, 0], cloud[:, 1], s=3, c=color, alpha=0.52, lw=0)
        ax.set(xlim=(-210, 210), ylim=(-270, 270), aspect="equal")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.spines[:].set_visible(False)
        ax.set_facecolor("#f4f7f8")
        ax.set_title(name, weight="bold", color=INK)
        ax.set_xlabel(label, color=INK, weight="bold")
    fig.subplots_adjust(top=0.78, bottom=0.1, wspace=0.035, left=0.015, right=0.985)
    fig.text(
        0.02,
        0.91,
        "Tibia   /   150° rotation, missing surface and clutter",
        color=INK,
        weight="bold",
        fontsize=18,
    )
    fig.text(
        0.02,
        0.85,
        f"Target in teal   ·   Source in red   ·   XY projection, cropped view   ·   Seed {seed}   ·   3D probe RMSE below",
        color=INK,
    )
    fig.savefig(path, dpi=145)
    plt.close(fig)


def build(out):
    rows = read(out / "trials.csv")
    stats = summarize(rows)
    write(out / "summary.csv", stats)
    matrix(stats, out / "matrix.png")
    overlay(rows, out / "alignment.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("results"))
    build(parser.parse_args().out)
