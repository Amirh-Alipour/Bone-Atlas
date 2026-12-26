import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from experiment import CASES, METHODS, generate, measure
from registration import Fit, anchor_poses, icp, shortlist


def shape():
    g = np.random.default_rng(515)
    x = g.normal(size=(500, 3)) * [12, 105, 6]
    x[x[:, 1] > 100, 0] += 23
    return x


@pytest.mark.parametrize("method", METHODS)
def test_identity(method):
    x = shape()
    fit = METHODS[method](x, x)
    np.testing.assert_allclose(fit.apply(x), x, atol=1e-8)


def test_large_rotation():
    x = shape()
    y = x @ Rotation.from_euler("zyx", [161, 22, 10], degrees=True).as_matrix().T + [
        40,
        -10,
        50,
    ]
    fit = shortlist(y, x)
    np.testing.assert_allclose(fit.apply(y), x, atol=1e-7)


def test_inverted_fit_direction():
    x = shape()
    y = x[x[:, 1] < 130]
    fit = shortlist(x, y)
    np.testing.assert_allclose(fit.apply(x), x, atol=1e-6)


def test_proper_poses():
    x = shape()
    for r, _ in anchor_poses(x, x[:400]):
        assert np.linalg.det(r) == pytest.approx(1)
        np.testing.assert_allclose(r.T @ r, np.eye(3), atol=1e-10)


def test_generation_and_metric():
    surf = (np.eye(3), np.array([[0, 1, 2]]))
    x, y, p, q, t = generate(surf, 42, CASES["mixed"])
    assert (len(x), len(y), len(p)) == (1714, 1600, 100)
    for a, b in zip((x, y, p, q, t), generate(surf, 42, CASES["mixed"])):
        np.testing.assert_array_equal(a, b)
    fit = Fit(q.T, -q.T @ t, [1.0], 10, True)
    result = measure(fit, p, q, t)
    for k in ["rmse", "rotation", "translation", "p95"]:
        assert result[k] < 1e-10


@pytest.mark.parametrize("k", [0, -1, 1.1])
def test_bad_trim(k):
    with pytest.raises(ValueError):
        icp(shape(), shape(), k)


def test_invalid_geometry():
    with pytest.raises(ValueError):
        icp(np.zeros((35, 3)), shape())


def test_cli(tmp_path):
    x = shape()
    for name, data in [("x", x), ("y", x + 0.1), ("p", x[:1])]:
        np.savetxt(tmp_path / name, data, delimiter=",")
    cmd = [
        sys.executable,
        str(Path(__file__).resolve().parents[1] / "align.py"),
        "x",
        "y",
        "--probes",
        "p",
        "--out",
        "run",
    ]
    subprocess.run(cmd, cwd=tmp_path, check=True)
    got = np.loadtxt(tmp_path / "run" / "transferred.csv", delimiter=",")
    np.testing.assert_allclose(got, x[0] + 0.1, atol=1e-7)
    assert subprocess.run(cmd, cwd=tmp_path, check=False).returncode != 0
