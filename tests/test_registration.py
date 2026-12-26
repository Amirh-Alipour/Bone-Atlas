import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from geometry import sample
from registration import icp, rigid_fit

X = np.random.default_rng(42).normal(size=(250, 3))
R = Rotation.from_rotvec([0.015, -0.02, 0.035]).as_matrix()
T = np.array([0.04, 0.03, -0.01])
Y = X @ R.T + T


def test_fit():
    r, t = rigid_fit(X, Y)
    np.testing.assert_allclose(r, R, atol=1e-10)
    np.testing.assert_allclose(t, T, atol=1e-10)


def test_reflection_rejected():
    r, _ = rigid_fit(X, -X)
    assert np.linalg.det(r) == pytest.approx(1)


@pytest.mark.parametrize("keep", [0.8, 1])
def test_composition(keep):
    fit = icp(Y[::-1], X, keep)
    r, t, costs = fit.rotation, fit.translation, fit.history
    np.testing.assert_allclose(Y @ r.T + t, X, atol=1e-9)
    assert np.all(np.diff(costs) <= 1e-10)


def test_trim_outliers():
    source = np.vstack([Y, X[:50] + 30])
    fit = icp(source, X, keep=0.8)
    r, t = fit.rotation, fit.translation
    np.testing.assert_allclose(Y @ r.T + t, X, atol=1e-8)


@pytest.mark.parametrize("bad", [X[:2], X[:, :2], X * np.nan])
def test_bad_input(bad):
    with pytest.raises(ValueError):
        icp(X, bad)


def test_sampling():
    surface = np.eye(3), np.array([[0, 1, 2]])
    p = sample(surface, 50, np.random.default_rng(5))
    assert np.all(p >= 0)
    np.testing.assert_allclose(p.sum(axis=1), 1)
