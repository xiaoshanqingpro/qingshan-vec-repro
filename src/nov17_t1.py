"""T1, 17 November. Temporal reweighting without expression shifts."""

import numpy as np


def generate(previous, last):
    earlier = previous.obs["celltype"].astype(str).to_numpy()
    current = last.obs["celltype"].astype(str).to_numpy()
    weights = np.ones(last.n_obs, float)
    for label in np.unique(current):
        if np.sum(earlier == label) < 40:
            continue
        rows = np.flatnonzero(current == label)
        x = last.X[rows]
        direction = (np.asarray(x.mean(0)).ravel()
                     - np.asarray(previous.X[earlier == label].mean(0)).ravel())
        if np.linalg.norm(direction) > 1e-9:
            projection = np.asarray(x @ direction).ravel()
            z = (projection - projection.mean()) / (projection.std() + 1e-9)
            local = np.exp(3 * np.clip(z, -2, 2))
            weights[rows] = local / local.mean()
    weights /= weights.sum()
    indices = np.random.default_rng(17).choice(last.n_obs, 4000, replace=False, p=weights)
    return last.X[indices], None
