"""Freeze a Heart run, supervise a local worker and verify the chosen file."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
PANEL = "panels/T2__heart__test_extrap.genes.txt"


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def write(path, obj):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(obj, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def snapshot(inputs, mode, seconds):
    from .heart import PLAN, run
    paths = ["panels/index.json", PANEL]
    paths.extend(s + ".h5ad" for s in run.TASKS["T2-heart"].stages)
    code = [p for folder in ("src", "harness") for p in (ROOT / folder).glob("*.py")]
    return {
        "mode": mode, "wall_seconds": seconds, "plan": PLAN,
        "inputs": {name: digest(inputs / name) for name in paths},
        "code": {p.relative_to(ROOT).as_posix(): digest(p) for p in code},
    }


def check_lock(folder, inputs, expected):
    lock = folder / "lock.json"
    if digest(lock) != expected:
        raise ValueError("Run lock changed")
    state = read(lock)
    if state != snapshot(inputs, state["mode"], state["wall_seconds"]):
        raise ValueError("Plan, source or inputs changed")


def rank_run(folder, genes, expected):
    from .heart import PLAN, diagnostics, ranked
    records = []
    for seed in map(int, PLAN["variants"]):
        candidate = folder / f"seed{seed}.h5ad"
        receipt = read(candidate.with_suffix(".json"))
        if receipt != {"seed": seed, "lock": expected, "sha256": digest(candidate)}:
            raise ValueError("Candidate or receipt changed")
        row = diagnostics(candidate, genes, seed)
        records.append({**row, "sha256": receipt["sha256"]})
    return ranked(records)


def worker(folder, inputs, expected):
    from .heart import PLAN, generate, run
    check_lock(folder, inputs, expected)
    genes, stages = run.load_inputs("T2-heart", inputs)
    for seed in map(int, PLAN["variants"]):
        path = folder / f"seed{seed}.h5ad"
        run.write_forecast("T2-heart", genes, *generate(stages, seed), path)
        write(path.with_suffix(".json"), {"seed": seed, "lock": expected, "sha256": digest(path)})
    ranking = rank_run(folder, genes, expected)
    winner = ranking[0]
    final = folder / "selected.h5ad"
    with (folder / f"seed{winner['seed']}.h5ad").open("rb") as src, final.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if digest(final) != winner["sha256"]:
        raise ValueError("Final copy mismatch")
    check_lock(folder, inputs, expected)
    write(folder / "selection.json", {"lock": expected, "ranking": ranking,
                                      "selected_seed": winner["seed"]})


def verify(folder, inputs):
    from .heart import run
    expected = read(folder / "complete.json")["lock"]
    check_lock(folder, inputs, expected)
    genes = run.read_panel(inputs / "panels", run.TASKS["T2-heart"])
    ranking = rank_run(folder, genes, expected)
    winner = ranking[0]
    if (read(folder / "selection.json") != {"lock": expected, "ranking": ranking,
                                            "selected_seed": winner["seed"]}
            or digest(folder / "selected.h5ad") != winner["sha256"]):
        raise ValueError("Selection mismatch")
    print(f"Verified {winner['variant']} seed {winner['seed']}")


def supervise(folder, inputs, mode, seconds):
    folder.mkdir(parents=True, exist_ok=False)
    write(folder / "lock.json", snapshot(inputs, mode, seconds))
    expected = digest(folder / "lock.json")
    command = [sys.executable, "-B", "-m", "harness", "_worker",
               "--inputs", str(inputs), "--run", str(folder), "--lock", expected]
    start = time.monotonic()
    try:
        subprocess.run(command, cwd=ROOT, check=True, timeout=seconds)
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
        write(folder / "failed.json", {"reason": type(exc).__name__, "lock": expected})
        raise
    write(folder / "complete.json", {"lock": expected, "elapsed": time.monotonic() - start})
    print(f"{mode} selection", read(folder / "selection.json")["selected_seed"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["demo", "heart", "verify", "_worker"])
    parser.add_argument("--inputs", type=Path, default=Path("data"))
    parser.add_argument("--run", type=Path)
    parser.add_argument("--seconds", type=int, default=5400)
    parser.add_argument("--lock", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error("The worker budget must be positive")
    if args.action == "demo":
        sys.path.insert(0, str(ROOT / "tests"))
        from smoke_test import fixtures
        with tempfile.TemporaryDirectory() as tmp:
            inputs, folder = Path(tmp) / "data", Path(tmp) / "trial"
            fixtures(inputs)
            supervise(folder, inputs, "synthetic", args.seconds)
            verify(folder, inputs)
        return
    if not args.run:
        parser.error("Specify a run directory with --run")
    folder, inputs = args.run.resolve(), args.inputs.resolve()
    if args.action == "heart":
        supervise(folder, inputs, "local", args.seconds)
    elif args.action == "verify":
        verify(folder, inputs)
    else:
        worker(folder, inputs, args.lock)


if __name__ == "__main__":
    main()
