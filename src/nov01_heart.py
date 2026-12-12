"""T2 Heart, 1 November. X1 with the seed chosen by the frozen selector."""

import numpy as np


def sample_soft(last, prev, n=2000, beta=2.0, seed=2):
    rng = np.random.default_rng(seed)
    x_last, x_prev = last.X.toarray(), prev.X.toarray()
    current = last.obs["celltype"].astype(str).values
    earlier = prev.obs["celltype"].astype(str).values
    picks = []
    for label in np.unique(current):
        pool = np.flatnonzero(current == label)
        count = int(round(n * (current == label).mean()))
        if count == 0:
            continue
        x = x_last[pool]
        weights = np.ones(len(pool))
        if (earlier == label).any():
            mean = x.mean(0)
            direction = mean - x_prev[earlier == label].mean(0)
            norm = np.linalg.norm(direction)
            if norm >= 1e-9:
                projection = (x - mean) @ direction / norm
                z = (projection - projection.mean()) / (projection.std() + 1e-9)
                weights = np.exp(beta * z.astype(np.float64))
                if not np.isfinite(weights).all() or weights.sum() <= 0:
                    weights = np.ones(len(pool))
        picks.append(rng.choice(pool, count, replace=True, p=weights / weights.sum()))

    indices = np.concatenate(picks)
    if len(indices) < n:
        extra = rng.choice(last.n_obs, n - len(indices), replace=True)
        indices = np.concatenate([indices, extra])
    return indices[:n]


def log_volume(stage):
    points = stage.obsm["spatial_3D"].astype(float)
    radius = float(np.sqrt(((points - points.mean(0)) ** 2).sum(1).mean()))
    if radius == 0:
        raise ValueError("Heart input has zero spatial extent")
    return np.log(radius ** 3)


def generate(first, prev, last, *, seed=2, beta=2.0, damp=0.7):
    indices = sample_soft(last, prev, seed=seed, beta=beta)
    design = np.vstack([np.ones(3), [8.25, 8.75, 9.5]]).T
    volumes = [log_volume(stage) for stage in (first, prev, last)]
    slope = np.linalg.lstsq(design, volumes, rcond=None)[0][1]
    target = volumes[-1] + damp * slope * (12.5 - 9.5)
    scale = float(np.exp((target - volumes[-1]) / 3.0))
    xyz = last.obsm["spatial_3D"][indices]
    center = xyz.mean(0)
    return last.X[indices], (xyz - center) * scale + center
