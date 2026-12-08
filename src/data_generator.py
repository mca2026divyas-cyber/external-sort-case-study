"""Generate reproducible synthetic log CSV data."""
import argparse
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path


def generate(path, records=100000, seed=42):
    rng = random.Random(seed)
    start = datetime(2026, 1, 1)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(("timestamp", "message"))
        for i in range(records):
            seconds = rng.randrange(max(records // 5, 1))
            stamp = (start + timedelta(seconds=seconds)).isoformat()
            writer.writerow((stamp, f"log event {i:08d} level={rng.choice(['INFO','WARN','ERROR'])}"))
    return path


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--output", default="data/logs.csv")
    p.add_argument("--records", type=int, default=100000)
    p.add_argument("--seed", type=int, default=42)
    a = p.parse_args()
    print(generate(a.output, a.records, a.seed))
