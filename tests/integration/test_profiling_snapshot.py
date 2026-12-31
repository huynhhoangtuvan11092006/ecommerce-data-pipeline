"""Replay the CLI scripts against the local Olist snapshot in isolation."""

import csv
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase


ROOT = Path(__file__).resolve().parents[2]


def rows(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.reader(stream))


class ProfilingSnapshot(TestCase):
    def test_local_snapshot(self):
        raw = ROOT / "data/raw"
        baseline = ROOT / "docs/profiling"
        self.assertEqual(len(list(raw.glob("*.csv"))), 9, "Expected nine local Olist files")
        with TemporaryDirectory() as temp:
            workspace = Path(temp)
            for source, pattern in [(raw, "*.csv"), (ROOT / "src/profiling", "*.py")]:
                target = workspace / source.relative_to(ROOT)
                target.mkdir(parents=True)
                for path in source.glob(pattern):
                    shutil.copyfile(path, target / path.name)

            scripts = sorted((workspace / "src/profiling").glob("*.py"))
            for script in scripts:
                run = subprocess.run(
                    [sys.executable, "-X", "utf8", str(script)],
                    cwd=workspace, capture_output=True, encoding="utf-8", timeout=120,
                )
                self.assertEqual(run.returncode, 0, f"{script.name}: {run.stderr}")

            output = workspace / "docs/profiling"
            overview = rows(output / "dataset_overview.csv")
            orders = next(row for row in overview if row[0] == "olist_orders_dataset.csv")
            self.assertEqual(orders[1:3], ["99441", "8"])
            reports = list(output.glob("*.csv"))
            self.assertEqual(len(reports), 15)
            for report in reports:
                with self.subTest(report=report.name):
                    actual = rows(report)
                    if report.name == "data_types_analysis.csv":
                        # Sample values are local-only. A fresh checkout may lack this CSV.
                        self.assertEqual(len(actual) - 1, 52)
                        if not (baseline / report.name).exists():
                            continue
                    self.assertTrue(actual == rows(baseline / report.name), report.name)
