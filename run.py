"""Rebuild the research offline."""

import argparse
import json
from pathlib import Path

from study import analyze, read_cache


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    m = read_cache(a.cache)
    a.output.mkdir(parents=True, exist_ok=True)
    data = analyze(m)
    (a.output / "results.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )
    print(
        "Frozen data:",
        data["digest"],
        "sessions",
        len(m.days),
        "closed",
        data["closed"],
    )
    print(
        "Exact attribution checked across",
        sum(map(len, data["metrics"].values())),
        "book-period pairs",
    )
    print("Grid SD", data["grid_std"], "median", data["grid_median"])
    print("Paired bootstrap effects:", len(data["bootstrap"]) * 3)


if __name__ == "__main__":
    main()
