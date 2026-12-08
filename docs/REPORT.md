# Benchmark and Analysis Report: External Sorting for Large Logs

Case Study No. 24 · Data Structures and Algorithm · ITM Skills University · Divya More · MCA (2026-28) · Roll no: 34

## 1. Summary

This report compares an in-memory sort with a multiway external merge sort on synthetic log records, using measured runtimes, disk read and write counts, and a correctness check on every run. Three findings stand out:

1. **Correctness.** The external sort produced output identical to the in-memory baseline in all 12 external configurations, and all 12 unit tests pass.
2. **Measured I/O matches theory exactly.** Every configuration read and wrote exactly N(P + 2) records, where P is the number of merge passes, as derived in the algorithm design document.
3. **On data that fits in memory, the in-memory sort wins.** External sorting was 1.8 to 7.2 times slower. Within external sorting, a larger run size and a larger fan-in reduced both I/O and runtime.

The benchmark data fits comfortably in memory, so these results measure the overhead of external sorting. They do not show its benefit at sizes that exceed memory, which is the situation the method is designed for.

## 2. Problem and Objective

A monitoring system must sort log records that do not fit in available memory, so the design must account for disk reads and writes and not only CPU comparisons. The objective of this study is to:

- implement a correct stable external merge sort and an in-memory baseline;
- evaluate correctness on edge cases with reproducible tests;
- measure runtime and operation counts across input sizes, run sizes and merge fan-ins;
- compare observed behavior with theoretical complexity, and identify the conditions that favor each approach.

## 3. Method

### 3.1 Algorithms

**External merge sort (primary solution).** Phase 1 reads up to M records (`run_size`), sorts them in memory and writes them to disk as a sorted run. Phase 2 repeatedly merges groups of up to k runs (`fan_in`) with a min-heap until one run remains, then copies it to the output file. Each record carries its input position as a sequence number, and records are ordered by `(timestamp, sequence)`. This makes the sort stable.

**In-memory sort (baseline).** All records are loaded into a list, sorted with the same `(timestamp, sequence)` key, and written out. It uses O(N) memory.

### 3.2 Experimental setup

The same generated input file is used for every method and configuration at a given N, so differences are not caused by different data. Every run executes in a temporary directory that is removed afterwards.

| Item | Value |
|---|---|
| Machine | MacBook Air 13-inch, Apple M5 chip, 16 GB memory |
| Operating system | macOS Tahoe 26.5.1 |
| Language and environment | Python 3.15.2 in a virtual environment (`.venv`) |
| Libraries | Standard library (`csv`, `heapq`, `time`, `tempfile`), matplotlib for the graph |
| Input data | Synthetic log records (`timestamp`, `message`) from the project's data generator, with fixed seed 42 |
| Input sizes N | 1,000; 10,000; 50,000 records |
| Run sizes M | 1,000 and 5,000 records |
| Fan-ins k | 2 and 4 |
| Repetitions | 3 per configuration |
| Timing | `time.perf_counter()`, reporting the median of the 3 runs |

### 3.3 Metrics

The metrics are median runtime in seconds (less sensitive than the mean to one slow outlier), logical disk reads and writes counted inside the code (not physical blocks), initial runs and merge passes from the sort statistics, and a correctness flag that is true when the output is byte-for-byte identical to the in-memory baseline on every repetition.

### 3.4 Reproducibility

`python benchmark.py` regenerates `results/benchmark.csv` and `results/benchmark_comparison.png`. `pytest -v` runs the 12 tests, and its output is saved in `results/test_output.txt`. All source files are listed in `README.md`.

## 4. Results

### 4.1 Full benchmark table

Times are the median of 3 runs. Reads and writes are equal in every row. Runs is the number of initial sorted runs and Passes is the number of merge passes.

