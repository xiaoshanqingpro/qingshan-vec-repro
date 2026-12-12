"""Exercise all four real CLI paths with sparse, generated AnnData inputs."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse


CLI = Path(__file__).resolve().parents[1] / "src" / "run.py"
BOARDS = {
    "T2:heart:test_extrap": ("T2_heart_E12.5.h5ad", 2000, 500),
    "T1:test": ("T1_E12.5.h5ad", 4000, 32285),
    "T2:embryo:test_interp": ("T2_embryo_E7.75.h5ad", 3000, 497),
    "T3:bcatenin": ("T3_bcatenin_E8.75.h5ad", 4000, 500),
}


def genes(n):
    return [f"feature_{j}" for j in range(n)]


def fixtures(root):
    panels = root / "panels"
    panels.mkdir(parents=True)
    index = {}
    for board, (_, _, n_genes) in BOARDS.items():
        panel = "\n".join(genes(n_genes))
        filename = board.replace(":", "__") + ".genes.txt"
        (panels / filename).write_text(panel + "\n", encoding="utf-8")
        index[board] = {"genes_sha256": sha256(panel.encode()).hexdigest()[:16]}
    (panels / "index.json").write_text(json.dumps(index), encoding="utf-8")

    rng = np.random.default_rng(21)
    samples = [
        ("train/T2/E8.25_late", 180, 1),
        ("train/T2/E8.75", 3150, 2),
        ("train/T2/E9.5", 2400, 3),
        ("train/E9.5_RNA", 240, 4),
        ("validation/T1/E10.5_RNA", 4100, 5),
        ("validation/T2/E7.5", 1600, 6),
        ("train/T2/E8.0", 1650, 7),
        ("validation/T2/E8.5", 1100, 8),
    ]
    for name, rows, marker in samples:
        width = 32285 if name.endswith("_RNA") else 500
        # The first gene identifies the donor stage and the second identifies the row.
        values = np.column_stack([np.full(rows, marker), np.arange(rows) / rows,
                                  rng.random((rows, 4))]).astype(np.float32)
        matrix = sparse.hstack([values, sparse.csr_matrix((rows, width - 6), dtype="f4")],
                               format="csr")
        obs = pd.DataFrame({"celltype": np.array(["A", "B", "C"])[np.arange(rows) % 3]},
                           index=[f"private_fixture_{i}" for i in range(rows)])
        stage = ad.AnnData(matrix, obs=obs, var=pd.DataFrame(index=genes(width)))
        if width == 500:
            stage.obsm["spatial_3D"] = rng.normal(size=(rows, 3)).astype("f4")
        path = root / (name + ".h5ad")
        path.parent.mkdir(exist_ok=True, parents=True)
        stage[:, ::-1].copy().write_h5ad(path)


def main():
    with TemporaryDirectory() as folder:
        root = Path(folder)
        fixtures(root)
        for run in ("one", "two"):
            subprocess.run([sys.executable, "-B", str(CLI), "--task", "all",
                            "--inputs", str(root), "--output-dir", str(root / run)],
                           cwd=root, check=True)
        for name, rows, width in BOARDS.values():
            first, second = [ad.read_h5ad(root / run / name) for run in ("one", "two")]
            assert first.shape == (rows, width) and list(first.var_names) == genes(width)
            assert first.obs_names.is_unique and first.obs.shape[1] == 0
            assert all(key.startswith("cell_") for key in first.obs_names)
            assert (first.X != second.X).nnz == 0
            assert np.isfinite(first.X.data).all() and first.X.min() >= 0
            donors = first.X[:, 0].toarray().ravel()
            if name.startswith("T1"):
                assert not first.obsm and np.all(donors == 5)
                assert np.unique(first.X[:, 1].toarray()).size == 4000
                continue
            xyz = first.obsm["spatial_3D"]
            assert xyz.shape == (rows, 3) and np.isfinite(xyz).all()
            np.testing.assert_array_equal(xyz, second.obsm["spatial_3D"])
            if name.startswith("T3"):
                assert np.all(donors[:3000] == 2) and np.all(donors[3000:] == 8)
            elif name.startswith("T2_embryo"):
                assert np.all(donors[:1500] == 6) and np.all(donors[1500:] == 7)
            else:
                assert np.all(donors == 3)
        print("PASS - four forecasts, H5AD readback and deterministic rerun")


if __name__ == "__main__":
    main()
