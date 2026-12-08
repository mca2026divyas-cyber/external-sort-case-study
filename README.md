# Case Study 24 — External Sorting for Large Logs

**Topic:** External merge sort  
**Course:** Data Structures and Algorithm

## Problem
Sort log records when the complete input cannot fit in RAM. The design measures disk I/O as well as CPU work.

## Included
- `src/external_sort.py`: stable external multiway merge sort and in-memory baseline.
- `src/data_generator.py`: deterministic synthetic log generator.
- `tests/`: correctness and edge-case tests.
- `benchmark.py`: repeated benchmark across input sizes, run sizes and fan-in values.
- `docs/DESIGN.md`: model, invariants, pseudocode and complexity.
- `docs/REPORT.md`: analysis template and interpretation guidance.
- `presentation.pptx`: four-slide summary.

## Requirements
Python 3.9+; no third-party packages are required for the sorting code and tests.
For PowerPoint generation, the supplied presentation is already built.

## Run
From the project root:

```bash
python -m src.data_generator --output data/logs.csv --records 100000
python -m src.external_sort data/logs.csv results/sorted.csv --run-size 10000 --fan-in 4
python -m unittest discover -s tests -v
python benchmark.py
```

The sort key is `timestamp`. Equal timestamps retain input order by carrying the original sequence number as a tie-breaker. Output columns are `timestamp,sequence,message`.

## Parameters
- `run_size`: maximum records held in the initial in-memory run buffer.
- `fan_in`: maximum number of sorted runs merged at once.
- Temporary runs are stored in a temporary directory and removed automatically.

## Important interpretation
The `disk_reads` and `disk_writes` counters are logical CSV-record operations performed by the algorithm, not operating-system physical I/O counters. `bytes_read` and `bytes_written` are approximate serialized row-byte totals. Timings depend on machine, filesystem cache, and Python version. Re-run benchmarks on the submission machine and report the environment.

## Deliverables
- `docs/DESIGN.md`: algorithm design document
- `docs/REPORT.md`: benchmark and analysis report
- `src/` and `tests/`: source code and 12 unit tests
- `results/`: benchmark.csv, benchmark_comparison.png, test_output.txt
- `presentation/External_Sorting_Slides.pptx`: 4-slide presentation
