"""Run python analyze.py [folder_of_six_review_csvs] > results.csv. Python 3.10+."""

import csv
import math
from pathlib import Path
from statistics import mean, median
import sys

pairs = ["01-02", "07-08", "11-12", "05-06", "03-04", "09-10"]


def xyz(r, k):
    return [float(r[k + "_" + axis]) for axis in "xyz"]


def check(path):
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert [r["role"] for r in rows] == ["A", "B", "M"], path
    a, b, m = rows
    for r in rows:
        assert (r["scenario"], r["seed"], r["part"], r["method"]) == (
            "bend30",
            "54",
            "L_tibia",
            "Refit",
        ), path
        assert all(r[k] == a[k] for k in ("a", "b", "review_rating")), path
        for key, u, v in [
            ("mark_error_mm", "mark", "target"),
            ("fit_error_mm", "fit", "target"),
            ("gap_mm", "mark", "fit"),
        ]:
            assert abs(math.dist(xyz(r, u), xyz(r, v)) - float(r[key])) < 1e-8, path
    for k in ["source", "target", "fit", "mark"]:
        assert (
            math.dist(xyz(m, k), [(x + y) / 2 for x, y in zip(xyz(a, k), xyz(b, k))])
            < 1e-8
        ), path
    pair = m["a"] + "-" + m["b"]
    idx = pairs.index(pair)
    x, y, z = [float(r["mark_error_mm"]) for r in rows]
    # Angle between error vectors. 0 degrees means the errors point in the same direction.
    cosine = (4 * z * z - x * x - y * y) / (2 * x * y) if x * y else None
    angle = (
        math.degrees(math.acos(max(-1, min(1, cosine)))) if cosine is not None else ""
    )
    return [
        idx + 1,
        pair,
        "middle" if idx % 2 else "outer",
        m["review_rating"],
        x,
        y,
        z,
        (x + y) / 2,
        max(x, y),
        float(m["fit_error_mm"]),
        float(m["gap_mm"]),
        angle,
    ]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "raw"
    rows = sorted(check(p) for p in folder.glob("*.csv"))
    assert [r[1] for r in rows] == pairs, "Expected one review per planned pair"
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(
        "trial,pair,group,rating,A_mm,B_mm,M_mm,avg_AB_mm,worst_AB_mm,refit_M_mm,gap_M_mm,angle_deg".split(
            ","
        )
    )
    out.writerows(rows)
    print(
        "Median over individual anchors (n=12)",
        median(v for row in rows for v in row[4:6]),
        file=sys.stderr,
    )
    for group in ["outer", "middle", "all", "clear", "uncertain", "second_review"]:
        subset = [r for r in rows if group in (r[2], r[3], "all")]
        if subset:
            print(group, "mean pair error", mean(r[7] for r in subset), file=sys.stderr)
            print(
                group,
                len(subset),
                "median M, avg_AB, worst_AB, refit_M:",
                *[round(median(r[i] for r in subset), 4) for i in [6, 7, 8, 9]],
                file=sys.stderr
            )
