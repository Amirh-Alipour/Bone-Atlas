import csv
import subprocess
import sys

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

import paired
from articulated import BONES, ROOT, apply, markers, simulate


def test_rigid_midpoint_commutes_with_transfer():
    pair = np.array([[5.0, 7.0, 3.0], [2.0, -4.0, 6.0]])
    pose = Rotation.from_rotvec([0.5, -1, 0.2]).as_matrix(), np.array([8, 4, 2])
    np.testing.assert_allclose(apply(pair, pose).mean(0), apply(pair.mean(0), pose))


@pytest.mark.parametrize("a,b,mid,span", [(4, 0, 2, -4), (4, 4, 4, 0), (4, -4, 0, -8)])
def test_anchor_errors_can_cancel_or_accumulate(a, b, mid, span):
    pair = np.array([[0.0, 0.0, 0.0], [20.0, 0.0, 0.0]])
    marked = pair + [[a, 0, 0], [b, 0, 0]]
    assert paired.compare(pair, marked)[-4:] == [abs(a), abs(b), mid, span]


@pytest.mark.parametrize(
    "line",
    [
        "tibia,0,2,1,2,3,4,5,6",
        "tibia,1,3,1,2,3,4,5,6",
        "tibia,1,1,1,2,3,4,5,6",
        "tibia,1,2,1,2,3,1,2,3",
        "tibia,1,2,NaN,2,3,4,5,6",
        "fibula,1,2,1,2,3,4,5,6",
    ],
)
def test_invalid_pair(tmp_path, line):
    path = tmp_path / "pairs.csv"
    path.write_text(",".join(paired.INPUT) + "\n" + line)
    with pytest.raises(ValueError, match="line 2"):
        paired.review(
            path, {"tibia": np.eye(3)[:2]}, {"tibia": (np.eye(3), np.zeros(3))}
        )


def test_target_review_cannot_change_fit(tmp_path):
    x, y, truth = simulate("R", "offset30", 46)
    for folder in ["src", "dst", "points"]:
        (tmp_path / folder).mkdir()
    for bone in BONES:
        for name, cloud in [("src", x[bone]), ("dst", y[bone])]:
            np.savetxt(tmp_path / name / (bone + ".csv"), cloud, delimiter=",")
    p = markers("R", "fibula")
    np.savetxt(tmp_path / "points/fibula.csv", apply(p, truth["fibula"]), delimiter=",")
    with (tmp_path / "pairs.csv").open("w") as f:
        csv.writer(f).writerows([paired.INPUT, ["fibula", 5, 6, *p[-2:].flat]])
    for name, args in [("plain", []), ("audit", ["--review-pairs", "pairs.csv"])]:
        subprocess.run(
            [sys.executable, ROOT / "transfer.py", "src", "dst", "points", name, *args],
            cwd=tmp_path,
            check=True,
        )
    for path in (tmp_path / "plain").glob("*.csv"):
        assert path.read_bytes() == (tmp_path / "audit" / path.name).read_bytes()
    with (tmp_path / "audit/pair_review.csv").open() as f:
        (row,) = csv.DictReader(f)
    assert float(row["midpoint_gap_mm"]) > 10
    assert abs(float(row["span_change_mm"])) < 1e-8


@pytest.mark.parametrize(
    "seed, method, expected",
    [(46, "Refit", 16.329), (51, "Axis", 14.087), (51, "Refit", 0.849)],
)
def test_midpoint_despite_preserved_span(seed, method, expected):
    """The same pair has exact separation even when both ends drift together."""
    from articulated import solve

    x, y, truth = simulate("R", "offset30", seed)
    target = markers("R", "fibula")[[4, 5]]
    moved = apply(target, truth["fibula"])
    pose = solve(x, y, method)["fibula"]
    predicted = apply(moved, pose)
    gap, span_change = paired.compare(predicted, target)[-2:]
    assert span_change == pytest.approx(0, abs=1e-8)
    assert gap == pytest.approx(expected, abs=0.0005)
    print(
        f"seed {seed} {method}: midpoint {gap:.3f} mm, span change {abs(span_change):.3f} mm"
    )
