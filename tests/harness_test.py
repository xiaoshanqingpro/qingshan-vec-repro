"""Offline regression checks for selection, receipts and budget enforcement."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.__main__ import supervise, verify
from harness.heart import ranked
from harness.validation import select, total, WEIGHTS
from smoke_test import fixtures


class SelectionTests(unittest.TestCase):
    def test_prior_and_order(self):
        def row(seed, prior, coords, expr):
            return dict(seed=seed, proxy_prior_rank=prior,
                        coordinate_duplicate_fraction=coords,
                        expression_duplicate_fraction=expr)
        baseline = row(0, 1, 0, 0)
        first = row(1, 0, .2, .3)
        for second, winner in [(row(2, 0, .1, .4), 2), (row(2, 0, .2, .1), 2),
                               (row(2, 0, .2, .3), 1)]:
            self.assertEqual(ranked([baseline, second, first])[0]["seed"], winner)

    def test_repeats(self):
        for task, weights in WEIGHTS.items():
            self.assertAlmostEqual(total(task, dict.fromkeys(weights, 50)), 50)
        rows = [dict(candidate=name, scenario="toy", seed=seed, sample=str(seed),
                     baseline=dict.fromkeys(WEIGHTS["T1"], 10),
                     skills=dict.fromkeys(WEIGHTS["T1"], score))
                for name, score in (("a", 12), ("b", 11)) for seed in (17, 101, 202)]
        self.assertEqual(select("T1", rows)["selected"], "a")
        rows[2]["skills"] = rows[2]["baseline"]
        self.assertIsNone(select("T1", rows)["selected"])
        with self.assertRaises(ValueError):
            select("T1", rows[:-1])
        rows[-1]["sample"] = "mismatch"
        with self.assertRaises(ValueError):
            select("T1", rows)

    def test_run(self):
        with TemporaryDirectory() as tmp:
            inputs, folder = Path(tmp) / "data", Path(tmp) / "trial"
            fixtures(inputs)
            supervise(folder, inputs, "synthetic", 120)
            verify(folder, inputs)
            with self.assertRaises(FileExistsError):
                supervise(folder, inputs, "synthetic", 120)
            for name in ("lock.json", "seed1.json", "seed2.h5ad", "selected.h5ad"):
                path = folder / name
                original = path.read_bytes()
                path.write_bytes(b"{}")
                with self.assertRaises(ValueError):
                    verify(folder, inputs)
                path.write_bytes(original)
            failed = Path(tmp) / "short"
            with self.assertRaises(subprocess.TimeoutExpired):
                supervise(failed, inputs, "synthetic", 0.001)
            self.assertFalse((failed / "complete.json").exists())
            self.assertEqual(json.loads((failed / "failed.json").read_text())["reason"],
                             "TimeoutExpired")


if __name__ == "__main__":
    unittest.main()
