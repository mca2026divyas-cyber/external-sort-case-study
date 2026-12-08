# Benchmark and Analysis Report — Case Study 24

## Objective
Compare in-memory sorting with multiway external merge sort for timestamped log records. The central question is not simply which method uses fewer CPU comparisons, but when bounded-memory processing justifies additional disk reads and writes.

## Experimental method
Use `benchmark.py` to generate deterministic input files and repeat each measurement. Keep the Python version, machine, storage device, power mode, and background workload consistent. The script records median elapsed time, logical record reads/writes, run count, and merge passes.

## Results
Run the benchmark on the machine used for submission and paste the generated `results/benchmark.csv` values and graph here. Do not treat timings from another machine as directly comparable. The counters in this project are logical CSV-record operations, not hardware-level disk I/O counters.


### Benchmark Comparison Graph

The following graph compares the execution time of In-Memory Sorting and External Merge Sorting for different input sizes.

![Benchmark Comparison Graph](../results/benchmark_comparison.png)


## Expected analysis
- Small inputs: in-memory sorting will usually be faster because it avoids temporary files and merge passes.
- Larger inputs: external sorting becomes useful when the full input exceeds the memory budget; it trades additional I/O for bounded working memory.
- Increasing `run_size` reduces the number of initial runs and can reduce merge passes, but increases memory consumption.
- Increasing `fan_in` can reduce merge-pass count, but requires more simultaneously open input streams and a larger heap.
- Duplicate timestamps should not change ordering correctness because the original sequence number is used as a tie-breaker.

## Correctness evidence
Run `python -m unittest discover -s tests -v`. Compare external-sort output with the in-memory baseline on small files and inspect sorted timestamp order. The test suite checks duplicate timestamps, empty input, uneven runs, and invalid parameter values.

## Limitations
The project uses CSV text and logical row-level counters. It does not measure OS page-cache misses, physical device operations, or peak resident set size. Python object overhead also means `run_size` is a record-count limit, not an exact byte-level memory cap. A production log sorter should use byte-based buffers, robust CSV quoting accounting, configurable key parsing, and explicit disk-space/error handling.

## Conclusion
External merge sort is the appropriate algorithmic design when the input is larger than available memory. For small inputs, an in-memory sort is a useful baseline and likely faster. The preferred approach depends on input size, memory budget, storage performance, run size, and merge fan-in.
