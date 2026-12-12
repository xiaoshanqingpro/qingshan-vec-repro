"""Aggregate local skill scores and compare validation repeats.

Each row pairs an alternative and baseline on one shared sample. Supply
normalised skills (0 to 100) from an external evaluator, never raw metrics.
"""

import argparse
import json
import math
from pathlib import Path
from statistics import mean

WEIGHTS = {
    "T1": {"de_score": .25, "de_direction": .25, "mmd_u": .30, "variogram": .20},
    "T2": {"de_score": .125, "de_direction": .125, "mmd_u": .15, "variogram": .10,
           "d2_shape": 1/12, "occupancy_dice": 1/12, "scale_log_ratio": 1/12,
           "neighborhood_mmd": .25},
    "T3": {"de_score": .30, "de_direction": .25, "severity_slope": .25,
           "mmd_u": .12, "variogram": .08},
}
SEEDS = (17, 101, 202)
LOWER = {"mmd_u", "variogram", "d2_shape", "scale_log_ratio", "neighborhood_mmd",
         "severity_slope"}
ABSOLUTE = {"scale_log_ratio", "severity_slope"}


def normalise(task, raw, anchors):
    """Use the separately supplied evaluator's calibration function."""
    from common.core_metrics import skill

    if set(raw) != set(WEIGHTS[task]):
        raise ValueError("Raw metric keys must match the task")
    scores = {}
    for key, value in raw.items():
        floor, ceiling = anchors[key]["floor"], anchors[key]["ceiling"]
        if not all(math.isfinite(v) for v in (value, floor, ceiling)):
            raise ValueError("Non-finite metric or anchor")
        if key in ABSOLUTE:
            value, floor, ceiling = abs(value), abs(floor), abs(ceiling)
        scores[key] = float(100 * skill(value, floor, ceiling, key in LOWER))
    return scores


def total(task, skills):
    weights = WEIGHTS[task]
    if set(skills) != set(weights):
        raise ValueError("Expected the complete metric panel")
    if any(type(v) not in (int, float) or not 0 <= v <= 100 for v in skills.values()):
        raise ValueError("Skills must be finite numbers in [0, 100]")
    return math.fsum(skills[k] * w for k, w in weights.items())


def select(task, rows):
    """Choose the discovery leader, requiring positive repeats for each scenario."""
    groups, baselines = {}, {}
    for row in rows:
        name, seed = row["candidate"], row["seed"]
        key = (row["scenario"], seed)
        if not name or type(seed) is not int or seed not in SEEDS or not row["sample"]:
            raise ValueError("Invalid candidate, seed or sample label")
        baseline = total(task, row["baseline"])
        ref = (row["sample"], row["baseline"])
        if baselines.setdefault(key, ref) != ref:
            raise ValueError("Candidates must share the same baseline and sample")
        group = groups.setdefault(name, {})
        if key in group:
            raise ValueError("Repeated candidate for a scenario and seed")
        group[key] = (total(task, row["skills"]), baseline)
    scenarios = {s for s, _ in baselines}
    required = {(s, seed) for s in scenarios for seed in SEEDS}
    if not groups or any(set(g) != required for g in groups.values()):
        raise ValueError("Supply every finalist for every scenario and all three seeds")
    discovery = {n: mean(g[s, 17][0] for s in scenarios) for n, g in groups.items()}
    leader = min(groups, key=lambda n: (-discovery[n], n))
    gains = [{"scenario": s, "seed": seed, "gain": score - base}
             for (s, seed), (score, base) in sorted(groups[leader].items())]
    passed = all(r["gain"] > 0 for r in gains if r["seed"] != 17)
    return {"leader": leader, "discovery": discovery, "paired_gains": gains,
            "selected": leader if passed else None}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=WEIGHTS)
    parser.add_argument("rows", type=Path)
    parser.add_argument("--raw-board", help="Validation board for raw metric inputs")
    parser.add_argument("--index", type=Path, default=Path("data/panels/index.json"))
    args = parser.parse_args()
    rows = json.loads(args.rows.read_text(encoding="utf-8"))
    if args.raw_board:
        if args.raw_board.split(":")[0] != args.task:
            parser.error("Board and task must match")
        anchors = json.loads(args.index.read_text(encoding="utf-8"))[args.raw_board]["anchors"]
        for row in rows:
            if "baseline" in row or "skills" in row:
                parser.error("Do not mix raw metrics and normalised skills")
            row["baseline"] = normalise(args.task, row["baseline_raw"], anchors)
            row["skills"] = normalise(args.task, row["raw"], anchors)
    print(json.dumps(select(args.task, rows), indent=2, allow_nan=False))
