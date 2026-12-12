"""T2 Embryo, 17 November. Aligned stage mixture at E7.75."""

import numpy as np
from scipy import sparse


def radius(points):
    value = np.sqrt(np.mean(np.sum((points - points.mean(0)) ** 2, axis=1)))
    if value == 0:
        raise ValueError("Embryo input has zero spatial extent")
    return value


def generate(low, high):
    left, right = low.obsm["spatial_3D"], high.obsm["spatial_3D"]
    r_left, r_right = radius(left), radius(right)
    a = (left - left.mean(0)) / r_left
    b = (right - right.mean(0)) / r_right
    early = low.obs["celltype"].astype(str).to_numpy()
    late = high.obs["celltype"].astype(str).to_numpy()
    shared = [
        label for label in np.intersect1d(early, late)
        if label != "Unknown" and (early == label).sum() > 50 and (late == label).sum() > 50
    ]
    if len(shared) >= 3:
        ac = np.array([a[early == label].mean(0) for label in shared])
        bc = np.array([b[late == label].mean(0) for label in shared])
        u, _, vt = np.linalg.svd(ac.T @ bc)
        sign = np.eye(3)
        sign[-1, -1] = np.linalg.det(u @ vt)
        a = a @ (u @ sign @ vt)

    # The selected mixture never reads the transport branch's nearest neighbors.
    scale = np.exp(0.5 * np.log(r_left) + 0.5 * np.log(r_right))
    i = np.random.default_rng(17).choice(low.n_obs, 1500, replace=False)
    j = np.random.default_rng(18).choice(high.n_obs, 1500, replace=False)
    coords = np.vstack([a.astype(np.float32)[i], b.astype(np.float32)[j]]) * scale
    return sparse.vstack([low.X[i], high.X[j]], format="csr"), coords
