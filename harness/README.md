# Running the qingshan harness

The harness exposes the competition team's decision rules as a portable local workflow. Run the examples from the repository root after installing the [project dependencies](../README.md#quick-start).

## Try the Heart selector offline

```sh
python -m harness demo
python tests/harness_test.py
```

The demo builds temporary, synthetic H5AD files. It runs the three candidates, checks the selected output, and removes the temporary workspace. The regression checks cover ranking ties, mismatched samples, incomplete repeats, changed receipts and files, overwrite protection and a worker timeout.

## Replay the 1 November Heart search

Prepare only the Heart files in the [input table](../README.md#supply-the-official-inputs). Choose a fresh run directory.

```sh
python -m harness heart --inputs data --run outputs/heart-01 --seconds 5400
python -m harness verify --inputs data --run outputs/heart-01
```

| Phase | Local operation | Evidence in the run directory |
| --- | --- | --- |
| Freeze | Record SHA-256 digests of source, stages, panel and index alongside the fixed recipe and budget | `lock.json` |
| Generate | Run a single supervised Python worker with a wall clock limit | `seed0.h5ad` to `seed2.h5ad` and matching receipts |
| Rank | Read back every candidate, check panel order and values, and compute duplicate fractions | `selection.json` |
| Finalise | Check the selected copy and recheck inputs and code | `selected.h5ad` and `complete.json` |
| Verify | Recompute the hashes and ranking from disk using the same source and inputs | Terminal confirmation |

Seed 0 is X0, a uniform draw of 2,000 E9.5 cells without replacement. Seeds 1 and 2 use X1, the [weighted Heart forecast](../docs/SOURCE_MANIFEST.md#t2-heart). Rank by the fixed X1 preference, then lower coordinate duplicate fraction, lower expression duplicate fraction and smaller seed. Each fraction is one minus the number of distinct rows divided by the row count. This rule uses no target observations. On the original inputs X1 seed 2 was selected. Different inputs can change the winner. The direct forecast command always uses the historical seed.

The budget covers the worker, including its input checks. Initial hashing and later verification are outside it. A timeout or worker error leaves a failed run. Never treat a partial file as a completed selection. Reuse the same files and line endings when verifying. Hashes detect accidental changes and provide no cryptographic proof of authorship.

## Compare 17 November validation finalists

The [validation tool](validation.py) takes one local JSON array. Each row pairs one candidate with the baseline evaluated on the same sampled observations. Use distinct sample labels for distinct draws. The tool checks labels and baseline values and cannot verify the sampling itself. This example creates an entirely synthetic T1 comparison.

```python
import json
from pathlib import Path
from harness.validation import WEIGHTS

rows = []
for candidate, values in {"A": [60, 55, 57], "B": [54, 53, 55]}.items():
    for seed, value in zip((17, 101, 202), values):
        rows.append(dict(candidate=candidate, scenario="example", seed=seed,
                         sample=f"draw-{seed}", baseline=dict.fromkeys(WEIGHTS["T1"], 50),
                         skills=dict.fromkeys(WEIGHTS["T1"], value)))
with Path("toy.json").open("x", encoding="utf-8") as stream:
    json.dump(rows, stream)
```

```sh
python -m harness.validation T1 toy.json
```

The example selects A. The tool combines the complete 0–100 skill panel using task-specific weights. For each task, submit all finalists for the same set of scenarios. Discovery ranks the mean across scenarios at seed 17. A tied mean uses alphabetical order for reproducibility. The discovery leader must beat its paired baseline at both 101 and 202 in every supplied scenario. A failed repeat yields `null`. For T3 use the two matched validation embryos for discovery and report other transfer checks separately.

For raw metrics, obtain the [pinned evaluator](https://github.com/aristoteleo/veckit/tree/cc3859ab2a2305efc4544815d3f44f660efa77d4) separately. Put its checkout root on the Python import path so `common.core_metrics.skill` is importable. Supply the corresponding official panel index, replacing the input keys `baseline` and `skills` with `baseline_raw` and `raw`. The metric names are the keys of `WEIGHTS`.

```sh
python -m harness.validation T2 paired.json --raw-board T2:embryo:val_interp --index data/panels/index.json
```

The caller supplies the per-metric observations. Calibration uses the board's floor, ceiling, metric direction and absolute-value conventions. Keep the inputs and outputs local. These comparisons cannot recreate the hidden evaluation.

## What was adapted

The November 1 freeze, adapter, worker, supervisor and selector supplied the run structure. The portable version uses one direct child process, aborts on a malformed candidate and writes fresh local receipts. The original Windows/WSL heartbeat bridge, hosted agent, prompt history, account services and submission automation are outside this implementation.

The November 17 scoring and finalisation scripts supplied the weights, paired baseline comparisons and repeat rule. This release implements those calculations for user-supplied finalist panels. It omits candidate discovery by a hosted model and the original experiment records.