| N | Method | Run size | Fan-in | Median time (s) | Reads = writes | Runs | Passes | Correct |
|---|---|---|---|---|---|---|---|---|
| 1,000 | In-memory | n/a | n/a | 0.0016 | 1,000 | n/a | n/a | n/a (baseline) |
| 1,000 | External | 1,000 | 2 | 0.0033 | 2,000 | 1 | 0 | True |
| 1,000 | External | 1,000 | 4 | 0.0031 | 2,000 | 1 | 0 | True |
| 1,000 | External | 5,000 | 2 | 0.0032 | 2,000 | 1 | 0 | True |
| 1,000 | External | 5,000 | 4 | 0.0028 | 2,000 | 1 | 0 | True |
| 10,000 | In-memory | n/a | n/a | 0.0137 | 10,000 | n/a | n/a | n/a (baseline) |
| 10,000 | External | 1,000 | 2 | 0.0770 | 60,000 | 10 | 4 | True |
| 10,000 | External | 1,000 | 4 | 0.0522 | 40,000 | 10 | 2 | True |
| 10,000 | External | 5,000 | 2 | 0.0387 | 30,000 | 2 | 1 | True |
| 10,000 | External | 5,000 | 4 | 0.0401 | 30,000 | 2 | 1 | True |
| 50,000 | In-memory | n/a | n/a | 0.0713 | 50,000 | n/a | n/a | n/a (baseline) |
| 50,000 | External | 1,000 | 2 | 0.5136 | 400,000 | 50 | 6 | True |
| 50,000 | External | 1,000 | 4 | 0.3236 | 250,000 | 50 | 3 | True |
| 50,000 | External | 5,000 | 2 | 0.3814 | 300,000 | 10 | 4 | True |
| 50,000 | External | 5,000 | 4 | 0.2686 | 200,000 | 10 | 2 | True |

The in-memory rows show reads and writes of N each, with no intermediate files.

### 4.2 Runtime graph

<img src="../results/benchmark_comparison.png" width="480" alt="Figure 1: Median runtime against number of records">

**Figure 1.** Median runtime against number of records for the in-memory sort (black line) and the four external configurations (run size 1,000 or 5,000, fan-in 2 as solid lines and fan-in 4 as dashed lines).

The graph shows five lines that all rise with N. The in-memory line is the lowest at every size. Among the external lines, the one with run size 5,000 and fan-in 4 is lowest and the one with run size 1,000 and fan-in 2 is highest, and the gaps widen as N grows.

### 4.3 External sort relative to the baseline

Slowdown is the external median time divided by the in-memory median time at the same N.

| N | Run 1,000, k=2 | Run 1,000, k=4 | Run 5,000, k=2 | Run 5,000, k=4 |
|---|---|---|---|---|
| 1,000 | 2.1× | 2.0× | 2.1× | 1.8× |
| 10,000 | 5.6× | 3.8× | 2.8× | 2.9× |
| 50,000 | 7.2× | 4.5× | 5.3× | 3.8× |

## 5. Analysis

### 5.1 Theory against observation: I/O counts

With N records, R = ceil(N / M) initial runs and fan-in k, the number of merge passes is P = ceil(log_k R). The implementation reads the input once, writes the runs once, reads and writes every record once per merge pass, and finally copies the result to the output file. That gives **N(P + 2) reads and N(P + 2) writes**.

Every row in Section 4.1 matches this formula exactly. For example, at N = 50,000 with run size 1,000 there are 50 runs. Fan-in 2 needs 6 passes, giving 50,000 × 8 = 400,000 reads and writes, and fan-in 4 needs 3 passes, giving 50,000 × 5 = 250,000. For N = 1,000, a single run is produced, no merge pass occurs, and the 2N count comes only from writing the run and copying it to the output. The exact agreement shows that the code performs the intended number of passes and the counters measure what the theory describes.

### 5.2 Effect of fan-in

A larger fan-in reduces the number of passes because each pass reduces the run count by a factor of k. At N = 50,000 and run size 1,000, moving from fan-in 2 to 4 cut passes from 6 to 3, I/O from 400,000 to 250,000 (a 37.5% reduction) and runtime from 0.514 s to 0.324 s (a 37% reduction). At run size 5,000 the reductions were 33% in I/O and 30% in runtime. Runtime follows I/O closely, which supports the case study's premise that disk operations, not only comparisons, drive the cost.

