# qingshan · Virtual Embryo Challenge 2026

**First author** — Haoyang Li

Reproduce the four population forecasts counted for qingshan in the Agent Team track. The methods sample measured mouse cells from released stages. T1 and Heart weight cells along changes in expression. Embryo and T3 combine cells from two stages.

| Task | Counted entry | Forecast | Cells × genes |
| --- | --- | --- | ---: |
| `T2-heart` | 1 Nov 2026 | E12.5 heart, X1 with seed **2** | 2,000 × 500 |
| `T1` | 17 Nov 2026 | E12.5 cardiac RNA | 4,000 × 32,285 |
| `T2-embryo` | 17 Nov 2026 | E7.75 embryo spatial interpolation | 3,000 × 497 |
| `T3` | 17 Nov 2026 | E8.75 β-catenin knockout population | 4,000 × 500 |

The later Heart run on 17 November did not replace the 1 November entry. This repository implements the four counted recipes. See the [method notes](docs/SOURCE_MANIFEST.md) for stages, seeds and differences from the original harnesses.

## Quick start

Use Python 3.11 in a fresh virtual environment. Run these commands from the repository root with that environment active.

```sh
python -m pip install -r requirements.txt
python tests/smoke_test.py
```

The test generates sparse AnnData files in a temporary directory. It runs all four tasks twice, reopens the H5AD outputs and checks their dimensions, gene order, donor stages, coordinates and deterministic sampling. After dependency installation, the test works offline without an account or challenge files.

## Run the experiment harness

```sh
python -m harness demo
```

This offline example freezes the Heart plan, supervises a worker, produces three candidates, selects one and verifies its provenance. Run [the local harness](harness/README.md) on your own inputs to inspect the candidate ranking and file digests. The guide also includes a paired validation example for T1, T2 and T3.

## Supply the official inputs

1. Use the [organisers’ data page](https://virtualembryo.ai/challenge/data) to obtain the released training files through your own authorised access. Heart uses training data alone. T1, Embryo and T3 also require the respective official validation stages released for P3. Availability depends on the organisers. If you lack those files, you can still run the synthetic test.
2. Download the [panel index](https://virtualembryo.ai/challenge/panels/index.json) and the ordered lists for the tasks you want to run. Save them in `data/panels/` with the original filenames. The runner checks each list against the index and reorders the input genes. Missing genes cause an error.
3. Place the H5AD files under `data/` as listed below. Keep the original observation order, release expression values in `X` and gene identifiers in `var_names`. T1, Heart and Embryo use `obs["celltype"]`. All spatial stages require finite `obsm["spatial_3D"]` coordinates with three columns.

| Task | Files relative to `data/` | Ordered gene list |
| --- | --- | --- |
| Heart | `train/T2/E8.25_late.h5ad`, `train/T2/E8.75.h5ad`, `train/T2/E9.5.h5ad` | [T2__heart__test_extrap.genes.txt](https://virtualembryo.ai/challenge/panels/T2__heart__test_extrap.genes.txt) |
| T1 | `train/E9.5_RNA.h5ad`, `validation/T1/E10.5_RNA.h5ad` | [T1__test.genes.txt](https://virtualembryo.ai/challenge/panels/T1__test.genes.txt) |
| Embryo | `validation/T2/E7.5.h5ad`, `train/T2/E8.0.h5ad` | [T2__embryo__test_interp.genes.txt](https://virtualembryo.ai/challenge/panels/T2__embryo__test_interp.genes.txt) |
| T3 | `validation/T2/E8.5.h5ad`, `train/T2/E8.75.h5ad` | [T3__bcatenin.genes.txt](https://virtualembryo.ai/challenge/panels/T3__bcatenin.genes.txt) |

## Run a forecast

Each command reads only the stages for the requested task.

```sh
python src/run.py --task T2-heart
python src/run.py --task T1
python src/run.py --task T2-embryo
python src/run.py --task T3
```

You can also run all four together and choose a different destination.

```sh
python src/run.py --task all --inputs data --output-dir outputs/replay
```

The default destination is `outputs/`. Existing files are protected from overwrite. The output stores expression as a sparse matrix and assigns fresh cell identifiers. Spatial outputs also include `spatial_3D`. Sampled expression rows can contain measured cells, so keep these files within your authorised data environment.

## What can be reproduced

The code regenerates the selected forecasts given matching inputs. The portable harness additionally replays the Heart selection and compares supplied validation metrics. Only raw metric calibration requires the separate evaluator. The original hosted agent sessions and uploads are outside this release. The dependencies pin the versions used in the synthetic check. Different numerical libraries, row order, metadata and HDF5 compression can affect reproducibility or file hashes.

The smoke test checks computation and file structure. Official scores require the organisers’ held-out evaluation. T3 estimates a population shift and makes no gene-specific mechanistic prediction.

See the [release scope](docs/RELEASE_AUDIT.md) for the files included and excluded.
