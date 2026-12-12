"""T3, 17 November. Developmental delay mixture of two wild-type stages."""

import numpy as np
from scipy import sparse


def generate(early, late):
    i = np.random.default_rng(17).choice(late.n_obs, 3000, replace=False)
    j = np.random.default_rng(18).choice(early.n_obs, 1000, replace=False)
    expression = sparse.vstack([late.X[i], early.X[j]], format="csr")
    coords = np.vstack([late.obsm["spatial_3D"][i], early.obsm["spatial_3D"][j]])
    return expression, coords
