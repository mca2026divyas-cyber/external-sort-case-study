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
        self.write_rows(self.source, [
            ("2026-01-03T10:00:00", "third"),
            ("2026-01-01T10:00:00", "first"),
            ("2026-01-02T10:00:00", "second"),
            ("2026-01-01T10:00:00", "same-time later"),
            ("2026-01-04T10:00:00", "last"),
        ])

    def tearDown(self):
        self.tmp.cleanup()

    def write_rows(self, path, rows):
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(("timestamp", "message"))
            w.writerows(rows)

    def read(self, path):
        with path.open(newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    # ---------- original tests ----------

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

    # ---------- new tests ----------

    def test_hand_worked_example(self):
        # Expected output worked out by hand from the 5 input records.
        out = self.root / "hand.csv"
        external_merge_sort(self.source, out, run_size=2, fan_in=2)
        expected = [
            ("2026-01-01T10:00:00", "first"),
            ("2026-01-01T10:00:00", "same-time later"),
            ("2026-01-02T10:00:00", "second"),
            ("2026-01-03T10:00:00", "third"),
            ("2026-01-04T10:00:00", "last"),
        ]
        self.assertEqual([(r["timestamp"], r["message"]) for r in self.read(out)],
                         expected)

    def test_already_sorted_input(self):
        rows = [(f"2026-01-{d:02d}T10:00:00", f"m{d}") for d in range(1, 8)]
        src = self.root / "sorted_in.csv"
        self.write_rows(src, rows)
        out = self.root / "sorted_out.csv"
        stats = external_merge_sort(src, out, run_size=3, fan_in=2)
        self.assertEqual([(r["timestamp"], r["message"]) for r in self.read(out)],
                         rows)
        self.assertEqual(stats.records, 7)

    def test_reverse_sorted_input(self):
        rows = [(f"2026-01-{d:02d}T10:00:00", f"m{d}") for d in range(7, 0, -1)]
        src = self.root / "reverse_in.csv"
        self.write_rows(src, rows)
        out = self.root / "reverse_out.csv"
        external_merge_sort(src, out, run_size=3, fan_in=2)
        self.assertEqual([r["message"] for r in self.read(out)],
                         [f"m{d}" for d in range(1, 8)])

    def test_uneven_final_run(self):
        # 7 records with run_size=3 -> runs of 3, 3 and 1.
        rows = [(f"2026-01-{d:02d}T10:00:00", f"m{d}") for d in (5, 2, 7, 1, 6, 3, 4)]
        src = self.root / "uneven_in.csv"
        self.write_rows(src, rows)
        out, base = self.root / "uneven_out.csv", self.root / "uneven_base.csv"
        stats = external_merge_sort(src, out, run_size=3, fan_in=2)
        in_memory_sort(src, base)
        self.assertEqual(stats.records, 7)
        self.assertEqual(stats.initial_runs, 3)
        self.assertEqual(self.read(out), self.read(base))

    def test_all_duplicate_keys_keep_input_order(self):
        rows = [("2026-01-01T10:00:00", f"m{i}") for i in range(7)]
        src = self.root / "dups_in.csv"
        self.write_rows(src, rows)
        out = self.root / "dups_out.csv"
        external_merge_sort(src, out, run_size=2, fan_in=2)
        self.assertEqual([r["message"] for r in self.read(out)],
                         [f"m{i}" for i in range(7)])

    def test_stable_across_multiple_merge_passes(self):
        # run_size=1 and fan_in=2 force many merge passes.
        rows = [("2026-01-02T10:00:00", "b0"), ("2026-01-01T10:00:00", "a0"),
                ("2026-01-02T10:00:00", "b1"), ("2026-01-01T10:00:00", "a1"),
                ("2026-01-02T10:00:00", "b2"), ("2026-01-01T10:00:00", "a2")]
        src = self.root / "passes_in.csv"
        self.write_rows(src, rows)
        out = self.root / "passes_out.csv"
        external_merge_sort(src, out, run_size=1, fan_in=2)
        self.assertEqual([r["message"] for r in self.read(out)],
                         ["a0", "a1", "a2", "b0", "b1", "b2"])

    def test_single_record(self):
        src = self.root / "one_in.csv"
        self.write_rows(src, [("2026-01-01T10:00:00", "only")])
        out = self.root / "one_out.csv"
        stats = external_merge_sort(src, out, run_size=3, fan_in=2)
        self.assertEqual(stats.records, 1)
        self.assertEqual([r["message"] for r in self.read(out)], ["only"])

    def test_fan_in_larger_than_number_of_runs(self):
        a, b = self.root / "wide.csv", self.root / "base.csv"
        external_merge_sort(self.source, a, run_size=2, fan_in=10)
        in_memory_sort(self.source, b)
        self.assertEqual(self.read(a), self.read(b))


if __name__ == "__main__":
    unittest.main()