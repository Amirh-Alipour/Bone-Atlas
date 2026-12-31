"""Compare transferred source pairs with separately marked target anchors."""

import csv

import numpy as np

from articulated import apply

INPUT = ("bone", "a", "b", "ax", "ay", "az", "bx", "by", "bz")
OUTPUT = (
    *INPUT,
    "pred_ax",
    "pred_ay",
    "pred_az",
    "pred_bx",
    "pred_by",
    "pred_bz",
    "pred_mx",
    "pred_my",
    "pred_mz",
    "marked_mx",
    "marked_my",
    "marked_mz",
    "a_gap_mm",
    "b_gap_mm",
    "midpoint_gap_mm",
    "span_change_mm",
)


def compare(predicted, marked):
    """Distances in a common target frame. Neither observation is ground truth."""
    for pair in (predicted, marked):
        if pair.shape != (2, 3) or not np.isfinite(pair).all():
            raise ValueError("Expected two finite XYZ coordinates")
        if np.array_equal(pair[0], pair[1]):
            raise ValueError("Anchors must be distinct")
    p, q = predicted.mean(axis=0), marked.mean(axis=0)
    gaps = np.linalg.norm(predicted - marked, axis=1)
    span_change = np.linalg.norm(marked[1] - marked[0]) - np.linalg.norm(
        predicted[1] - predicted[0]
    )
    return [*p, *q, *gaps, np.linalg.norm(p - q), span_change]


def review(path, points, fits):
    """Read 1-based indices within one bone. Target marks never enter the fit."""
    results = []
    with path.open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream)
        if tuple(next(reader, [])) != INPUT:
            raise ValueError("Expected header " + ",".join(INPUT))
        for row in reader:
            try:
                bone, a, b, *xyz = row
                ids = [int(a), int(b)]
                if bone not in points or not 1 <= min(ids) <= max(ids) <= len(
                    points[bone]
                ):
                    raise ValueError("Unknown bone or source point number")
                src = points[bone][np.array(ids) - 1]
                predicted = apply(src, fits[bone])
                marked = np.asarray(xyz, dtype=float).reshape(2, 3)
                results.append(
                    [
                        bone,
                        *ids,
                        *marked.flat,
                        *predicted.flat,
                        *compare(predicted, marked),
                    ]
                )
            except ValueError as exc:
                raise ValueError(f"Pair on line {reader.line_num}: {exc}") from exc
    if not results:
        raise ValueError("Expected at least one pair")
    return results
