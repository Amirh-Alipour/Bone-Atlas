from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree


@dataclass
class Fit:
    rotation: np.ndarray
    translation: np.ndarray
    history: list
    retained: int
    stopped: bool

    def apply(self, points):
        return points @ self.rotation.T + self.translation


def cloud(points):
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[1] != 3 or len(p) < 3 or not np.isfinite(p).all():
        raise ValueError("Expected finite N x 3 points")
    if np.linalg.matrix_rank(p - p.mean(0)) < 2:
        raise ValueError("Input must span at least a plane")
    return p


def rigid_fit(x, y):
    a, b = x.mean(0), y.mean(0)
    u, _, vt = np.linalg.svd((x - a).T @ (y - b))
    if np.linalg.det(vt.T @ u.T) < 0:
        vt[-1] *= -1
    r = vt.T @ u.T
    return r, b - r @ a


def robust_limit(distances):
    med = np.median(distances)
    mad = np.median(abs(distances - med))
    return med + max(3 * 1.4826 * mad, 1e-10)


def refine(x, tree, r, t, keep, limit=100, tol=1e-5):
    history = []
    for step in range(limit + 1):
        moved = x @ r.T + t
        d, match = tree.query(moved)
        if keep is None:
            ids = np.flatnonzero(d <= robust_limit(d))
        else:
            k = max(3, int(len(d) * keep))
            ids = np.argpartition(d, k - 1)[:k]
        history.append(float(np.sqrt(np.mean(d[ids] ** 2))))
        stopped = step > 0 and abs(history[-1] - history[-2]) < tol
        if stopped or step == limit:
            return Fit(r, t, history, len(ids), stopped)
        dr, dt = rigid_fit(moved[ids], tree.data[match[ids]])
        r, t = dr @ r, dr @ t + dt


def icp(source, target, keep=1.0, limit=100, tol=1e-5):
    if (keep is not None and not 0 < keep <= 1) or limit < 1 or tol < 0:
        raise ValueError("Invalid trim fraction, iteration limit or tolerance")
    return refine(
        cloud(source), cKDTree(cloud(target)), np.eye(3), np.zeros(3), keep, limit, tol
    )


def denoise(p):
    d = cKDTree(p).query(p, k=min(7, len(p)))[0][:, -1]
    return cloud(p[d <= robust_limit(d)])


def axes(p):
    _, v = np.linalg.eigh(np.cov(p.T))
    frame = v[:, ::-1].copy()
    frame[:, -1] *= np.linalg.det(frame)
    return frame


def coarse(x, y):
    a, b = axes(x), axes(y)
    for sx, sy in [(1, 1), (1, -1), (-1, 1), (-1, -1)]:
        r = (b * [sx, sy, sx * sy]) @ a.T
        yield r, y.mean(0) - r @ x.mean(0)


def multi(source, target):
    x, y = map(denoise, [cloud(source), cloud(target)])
    tree = cKDTree(y)

    def score(pose):
        r, t = pose
        return np.median(tree.query(x @ r.T + t)[0])

    r, t = min(coarse(x, y), key=score)
    return refine(x, tree, r, t, None)


def anchor_poses(x, y, rolls=12):
    a, b = axes(x), axes(y)
    cx, cy = x.mean(0), y.mean(0)
    end_y = np.quantile((y - cy) @ b[:, 0], [0.01, 0.99])
    end_x = np.quantile((x - cx) @ a[:, 0], [0.01, 0.99])
    yield np.eye(3), np.zeros(3)
    for sign in (-1, 1):
        gap = end_y - np.sort(sign * end_x)
        offsets = [0.0, *gap] if abs(np.diff(gap)[0]) > 0.04 * np.ptp(end_y) else [0.0]
        for angle in np.linspace(0, 2 * np.pi, rolls, endpoint=False):
            c, s = np.cos(angle), np.sin(angle)
            r = b @ np.array([[sign, 0, 0], [0, c, -s * sign], [0, s, c * sign]]) @ a.T
            for offset in offsets:
                yield r, cy - r @ cx + offset * b[:, 0]


def span(p):
    return np.ptp(np.quantile(p @ axes(p)[:, 0], [0.01, 0.99]))


def capped_cost(d):
    return float(np.mean(np.minimum(d, 3 * np.median(d)) ** 2))


def select_pose(x, y, tree, subset, rerank):
    groups = {}
    line = axes(y)[:, 0]
    cx, cy = x.mean(0), y.mean(0)
    poses = []
    for r, t in anchor_poses(x, y):
        d = tree.query(subset @ r.T + t)[0]
        key = round(((r @ cx + t - cy) @ line) / 15)
        entry = (capped_cost(d), r, t)
        groups.setdefault(key, []).append(entry)
        poses.append(entry)
    if not rerank:
        return min(poses, key=lambda e: e[0])[1:]
    candidates = []
    for group in groups.values():
        for _, r, t in sorted(group, key=lambda e: e[0])[:2]:
            warm = refine(subset, tree, r, t, None, limit=12)
            d = tree.query(warm.apply(x))[0]
            candidates.append((capped_cost(d), warm))
    best = min(candidates, key=lambda e: e[0])[1]
    return best.rotation, best.translation


def anchored(source, target, rerank=False):
    x, y = map(denoise, [cloud(source), cloud(target)])
    backwards = span(y) < 0.93 * span(x)
    if backwards:
        x, y = y, x
    tree = cKDTree(y)
    subset = x[
        np.random.default_rng(42).choice(len(x), min(420, len(x)), replace=False)
    ]
    r, t = select_pose(x, y, tree, subset, rerank)
    fit = refine(x, tree, r, t, None)
    if backwards:
        fit.rotation = fit.rotation.T
        fit.translation = -fit.rotation @ fit.translation
    return fit


def shortlist(source, target):
    return anchored(source, target, rerank=True)