### 5.3 Effect of run size (buffer size)

A larger run size produces fewer, longer initial runs, which can reduce the number of passes. At N = 50,000 and fan-in 2, increasing the run size from 1,000 to 5,000 reduced runs from 50 to 10, passes from 6 to 4, and runtime from 0.514 s to 0.381 s. The price is memory: the buffer holds M records at once.

At N = 10,000 with run size 5,000 there are only 2 runs, so fan-in 2 and 4 both need one pass and perform identical I/O (30,000). Their small timing difference (0.0387 s against 0.0401 s) is noise, a reminder that only 3 repetitions were taken.

### 5.4 Why in-memory wins here, and when each approach is preferred

The in-memory sort performs N reads and N writes with no intermediate files. The external sort performs N(P + 2) of each, plus the CPU work of heap operations, and for each configuration here P + 2 ranges from 2 to 8. The slowdown therefore ranges from about 2× (no merge pass at N = 1,000) to about 7× (six passes at N = 50,000). The CPU complexity of both methods is O(N log N), so the difference is the extra I/O, not a different asymptotic order of comparisons.

The workload decides which approach to use:

- **Data fits in memory:** use the in-memory sort. It is simpler and faster, as measured here.
- **Data exceeds memory:** the in-memory approach is no longer possible, and external merge sort is the appropriate method. Its memory use is bounded by M records during run generation and by k records during merging, whatever the value of N.
- **Within external sorting:** use the largest run size memory allows, and a fan-in large enough that few passes are needed, since both reduce I/O and runtime.

The benchmark did not test the second condition, because all input sizes fit in 16 GB of memory. The analysis is therefore supported by measurement only for the first condition and for comparisons between external configurations.

## 6. Correctness Evidence

- **Benchmark check.** In every one of the 12 external configurations, on all 3 repetitions, the output was byte-for-byte identical to the in-memory baseline output. The `correct` column in `benchmark.csv` is True in every row.
- **Unit tests.** pytest reports 12 passed. The tests cover duplicate keys, stable order (including across many merge passes), already sorted input, reverse-sorted input, an uneven final run, all-duplicate keys, an empty file, a single record, a fan-in larger than the number of runs, invalid parameters, a hand-worked expected output, and agreement with the baseline.
- **Expected outputs.** The hand-worked test fixes the exact expected output for a five-record input with two equal timestamps, so a stability error would fail it.

## 7. Limitations

- **Data fits in memory.** The largest input (50,000 records) is far smaller than the machine's 16 GB of memory, so the benchmark shows overhead and cannot show where external sorting becomes necessary.
- **Operating-system caching.** The operating system keeps recently written files in memory, so "disk" reads and writes here are partly served from cache. On a real system with data larger than memory, or on slower storage, the I/O cost, and so the gap between the methods, would likely be larger.
- **Logical counts, memory not profiled.** The counters count records read and written, not physical disk blocks or seeks. Memory is bounded by design (M and k records) and was not profiled.
- **Small sample.** Each configuration was timed 3 times on one machine with one data seed. Differences of a few percent, such as the one in Section 5.3, are within noise.
- **Implementation overhead.** Every intermediate run file is kept until the sort finishes, so peak temporary disk use is about (P + 1) · N records. Deleting runs once consumed would reduce this to about 2N. The final copy to the output file adds N reads and N writes, which a production implementation could avoid by writing the last merge directly to the output.

## 8. Conclusion and Recommendation

The external merge sort is correct, stable and behaves exactly as the theory predicts: its measured reads and writes equal N(P + 2) in every configuration, and its runtime tracks I/O, improving with larger run size and larger fan-in. On inputs that fit in memory, the in-memory sort is faster by a factor of about 2 to 7, so it should be used whenever the data fits.

**Recommendation.** For log files that exceed available memory, use external merge sort with the largest run size memory permits and a fan-in of at least 4, which was the best configuration measured (run size 5,000, fan-in 4). For data that fits in memory, use the in-memory sort. To confirm the crossover point on a real workload, the benchmark should be repeated with inputs larger than memory and with the operating-system cache controlled.
