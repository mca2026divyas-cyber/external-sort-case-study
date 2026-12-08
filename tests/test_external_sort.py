import csv
import tempfile
import unittest
from pathlib import Path
from src.external_sort import external_merge_sort, in_memory_sort


class ExternalSortTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "input.csv"
        with self.source.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(("timestamp", "message"))
            w.writerows([
                ("2026-01-03T10:00:00", "third"),
                ("2026-01-01T10:00:00", "first"),
                ("2026-01-02T10:00:00", "second"),
                ("2026-01-01T10:00:00", "same-time later"),
                ("2026-01-04T10:00:00", "last"),
            ])

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, path):
        with path.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def test_external_sorted_and_stable(self):
        out = self.root / "external.csv"
        stats = external_merge_sort(self.source, out, run_size=2, fan_in=2)
        rows = self.read(out)
        self.assertEqual([r["timestamp"] for r in rows],
                         sorted(r["timestamp"] for r in rows))
        self.assertEqual(rows[0]["message"], "first")
        self.assertEqual(rows[1]["message"], "same-time later")
        self.assertEqual(stats.records, 5)
        self.assertGreater(stats.initial_runs, 1)

    def test_matches_memory_baseline(self):
        a, b = self.root / "a.csv", self.root / "b.csv"
        external_merge_sort(self.source, a, run_size=2, fan_in=3)
        in_memory_sort(self.source, b)
        self.assertEqual(self.read(a), self.read(b))

    def test_empty_file(self):
        empty = self.root / "empty.csv"
        with empty.open("w", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow(("timestamp", "message"))
        out = self.root / "empty_sorted.csv"
        stats = external_merge_sort(empty, out, run_size=3, fan_in=2)
        self.assertEqual(stats.records, 0)
        self.assertEqual(self.read(out), [])

    def test_invalid_parameters(self):
        with self.assertRaises(ValueError):
            external_merge_sort(self.source, self.root / "x.csv", run_size=0)
        with self.assertRaises(ValueError):
            external_merge_sort(self.source, self.root / "x.csv", fan_in=1)


if __name__ == "__main__":
    unittest.main()
