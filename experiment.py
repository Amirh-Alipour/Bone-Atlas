from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from geometry import sample
from registration import anchored, icp, multi, shortlist


@dataclass(frozen=True)
class Case:
    degrees: float = 10
    junk: float = 0
    crop: float = 0
    noise: float = 1
    target_junk: float = 0
    ghost: bool = False


CASES = {
    "clean": Case(noise=0),
    "noise": Case(),
    "out10": Case(junk=0.1),
    "out20": Case(junk=0.2),
    "out30": Case(junk=0.3),
    "partial": Case(crop=0.2),
    "large": Case(degrees=55),
    "stress": Case(degrees=150),
    "mixed": Case(150, 0.3, 0.2, 1, 0.1),
    "ghost": Case(150, 0.3, 0.2, 1, 0, True),
}
METHODS = {
    "ICP": lambda x, y: icp(x, y),
    "Trim80": lambda x, y: icp(x, y, 0.8),
    "MAD": lambda x, y: icp(x, y, None),
    "PCA4": multi,
    "Anchored": anchored,
    "Shortlist": shortlist,
}


def unit(rng):
    v = rng.normal(size=3)
    return v / np.linalg.norm(v)


def clutter(p, fraction, rng):
    n = round(len(p) * fraction / (1 - fraction))
    return np.vstack([p, rng.uniform(-260, 260, (n, 3))])


def generate(surface, seed, case):
    rng = np.random.default_rng(seed)
    y, x, probes = [sample(surface, n, rng) for n in (1800, 1200, 100)]
    q = Rotation.from_rotvec(unit(rng) * np.deg2rad(case.degrees)).as_matrix()
    shift = unit(rng) * 12
    x = x @ q.T + shift + rng.normal(size=x.shape) * case.noise
    if case.crop:
        y = y[y[:, 1] <= np.quantile(y[:, 1], 1 - case.crop)]
    if case.ghost:
        n = round(len(x) * case.junk / (1 - case.junk))
        x = np.vstack(
            [x, x[rng.choice(len(x), n, replace=False)] + np.array([35, 0, 0]) @ q.T]
        )
    else:
        x = clutter(x, case.junk, rng)
    y = clutter(y, case.target_junk, rng)
    rng.shuffle(x)
    rng.shuffle(y)
    return x, y, probes, q, shift


def measure(fit, probes, q, shift):
    err = np.linalg.norm(fit.apply(probes @ q.T + shift) - probes, axis=1)
    return {
        "rmse": float(np.sqrt(np.mean(err**2))),
        "p95": float(np.percentile(err, 95)),
        "rotation": float(
            np.rad2deg(Rotation.from_matrix(fit.rotation @ q).magnitude())
        ),
        "translation": float(np.linalg.norm(fit.translation + q.T @ shift)),
        "iterations": len(fit.history) - 1,
        "stopped": fit.stopped,
        "residual": fit.history[-1],
        "retained": fit.retained,
    }
