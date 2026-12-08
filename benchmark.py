"""Repeatable comparison of in-memory and external sorting."""
import csv
import statistics
import subprocess
import sys
import tempfile
import matplotlib.pyplot as plt
from pathlib import Path
from src.data_generator import generate
from src.external_sort import external_merge_sort, in_memory_sort
from dataclasses import asdict

ROOT = Path(__file__).parent


def benchmark(records_list=(1000, 10000, 50000), repeats=3,
              run_sizes=(1000, 5000), fan_ins=(2, 4)):
    out_path = ROOT / "results" / "benchmark.csv"
    out_path.parent.mkdir(exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for n in records_list:
            source = generate(td / f"logs_{n}.csv", n, seed=42)
            for method in ("memory", "external"):
                configs = [(None, None)] if method == "memory" else [
                    (r, k) for r in run_sizes for k in fan_ins
                ]
                for run_size, fan_in in configs:
                    measurements = []
                    for rep in range(repeats):
                        target = td / f"out_{method}_{n}_{run_size}_{fan_in}_{rep}.csv"
                        if method == "memory":
                            stats = in_memory_sort(source, target)
                        else:
                            stats = external_merge_sort(source, target, run_size, fan_in)
                        measurements.append(asdict(stats))
                    row = {
                        "records": n, "method": method,
                        "run_size": run_size or "",
                        "fan_in": fan_in or "",
                        "median_seconds": statistics.median(x["elapsed_seconds"] for x in measurements),
                        "disk_reads": measurements[-1]["disk_reads"],
                        "disk_writes": measurements[-1]["disk_writes"],
                        "initial_runs": measurements[-1]["initial_runs"],
                        "merge_passes": measurements[-1]["merge_passes"],
                    }
                    results.append(row)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"Wrote {out_path}")
    return results


if __name__ == "__main__":
    benchmark()

def create_benchmark_graph():
    grouped = {}

    with open(ROOT / "results" / "benchmark.csv", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            records = int(row["records"])
            method = row["method"]
            seconds = float(row["median_seconds"])

            grouped.setdefault((records, method), []).append(seconds)

    plt.figure(figsize=(10, 6))

    for method, label in [
        ("memory", "In-Memory Sorting"),
        ("external", "External Merge Sorting")
    ]:
        sizes = []
        times = []

        for (records, current_method), values in sorted(grouped.items()):
            if current_method == method:
                sizes.append(records)
                times.append(statistics.mean(values))

        plt.plot(sizes, times, marker="o", label=label)

    plt.xlabel("Number of Records")
    plt.ylabel("Median Execution Time (seconds)")
    plt.title("In-Memory Sorting vs External Merge Sorting")
    plt.legend()
    plt.grid(True)
    plt.tight_layout()

    output = ROOT / "results" / "benchmark_comparison.png"
    plt.savefig(output, dpi=300)

    print(f"Graph saved successfully: {output}")

    plt.show()


if __name__ == "__main__":
    create_benchmark_graph()

