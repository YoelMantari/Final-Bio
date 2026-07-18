"""Calculate paired comparisons for the replicated base layouts."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.layout_analysis import analyze_paired_layouts  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/base_scenarios.csv"))
    parser.add_argument("--output", type=Path, default=Path("data/layout_pairwise_comparisons.csv"))
    args = parser.parse_args()
    result = analyze_paired_layouts(pd.read_csv(args.input))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False)
    print(result.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
