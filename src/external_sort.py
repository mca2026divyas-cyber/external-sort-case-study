"""Stable external merge sort for CSV log records.

Input CSV columns: timestamp, message. Records are sorted by timestamp while
preserving their original input order when timestamps are equal.
"""
from __future__ import annotations

import argparse
import csv
import heapq
import json
import os
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterator


@dataclass
class SortStats:
    records: int = 0
    initial_runs: int = 0
    merge_passes: int = 0
    disk_reads: int = 0       # logical record reads
    disk_writes: int = 0      # logical record writes
    bytes_read: int = 0
    bytes_written: int = 0
    elapsed_seconds: float = 0.0


def _read_csv(path: Path, stats: SortStats) -> Iterator[tuple[str, int, str]]:
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"timestamp", "message"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain timestamp and message columns")
        for sequence, row in enumerate(reader):
            record = (row["timestamp"], sequence, row["message"])
            stats.disk_reads += 1
            stats.bytes_read += len((row["timestamp"] + "," + row["message"] + "\n").encode("utf-8"))
            yield record


def _write_run(path: Path, rows: list[tuple[str, int, str]], stats: SortStats) -> None:
    rows.sort(key=lambda r: (r[0], r[1]))
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for timestamp, sequence, message in rows:
            writer.writerow((timestamp, sequence, message))
            stats.disk_writes += 1
            stats.bytes_written += len((timestamp + "," + str(sequence) + "," + message + "\n").encode("utf-8"))


def _run_reader(path: Path, stats: SortStats):
    with path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        for timestamp, sequence, message in reader:
            stats.disk_reads += 1
            stats.bytes_read += len((timestamp + "," + sequence + "," + message + "\n").encode("utf-8"))
            yield (timestamp, int(sequence), message)


def _merge_group(paths: list[Path], output: Path, stats: SortStats) -> None:
    """Merge at most fan_in sorted runs using a min-heap."""
    readers = [_run_reader(p, stats) for p in paths]
    heap = []
    for run_index, reader in enumerate(readers):
        try:
            item = next(reader)
            heapq.heappush(heap, (item[0], item[1], run_index, item[2]))
        except StopIteration:
            pass

    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        while heap:
            timestamp, sequence, run_index, message = heapq.heappop(heap)
            writer.writerow((timestamp, sequence, message))
            stats.disk_writes += 1
            stats.bytes_written += len((timestamp + "," + str(sequence) + "," + message + "\n").encode("utf-8"))
            try:
                item = next(readers[run_index])
                heapq.heappush(heap, (item[0], item[1], run_index, item[2]))
            except StopIteration:
                pass


def external_merge_sort(input_csv: str | Path, output_csv: str | Path,
                        run_size: int = 10000, fan_in: int = 4) -> SortStats:
    """Sort a CSV file using bounded in-memory runs and multiway disk merging."""
    if run_size < 1:
        raise ValueError("run_size must be at least 1")
    if fan_in < 2:
        raise ValueError("fan_in must be at least 2")

    input_csv, output_csv = Path(input_csv), Path(output_csv)
    stats = SortStats()
    started = time.perf_counter()

    with tempfile.TemporaryDirectory(prefix="external_sort_") as temp_dir:
        temp = Path(temp_dir)
        runs = []
        buffer = []
        for record in _read_csv(input_csv, stats):
            buffer.append(record)
            stats.records += 1
            if len(buffer) >= run_size:
                run_path = temp / f"run_{len(runs)}.csv"
                _write_run(run_path, buffer, stats)
                runs.append(run_path)
                buffer = []
        if buffer:
            run_path = temp / f"run_{len(runs)}.csv"
            _write_run(run_path, buffer, stats)
            runs.append(run_path)
        stats.initial_runs = len(runs)

        pass_number = 0
        while len(runs) > 1:
            pass_number += 1
            next_runs = []
            for group_start in range(0, len(runs), fan_in):
                group = runs[group_start:group_start + fan_in]
                merged_path = temp / f"pass_{pass_number}_run_{len(next_runs)}.csv"
                _merge_group(group, merged_path, stats)
                next_runs.append(merged_path)
            runs = next_runs
            stats.merge_passes += 1

        output_csv.parent.mkdir(parents=True, exist_ok=True)
        if runs:
            # Copy final run to requested output, counting this as a read and write.
            with runs[0].open("r", newline="", encoding="utf-8") as src, \
                 output_csv.open("w", newline="", encoding="utf-8") as dst:
                reader, writer = csv.reader(src), csv.writer(dst)
                writer.writerow(("timestamp", "sequence", "message"))
                for row in reader:
                    stats.disk_reads += 1
                    stats.bytes_read += len((",".join(row) + "\n").encode("utf-8"))
                    writer.writerow(row)
                    stats.disk_writes += 1
                    stats.bytes_written += len((",".join(row) + "\n").encode("utf-8"))
        else:
            with output_csv.open("w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(("timestamp", "sequence", "message"))

    stats.elapsed_seconds = time.perf_counter() - started
    return stats


def in_memory_sort(input_csv: str | Path, output_csv: str | Path) -> SortStats:
    """Baseline: load all rows into memory and sort them."""
    input_csv, output_csv = Path(input_csv), Path(output_csv)
    stats = SortStats()
    started = time.perf_counter()
    rows = []
    with input_csv.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not {"timestamp", "message"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV must contain timestamp and message columns")
        for sequence, row in enumerate(reader):
            rows.append((row["timestamp"], sequence, row["message"]))
            stats.disk_reads += 1
            stats.records += 1
    rows.sort(key=lambda r: (r[0], r[1]))
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("timestamp", "sequence", "message"))
        for timestamp, sequence, message in rows:
            writer.writerow((timestamp, sequence, message))
            stats.disk_writes += 1
    stats.elapsed_seconds = time.perf_counter() - started
    return stats


def main():
    parser = argparse.ArgumentParser(description="Sort large log CSV files")
    parser.add_argument("input", help="Input CSV with timestamp,message columns")
    parser.add_argument("output", help="Output sorted CSV")
    parser.add_argument("--run-size", type=int, default=10000)
    parser.add_argument("--fan-in", type=int, default=4)
    parser.add_argument("--method", choices=("external", "memory"), default="external")
    args = parser.parse_args()
    if args.method == "external":
        stats = external_merge_sort(args.input, args.output, args.run_size, args.fan_in)
    else:
        stats = in_memory_sort(args.input, args.output)
    print(json.dumps(asdict(stats), indent=2))


if __name__ == "__main__":
    main()
