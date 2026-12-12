"""Portable version of the November 1 run adapter and selector."""

from pathlib import Path
import sys

import anndata as ad
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import run
import nov01_heart


PLAN = {
    "task": "T2-heart",
    "variants": {"0": "X0", "1": "X1", "2": "X1"},
    "proxy_prior_rank": {"X1": 0, "X0": 1},
    "beta": 2.0,
    "damp": 0.7,
    "n_cells": 2000,
}


def generate(stages, seed):
    first, prev, last = stages
    if PLAN["variants"][str(seed)] == "X0":
        if last.n_obs < PLAN["n_cells"]:
            raise ValueError("X0 requires at least 2000 E9.5 cells")
        index = np.random.default_rng(seed).choice(last.n_obs, PLAN["n_cells"], replace=False)
        return last.X[index], last.obsm["spatial_3D"][index]
    return nov01_heart.generate(first, prev, last, seed=seed, beta=PLAN["beta"],
                                damp=PLAN["damp"])


def diagnostics(path, genes, seed):
    a = ad.read_h5ad(path)
    x = a.X.toarray()
    c = np.asarray(a.obsm["spatial_3D"])
    if (a.shape != run.TASKS["T2-heart"].shape or list(a.var_names) != genes
            or not a.obs_names.is_unique or a.obs.shape[1] or c.shape != (2000, 3)
            or not np.isfinite(c).all() or not np.isfinite(x).all() or (x < 0).any()):
        raise ValueError("Invalid Heart forecast")
    variant = PLAN["variants"][str(seed)]
    return {
        "seed": seed,
        "variant": variant,
        "proxy_prior_rank": PLAN["proxy_prior_rank"][variant],
        "coordinate_duplicate_fraction": 1 - len(np.unique(c, axis=0)) / len(c),
        "expression_duplicate_fraction": 1 - len(np.unique(x, axis=0)) / len(x),
    }


def ranked(records):
    return sorted(records, key=lambda r: (
        r["proxy_prior_rank"], r["coordinate_duplicate_fraction"],
        r["expression_duplicate_fraction"], r["seed"],
    ))
