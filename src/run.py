"""Reproduce the four counted qingshan forecasts from locally supplied inputs."""

import argparse
from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
from typing import Callable

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

import nov01_heart
import nov17_embryo
import nov17_t1
import nov17_t3


@dataclass(frozen=True)
class Task:
    board: str
    stages: tuple[str, ...]
    shape: tuple[int, int]
    filename: str
    generate: Callable


TASKS = {
    "T2-heart": Task(
        "T2:heart:test_extrap",
        ("train/T2/E8.25_late", "train/T2/E8.75", "train/T2/E9.5"),
        (2000, 500), "T2_heart_E12.5.h5ad", nov01_heart.generate,
    ),
    "T1": Task(
        "T1:test", ("train/E9.5_RNA", "validation/T1/E10.5_RNA"),
        (4000, 32285), "T1_E12.5.h5ad", nov17_t1.generate,
    ),
    "T2-embryo": Task(
        "T2:embryo:test_interp", ("validation/T2/E7.5", "train/T2/E8.0"),
        (3000, 497), "T2_embryo_E7.75.h5ad", nov17_embryo.generate,
    ),
    "T3": Task(
        "T3:bcatenin", ("validation/T2/E8.5", "train/T2/E8.75"),
        (4000, 500), "T3_bcatenin_E8.75.h5ad", nov17_t3.generate,
    ),
}


def read_panel(folder, task):
    spec = json.loads((folder / "index.json").read_text(encoding="utf-8"))[task.board]
    name = task.board.replace(":", "__") + ".genes.txt"
    genes = (folder / name).read_text(encoding="utf-8").splitlines()
    digest = sha256("\n".join(genes).encode()).hexdigest()[:16]
    if (len(genes) != task.shape[1] or len(set(genes)) != len(genes)
            or not all(genes) or digest != spec["genes_sha256"]):
        raise ValueError(f"Wrong panel size, order or checksum for {task.board}")
    return genes


def read_stage(path, genes, *, spatial, labels):
    stage = ad.read_h5ad(path, backed="r")
    try:
        if not stage.var_names.is_unique:
            raise ValueError(f"Duplicate gene names in {path.name}")
        order = stage.var_names.get_indexer(genes)
        if (order < 0).any():
            raise ValueError(f"Missing required genes in {path.name}")
        x = stage.X
        values = x.to_memory() if hasattr(x, "to_memory") else x[:]
        matrix = sparse.csr_matrix(values, dtype=np.float32)[:, order]
        if not np.isfinite(matrix.data).all() or (matrix.data < 0).any():
            raise ValueError(f"Invalid expression in {path.name}")
        obs = pd.DataFrame(index=pd.RangeIndex(stage.n_obs).astype(str))
        if labels:
            if "celltype" not in stage.obs or stage.obs["celltype"].isna().any():
                raise ValueError(f"Missing celltype in {path.name}")
            obs["celltype"] = stage.obs["celltype"].astype(str).to_numpy()
        result = ad.AnnData(matrix, obs=obs, var=pd.DataFrame(index=genes))
        if spatial:
            xyz = np.asarray(stage.obsm["spatial_3D"], dtype=np.float32)
            if xyz.shape != (stage.n_obs, 3) or not np.isfinite(xyz).all():
                raise ValueError(f"Invalid spatial_3D in {path.name}")
            result.obsm["spatial_3D"] = xyz
        return result
    finally:
        stage.file.close()


def load_inputs(name, inputs):
    task = TASKS[name]
    genes = read_panel(inputs / "panels", task)
    stages = [
        read_stage(inputs / (stage + ".h5ad"), genes, spatial=name != "T1",
                   labels=name != "T3")
        for stage in task.stages
    ]
    return genes, stages


def write_forecast(name, genes, matrix, coords, target):
    task = TASKS[name]
    if target.exists():
        raise FileExistsError(f"Choose a new output directory to preserve {target}")
    if (matrix.shape != task.shape or not np.isfinite(matrix.data).all()
            or (matrix.data < 0).any()):
        raise ValueError(f"Invalid expression output for {name}")
    rows = [f"cell_{i:05d}" for i in range(matrix.shape[0])]
    result = ad.AnnData(matrix, obs=pd.DataFrame(index=rows), var=pd.DataFrame(index=genes))
    if name != "T1":
        if coords.shape != (len(rows), 3) or not np.isfinite(coords).all():
            raise ValueError(f"Invalid spatial output for {name}")
        result.obsm["spatial_3D"] = np.asarray(coords, dtype=np.float32)
    target.parent.mkdir(exist_ok=True, parents=True)
    result.write_h5ad(target, compression="gzip")
    print(f"{name}  {result.n_obs} x {result.n_vars}  {target.name}")


def run(name, inputs, output_dir):
    task = TASKS[name]
    genes, stages = load_inputs(name, inputs)
    write_forecast(name, genes, *task.generate(*stages), output_dir / task.filename)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", choices=[*TASKS, "all"], required=True)
    parser.add_argument("--inputs", type=Path, default=Path("data"))
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    for name in TASKS if args.task == "all" else [args.task]:
        run(name, args.inputs, args.output_dir)


if __name__ == "__main__":
    main()
