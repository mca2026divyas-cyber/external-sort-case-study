# Algorithm Design Document

## 1. Computational model

**Input:** A CSV file with header `timestamp,message`; each data row is one log record. Timestamps are compared lexicographically, so the required format should be consistently sortable (for example ISO-8601 timestamps with the same timezone convention).

**Output:** A CSV file sorted in nondecreasing timestamp order, with columns `timestamp,sequence,message`. `sequence` is the zero-based original input position.

**Assumptions:** The input is readable; the output directory is writable; a run buffer of `run_size` records and a merge heap of at most `fan_in` records fit in memory. Temporary disk space is available.

**Constraints:** `run_size >= 1`, `fan_in >= 2`. Duplicate timestamps are permitted. Empty input is permitted.

## 2. Data structures
- Bounded list buffer for each initial run.
- Temporary files containing sorted runs.
- Min-heap containing at most one current record from each run being merged.
- Original sequence number to enforce stable ordering.

## 3. Pseudocode

```text
EXTERNAL-SORT(input, output, run_size, fan_in):
    runs = []
    while records remain in input:
        buffer = read at most run_size records
        attach each record's original sequence number
        sort buffer by (timestamp, sequence)
        write buffer as a temporary run
        append run path to runs

    while number of runs > 1:
        next_runs = []
        partition runs into groups of at most fan_in
        for each group:
            merge group with a min-heap
            write merged output as a new temporary run
            append new run to next_runs
        runs = next_runs

    copy the final run to output
```

## 4. Correctness invariants
1. **Run ordering:** Every initial run is sorted by `(timestamp, sequence)` after its in-memory sort.
2. **Heap invariant:** During a merge, the heap contains the smallest not-yet-written record from each nonempty input run.
3. **Merge ordering:** Removing the heap minimum and replacing it with the next record from that same run emits records in sorted `(timestamp, sequence)` order.
4. **Stability:** The original sequence number is the second sort key, so records with equal timestamps preserve input order.
5. **Record preservation:** Each input record is written once in run generation and then propagated through merge passes; no record is intentionally dropped or duplicated.

Together these establish sorted output and preservation of all input records.

## 5. Complexity

Let `N` be the number of records, `M` the maximum records per initial run, and `K` the merge fan-in.

- Initial run generation: `O(N log M)` CPU comparisons.
- Each merge pass: `O(N log K)` CPU work using a heap.
- Number of initial runs: `R = ceil(N/M)`.
- Number of merge passes: approximately `ceil(log_K R)`.
- Total CPU: `O(N log M + N log K * ceil(log_K R))`.
- Buffer memory: `O(M + K)` records, excluding Python object/string overhead.
- I/O: each record is read/written during run creation, each merge pass, and final output copying. For `P` merge passes, logical record I/O is approximately `N * (2 + 2P)` operations (initial read/write, each pass read/write, final copy read/write); the implementation counters can be inspected for exact measured counts.

## 6. Baseline and trade-offs
The in-memory baseline loads all records and sorts them with Python's Timsort: `O(N log N)` time and `O(N)` memory. It is simple and often faster for small inputs because it avoids temporary-run management. External merge sort bounds working memory and is suitable when the full input does not fit RAM, at the cost of extra disk I/O and temporary storage.

## 7. Edge cases
Duplicate keys, already sorted input, reverse-sorted input, a final run smaller than `run_size`, fewer than `fan_in` runs, empty input, and invalid parameters should be checked. Tests cover duplicate keys, uneven final runs, empty input, baseline agreement, and parameter validation. Further workload tests can be added for sorted/reverse-sorted inputs.
