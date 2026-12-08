"""Repeatable comparison of in-memory and external sorting."""
import csv
import statistics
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
            oracle = None
            for method in ("memory", "external"):
                configs = [(None, None)] if method == "memory" else [
                    (r, k) for r in run_sizes for k in fan_ins
                ]
                for run_size, fan_in in configs:
                    measurements = []
                    all_correct = True
                    for rep in range(repeats):
                        target = td / f"out_{method}_{n}_{run_size}_{fan_in}_{rep}.csv"
                        if method == "memory":
                            stats = in_memory_sort(source, target)
                        else:
                            stats = external_merge_sort(source, target, run_size, fan_in)
                        measurements.append(asdict(stats))
                        if method == "memory" and rep == 0:
                            oracle = target.read_bytes()
                        all_correct = all_correct and target.read_bytes() == oracle
                    row = {
                        "records": n, "method": method,
                        "run_size": run_size or "",
                        "fan_in": fan_in or "",
                        "median_seconds": statistics.median(x["elapsed_seconds"] for x in measurements),
                        "disk_reads": measurements[-1]["disk_reads"],
                        "disk_writes": measurements[-1]["disk_writes"],
                        "initial_runs": measurements[-1]["initial_runs"],
                        "merge_passes": measurements[-1]["merge_passes"],
                        "correct": all_correct,
                    }
                    results.append(row)
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(f"Wrote {out_path}")
    return results


def create_benchmark_graph():
    # One line per configuration: (method, run_size, fan_in) -> {records: seconds}
    series = {}

    with open(ROOT / "results" / "benchmark.csv", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            key = (row["method"], row["run_size"], row["fan_in"])
            series.setdefault(key, {})[int(row["records"])] = float(row["median_seconds"])

    plt.figure(figsize=(10, 6))

    for (method, run_size, fan_in), points in sorted(series.items()):
        sizes = sorted(points)
        times = [points[s] for s in sizes]
        if method == "memory":
            label = "In-Memory Sort"
            style = {"color": "black", "linewidth": 2.5}
        else:
            label = f"External (run size {run_size}, fan-in {fan_in})"
            style = {"linestyle": "-" if fan_in == "2" else "--"}
        plt.plot(sizes, times, marker="o", label=label, **style)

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
    benchmark()
    create_benchmark_graph()