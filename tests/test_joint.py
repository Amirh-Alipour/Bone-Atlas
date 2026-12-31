import csv
import subprocess
import sys

import numpy as np
import pytest

from articulated import (
    BONES,
    CASES,
    COUNTS,
    ROOT,
    apply,
    markers,
    simulate,
    solve,
    surface,
)
from study import summarize
from transfer import stl


@pytest.mark.parametrize("side", ["R", "L"])
def test_layout(side):
    for bone, n in zip(BONES, COUNTS):
        v, t = surface(side, bone)
        assert np.isfinite(v).all() and t.max() < len(v)
        assert len(np.unique(markers(side, bone), axis=0)) == n
        assert np.all(v[:, 0] < 0) if side == "R" else np.all(v[:, 0] > 0)


def test_joint_truth():
    _, _, truth = simulate("R", "bend55", 42)
    assert np.allclose(truth["tibia"][0], truth["fibula"][0])
    _, _, other = simulate("R", "offset30", 42)
    assert not np.allclose(other["tibia"][0], other["fibula"][0])
    assert np.linalg.det(other["femur"][0]) == pytest.approx(1)


def test_study():
    def read(name):
        with (ROOT / f"results/joint_{name}.csv").open() as f:
            return list(csv.DictReader(f))

    rows = read("poses")
    trials, stats = summarize(rows)
    assert len(trials) == len(CASES) * 20 * 5
    for name, data in [("trials", trials), ("summary", stats)]:
        expected = read(name)
        assert len(data) == len(expected)
        for a, b in zip(data, expected):
            for key, val in a.items():
                if isinstance(val, str):
                    assert val == b[key]
                else:
                    assert float(b[key]) == pytest.approx(val)


def test_reject_incomplete_joint_study():
    with (ROOT / "results/joint_poses.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["seed"] == "40"]
    missing = [r for r in rows if (r["case"], r["method"]) != ("bend30", "Axis")]
    with pytest.raises(ValueError, match="every case"):
        summarize(missing, seeds=[40])
    with pytest.raises(ValueError, match="duplicate bone"):
        summarize(rows + [rows[0]], seeds=[40])
    rows[0]["m3"] = "inf"
    with pytest.raises(ValueError, match="Invalid rigid pose"):
        summarize(rows, seeds=[40])


def test_displaced_transfer(tmp_path):
    x, y, truth = simulate("R", "offset30", 51)
    for f in ["in", "ref", "points"]:
        (tmp_path / f).mkdir()
    for b in BONES:
        for folder, a in [
            ("in", x[b]),
            ("ref", y[b]),
            ("points", apply(markers("R", b), truth[b])),
        ]:
            np.savetxt(tmp_path / folder / (b + ".csv"), a, delimiter=",")
    subprocess.run(
        [sys.executable, str(ROOT / "transfer.py"), "in", "ref", "points", "out"],
        cwd=tmp_path,
        check=True,
    )
    for b in BONES:
        p = np.loadtxt(tmp_path / "out" / (b + "_transferred.csv"), delimiter=",")
        assert np.linalg.norm(p - markers("R", b), axis=1).mean() < 5
    pose = solve(x, y, "Linked")
    assert np.allclose(pose["tibia"][1], pose["fibula"][1])


def test_ascii_stl(tmp_path):
    f = tmp_path / "a.stl"
    f.write_text(
        "solid small\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendsolid small"
    )
    v, t = stl(f)
    assert v.shape == (3, 3) and t.shape == (1, 3)


@pytest.mark.parametrize("seed,expected_trigger", [(46, False), (51, True)])
def test_refit_gate_on_right_shank(seed, expected_trigger):
    """Check both sides of the 4 mm rule on the published offset example."""
    from scipy.spatial import cKDTree
    from articulated import refit

    x, y, _ = simulate("R", "offset30", seed)
    axis = solve(x, y, "Axis")
    actual = refit(x, y, axis)
    bones = ("tibia", "fibula")
    residual = max(
        np.median(cKDTree(y[b]).query(apply(x[b], axis[b]))[0]) for b in bones
    )
    assert bool(residual > 4) == expected_trigger
    for bone in BONES:
        changed = not np.allclose(apply(x[bone], axis[bone]), apply(x[bone], actual[bone]))
        assert changed == (expected_trigger and bone in bones)


@pytest.mark.parametrize("bone", ["tibia", "fibula"])
@pytest.mark.parametrize("distance,expected", [(3.9999, False), (4.0, False), (4.0001, True)])
def test_refit_boundary_uses_unrounded_medians(bone, distance, expected):
    from articulated import SHANK, refit_decision

    target = {b: np.zeros((1, 3)) for b in SHANK}
    aligned = target.copy()
    aligned[bone] = np.array([[0, 0, 0], [distance, 0, 0], [9, 0, 0]])
    medians, decision = refit_decision(aligned, target)
    assert medians[bone] == pytest.approx(distance)
    assert decision is expected


def test_inspect_published_gates():
    output = subprocess.check_output(
        [sys.executable, str(ROOT / "inspect_refit.py"), "offset30", "46", "51"],
        text=True,
    )
    rows = list(csv.DictReader(output.splitlines()))
    assert [(r["seed"], r["side"]) for r in rows] == [
        ("46", "R"), ("46", "L"), ("51", "R"), ("51", "L")
    ]
    assert [rows[i]["refit"] for i in (0, 2)] == ["False", "True"]
    assert float(rows[0]["fibula_mm"]) == pytest.approx(3.942, abs=0.0005)
    assert float(rows[2]["fibula_mm"]) == pytest.approx(4.003, abs=0.0005)
