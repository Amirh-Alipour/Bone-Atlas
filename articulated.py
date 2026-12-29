from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from geometry import sample
from registration import axes, rigid_fit, robust_limit

BONES = ("femur", "tibia", "fibula", "patella")
COUNTS = (16, 12, 6, 6)
SIZES = (1400, 1050, 650, 450)
CASES = {
    "neutral": 0,
    "bend12": 12,
    "bend30": 30,
    "bend55": 55,
    "crop30": 30,
    "noise30": 30,
    "offset30": 30,
}
METHODS = ("Whole", "Separate", "Linked", "Axis", "Refit")
ROOT = Path(__file__).resolve().parent


@lru_cache(maxsize=8)
def surface(side, bone):
    with np.load(ROOT / "atlas" / f"{side}_{bone}.npz") as f:
        return f["v"].astype(float), f["t"]


@lru_cache(maxsize=8)
def markers(side, bone):
    v, t = surface(side, bone)
    xyz = sample((v, t), 4000, np.random.default_rng(42))
    chosen = [np.argmax(xyz[:, 2])]
    d = np.full(len(xyz), np.inf)
    for _ in range(COUNTS[BONES.index(bone)] - 1):
        d = np.minimum(d, np.sum((xyz - xyz[chosen[-1]]) ** 2, axis=1))
        chosen.append(np.argmax(d))
    p = xyz[chosen]
    return p[np.argsort(-p[:, 2])]


def apply(p, pose):
    r, t = pose
    return p @ r.T + t


def compose(a, b):
    r, t = a
    q, s = b
    return r @ q, r @ s + t


def initial_pose(degrees, center):
    r = Rotation.from_euler("x", degrees, degrees=True).as_matrix()
    return r, center - r @ center


def simulate(side, case, seed):
    rng = np.random.default_rng(seed * 2 + int(side == "L"))
    pivot = np.array([(-80 if side == "R" else 80), -74, 410])
    base = Rotation.from_rotvec(rng.uniform(-0.06, 0.06, 3)).as_matrix()
    body = base, pivot - base @ pivot + rng.uniform(-6, 6, 3)
    x, y, truth = {}, {}, {}
    for b, n, factor in zip(BONES, SIZES, [0, 1, 1, 0.5]):
        surf = surface(side, b)
        truth[b] = compose(
            body,
            initial_pose(
                CASES[case] * factor
                + (4 if case == "offset30" and b == "fibula" else 0),
                pivot,
            ),
        )
        a, c = [sample(surf, n, rng) for _ in range(2)]
        if case == "crop30" and b in ("tibia", "fibula"):
            c = c[c[:, 2] > np.quantile(c[:, 2], 0.2)]
        x[b] = apply(a, truth[b]) + rng.normal(
            0, 2.5 if case == "noise30" else 0.6, size=a.shape
        )
        y[b] = c
    return x, y, truth


def start(x, y, group):
    b = group[0]
    a = x[b]
    c = y[b]
    if b == "patella":
        return np.eye(3), c.mean(0) - a.mean(0)
    u = axes(a)[:, 0]
    v = axes(c)[:, 0]
    if u @ v < 0:
        u = -u
    r = Rotation.align_vectors(v, u)[0].as_matrix()
    t = c.mean(0) - r @ a.mean(0)
    if v[2] < 0:
        v = -v
    if np.ptp(c @ v) < 0.92 * np.ptp(a @ u):
        t += v * (np.quantile(c @ v, 0.99) - np.quantile((a @ r.T + t) @ v, 0.99))
    return r, t


def solve(x, y, method):
    if method == "Refit":
        return refit(x, y, solve(x, y, "Axis"))
    if method not in METHODS:
        raise ValueError(method)
    groups = (
        [BONES]
        if method == "Whole"
        else [(b,) for b in BONES]
        if method == "Separate"
        else [("femur",), ("tibia", "fibula"), ("patella",)]
    )
    out = {}
    trees = {b: cKDTree(y[b]) for b in BONES}
    for group in groups:
        pose = start(x, y, group) if method == "Axis" else (np.eye(3), np.zeros(3))
        for _ in range(60):
            src, dst = [], []
            for b in group:
                z = apply(x[b], pose)
                d, j = trees[b].query(z)
                ok = d <= robust_limit(d)
                src.append(z[ok])
                dst.append(y[b][j[ok]])
            p, q = np.vstack(src), np.vstack(dst)
            step = rigid_fit(p, q)
            pose = compose(step, pose)
            if np.linalg.norm(apply(p, step) - p) / np.sqrt(len(p)) < 0.002:
                break
        out.update(dict.fromkeys(group, pose))
    return out


def evaluate(task):
    side, case, seed = task
    x, y, truth = simulate(side, case, seed)
    rows = []
    axis = None
    for method in METHODS:
        transforms = (
            refit(x, y, axis) if method == "Refit" and axis else solve(x, y, method)
        )
        if method == "Axis":
            axis = transforms
        for bone in BONES:
            r, t = compose(transforms[bone], truth[bone])
            p = markers(side, bone)
            errors = np.linalg.norm(apply(p, (r, t)) - p, axis=1)
            rows.append(
                dict(
                    side=side,
                    case=case,
                    seed=seed,
                    method=method,
                    bone=bone,
                    rmse=np.sqrt(np.mean(errors**2)),
                    **{
                        f"m{i}": v
                        for i, v in enumerate(np.column_stack([r, t]).ravel())
                    },
                )
            )
    return rows


SHANK = ("tibia", "fibula")
REFIT_CUTOFF_MM = 4.0


def refit_decision(aligned, target):
    """Report each median in mm and decide using the unrounded values."""
    distances = {
        bone: float(np.median(cKDTree(target[bone]).query(aligned[bone])[0]))
        for bone in SHANK
    }
    return distances, max(distances.values()) > REFIT_CUTOFF_MM


def refit(x, y, fits):
    out = fits.copy()
    from registration import icp

    aligned = {b: apply(x[b], fits[b]) for b in SHANK}
    _, should_refit = refit_decision(aligned, y)
    if should_refit:
        for b in SHANK:
            step = icp(aligned[b], y[b], keep=None, limit=60)
            out[b] = compose((step.rotation, step.translation), fits[b])
    return out
